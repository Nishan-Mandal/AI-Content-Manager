import uuid
from typing import List, Optional, Dict, Any
from datetime import datetime, timezone
from app.schemas.business import BusinessCreate, BusinessUpdate, BusinessResponse
from app.repositories.business_repository import business_repository, BusinessRepository
from app.core.logger import logger

class BusinessService:
    def __init__(self, repo: Optional[BusinessRepository] = None):
        self.repo = repo or business_repository

    async def register_business(self, req: BusinessCreate) -> BusinessResponse:
        """
        Registers a new client/business profile with domain archetype, ICP, and brand voice.
        """
        business_id = f"biz_{uuid.uuid4().hex[:10]}"
        data = req.model_dump()
        record = await self.repo.create_business(business_id, data)
        logger.info(f"Registered new business profile: {req.business_name} (ID: {business_id})")
        return BusinessResponse(**record)

    async def get_business(self, business_id: str) -> Optional[BusinessResponse]:
        doc = await self.repo.get_by_id(business_id)
        if not doc:
            return None
        return BusinessResponse(**doc)

    async def update_business(self, business_id: str, req: BusinessUpdate) -> Optional[BusinessResponse]:
        current = await self.repo.get_by_id(business_id)
        if not current:
            return None

        update_data = {k: v for k, v in req.model_dump(exclude_unset=True).items() if v is not None}
        if not update_data:
            return BusinessResponse(**current)

        update_data["updated_at"] = datetime.now(timezone.utc).isoformat()
        updated_doc = await self.repo.update_doc(business_id, update_data)
        final_doc = updated_doc or {**current, **update_data}
        
        logger.info(f"Updated business profile {business_id}: {list(update_data.keys())}")
        return BusinessResponse(**final_doc)

    async def list_businesses(self, limit: int = 50) -> List[BusinessResponse]:
        docs = await self.repo.list_all(limit=limit)
        return [BusinessResponse(**d) for d in docs]

business_service = BusinessService()
