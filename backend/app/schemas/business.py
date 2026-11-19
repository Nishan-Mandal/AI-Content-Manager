from pydantic import BaseModel, Field, field_validator
from typing import List, Optional, Literal, Dict, Any
from datetime import datetime
from app.schemas.social import AllowedSocialPlatform, SocialCredentials

AllowedIndustryDomain = Literal["tech", "fintech", "health", "b2b_saas", "d2c"]

class BusinessBase(BaseModel):
    business_name: str = Field(..., description="Name of the business / client")
    domain: str = Field(..., description="Website domain of the business")
    industry_domain: AllowedIndustryDomain = Field(
        default="tech",
        description="Choose from currently supported domain options: 'tech' (Technology & Engineering), 'fintech' (Finance & FinTech), 'health' (Healthcare & Medical), 'b2b_saas' (B2B SaaS & Enterprise), 'd2c' (D2C & E-Commerce)"
    )
    target_audience: str = Field(..., description="Target Ideal Customer Profile (ICP)")
    brand_tone: str = Field(default="Authoritative, practical, and data-backed", description="Brand voice and style guidelines")
    brand_cta: Optional[str] = Field(None, description="Custom promotional call to action")
    content_pillars: List[str] = Field(default_factory=list, description="Core thematic content pillars")
    gemini_api_key: Optional[str] = Field(None, description="Custom Google Gemini API key provided by the business")
    social_platforms: List[AllowedSocialPlatform] = Field(
        default_factory=list,
        description="Active platforms: ['facebook', 'instagram', 'linkedin']. Empty list disables posting."
    )
    social_credentials: Optional[SocialCredentials] = Field(
        default=None,
        description="Encrypted or stored API credentials for automated social media posting"
    )

    @field_validator("gemini_api_key", mode="before")
    @classmethod
    def clean_api_key(cls, v: Optional[str]) -> Optional[str]:
        if isinstance(v, str):
            v = v.strip()
            return v if v else None
        return v

class BusinessCreate(BusinessBase):
    pass

class BusinessUpdate(BaseModel):
    business_name: Optional[str] = None
    domain: Optional[str] = None
    industry_domain: Optional[AllowedIndustryDomain] = None
    target_audience: Optional[str] = None
    brand_tone: Optional[str] = None
    brand_cta: Optional[str] = None
    content_pillars: Optional[List[str]] = None
    gemini_api_key: Optional[str] = None
    social_platforms: Optional[List[AllowedSocialPlatform]] = None
    social_credentials: Optional[SocialCredentials] = None

    @field_validator("gemini_api_key", mode="before")
    @classmethod
    def clean_api_key(cls, v: Optional[str]) -> Optional[str]:
        if isinstance(v, str):
            v = v.strip()
            return v if v else None
        return v

class BusinessResponse(BusinessBase):
    business_id: str
    created_at: datetime
    updated_at: datetime
