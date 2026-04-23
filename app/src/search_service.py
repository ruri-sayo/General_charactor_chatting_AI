"""External search service for the optional /search command."""

from __future__ import annotations

import logging
from urllib.parse import quote

import aiohttp

logger = logging.getLogger(__name__)


class SearchService:
    def __init__(self, brave_api_key: str = ""):
        self.brave_api_key = brave_api_key

    async def search(self, query: str, max_results: int = 5) -> list[dict]:
        if self.brave_api_key:
            results = await self._brave_search(query, max_results)
            if results:
                return results
        return await self._duckduckgo_search(query, max_results)

    async def _brave_search(self, query: str, max_results: int) -> list[dict]:
        url = (
            "https://api.search.brave.com/res/v1/web/search"
            f"?q={quote(query)}&count={max_results}"
        )
        headers = {
            "Accept": "application/json",
            "X-Subscription-Token": self.brave_api_key,
        }
        timeout = aiohttp.ClientTimeout(total=20)
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.get(url, headers=headers) as response:
                if response.status != 200:
                    logger.warning("Brave search failed: %s", response.status)
                    return []
                data = await response.json()

        return [
            {
                "title": item.get("title", ""),
                "url": item.get("url", ""),
                "snippet": item.get("description", ""),
            }
            for item in data.get("web", {}).get("results", [])[:max_results]
        ]

    async def _duckduckgo_search(self, query: str, max_results: int) -> list[dict]:
        url = f"https://api.duckduckgo.com/?q={quote(query)}&format=json&no_html=1&skip_disambig=1"
        timeout = aiohttp.ClientTimeout(total=20)
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.get(url) as response:
                if response.status != 200:
                    return []
                data = await response.json()

        results = []
        if data.get("AbstractURL"):
            results.append(
                {
                    "title": data.get("Heading", query),
                    "url": data.get("AbstractURL", ""),
                    "snippet": data.get("AbstractText", ""),
                }
            )
        for topic in data.get("RelatedTopics", []):
            if "FirstURL" in topic:
                results.append(
                    {
                        "title": topic.get("Text", query).split(" - ")[0],
                        "url": topic.get("FirstURL", ""),
                        "snippet": topic.get("Text", ""),
                    }
                )
            for nested in topic.get("Topics", []):
                results.append(
                    {
                        "title": nested.get("Text", query).split(" - ")[0],
                        "url": nested.get("FirstURL", ""),
                        "snippet": nested.get("Text", ""),
                    }
                )
            if len(results) >= max_results:
                break
        return results[:max_results]
