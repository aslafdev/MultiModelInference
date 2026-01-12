#shared/schemas/jobs.py
from enum import Enum
from pydantic import BaseModel
from typing import Optional
from typing import Literal, Optional
from pydantic import BaseModel 
from typing import Union, Annotated
from pydantic import Field, TypeAdapter


class JobStatus(str, Enum):
    CREATED = "CREATED"
    QUEUED = "QUEUED"
    RUNNING = "RUNNING"
    FINISHED = "FINISHED"
    FAILED = "FAILED"


class Job(BaseModel):
    job_id: str
    status: JobStatus
    cmd: Literal["load", "analyze"]
    model_id: str
    worker_id: Optional[str] = None
    created_at: int
    updated_at: int
    error_message: Optional[str] = None


class JobEvent(BaseModel):
    type : Literal['job'] = 'job'
    event: Literal["STARTED", "PROGRESS", "FINISHED", "FAILED"]
    job_id: str
    model_id:str
    src: str
    ts: int
    current: Optional[int] = None
    total: Optional[int] = None
    phase: Optional[str] = None
    error_message: Optional[str] = None
   

class ModelStatus(BaseModel):
    model_id: str
    status: Literal["QUEUED","LOADING", "LOADED", "ERROR"]
    updated_at: int
    worker_id: Optional[str] = None
    error: Optional[str] = None


class ModelEvent(BaseModel):
    type : Literal['model'] = 'model'
    event: Literal["LOADING", "LOADED", "ERROR", "UNASSIGNED"]
    model_id: str
    src: str
    ts: int
    error_message: Optional[str] = None


Event = Annotated[Union[JobEvent, ModelEvent], Field(discriminator="type")]

event_adapter = TypeAdapter(Event)


def get_model_mapping(model_status: ModelStatus):
    mapping = {
        "model_id": model_status.model_id,
        "status": model_status.status,
        "updated_at": model_status.updated_at,
    }
    if model_status.worker_id is not None:
        mapping["worker_id"] = model_status.worker_id
    if model_status.error is not None:
        mapping["error"] = model_status.error
    return mapping  

