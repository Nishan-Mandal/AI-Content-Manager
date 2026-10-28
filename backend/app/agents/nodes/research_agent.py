from typing import Dict, Any, List
import asyncio
from app.agents.base_node import BaseAgentNode
from app.agents.state import BlogState
from app.core.logger import logger
from app.services.search_service import SearchService

class ResearchAgentNode(BaseAgentNode):
    MAX_SEARCH_QUERIES: int = 2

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
        # Strictly capped at 2 search queries per generation — never exceed 2
        queries = state.get("search_queries", [])[:self.MAX_SEARCH_QUERIES]
        citations: List[Dict[str, Any]] = []
        research_notes: List[str] = []
        seen_urls = set()
        provider = SearchService.get_provider().title()

        # Execute live Google web search when queries exist and provider is configured
        if queries and SearchService.is_configured():
            try:
                logger.info(
                    f"[ResearchAgent] Executing {len(queries)} research queries via {provider} "
                    f"(strictly capped at {self.MAX_SEARCH_QUERIES} queries max)..."
                )
                search_tasks = [
                    SearchService.search_web(query=q, num_results=3)
                    for q in queries
                ]
                results = await asyncio.gather(*search_tasks, return_exceptions=True)

                for res in results:
                    if isinstance(res, list):
                        for item in res:
                            title = item.get("title", "Google Research Source").strip()
                            url = item.get("url", "").strip()
                            snippet = item.get("snippet", "").strip()
                            if not url or url in seen_urls or not snippet:
                                continue
                            seen_urls.add(url)
                            citations.append({
                                "source_name": title,
                                "url": url,
                                "snippet": snippet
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
            "research_summary": "\n\n".join(research_notes) if research_notes else "",
            "research_citations": citations,
            f"{self.step_name}_summary": summary
        }
