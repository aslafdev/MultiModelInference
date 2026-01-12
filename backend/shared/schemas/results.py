from pydantic import BaseModel, Field
from typing import Dict, List, Optional, Union
from datetime import datetime
from datetime import timezone
# Definicja surowych typów danych
Scalar = Union[int, float, str, bool]


class Artifact(BaseModel):
    name : str
    static_path : str

class FileResultDetail(BaseModel):
    input : Artifact
    kv: Dict[str, Scalar] = Field(default_factory=dict)
    artifacts: List[Artifact] = Field(default_factory=list)

class JobResult(BaseModel):
    job_id : str
    model_id : str
    finished_at : datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    table: List[Dict[str, Scalar]] = Field(default_factory=list)
    details: Dict[str, FileResultDetail] = Field(default_factory=dict)
    
   
class JobHistoryItem(BaseModel):
    job_id: str
    model_id: str
    finished_at: datetime

