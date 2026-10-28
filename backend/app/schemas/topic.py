from pydantic import BaseModel, Field
from typing import List

class TopicDiscoveryResult(BaseModel):
    chosen_topic: str = Field(..., description="The finalized high-impact article title and editorial angle")
    search_queries: List[str] = Field(
        ..., 
        description="Exactly 2 targeted live Google web search queries (3 to 6 words each) directly focused on the exact subject matter of the topic to gather relevant practical facts, reviews, services, or data."
    )
