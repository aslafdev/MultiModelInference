import json
import time
from typing import Optional
from shared.schemas.jobs import JobStatus

class WorkerEventEmitter:
    def __init__(
        self,
        redis_client,
        worker_id: str,
        job_id: str,
        model_id: str,
        cmd: str 
    ):
        self.redis = redis_client
        self.worker_id = worker_id
        self.cmd = cmd
        self.job_id = job_id
        self.model_id = model_id
        self.job_key = f"job:{self.job_id}"

    # =========================
    # PRIVATE HELPERS
    # =========================

    def _update_model_registry_if_needed(self,model_status: str):
        """
        Aktualizuje stan modelu w Rejestrze tylko jeśli aktualne zadanie to 'load'.
        Dzięki temu StateManager wie, czy model jest gotowy do analizy.
        """
        if self.cmd == "load":
            model_key = f"model:{self.model_id}"
            self.redis.hset(model_key, mapping={
                "status": model_status,
                "updated_at": int(time.time())
            })

    def _update_job_state(
        self, 
        ts:int,
        status: Optional[JobStatus] = None, 
        error: Optional[str] = None,
        model_registry_status: Optional[str] = None
    ):
        """
        Atomowo aktualizuje Hash zadania, indeksy statusów oraz (opcjonalnie) rejestr modeli.
        """

        if self.cmd == "load":
            self._update_model_registry_if_needed(model_registry_status)
        else:

            old_status = self.redis.hget(self.job_key, "status")
            
            if not old_status:
                # Jeśli job nie istnieje (np. wygasł TTL), przerywamy
                return 

            update_data = {
                "updated_at": ts
            }
            
            if status:
                update_data["status"] = status.value
            if error:
                update_data["error_message"] = error

            # Pipeline zapewnia atomowość i wysoką wydajność
            pipe = self.redis.pipeline()
            pipe.hset(self.job_key, mapping=update_data)
            if status and status.value != old_status:
                pipe.srem(f"jobs:status:{old_status}", self.job_id)
                pipe.sadd(f"jobs:status:{status.value}", self.job_id)  
            pipe.execute()

    def _publish(self, payload: dict):
        """Publikuje zdarzenie do ogólnej kolejki eventów dla systemów monitorujących."""
        self.redis.rpush("queue:events", json.dumps(payload))

    def _base_event(self, event: str, ts :int) -> dict:
        """Tworzy bazowy schemat zdarzenia."""
        return {
            "event": event,
            "cmd": self.cmd,
            "job_id": self.job_id,
            "model_id": self.model_id,
            "worker_id": self.worker_id,
            "ts": ts,
        }

    # =========================
    # PUBLIC API
    # =========================

    def job_started(self):
        """Uruchamia zadanie: ustawia status RUNNING oraz model na 'loading'."""
        ts = int(time.time())
        self._update_job_state(
            ts=ts,
            status=JobStatus.RUNNING, 
            model_registry_status="loading"
        )
        self._publish(self._base_event("JOB_STARTED", ts))

    def job_progress(self, current: int, total: int, phase: Optional[str] = None):
        """Raportuje postęp zadania bez zmiany stanu rejestru."""
        ts = int(time.time())
        progress = round(current / total, 2)
        self._update_job_state(ts=ts)
        
        payload = self._base_event("JOB_PROGRESS", ts)
        payload.update({"current": current, "total": total, "progress": progress})
        if phase: 
            payload["phase"] = phase
        self._publish(payload)
        
    def job_finished(self):
        """Kończy zadanie sukcesem: ustawia status FINISHED oraz model na 'loaded'."""
        ts = int(time.time())
        self._update_job_state(
            ts=ts,
            status=JobStatus.FINISHED, 
            model_registry_status="loaded"
        )
        self._publish(self._base_event("JOB_FINISHED", ts))
    def job_failed(self, error_message: str):
        """Zapisuje błąd zadania: ustawia status FAILED oraz model na 'error'."""
        ts = int(time.time())
        self._update_job_state(
            ts=ts,
            status=JobStatus.FAILED, 
            error=error_message, 
            model_registry_status="error"
        )
        
        payload = self._base_event("JOB_FAILED", ts=ts)
        payload["error"] = error_message
        self._publish(payload)

  