from fastapi import APIRouter, HTTPException, Query
from typing import List, Optional
from api.mongodb import db
from shared.schemas.results import JobHistoryItem, JobResult

router = APIRouter(prefix="/results", tags=["results"])


@router.get("", response_model=List[JobHistoryItem])
async def get_view(
    model_id: Optional[str] = Query(None),
):
    query = {"model_id": model_id} if model_id else {}

    cursor = (
        db["job_results"]
        .find(
            query,
            projection={
                "_id": 0,
                "job_id": 1,
                "model_id": 1,
                "finished_at": 1,
            },
        )
        .sort("finished_at", -1)
    )

    items = [JobHistoryItem(**doc) async for doc in cursor]
    return items


@router.get("/{job_id}", response_model=JobResult)
async def get_job_details(job_id: str):
    doc = await db["job_results"].find_one(
        {"job_id": job_id},
        {"_id": 0},
    )

    if not doc:
        raise HTTPException(status_code=404, detail="Job result not found")

    return JobResult(**doc)
