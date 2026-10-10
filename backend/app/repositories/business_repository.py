from typing import Dict, Any, Optional, List
from datetime import datetime, timezone
from app.repositories.base_repository import BaseRepository
from app.core.logger import logger

class BusinessRepository(BaseRepository):
    def __init__(self):
        super().__init__("businesses")

    async def create_business(self, business_id: str, data: Dict[str, Any]) -> Dict[str, Any]:
        now = datetime.now(timezone.utc).isoformat()
        record = {
            "business_id": business_id,
            "created_at": now,
            "updated_at": now,
            "published_articles_count": 0,
            **data
        }
        await self.set_doc(business_id, record)
        return record

business_repository = BusinessRepository()
