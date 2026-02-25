import json
import logging
import re

from llm.schemas import LLMResponse

logger = logging.getLogger(__name__)


class ResponseParser:
    """4-strategy fallback parser that never raises."""

    def parse(self, raw: str) -> LLMResponse:
        raw = raw.strip()

        # Strategy 1: Direct JSON parse
        result = self._try_direct(raw)
        if result:
            return result

        # Strategy 2: Strip markdown code fences
        result = self._try_strip_fences(raw)
        if result:
            return result

        # Strategy 3: Regex extract JSON object
        result = self._try_regex_extract(raw)
        if result:
            return result

        # Strategy 4: Wrap raw text as chat response
        logger.warning("All JSON strategies failed, wrapping raw text as chat response")
        return LLMResponse(type="chat", text=raw)

    def _try_direct(self, raw: str) -> LLMResponse | None:
        try:
            data = json.loads(raw)
            return LLMResponse.model_validate(data)
        except (json.JSONDecodeError, Exception):
            return None

    def _try_strip_fences(self, raw: str) -> LLMResponse | None:
        try:
            cleaned = re.sub(r"^```(?:json)?\s*\n?", "", raw)
            cleaned = re.sub(r"\n?```\s*$", "", cleaned)
            if cleaned != raw:
                data = json.loads(cleaned)
                return LLMResponse.model_validate(data)
        except (json.JSONDecodeError, Exception):
            pass
        return None

    def _try_regex_extract(self, raw: str) -> LLMResponse | None:
        try:
            match = re.search(r"\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}", raw, re.DOTALL)
            if match:
                data = json.loads(match.group())
                return LLMResponse.model_validate(data)
        except (json.JSONDecodeError, Exception):
            pass
        return None
