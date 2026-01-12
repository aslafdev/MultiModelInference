import redis
import json 
import time
from typing import Optional
from shared.schemas.jobs import JobStatus, Job, JobEvent
from shared.schemas.jobs import ModelStatus, ModelEvent, get_model_mapping
class JobLifecycleService:
    
    @staticmethod
    def update_job_state(redis: redis.Redis, job_id: str, ts: int, status: Optional[JobStatus] = None, error: Optional[str] = None):
        old_status = redis.hget(f"job:{job_id}", "status")
        
        if not old_status:
            return 

        update_data = {
            "updated_at": ts
        }
        
        if status:
            update_data["status"] = status.value
        if error:
            update_data["error_message"] = error

        pipe = redis.pipeline()
        pipe.hset(f"job:{job_id}", mapping=update_data)
        if status and status.value != old_status:
            pipe.srem(f"jobs:status:{old_status}", job_id)
            pipe.sadd(f"jobs:status:{status.value}", job_id)  
        return pipe


    @staticmethod
    def job_started(job_id: str,model_id: str, worker_id: str,redis: redis.Redis):
        ts = int(time.time())
        event = JobEvent(event="STARTED", job_id=job_id, model_id=model_id, src=worker_id, ts=ts).model_dump_json()
        pipe =  JobLifecycleService.update_job_state(redis, job_id, ts, status=JobStatus.RUNNING)
        pipe.rpush("queue:events", event)
        pipe.execute()
       
    @staticmethod
    def job_progress(job_id:str, model_id: str, worker_id:str, current:int, total:int, phase:str, redis: redis.Redis):
        ts = int(time.time())
        pipe = JobLifecycleService.update_job_state(redis, job_id, ts)
        event = JobEvent(
            event="PROGRESS",
            job_id=job_id,
            model_id=model_id,
            src=worker_id,
            ts=ts,
            current=current,
            total=total,
            phase=phase
        ).model_dump_json()
      
        pipe.rpush("queue:events", event)
        pipe.execute()

    
    @staticmethod
    def job_finished(job_id:str, model_id: str, worker_id:str, redis: redis.Redis):
        ts = int(time.time())
        event = JobEvent(event="FINISHED", job_id=job_id, model_id=model_id, src=worker_id, ts=ts).model_dump_json()
        pipe = JobLifecycleService.update_job_state(redis, job_id, ts, status=JobStatus.FINISHED)
        pipe.rpush("queue:events", event)
        pipe.execute()

    @staticmethod
    def job_failed(job_id:str, model_id: str, worker_id:str, error_message:str, redis: redis.Redis):
        ts = int(time.time())
        event = JobEvent(event="FAILED", job_id=job_id, model_id=model_id, src=worker_id, ts=ts, error_message=error_message).model_dump_json()
        pipe = JobLifecycleService.update_job_state(redis, job_id, ts, status=JobStatus.FAILED, error=error_message)
        pipe.rpush("queue:events", event)
        pipe.execute()
           



class ModelLifecycleService:

    @staticmethod
    def update_model_registry(redis : redis.Redis,redis_model:ModelStatus):
        model_key = f"model:{redis_model.model_id}"
        mapping = get_model_mapping(redis_model)
        pipe = redis.pipeline()
        pipe.hset(model_key, mapping=mapping)
        return pipe


    @staticmethod
    def load_started(model_id: str, worker_id: str, redis: redis.Redis):
        ts = int(time.time())

        event = ModelEvent(event="LOADING", model_id=model_id, src=worker_id, ts=ts).model_dump_json()
        pipe = ModelLifecycleService.update_model_registry(redis, ModelStatus(model_id=model_id, status="LOADING", updated_at=ts, worker_id=worker_id))
        pipe.rpush("queue:events", event)
        pipe.execute()
    
    
    @staticmethod
    def load_finished(model_id: str, worker_id: str, redis: redis.Redis):
        ts = int(time.time())
        event = ModelEvent(event="LOADED", model_id=model_id, src=worker_id, ts=ts).model_dump_json()
        pipe = ModelLifecycleService.update_model_registry(redis, ModelStatus(model_id=model_id, status="LOADED", updated_at=ts, worker_id=worker_id))
        pipe.rpush("queue:events", event) 
        pipe.execute()

    
    @staticmethod
    def load_failed(model_id: str, worker_id: str, error_message: str, redis: redis.Redis):
        ts = int(time.time())
        event = ModelEvent(event="ERROR", model_id=model_id, src=worker_id, ts=ts, error_message=error_message).model_dump_json()
        pipe = ModelLifecycleService.update_model_registry(redis, ModelStatus(model_id=model_id, status="ERROR", updated_at=ts, worker_id=worker_id))
        pipe.rpush("queue:events", event)
        pipe.execute()
