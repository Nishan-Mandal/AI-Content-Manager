from typing import Dict, Any, Optional, List
from datetime import datetime, timezone
from app.repositories.base_repository import BaseRepository
from app.core.logger import logger

class LogRepository(BaseRepository):
    def __init__(self):
        super().__init__("generation_logs")

    async def init_generation_log(self, generation_id: str, article_id: str, business_id: str) -> Dict[str, Any]:
        now = datetime.now(timezone.utc).isoformat()
        initial_record = {
            "generation_id": generation_id,
            "article_id": article_id,
            "business_id": business_id,
            "overall_status": "processing",
            "current_step": "context_loading",
            "progress_percentage": 5,
            "steps": [],
            "created_at": now,
            "updated_at": now
        }
        await self.set_doc(generation_id, initial_record)
        return initial_record

    async def record_step(
        self,
        generation_id: str,
        step_name: str,
        display_name: str,
        status: str,
        summary: Optional[str] = None,
        started_at: Optional[str] = None,
        completed_at: Optional[str] = None,
        duration_sec: Optional[float] = None,
        progress_percentage: Optional[int] = None
    ):
        """
        Appends or updates a step record in the generation's step array.
        """
        try:
            log_doc = await self.get_by_id(generation_id) or {}
            steps: List[Dict[str, Any]] = log_doc.get("steps", [])

            # Check if step already exists
            existing_step = next((s for s in steps if s.get("step_name") == step_name), None)
            now = datetime.now(timezone.utc).isoformat()

            if existing_step:
                existing_step["status"] = status
                if summary:
                    existing_step["summary"] = summary
                if completed_at:
                    existing_step["completed_at"] = completed_at
                if duration_sec is not None:
                    existing_step["duration_sec"] = duration_sec
            else:
                step_obj = {
                    "step_name": step_name,
                    "display_name": display_name,
                    "status": status,
                    "summary": summary,
                    "started_at": started_at or now,
                    "completed_at": completed_at,
                    "duration_sec": duration_sec
                }
                steps.append(step_obj)

            update_payload = {
                "steps": steps,
                "current_step": step_name,
                "updated_at": now
            }
            if progress_percentage is not None:
                update_payload["progress_percentage"] = progress_percentage

            await self.update_doc(generation_id, update_payload)
            logger.debug(f"[LogRepository] Step '{step_name}' updated to '{status}' for gen {generation_id}")
        except Exception as e:
            logger.error(f"Error recording step for gen {generation_id}: {e}")

    async def complete_generation_log(self, generation_id: str, total_duration_sec: Optional[float] = None):
        now = datetime.now(timezone.utc).isoformat()
        payload = {
            "overall_status": "completed",
            "progress_percentage": 100,
            "total_duration_sec": total_duration_sec,
            "completed_at": now,
            "updated_at": now
        }
        await self.update_doc(generation_id, payload)

    async def fail_generation_log(
        self,
        generation_id: str,
        error_message: str,
        total_duration_sec: Optional[float] = None
    ):
        now = datetime.now(timezone.utc).isoformat()
        payload = {
            "overall_status": "failed",
            "error_message": error_message,
            "total_duration_sec": total_duration_sec,
            "completed_at": now,
            "updated_at": now
        }
        await self.update_doc(generation_id, payload)

log_repository = LogRepository()

