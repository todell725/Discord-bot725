import json
import logging

from llm.client import LLMClient
from memory.episodic import EpisodicMemory
from memory.profile_manager import ProfileManager

logger = logging.getLogger(__name__)

OBSERVER_PROMPT = """\
You are an analytical observer. Review the following conversation exchanges between \
a user and an AI companion named Luna. Extract key information.

Respond with ONLY a JSON object:
{{
  "preferences": ["list of user likes/interests discovered"],
  "personality_update": "brief personality summary of the user",
  "score_delta": <integer from -5 to 5, positive if interactions are warm/engaging>,
  "key_facts": ["important facts learned about the user"]
}}

Conversation exchanges:
{exchanges}
"""


class Observer:
    def __init__(
        self,
        llm_client: LLMClient,
        episodic: EpisodicMemory,
        profiles: ProfileManager,
    ) -> None:
        self._llm = llm_client
        self._episodic = episodic
        self._profiles = profiles

    async def run_observation(self, user_id: int) -> None:
        try:
            recent = self._episodic.get_recent(user_id, n=10)
            if not recent:
                return

            exchanges_text = "\n\n".join(recent)
            prompt = OBSERVER_PROMPT.format(exchanges=exchanges_text)

            raw = await self._llm.chat_completion(
                messages=[{"role": "user", "content": prompt}],
                temperature=0.3,
                max_tokens=512,
            )

            data = self._parse_observation(raw)
            if not data:
                return

            profile = self._profiles.load(user_id)

            if data.get("preferences"):
                for pref in data["preferences"]:
                    if pref and pref not in profile.preferences:
                        profile.preferences.append(pref)
                profile.preferences = profile.preferences[-20:]

            if data.get("personality_update"):
                profile.personality_summary = data["personality_update"]

            if data.get("score_delta"):
                delta = max(-5, min(5, int(data["score_delta"])))
                profile.relationship_score = max(
                    0, min(100, profile.relationship_score + delta)
                )

            if data.get("key_facts"):
                for fact in data["key_facts"]:
                    if fact:
                        profile.memory_notes.append(fact)
                from memory.profile_manager import MAX_MEMORY_NOTES
                profile.memory_notes = profile.memory_notes[-MAX_MEMORY_NOTES:]

            self._profiles.save(profile)
            logger.info(
                "Observer updated profile for user %s (score delta: %s)",
                user_id,
                data.get("score_delta", 0),
            )

        except Exception:
            logger.exception("Observer failed for user %s", user_id)

    def _parse_observation(self, raw: str) -> dict | None:
        raw = raw.strip()
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            pass

        import re
        match = re.search(r"\{.*\}", raw, re.DOTALL)
        if match:
            try:
                return json.loads(match.group())
            except json.JSONDecodeError:
                pass

        logger.warning("Observer could not parse LLM response")
        return None
