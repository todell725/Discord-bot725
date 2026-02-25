from typing import Literal, Optional

from pydantic import BaseModel, field_validator, model_validator


class LLMResponse(BaseModel):
    type: Literal["chat", "image_request"]
    text: str
    internal_mood: str = "playful"
    fooocus_prompt: Optional[str] = None
    memory_update: Optional[str] = None

    @field_validator("type", mode="before")
    @classmethod
    def normalize_type(cls, v: str) -> str:
        v = str(v).strip().lower()
        if v in ("image", "img", "image_request", "selfie", "photo", "picture"):
            return "image_request"
        return "chat"

    @model_validator(mode="after")
    def require_fooocus_prompt_for_image(self) -> "LLMResponse":
        if self.type == "image_request" and not self.fooocus_prompt:
            self.fooocus_prompt = self.text
        return self
