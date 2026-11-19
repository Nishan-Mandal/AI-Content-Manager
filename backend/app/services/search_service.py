from typing import Dict, Any, List, Optional
import httpx
from app.config import settings
from app.core.logger import logger

class SearchService:
    """
    Unified search & image service supporting both:
      1. Serper.dev ('serper')
      2. SerpApi ('serpapi')
    Configured via SEARCH_PROVIDER in .env.
    """
    SERPER_SEARCH_URL = "https://google.serper.dev/search"
    SERPER_IMAGES_URL = "https://google.serper.dev/images"

    SERPAPI_URL = "https://serpapi.com/search.json"

    @classmethod
    def get_provider(cls) -> str:
        return getattr(settings, "SEARCH_PROVIDER", "serper").strip().lower()

    @classmethod
    def is_configured(cls) -> bool:
        provider = cls.get_provider()
        if provider == "serpapi":
            return bool(getattr(settings, "SERPAPI_API_KEY", None))
        return bool(getattr(settings, "SERPER_API_KEY", None))

    # =========================================================================
    # 1. WEB SEARCH
    # =========================================================================

    @classmethod
    async def search_web(
        cls, 
        query: str, 
        num_results: int = 3,
        gl: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Executes Google Web Search using the active provider (serper or serpapi).
        """
        provider = cls.get_provider()
        clean_query = query.replace("#", "").replace("*", "").strip()

        if provider == "serpapi":
            return await cls._search_web_serpapi(clean_query, num_results, gl)
        return await cls._search_web_serper(clean_query, num_results, gl)

    @classmethod
    async def _search_web_serper(
        cls, 
        query: str, 
        num_results: int = 3,
        gl: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        api_key = getattr(settings, "SERPER_API_KEY", None)
        if not api_key:
            logger.warning("[SearchService] SERPER_API_KEY missing. Skipping web search.")
            return []

        payload: Dict[str, Any] = {
            "q": query,
            "num": min(max(1, num_results), 10)
        }
        if gl:
            payload["gl"] = gl

        headers = {
            "X-API-KEY": api_key,
            "Content-Type": "application/json"
        }

        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                res = await client.post(cls.SERPER_SEARCH_URL, json=payload, headers=headers)
                if res.status_code == 200:
                    data = res.json()
                    results: List[Dict[str, Any]] = []

                    # Knowledge graph if available
                    kg = data.get("knowledgeGraph")
                    if kg and isinstance(kg, dict):
                        kg_title = kg.get("title", "")
                        kg_desc = kg.get("description", "")
                        if kg_desc:
                            results.append({
                                "title": f"Google Knowledge Graph: {kg_title}",
                                "url": kg.get("website") or "https://google.com",
                                "snippet": kg_desc
                            })

                    # Organic results
                    for item in data.get("organic", [])[:num_results]:
                        link = item.get("link", "")
                        title = item.get("title", "Google Research Source")
                        snippet = item.get("snippet", "")
                        if link:
                            results.append({
                                "title": title,
                                "url": link,
                                "snippet": snippet
                            })
                    return results
                else:
                    logger.error(f"[SearchService:Serper] Web search failed ({res.status_code}): {res.text}")
        except Exception as e:
            logger.error(f"[SearchService:Serper] Exception during web search for '{query}': {e}")
        return []

    @classmethod
    async def _search_web_serpapi(
        cls, 
        query: str, 
        num_results: int = 3,
        gl: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        api_key = getattr(settings, "SERPAPI_API_KEY", None)
        if not api_key:
            logger.warning("[SearchService] SERPAPI_API_KEY missing. Skipping web search.")
            return []

        params: Dict[str, Any] = {
            "engine": "google",
            "q": query,
            "num": min(max(1, num_results), 10),
            "api_key": api_key
        }
        if gl:
            params["gl"] = gl

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                res = await client.get(cls.SERPAPI_URL, params=params)
                if res.status_code == 200:
                    data = res.json()
                    results: List[Dict[str, Any]] = []

                    # Knowledge graph
                    kg = data.get("knowledge_graph")
                    if kg and isinstance(kg, dict):
                        kg_title = kg.get("title", "")
                        kg_desc = kg.get("description", "")
                        if kg_desc:
                            results.append({
                                "title": f"Google Knowledge Graph: {kg_title}",
                                "url": kg.get("website") or "https://google.com",
                                "snippet": kg_desc
                            })

                    # Organic results
                    for item in data.get("organic_results", [])[:num_results]:
                        link = item.get("link", "")
                        title = item.get("title", "Google Research Source")
                        snippet = item.get("snippet", "")
                        if link:
                            results.append({
                                "title": title,
                                "url": link,
                                "snippet": snippet
                            })
                    return results
                else:
                    logger.error(f"[SearchService:SerpApi] Web search failed ({res.status_code}): {res.text}")
        except Exception as e:
            err_detail = str(e) or f"{type(e).__name__} (Network / Read Timeout)"
            logger.error(f"[SearchService:SerpApi] Exception during web search for '{query}': {err_detail}")
        return []

    # =========================================================================
    # 2. IMAGE SEARCH (Strict: Raises RuntimeError on failure, NO fallbacks)
    # =========================================================================

    @classmethod
    async def search_images(
        cls, 
        query: str, 
        num_results: int = 1
    ) -> List[Dict[str, Any]]:
        """
        Executes Google Images Search using the active provider (serper or serpapi).
        Strict: Raises RuntimeError on any failure or missing results.
        """
        provider = cls.get_provider()
        clean_query = query.strip()

        if provider == "serpapi":
            return await cls._search_images_serpapi(clean_query, num_results)
        return await cls._search_images_serper(clean_query, num_results)

    @classmethod
    async def _search_images_serper(
        cls, 
        query: str, 
        num_results: int = 1
    ) -> List[Dict[str, Any]]:
        api_key = getattr(settings, "SERPER_API_KEY", None)
        if not api_key:
            raise RuntimeError(
                "[SearchService] Cannot search images: SERPER_API_KEY is not configured in .env."
            )

        payload = {
            "q": query,
            "num": 10
        }
        headers = {
            "X-API-KEY": api_key,
            "Content-Type": "application/json"
        }

        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                res = await client.post(cls.SERPER_IMAGES_URL, json=payload, headers=headers)
        except Exception as e:
            err_detail = str(e) or f"{type(e).__name__} (Network / Read Timeout)"
            raise RuntimeError(f"[SearchService:Serper] Network error during image search for '{query}': {err_detail}") from e

        if res.status_code != 200:
            raise RuntimeError(
                f"[SearchService:Serper] Images API returned error status {res.status_code}: {res.text}"
            )

        data = res.json()
        raw_images = data.get("images", [])
        valid_ratio_images: List[Dict[str, Any]] = []
        fallback_images: List[Dict[str, Any]] = []

        for item in raw_images:
            img_url = item.get("imageUrl") or item.get("thumbnailUrl")
            title = item.get("title", query)
            source = item.get("source") or item.get("domain") or "Google Images"
            w = item.get("imageWidth") or item.get("width")
            h = item.get("imageHeight") or item.get("height")

            if not img_url:
                continue

            entry = {
                "url": img_url,
                "alt": title[:150],
                "caption": f"Source: {source}",
                "source": "Google Images (via Serper)",
                "width": w,
                "height": h
            }

            # Filter for standard social & web aspect ratios (Instagram requires 0.8 <= w/h <= 1.91)
            if w and h and h > 0:
                ratio = w / h
                if 0.8 <= ratio <= 1.91:
                    valid_ratio_images.append(entry)
                else:
                    fallback_images.append(entry)
            else:
                valid_ratio_images.append(entry)

        # Prioritize valid aspect ratio images, falling back to others if none match
        images = (valid_ratio_images + fallback_images)[:num_results]

        if not images:
            raise RuntimeError(f"[SearchService:Serper] No image results found on Google Images for query: '{query}'.")

        return images

    @classmethod
    async def _search_images_serpapi(
        cls, 
        query: str, 
        num_results: int = 1
    ) -> List[Dict[str, Any]]:
        api_key = getattr(settings, "SERPAPI_API_KEY", None)
        if not api_key:
            raise RuntimeError(
                "[SearchService] Cannot search images: SERPAPI_API_KEY is not configured in .env."
            )

        params = {
            "engine": "google",
            "tbm": "isch",
            "q": query,
            "api_key": api_key
        }

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                res = await client.get(cls.SERPAPI_URL, params=params)
        except Exception as e:
            err_detail = str(e) or f"{type(e).__name__} (Network / Read Timeout)"
            raise RuntimeError(f"[SearchService:SerpApi] Network error during image search for '{query}': {err_detail}") from e

        if res.status_code != 200:
            raise RuntimeError(
                f"[SearchService:SerpApi] SerpApi returned error status {res.status_code}: {res.text}"
            )

        data = res.json()
        raw_images = data.get("images_results", [])
        valid_ratio_images: List[Dict[str, Any]] = []
        fallback_images: List[Dict[str, Any]] = []

        for item in raw_images:
            img_url = item.get("original") or item.get("thumbnail")
            title = item.get("title", query)
            source = item.get("source") or "Google Images"
            w = item.get("original_width") or item.get("width")
            h = item.get("original_height") or item.get("height")

            if not img_url:
                continue

            entry = {
                "url": img_url,
                "alt": title[:150],
                "caption": f"Source: {source}",
                "source": "Google Images (via SerpApi)",
                "width": w,
                "height": h
            }

            # Filter for standard social & web aspect ratios (Instagram requires 0.8 <= w/h <= 1.91)
            if w and h and h > 0:
                ratio = w / h
                if 0.8 <= ratio <= 1.91:
                    valid_ratio_images.append(entry)
                else:
                    fallback_images.append(entry)
            else:
                valid_ratio_images.append(entry)

        images = (valid_ratio_images + fallback_images)[:num_results]

        if not images:
            raise RuntimeError(f"[SearchService:SerpApi] No image results found on Google Images for query: '{query}'.")

        return images

