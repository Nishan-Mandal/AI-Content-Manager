from pydantic import BaseModel, Field, model_validator
from typing import List, Optional, Literal, Any

AllowedSocialPlatform = Literal["facebook", "instagram", "linkedin"]

class SocialCredentials(BaseModel):
    facebook_page_id: Optional[str] = Field(None, description="Facebook Page ID")
    facebook_access_token: Optional[str] = Field(None, description="Long-lived / permanent Facebook Page Access Token")
    instagram_account_id: Optional[str] = Field(None, description="Instagram Business/Creator Account ID")
    instagram_access_token: Optional[str] = Field(None, description="Meta Graph API access token with instagram_content_publish")
    linkedin_author_urn: Optional[str] = Field(None, description="LinkedIn Author URN e.g. urn:li:organization:123456 or urn:li:person:abcdef")
    linkedin_access_token: Optional[str] = Field(None, description="LinkedIn OAuth 2.0 Access Token with w_member_social or w_organization_social")

class SocialPost(BaseModel):
    content: str = Field(..., description="Platform-tailored post text, hook, key takeaways, and call-to-action")
    hashtags: List[str] = Field(default_factory=list, description="Relevant hashtags without '#' prefix")
    article_link: Optional[str] = Field(None, description="Canonical blog article backlink")
    image_url: Optional[str] = Field(None, description="Hero image URL")

    @model_validator(mode="before")
    @classmethod
    def normalize_content_fields(cls, data: Any) -> Any:
        if isinstance(data, dict):
            # Normalize legacy field names ('caption', 'commentary', 'message') to 'content'
            if "content" not in data:
                for legacy_key in ("caption", "commentary", "message"):
                    if legacy_key in data:
                        data["content"] = data[legacy_key]
                        break
        return data

# Backward compatibility aliases
InstagramPost = SocialPost
LinkedInPost = SocialPost
FacebookPost = SocialPost

class SocialMediaPayload(BaseModel):
    facebook: Optional[SocialPost] = None
    instagram: Optional[SocialPost] = None
    linkedin: Optional[SocialPost] = None


