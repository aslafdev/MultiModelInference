from pydantic import BaseModel 
from typing import Literal
from typing import List
from typing import Union
from pydantic import model_validator

from shared.models.base import AnalyzerArgs




class LoadPayload(BaseModel):
    model_id  : str


class FileLink(BaseModel):
    filename : str
    path : str
    

class AnalyzePayload(BaseModel): 
    model_id : str
    args : AnalyzerArgs
    images : List[FileLink]



class JobEnvelope(BaseModel):
    job_id: str
    cmd: Literal["load", "analyze"]
    payload: Union[
        LoadPayload,
        AnalyzePayload, 
    ]


    @model_validator(mode="after")
    def check_payload_vs_cmd(self):
        if self.cmd == "load" and not isinstance(self.payload, LoadPayload):
            raise ValueError("cmd=load requires LoadPayload")

        if self.cmd == "analyze" and not isinstance(self.payload, AnalyzePayload):
            raise ValueError("cmd=analyze requires AnalyzePayload")

        return self
    



















