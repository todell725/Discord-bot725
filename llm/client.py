import logging

import httpx
from openai import AsyncOpenAI

from config.settings import settings

logger = logging.getLogger(__name__)


class LLMClient:
    def __init__(self) -> None:
        self._client = AsyncOpenAI(
            base_url=settings.llm_base_url,
            api_key="ollama",
            timeout=httpx.Timeout(settings.llm_timeout, connect=10.0),
        )
        self.model = settings.llm_model

    async def chat_completion(
        self,
        messages: list[dict],
        temperature: float = 0.8,
        max_tokens: int = 1024,
    ) -> str:
        response = await self._client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
        )
        return response.choices[0].message.content or ""

    async def health_check(self) -> bool:
        try:
            await self._client.models.list()
            return True
        except Exception:
            logger.warning("LLM health check failed", exc_info=True)
            return False
