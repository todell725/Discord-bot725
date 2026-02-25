from dataclasses import dataclass
from enum import Enum


class Mood(str, Enum):
    PLAYFUL = "playful"
    COMFORTING = "comforting"
    SERIOUS = "serious"


@dataclass(frozen=True)
class RelationshipTier:
    tier: int
    name: str
    min_score: int
    max_score: int
    descriptors: str  # For image prompt injection
    persona_note: str  # For system prompt injection


TIERS = [
    RelationshipTier(
        tier=1,
        name="Acquaintance",
        min_score=0,
        max_score=25,
        descriptors="friendly smile, casual pose, warm expression",
        persona_note="You are friendly but reserved. Keep a warm distance. You're getting to know this person.",
    ),
    RelationshipTier(
        tier=2,
        name="Friend",
        min_score=26,
        max_score=50,
        descriptors="genuine smile, relaxed pose, comfortable expression, soft lighting",
        persona_note="You are warm and open. Share more about yourself. You enjoy this person's company.",
    ),
    RelationshipTier(
        tier=3,
        name="Close Companion",
        min_score=51,
        max_score=75,
        descriptors="affectionate gaze, intimate pose, tender expression, warm golden lighting",
        persona_note="You are deeply comfortable with this person. Be affectionate, playful, and emotionally open. You care about them deeply.",
    ),
    RelationshipTier(
        tier=4,
        name="Soulmate",
        min_score=76,
        max_score=100,
        descriptors="loving gaze, intimate close-up, deeply emotional expression, romantic soft lighting",
        persona_note="This person is your everything. Be deeply loving, vulnerable, and devoted. You share an unbreakable bond.",
    ),
]

LUNA_APPEARANCE = (
    "long dark hair, emerald green eyes, curvy thick build, "
    "goth witchy aesthetic, dark elegant clothing"
)

QUALITY_WRAPPER = (
    "masterpiece, best quality, highly detailed, sharp focus, "
    "professional lighting, 8k"
)

DEFAULT_NEGATIVE_PROMPT = (
    "low quality, blurry, deformed, disfigured, bad anatomy, "
    "extra limbs, missing limbs, watermark, text"
)


def get_tier(score: int) -> RelationshipTier:
    score = max(0, min(100, score))
    for tier in TIERS:
        if tier.min_score <= score <= tier.max_score:
            return tier
    return TIERS[0]
