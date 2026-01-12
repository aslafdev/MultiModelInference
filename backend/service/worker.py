import json
import traceback
import redis
import sys
import signal
import time
import os
from typing import List
from PIL import Image
from pathlib import Path

from shared.config import RESULTS_DIR
from service.redis_manager import RedisConnectionManager
from service.logger import get_logger, init_logger
from shared.schemas.commands import JobEnvelope, LoadPayload, AnalyzePayload, FileLink, AnalyzerArgs
from shared.models.registry import ModelRegistry
from shared.schemas.results import JobResult, FileResultDetail, Artifact
from shared.models.anal_output import AnalyzerOutput
from service.events import WorkerEventEmitter
from service.mongo import ping_mongo
from service.mongo import save_job_result
from service.lifecycle import JobLifecycleService, ModelLifecycleService
from shared.config import abs_path_to_url
from shared.schemas.jobs import JobEvent, ModelEvent



class Worker: 

    def __init__(self, worker_id: str):
        self.worker_id = worker_id
        init_logger(worker_id)
        self.logger = get_logger()

        signal.signal(signal.SIGTERM, self.singal_callback)
        signal.signal(signal.SIGINT, self.singal_callback)

        self.redis_manager = RedisConnectionManager(
            host=os.getenv("REDIS_HOST", "localhost"),
            port=int(os.getenv("REDIS_PORT", 6379)),
            max_connections=6)
        self.r = self.redis_manager.get_client()
        self.queue = f"queue:worker:{self.worker_id}"
        self.shared_queue = "queue:workers"
        self.running = True

        self.registry = ModelRegistry()

        self.state = {
            "state": "IDLE", #IDLE, BUSY
            "job_id": None,
            "cmd": None,
            "models": []
        }


    def singal_callback(self, signum, frame):
        get_logger().info("Shutdown signal")
        self.running = False

    def shutdown(self):
        loaded_models = self.registry.get_loaded_heavy_model_ids()
        models_kesys = [f"model:{m_id}" for m_id in loaded_models]

        pipe = self.r.pipeline()
        ts = int(time.time())
        pipe.srem("registry:active_workers", self.worker_id)
        if models_kesys:
            pipe.srem("registry:managed_models", *loaded_models)
            pipe.delete(*models_kesys)

        for m_id in loaded_models:
            event = ModelEvent(event = "UNASSIGNED", model_id=m_id, src=self.worker_id, ts=ts)
            pipe.rpush("queue:events", event.model_dump_json())
        
        pipe.delete(f"worker:{self.worker_id}:status")
        pipe.execute()    

        self.logger.info("Worker stopped cleanly")
        


    def update_status(self,state: str, job_id: str = None, cmd: str = None): 
        try:
            loaded_models = self.registry.get_loaded_heavy_model_ids()
            self.state["state"] = state
            self.state["job_id"] = job_id
            self.state["cmd"] = cmd
            self.state["models"] = loaded_models
            key = f"worker:{self.worker_id}:status"
            mapping = {
                "state": state,
                "job_id": job_id or "",
                "cmd": cmd or "",
                "models": json.dumps(loaded_models)
            }
            self.r.hset(key, mapping=mapping)
        except Exception as exc:
            self.logger.error(f"Status update error: {exc}")
    


    def run(self):

        ping_mongo()

        self.logger.info(f"Worker started")


        self.registry.discover()
        self.registry.load_utility_models()

        self.logger.info(f"Heavy models available for loading: {self.registry.get_heavy_models_ids()}")
        self.logger.info(f"Utility models loaded: {self.registry.get_utility_models_ids()}")

        self.update_status(state="IDLE")

        self.r.sadd("registry:active_workers", self.worker_id)

      
        q_list = [self.queue, self.shared_queue]

        while self.running:
            try:
                result = self.r.blpop(q_list, timeout=1)

                if result is None:
                    continue

                _, raw_task = result
                self.process_task(data = raw_task)

            except redis.RedisError as exc:
                self.logger.error(f"Redis error: {exc}")
          
        
        self.shutdown()
      
  
    def process_task(self, data):
        job = JobEnvelope.model_validate_json(data)
        self.logger.info(f"Processing job {job.job_id} cmd={job.cmd}")
        self.update_status(state="BUSY", job_id=job.job_id, cmd=job.cmd)

        try:

            if job.cmd == "load":
                self.load_model(job.job_id, job.payload)
            
            elif job.cmd == "analyze" : 
                self.analyze(job.job_id, job.payload)
            else:
                self.logger.warning(f"Unsupported cmd: {job.cmd}")
        finally:
            self.update_status(state="IDLE")
            self.logger.info(f"Finished job {job.job_id} cmd={job.cmd}")


    def load_model(self, job_id: str, payload: LoadPayload):
        model_id = payload.model_id
        
        if model_id in self.registry.get_loaded_heavy_model_ids():
            ModelLifecycleService.load_finished(model_id, self.worker_id, self.r)
            return 

        ModelLifecycleService.load_started(model_id, self.worker_id, self.r)
        try:
            self.registry.load_heavy_model(model_id)
            ModelLifecycleService.load_finished(model_id, self.worker_id, self.r)
        except Exception as exc:
            ModelLifecycleService.load_failed(model_id, self.worker_id, str(exc), self.r)
   

    def analyze(self, job_id: str, payload: AnalyzePayload):
        model_id = payload.model_id
        images: List[FileLink] = payload.images  # Zakładam, że to lista FileLink
        
        analyzer = self.registry.get_analyzer(model_id)
        if not analyzer:
            JobLifecycleService.job_failed(job_id, self.worker_id, "Model nie jest załadowany.", self.r)
            return

        JobLifecycleService.job_started(job_id,model_id=model_id, worker_id=self.worker_id, redis=self.r)
        
        final_table = []
        final_details = {}
      
        try:
            results_dir = RESULTS_DIR /job_id
            results_dir.mkdir(parents=True, exist_ok=True)

            for i, img_link in enumerate(images): # Zmieniono nazwę na img_link
                if not self.running: break

                # Używamy img_link.path do otwarcia, ale zmienną obrazu nazywamy inaczej
                with Image.open(img_link.path) as raw_img:
                    img_rgb = raw_img.convert("RGB")

                # Analiza
                output: AnalyzerOutput = analyzer.analyze(img_rgb, payload.args)
                
            
                input_artifact = Artifact(
                    name=img_link.filename,
                    static_path=abs_path_to_url(img_link.path)
                )
                
                saved_artifacts = []
                for label, art_img in output.artifacts.items():
                    if art_img:
                        # Unikalna nazwa dla artefaktu, np. mask_foto1.jpg
                        art_filename = f"{label}_{img_link.filename}"
                        art_path = results_dir / art_filename
                        art_img.save(art_path)
                        saved_artifacts.append(Artifact(
                            name=label,
                            static_path=abs_path_to_url(art_path)
                        ))

                # Budowanie wiersza tabeli - używamy img_link.filename
                row = {"FILE": img_link.filename}
                row.update(output.table_row)
                final_table.append(row)

                # Klucz w details to teraz czysta nazwa pliku
                final_details[img_link.filename] = {
                    "input": input_artifact,
                    "kv": output.kv,
                    "artifacts": saved_artifacts
                }

                JobLifecycleService.job_progress(job_id,model_id=model_id, worker_id=self.worker_id, current=i+1, total=len(images), phase=f"File: {img_link.filename}", redis=self.r)

            # Budowanie finalnego wyniku
            result = JobResult(
                job_id=job_id,
                model_id=model_id,
                table=final_table,
                details={
                    fname: FileResultDetail(**detail)
                    for fname, detail in final_details.items()
                }
            )
            self.logger.info(f"Analysis job {job_id} completed successfully.")
            
            try:
                save_job_result(result)
                self.logger.info(f"Result for job {job_id} saved to MongoDB.")
            except Exception as mongo_exc:
                self.logger.error(f"Failed to save to MongoDB: {mongo_exc}")

            JobLifecycleService.job_finished(job_id,model_id=model_id, worker_id=self.worker_id, redis=self.r)

        except Exception as e:
            self.logger.error(f"Error during analysis: {e}")
            traceback.print_exc() # Pomocne przy debugowaniu
            JobLifecycleService.job_failed(job_id,model_id=model_id, worker_id=self.worker_id, error=str(e), redis=self.r)