import secrets
import json 
import asyncio
from fastapi import APIRouter, Form, Query, Request, UploadFile, File
from typing import List
from fastapi import HTTPException
import shutil 
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import StreamingResponse

from shared.models.manifest import ModelManifest
from api.registry import registry   
from api.orchestrator.state_manager import state_manager
from shared.schemas.jobs import Job 
from shared.schemas.commands import AnalyzePayload, FileLink, JobEnvelope
from shared.models.base import AnalyzerArgs
from shared.config import RESULTS_DIR, STATIC_DIR, ASSETS_DIR
from api.orchestrator.state_manager import NoActiveWorkers, ModelAlreadyAssigned
from shared.schemas.jobs import ModelStatus
from api.orchestrator.events_listener import broker
from api.mongodb import db
from api.logger import logger
from api.schemas.assets import Asset 

router = APIRouter(prefix='/models', tags=['models'])

"""
@router.get("/{model_id}/schema")
async def get_validator_schema(model_id: str):
    Validator = registry.get_validator(model_id)
    return Validator.model_json_schema()
"""

@router.get("/", response_model=List[ModelManifest])
async def list_models():
    models = registry.getManifests()
    return models




@router.get("/status", response_model=List[ModelStatus])
async def get_models_status():
    models_status = await state_manager.get_all_managed_models()
    return models_status


@router.post("/{model_id}/load", response_model=ModelStatus)
async def load_model(model_id: str):
    try:
        model_status = await state_manager.request_model_load(model_id)
    except NoActiveWorkers as e:
        raise HTTPException(status_code=503, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=404, detail=str(e))
    
    return model_status
    

def save_files(files: List[UploadFile],job_id: str) -> List[FileLink]:

    path = RESULTS_DIR / job_id
    path.mkdir(parents=True, exist_ok=True)

    saved_names = []
    for file in files:
        file_path = path / file.filename
        with file_path.open("wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        file.file.close()
        saved_names.append(FileLink(path=str(file_path), filename=file.filename))
    return saved_names



@router.post('/{model_id}/analyze', response_model=Job)
async def analyze(
    model_id: str,
    args: str = Form(..., description="JSON string z parametrami"),
    files: List[UploadFile] = File(...)
):
    print(args)
    try:
        raw_args = json.loads(args)
    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail="Invalid JSON format in args")
    try:
        validated_params = registry.validate_request(model_id, raw_args)
    except Exception as e:
        raise HTTPException(status_code=422, detail=str(e))

    job_id = f"analyze_{secrets.token_hex(3)}" 
    links = await run_in_threadpool(save_files, files, job_id=job_id)

    AnalyzePayloadObj = AnalyzePayload(
        model_id=model_id,
        args = validated_params,
        images=links)
    

    job : Job  = await state_manager.request_analysis(job_id, model_id, AnalyzePayloadObj)
    if not job:
        raise HTTPException(status_code=503, detail="No available workers to process the analysis.")
  
    return job
   
@router.post("/{model_id}/analyze_asset/{asset_id}")
async def analyze_asset(
    model_id: str,
    asset_id: str,
    args: str = Form(..., description="JSON string z parametrami"),
):
    print(args)

    try:
        raw_args = json.loads(args)
    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail="Invalid JSON format in args")
    try:
        validated_params = registry.validate_request(model_id, raw_args)
    except Exception as e:
        raise HTTPException(status_code=422, detail=str(e))
 
    asset_data = await db.assets.find_one({"asset_id": asset_id})
    if not asset_data:
        raise HTTPException(status_code=404, detail=f"Asset {asset_id} not found.") 
    
    asset = Asset.model_validate(asset_data)
    if asset.status != "ready":
        raise HTTPException(status_code=400, detail=f"Asset {asset_id} is not ready for analysis.")
    
    job_id = f"analyze_{secrets.token_hex(3)}"
    links : List[FileLink] = []

    for file_name in asset.files:
        path = ASSETS_DIR / asset_id / file_name
        links.append(FileLink(path=str(path), filename=file_name))
    
    AnalyzePayloadObj = AnalyzePayload(
        model_id=model_id,
        args = validated_params,
        images=links)
    

    job : Job  = await state_manager.request_analysis(job_id, model_id, AnalyzePayloadObj)
    if not job:
        raise HTTPException(status_code=503, detail="No available workers to process the analysis.")
  
    return job
   

       


@router.get("/events")
async def sse_endpoint(request: Request):
    async def event_generator():
        async with broker.session() as queue:
            while True:
                if await request.is_disconnected():
                    break

                try:
                    # 2. Czekamy na dane z krótkim timeoutem dla pingów
                    # Złożoność pobierania z asyncio.Queue to $O(1)$
                    data = await asyncio.wait_for(queue.get(), timeout=20.0)
                    yield data
                
                except asyncio.TimeoutError:
                    #keep alive ping
                    yield ": ping\n\n"
                
                except asyncio.CancelledError:
                    break

    return StreamingResponse(event_generator(), media_type="text/event-stream")