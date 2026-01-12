from fastapi import APIRouter, HTTPException, Query
from typing import List, Optional
from api.mongodb import db
from api.schemas.assets import Asset

router = APIRouter(prefix='/assets', tags=['assets'])

@router.get("/", response_model=List[Asset])
async def list_assets(status: Optional[str] = Query(None)):
    """
    Pobiera listę zasobów. 
    Jeśli podano parametr 'status', filtruje wyniki (np. /assets/?status=ready).
    """
    query = {}
    if status:
        query["status"] = status

    cursor = db.assets.find(query).sort("created_at", -1)
    assets_data = await cursor.to_list(length=100)
    
    return [Asset.model_validate(asset) for asset in assets_data]


@router.get("/{asset_id}", response_model=Asset)
async def get_asset(asset_id: str):
    """
    Pobiera szczegóły jednego konkretnego zasobu.
    Przydatne do sprawdzania statusu przetwarzania ZIP.
    """
    asset_data = await db.assets.find_one({"asset_id": asset_id})
    if not asset_data:
        raise HTTPException(status_code=404, detail="Zasób nie istnieje")
    
    return Asset.model_validate(asset_data)