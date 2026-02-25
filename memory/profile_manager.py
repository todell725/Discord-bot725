import json
import logging
from pathlib import Path

from pydantic import BaseModel, Field

from config.constants import Mood, get_tier
from config.settings import settings

logger = logging.getLogger(__name__)

MAX_MEMORY_NOTES = 50


class UserProfile(BaseModel):
    user_id: int
    display_name: str = ""
    relationship_score: int = 0
    current_mood: str = Mood.PLAYFUL.value
    preferences: list[str] = Field(default_factory=list)
    memory_notes: list[str] = Field(default_factory=list)
    personality_summary: str = ""
    turn_count: int = 0

    def summary_text(self) -> str:
        tier = get_tier(self.relationship_score)
        parts = [f"Name: {self.display_name or 'Unknown'}"]
        parts.append(f"Relationship: {tier.name} ({self.relationship_score}/100)")
        if self.preferences:
            parts.append(f"Likes: {', '.join(self.preferences[:10])}")
        if self.personality_summary:
            parts.append(f"Personality: {self.personality_summary}")
        if self.memory_notes:
            recent = self.memory_notes[-5:]
            parts.append(f"Recent notes: {'; '.join(recent)}")
        return "\n".join(parts)


class ProfileManager:
    def __init__(self) -> None:
        self._cache: dict[int, UserProfile] = {}
        settings.profiles_path.mkdir(parents=True, exist_ok=True)

    def _file_path(self, user_id: int) -> Path:
        return settings.profiles_path / f"{user_id}.json"

    def load(self, user_id: int, display_name: str = "") -> UserProfile:
        if user_id in self._cache:
            return self._cache[user_id]

        path = self._file_path(user_id)
        if path.exists():
            data = json.loads(path.read_text())
            profile = UserProfile.model_validate(data)
        else:
            profile = UserProfile(user_id=user_id, display_name=display_name)

        self._cache[user_id] = profile
        return profile

    def save(self, profile: UserProfile) -> None:
        path = self._file_path(profile.user_id)
        path.write_text(profile.model_dump_json(indent=2))
        self._cache[profile.user_id] = profile

    def add_memory_note(self, user_id: int, note: str) -> None:
        profile = self.load(user_id)
        profile.memory_notes.append(note)
        if len(profile.memory_notes) > MAX_MEMORY_NOTES:
            profile.memory_notes = profile.memory_notes[-MAX_MEMORY_NOTES:]
        self.save(profile)

    def update_relationship_score(self, user_id: int, delta: int) -> None:
        profile = self.load(user_id)
        profile.relationship_score = max(0, min(100, profile.relationship_score + delta))
        self.save(profile)

    def increment_turns(self, user_id: int) -> int:
        profile = self.load(user_id)
        profile.turn_count += 1
        self.save(profile)
        return profile.turn_count

    def reset(self, user_id: int) -> None:
        profile = self.load(user_id)
        display_name = profile.display_name
        new_profile = UserProfile(user_id=user_id, display_name=display_name)
        self.save(new_profile)
        logger.info("Reset profile for user %s", user_id)
