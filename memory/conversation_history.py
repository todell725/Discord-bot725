from collections import deque

from config.settings import settings


class ConversationHistory:
    """Per-user sliding window of recent message pairs for short-term context."""

    def __init__(self, max_turns: int | None = None) -> None:
        self._max = max_turns or settings.conversation_history_limit
        self._buffers: dict[int, deque[dict]] = {}

    def add_exchange(self, user_id: int, user_msg: str, bot_msg: str) -> None:
        buf = self._buffers.setdefault(user_id, deque(maxlen=self._max * 2))
        buf.append({"role": "user", "content": user_msg})
        buf.append({"role": "assistant", "content": bot_msg})

    def get_messages(self, user_id: int) -> list[dict]:
        buf = self._buffers.get(user_id)
        if not buf:
            return []
        return list(buf)

    def clear(self, user_id: int) -> None:
        self._buffers.pop(user_id, None)
