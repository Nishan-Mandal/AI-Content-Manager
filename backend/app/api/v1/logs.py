from fastapi import APIRouter, Depends, HTTPException, status
from app.schemas.log import GenerationStepLog
from app.repositories.log_repository import LogRepository
from app.api.dependencies import get_log_repository

router = APIRouter(prefix="/logs", tags=["Generation Logs & Observability"])

@router.get("/{generation_id}", response_model=GenerationStepLog)
async def get_detailed_generation_logs(
    generation_id: str,
    repo: LogRepository = Depends(get_log_repository)
):
    """
    Fetches the detailed Firestore log for a generation run, including granular step records,
    per-step execution durations, summaries, and overall lifecycle timestamps.
    """
    doc = await repo.get_by_id(generation_id)
    if not doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Generation log '{generation_id}' not found."
        )
    return GenerationStepLog(**doc)
