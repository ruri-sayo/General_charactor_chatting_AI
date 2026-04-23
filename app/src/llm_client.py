"""OpenAI-compatible chat completion client."""

from __future__ import annotations

import logging

import aiohttp

logger = logging.getLogger(__name__)


class LLMClient:
    def __init__(self, providers: list[dict], fallback_message: str):
        self.providers = providers
        self.provider_map = {provider["key"]: provider for provider in providers}
        self.fallback_message = fallback_message

    def get_provider(self, provider_key: str) -> dict | None:
        return self.provider_map.get(provider_key)

    async def chat_completion(
        self,
        messages: list[dict],
        provider_key: str | None = None,
        *,
        max_tokens: int | None = None,
        temperature: float | None = None,
    ) -> str:
        if not self.providers:
            logger.error("No LLM providers configured.")
            return self.fallback_message

        providers_to_try = self._providers_to_try(provider_key)
        last_error = None

        for provider in providers_to_try:
            try:
                result = await self._call_provider(
                    provider,
                    messages,
                    max_tokens=max_tokens,
                    temperature=temperature,
                )
                if result:
                    logger.info("[%s] response generated", provider["name"])
                    return result
            except Exception as exc:
                logger.warning("[%s] failed: %s", provider["name"], exc)
                last_error = exc

        logger.error("All providers failed. last_error=%s", last_error)
        return self.fallback_message

    def _providers_to_try(self, provider_key: str | None) -> list[dict]:
        if provider_key and provider_key in self.provider_map:
            selected = self.provider_map[provider_key]
            return [selected] + [
                provider for provider in self.providers if provider["key"] != provider_key
            ]
        return list(self.providers)

    async def _call_provider(
        self,
        provider: dict,
        messages: list[dict],
        *,
        max_tokens: int | None,
        temperature: float | None,
    ) -> str:
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {provider['api_key']}",
        }
        payload = {
            "model": provider["model"],
            "messages": messages,
            "max_tokens": max_tokens or provider.get("max_tokens", 1024),
            "temperature": (
                temperature if temperature is not None else provider.get("temperature", 0.7)
            ),
        }
        timeout = aiohttp.ClientTimeout(total=provider.get("timeout", 60))
        url = provider["api_url"].rstrip("/") + "/chat/completions"

        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.post(url, json=payload, headers=headers) as response:
                if response.status == 200:
                    data = await response.json()
                    content = data["choices"][0]["message"]["content"]
                    return content.strip() if content else ""

                body = await response.text()
                if response.status == 429:
                    raise RuntimeError(f"429 Rate Limited: {body[:200]}")
                raise RuntimeError(f"HTTP {response.status}: {body[:200]}")
