import base64
import logging

import aiohttp

from config.constants import DEFAULT_NEGATIVE_PROMPT
from config.settings import settings

logger = logging.getLogger(__name__)


class FooocusClient:
    def __init__(self) -> None:
        self.base_url = settings.fooocus_api_url.rstrip("/")
        self.timeout = aiohttp.ClientTimeout(total=120)

    async def generate(
        self,
        prompt: str,
        negative_prompt: str = DEFAULT_NEGATIVE_PROMPT,
    ) -> bytes:
        url = f"{self.base_url}/v1/generation/text-to-image"
        payload = {
            "prompt": prompt,
            "negative_prompt": negative_prompt,
            "style_selections": ["Fooocus V2"],
            "performance_selection": "Speed",
            "aspect_ratios_selection": "768*1024",
            "image_number": 1,
            "image_seed": -1,
            "sharpness": 2.0,
            "cfg_scale": 7.0,
        }

        async with aiohttp.ClientSession(timeout=self.timeout) as session:
            async with session.post(url, json=payload) as resp:
                resp.raise_for_status()
                data = await resp.json()

        # Fooocus-API returns a list of results with base64 encoded images
        if isinstance(data, list) and data:
            image_data = data[0]
            if isinstance(image_data, dict) and "base64" in image_data:
                return base64.b64decode(image_data["base64"])
            if isinstance(image_data, dict) and "url" in image_data:
                return await self._download_image(image_data["url"])

        raise RuntimeError("Unexpected Fooocus-API response format")

    async def _download_image(self, url: str) -> bytes:
        async with aiohttp.ClientSession(timeout=self.timeout) as session:
            async with session.get(url) as resp:
                resp.raise_for_status()
                return await resp.read()

    async def health_check(self) -> bool:
        try:
            url = f"{self.base_url}/docs"
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=5)) as session:
                async with session.get(url) as resp:
                    return resp.status == 200
        except Exception:
            logger.warning("Fooocus health check failed", exc_info=True)
            return False
