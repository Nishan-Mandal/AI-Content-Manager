import time
from abc import ABC, abstractmethod
from typing import Dict, Any
from app.agents.state import BlogState
from app.repositories.log_repository import log_repository
from app.core.logger import logger

class BaseAgentNode(ABC):
    """
    Abstract Base Class for all LangGraph agent nodes.
    Automatically encapsulates step timing, console debugging,
    and step-by-step status logging in Firestore.
    """

    @property
    @abstractmethod
    def step_name(self) -> str:
        pass

    @property
    @abstractmethod
    def display_name(self) -> str:
        pass

    @property
    @abstractmethod
    def progress_percentage(self) -> int:
        pass

    async def __call__(self, state: BlogState) -> Dict[str, Any]:
        generation_id = state.get("generation_id", "unknown_gen")
        start_time = time.time()
        start_iso = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(start_time))

        logger.info(f"[{self.display_name}] Starting execution...")

        # Record step as in_progress in Firestore
        await log_repository.record_step(
            generation_id=generation_id,
            step_name=self.step_name,
            display_name=self.display_name,
            status="in_progress",
            started_at=start_iso
        )

        try:
            # Execute node logic
            updates = await self.execute(state)
            
            duration = round(time.time() - start_time, 2)
            end_iso = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
            summary = updates.pop(f"{self.step_name}_summary", f"Completed {self.display_name}")

            logger.success(f"[{self.display_name}] Completed in {duration}s")

            # Record step as completed in Firestore with updated progress percentage
            await log_repository.record_step(
                generation_id=generation_id,
                step_name=self.step_name,
                display_name=self.display_name,
                status="completed",
                summary=summary,
                completed_at=end_iso,
                duration_sec=duration,
                progress_percentage=self.progress_percentage
            )

            return updates

        except Exception as e:
            duration = round(time.time() - start_time, 2)
            end_iso = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
            err_msg = f"{type(e).__name__}: {str(e)}" if str(e) else type(e).__name__
            logger.error(f"[{self.display_name}] Failed: {err_msg}")

            await log_repository.record_step(
                generation_id=generation_id,
                step_name=self.step_name,
                display_name=self.display_name,
                status="failed",
                summary=f"Failed: {err_msg}",
                completed_at=end_iso,
                duration_sec=duration
            )
            # Re-raise so LangGraph's RetryPolicy activates on transient failures or halts cleanly
            raise e

    @abstractmethod
    async def execute(self, state: BlogState) -> Dict[str, Any]:
        """Core logic to be implemented by child nodes."""
        pass
