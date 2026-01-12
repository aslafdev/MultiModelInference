import secrets
import time
from typing import Optional, List, Dict
from shared.schemas.jobs import Job, JobStatus
from api.logger import logger
from api.redis import aredis
from shared.schemas.commands import LoadPayload, AnalyzePayload, JobEnvelope
from shared.schemas.jobs import ModelStatus, ModelEvent, get_model_mapping



class ModelAlreadyAssigned(Exception):
    pass

class NoActiveWorkers(Exception):
    pass


class StateManager:
    def __init__(self):
        self.redis = aredis
        self.logger = logger
        
        # Klucze rejestru - Prawda Ostateczna
        self.active_workers_key = "registry:active_workers" # SET: worker_id
        self.managed_models_key = "registry:managed_models" # SET: model_id
        self.model_prefix = "model:"                        # HASH: model:{id}

    # =========================
    # 1. ZARZĄDZANIE STANEM (REGISTRY)
    # =========================

    async def get_model_assignment(self, model_id: str) -> Optional[ModelStatus]:
        """Pobiera dane o modelu"""
        data = await self.redis.hgetall(f"{self.model_prefix}{model_id}")
        return ModelStatus(**data) if data else None
    
    async def get_all_managed_models(self) -> List[ModelStatus]:
        """Pobiera wszystkie zarządzane modele."""
        model_ids = await self.redis.smembers(self.managed_models_key)
        models = []
        if model_ids:
            pipe = self.redis.pipeline()
            for m_id in model_ids:
                pipe.hgetall(f"{self.model_prefix}{m_id}")
            results = await pipe.execute()
            for res in results:
                if res:
                    models.append(ModelStatus(**res))
        return models

    async def unassign_model(self, model_id: str):
        """Usuwa model z rejestrów."""
        pipe = self.redis.pipeline()
        pipe.delete(f"{self.model_prefix}{model_id}")
        pipe.srem(self.managed_models_key, model_id)
        await pipe.execute()
        self.logger.debug(f"Model {model_id} usunięty z rejestrów.")

    async def assign_model_to_best_worker(self, model_id: str) -> Optional[str]:
        """Wybiera najlepszego workera i atomowo rezerwuje miejsce."""
        # 1. Pobierz aktywnych (dostajemy listę stringów)
        active_ids = await self.redis.smembers(self.active_workers_key)
        if not active_ids:
            self.logger.error("Brak aktywnych workerów w rejestrze!")
            return None
        
        worker_load = {w_id: 0 for w_id in active_ids}

        # 2. Oblicz obciążenie
        managed_models = await self.redis.smembers(self.managed_models_key)
        if managed_models:
            pipe = self.redis.pipeline()
            for m_id in managed_models:
                pipe.hget(f"{self.model_prefix}{m_id}", "worker_id")
            
            results = await pipe.execute()
            for res in results:
                if res in worker_load:
                    worker_load[res] += 1

        # 3. Wybór najmniej obciążonego
        best_worker = min(worker_load, key=worker_load.get)
        
        # 4. Rezerwacja w Redis
        model_key = f"{self.model_prefix}{model_id}"
        model_status = ModelStatus(
            model_id=model_id,
            status="QUEUED",
            updated_at=int(time.time()),
            worker_id=best_worker
        )
        pipe = self.redis.pipeline()
        pipe.hset(model_key, mapping=get_model_mapping(model_status))
        pipe.sadd(self.managed_models_key, model_id)
        await pipe.execute()
        
        return model_status

    # =========================
    # 2. ORKIESTRACJA (AKCJE)
    # =========================

    async def request_model_load(self, model_id: str) -> Optional[Job]:
        """Inicjuje ładowanie modelu."""
        assignment  = await self.get_model_assignment(model_id)
        
        if assignment:
            w_id = assignment.worker_id
            if await self.redis.sismember(self.active_workers_key, w_id):
                self.logger.info(f"Model {model_id} już przypisany do {w_id}.")
                return assignment
            else:
                await self.unassign_model(model_id)

        model_status = await self.assign_model_to_best_worker(model_id)
        if not model_status: 
            raise NoActiveWorkers("Brak dostępnych workerów do załadowania modelu.")

        job_id = f"load_{secrets.token_hex(3)}"

        envelope = JobEnvelope(job_id=job_id, cmd='load', payload=LoadPayload(model_id=model_id))
        await self.redis.lpush(f"queue:worker:{model_status.worker_id}", envelope.model_dump_json())
        return model_status



      

    async def request_analysis(self, job_id: str, model_id: str, payload: AnalyzePayload) -> Optional[Job]:
        """Zleca analizę na podstawie istniejącego przypisania."""
        assignment = await self.get_model_assignment(model_id)
        
        if not assignment or assignment.status == "ERROR":
            self.logger.warning(f"Model {model_id} niegotowy do analizy.")
            return None

        worker_id = assignment.worker_id
        if not await self.redis.sismember(self.active_workers_key, worker_id):
            await self.unassign_model(model_id)
            return None

        return await self._create_and_dispatch(job_id, "analyze", model_id, worker_id, payload)

    # =========================
    # 3. DISPATCHER & UTILS
    # =========================

    async def _create_and_dispatch(self, job_id, cmd, model_id, worker_id, payload) -> Job:
        """Tworzy rekord Job i pcha go do kolejki."""
        now = int(time.time())
        job_data = {
            "job_id": job_id,
            "status": JobStatus.QUEUED.value,
            "cmd": cmd,
            "model_id": model_id,
            "worker_id": worker_id,
            "created_at": now,
            "updated_at": now
        }

        pipe = self.redis.pipeline()
        pipe.hset(f"job:{job_id}", mapping=job_data)
        pipe.sadd(f"jobs:status:{JobStatus.QUEUED.value}", job_id)
        envelope = JobEnvelope(job_id=job_id, cmd=cmd, payload=payload)
        pipe.lpush(f"queue:worker:{worker_id}", envelope.model_dump_json())
        await pipe.execute()
        
        return Job(**job_data)

    async def get_job(self, job_id: str) -> Optional[Job]:
        """Pobiera zadanie. Pola numeryczne wciąż wymagają rzutowania int()."""
        data = await self.redis.hgetall(f"job:{job_id}")
        if not data: return None
        
        data["created_at"] = int(data["created_at"])
        data["updated_at"] = int(data["updated_at"])
        return Job.model_validate(data)

state_manager = StateManager()