import logging
import time
import uuid

from memory.chroma_store import ChromaStore

logger = logging.getLogger(__name__)


class EpisodicMemory:
    def __init__(self, store: ChromaStore) -> None:
        self._store = store

    def _collection_name(self, user_id: int) -> str:
        return f"episodic_user_{user_id}"

    def store(
        self,
        user_id: int,
        user_message: str,
        bot_response: str,
        mood: str = "playful",
    ) -> None:
        collection = self._store.get_collection(self._collection_name(user_id))
        doc = f"User: {user_message}\nLuna: {bot_response}"
        collection.add(
            ids=[str(uuid.uuid4())],
            documents=[doc],
            metadatas=[{
                "user_message": user_message[:500],
                "bot_response": bot_response[:500],
                "mood": mood,
                "timestamp": time.time(),
            }],
        )

    def query_relevant(self, user_id: int, query_text: str, k: int = 5) -> list[str]:
        collection = self._store.get_collection(self._collection_name(user_id))
        if collection.count() == 0:
            return []
        results = collection.query(
            query_texts=[query_text],
            n_results=min(k, collection.count()),
        )
        return results["documents"][0] if results["documents"] else []

    def get_recent(self, user_id: int, n: int = 10) -> list[str]:
        collection = self._store.get_collection(self._collection_name(user_id))
        total = collection.count()
        if total == 0:
            return []

        # Fetch all docs so we can sort by timestamp and pick the true N most recent.
        # ChromaDB's .get(limit=n) returns by insertion order, not by timestamp,
        # so a small limit would miss recent entries if IDs aren't sequential.
        results = collection.get(
            include=["documents", "metadatas"],
        )
        paired = list(zip(results["metadatas"], results["documents"]))
        paired.sort(key=lambda x: x[0].get("timestamp", 0), reverse=True)
        return [doc for _, doc in paired[:n]]

    def clear(self, user_id: int) -> None:
        self._store.delete_collection(self._collection_name(user_id))
        logger.info("Cleared episodic memory for user %s", user_id)
