from config.constants import LUNA_APPEARANCE, QUALITY_WRAPPER, get_tier


class PromptEnhancer:
    def enhance(self, raw_prompt: str, relationship_score: int) -> str:
        tier = get_tier(relationship_score)
        parts = [
            raw_prompt.strip(),
            LUNA_APPEARANCE,
            tier.descriptors,
            QUALITY_WRAPPER,
        ]
        return ", ".join(parts)
