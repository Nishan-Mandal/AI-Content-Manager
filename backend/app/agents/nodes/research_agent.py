from typing import Dict, Any, List
import asyncio
from app.agents.base_node import BaseAgentNode
from app.agents.state import BlogState
from app.core.logger import logger
from app.services.search_service import SearchService

class ResearchAgentNode(BaseAgentNode):
    @property
    def step_name(self) -> str:
        return "web_research"

    @property
    def display_name(self) -> str:
        return "Deep Web Research & Citation Mining"

    @property
    def progress_percentage(self) -> int:
        return 35

    async def execute(self, state: BlogState) -> Dict[str, Any]:
        queries = state.get("search_queries", [])
        citations: List[Dict[str, Any]] = []
        research_notes: List[str] = []
        provider = SearchService.get_provider().title()

        # Execute live Google web search when queries exist and provider is configured
        if queries and SearchService.is_configured():
            try:
                logger.info(f"[ResearchAgent] Executing {len(queries)} research queries via {provider}...")
                search_tasks = [
                    SearchService.search_web(query=q, num_results=3)
                    for q in queries
                ]
                results = await asyncio.gather(*search_tasks, return_exceptions=True)

                for res in results:
                    if isinstance(res, list):
                        for item in res:
                            title = item.get("title", "Google Research Source")
                            url = item.get("url", "")
                            snippet = item.get("snippet", "")
                            citations.append({
                                "source_name": title,
                                "url": url,
                                "snippet": snippet[:300]
                            })
                            research_notes.append(f"Source: {title} ({url})\nFindings: {snippet}\n")
            except Exception as e:
                logger.error(f"[ResearchAgent] {provider} search failed: {e}.")

        summary = (
            f"Gathered {len(citations)} verified sources across {len(queries)} queries via {provider}"
            if citations else
            "Skipped web search / no external sources found; proceeding with domain knowledge."
        )

        return {
            "research_summary": "\n\n".join(research_notes[:6]) if research_notes else "",
            "research_citations": citations[:6],
            f"{self.step_name}_summary": summary
        }
