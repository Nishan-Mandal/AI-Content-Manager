from typing import Dict, Any, Optional, List
from datetime import datetime, timezone
from app.repositories.base_repository import BaseRepository
from app.core.logger import logger

class ArticleRepository(BaseRepository):
    def __init__(self):
        super().__init__("articles")

    async def create_article(self, article_id: str, data: Dict[str, Any]) -> Dict[str, Any]:
        now = datetime.now(timezone.utc).isoformat()
        record = {
            "article_id": article_id,
            "status": data.get("status", "processing"),
            "current_version": 1,
            "created_at": now,
            "updated_at": now,
            **data
        }
        await self.set_doc(article_id, record)
        await self.save_version_snapshot(article_id, 1, record, change_summary="Initial generation")
        return record

    async def save_version_snapshot(
        self,
        article_id: str,
        version_number: int,
        article_data: Dict[str, Any],
        change_summary: str = "Modified content",
        modified_by: str = "ai_refinement"
    ):
        """Saves an immutable historical version snapshot to Firestore subcollection."""
        if not self.is_connected:
            logger.warning(f"Firestore not connected. Skipped saving version {version_number} snapshot for article {article_id}.")
            return
        try:
            snapshot = {
                "version_number": version_number,
                "article_id": article_id,
                "title": article_data.get("title", ""),
                "content_markdown": article_data.get("content_markdown", ""),
                "content_html": article_data.get("content_html", ""),
                "modified_by": modified_by,
                "change_summary": change_summary,
                "created_at": datetime.now(timezone.utc).isoformat()
            }
            subcol = self.db.collection(self.collection_name).document(article_id).collection("versions")
            subcol.document(f"v_{version_number}").set(snapshot)
            logger.info(f"Saved version {version_number} snapshot in Firestore for article {article_id}")
        except Exception as e:
            logger.error(f"Error saving version snapshot for {article_id}: {e}")

    async def get_version_history(self, article_id: str) -> List[Dict[str, Any]]:
        """Fetches complete version history subcollection from Firestore."""
        if not self.is_connected:
            logger.warning(f"Firestore not connected. Returning empty version history for article {article_id}.")
            return []
        try:
            subcol = self.db.collection(self.collection_name).document(article_id).collection("versions")
            docs = subcol.order_by("version_number").stream()
            return [d.to_dict() for d in docs]
        except Exception as e:
            logger.error(f"Error fetching versions for {article_id}: {e}")
            return []

    async def rollback_to_version(self, article_id: str, target_version: int) -> Optional[Dict[str, Any]]:
        """Restores the content of a specific previous version snapshot in Firestore."""
        versions = await self.get_version_history(article_id)
        target = next((v for v in versions if v.get("version_number") == target_version), None)
        if not target:
            logger.warning(f"Target version {target_version} not found for article {article_id}.")
            return None

        current = await self.get_by_id(article_id)
        if not current:
            logger.warning(f"Article {article_id} not found in Firestore for rollback.")
            return None

        new_version = current.get("current_version", 1) + 1
        updated_data = {
            "title": target.get("title"),
            "content_markdown": target.get("content_markdown"),
            "content_html": target.get("content_html"),
            "current_version": new_version,
            "updated_at": datetime.now(timezone.utc).isoformat()
        }
        await self.update_doc(article_id, updated_data)
        await self.save_version_snapshot(
            article_id,
            new_version,
            updated_data,
            change_summary=f"Rolled back to version {target_version}",
            modified_by="user_rollback"
        )
        return {**current, **updated_data}

    async def get_latest_by_business(self, business_id: str, limit: int = 15) -> List[Dict[str, Any]]:
        """
        Fetches the latest articles for a business ordered by created_at DESC directly from Firestore.
        Requires composite index on articles: (business_id ASC, created_at DESC).
        """
        if not self.is_connected:
            logger.warning(f"Firestore not connected. Returning empty list for latest articles of business '{business_id}'.")
            return []
        from firebase_admin import firestore
        query = (
            self.db.collection(self.collection_name)
            .where("business_id", "==", business_id)
            .order_by("created_at", direction=firestore.Query.DESCENDING)
            .limit(limit)
        )
        return [{"id": d.id, **d.to_dict()} for d in query.stream()]

article_repository = ArticleRepository()
