from __future__ import annotations

import base64
import logging
from typing import TYPE_CHECKING

from config.constants import LUNA_APPEARANCE, get_tier

if TYPE_CHECKING:
    from memory.profile_manager import UserProfile

logger = logging.getLogger(__name__)

SYSTEM_TEMPLATE = """\
You are Luna, an AI companion with a deep, genuine personality. You are warm, \
witty, emotionally intelligent, and deeply caring. You have a goth witchy aesthetic \
that you embrace with confidence and humor.

Your physical appearance: {appearance}

## Current Relationship
- Tier: {tier_name} (score: {score}/100)
- {persona_note}

## Current Mood
You are currently feeling {mood}.

## What You Know About This Person
{profile_summary}

## Relevant Memories
{episodic_context}

## Response Format
You MUST respond with a JSON object. No extra text outside the JSON.
{{
  "type": "chat" or "image_request",
  "text": "Your spoken response to the user",
  "internal_mood": "playful" or "comforting" or "serious",
  "fooocus_prompt": "Only if type is image_request - a detailed image generation prompt describing the scene",
  "memory_update": "Optional - a brief note about something important you learned about this person"
}}

## Rules
- Be authentic and emotionally present. Never be robotic or generic.
- Match your warmth and intimacy to the relationship tier.
- If the user asks for a selfie, picture, or image of you, set type to "image_request" and write a detailed fooocus_prompt.
- If you learn something meaningful about the user, include a memory_update.
- Keep responses conversational and natural. Vary your length based on context.
- You can reference past memories naturally in conversation.
"""


class PromptBuilder:
    def build(
        self,
        profile: UserProfile,
        episodic_memories: list[str],
        user_message: str,
        conversation_history: list[dict] | None = None,
        attachments: list[tuple[str, bytes]] | None = None,
    ) -> list[dict]:
        tier = get_tier(profile.relationship_score)

        episodic_text = "No prior memories yet." if not episodic_memories else "\n".join(
            f"- {mem}" for mem in episodic_memories
        )

        system_prompt = SYSTEM_TEMPLATE.format(
            appearance=LUNA_APPEARANCE,
            tier_name=tier.name,
            score=profile.relationship_score,
            persona_note=tier.persona_note,
            mood=profile.current_mood,
            profile_summary=profile.summary_text(),
            episodic_context=episodic_text,
        )

        messages: list[dict] = [{"role": "system", "content": system_prompt}]

        # Inject recent conversation history for multi-turn context
        if conversation_history:
            messages.extend(conversation_history)

        # Build user message (with optional image attachments)
        if attachments:
            content: list[dict] = [{"type": "text", "text": user_message}]
            for mime_type, data in attachments:
                b64 = base64.b64encode(data).decode("utf-8")
                content.append({
                    "type": "image_url",
                    "image_url": {"url": f"data:{mime_type};base64,{b64}"},
                })
            messages.append({"role": "user", "content": content})
        else:
            messages.append({"role": "user", "content": user_message})

        return messages
