from typing import List
from fastapi import APIRouter, Depends, HTTPException, status, Query
from app.schemas.business import BusinessCreate, BusinessUpdate, BusinessResponse
from app.services.business_service import BusinessService
from app.api.dependencies import get_business_service

router = APIRouter(prefix="/businesses", tags=["Business Profiles"])

@router.get("/domains", tags=["Business Profiles"])
async def get_available_domain_options():
    """
    Returns the supported domain archetype options available for business registration.
    """
    return [
        {"id": "tech", "label": "Technology & Engineering", "description": "Principal engineer voice, technical depth, architectural trade-offs."},
        {"id": "fintech", "label": "Finance & FinTech", "description": "Quantitative analyst voice, unit economics, regulatory compliance, risk vs return."},
        {"id": "health", "label": "Healthcare & MedTech", "description": "Clinical researcher voice, evidence-grounded, medical literature standards."},
        {"id": "b2b_saas", "label": "B2B SaaS & Enterprise", "description": "Executive consultant voice, ROI-centric, operational maturity frameworks."},
        {"id": "d2c", "label": "D2C & E-Commerce", "description": "Vibrant lifestyle editor voice, storytelling, benefit-driven."}
    ]

@router.post("", response_model=BusinessResponse, status_code=status.HTTP_201_CREATED)
async def create_business(
    req: BusinessCreate,
    service: BusinessService = Depends(get_business_service)
):
    """
    Registers a new client/business profile with domain archetype, ICP, and brand voice.
    """
    return await service.register_business(req)

@router.get("/{business_id}", response_model=BusinessResponse)
async def get_business(
    business_id: str,
    service: BusinessService = Depends(get_business_service)
):
    """
    Fetches the profile and configuration of a registered business.
    """
    biz = await service.get_business(business_id)
    if not biz:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Business profile '{business_id}' not found."
        )
    return biz

@router.patch("/{business_id}", response_model=BusinessResponse)
async def update_business(
    business_id: str,
    req: BusinessUpdate,
    service: BusinessService = Depends(get_business_service)
):
    """
    Updates brand guidelines, content pillars, tone, or webhook configurations.
    """
    biz = await service.update_business(business_id, req)
    if not biz:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Business profile '{business_id}' not found."
        )
    return biz

@router.get("", response_model=List[BusinessResponse])
async def list_businesses(
    limit: int = Query(default=50, ge=1, le=100),
    service: BusinessService = Depends(get_business_service)
):
    """
    Lists all registered business profiles.
    """
    return await service.list_businesses(limit=limit)
