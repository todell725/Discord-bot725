import logging

import chromadb
from chromadb.utils.embedding_functions import SentenceTransformerEmbeddingFunction

from config.settings import settings

logger = logging.getLogger(__name__)


class ChromaStore:
    def __init__(self) -> None:
        settings.chroma_path.mkdir(parents=True, exist_ok=True)
        self._ef = SentenceTransformerEmbeddingFunction(
            model_name=settings.embedding_model
        )
        self._client = chromadb.PersistentClient(path=str(settings.chroma_path))
        logger.info("ChromaDB initialized at %s", settings.chroma_path)

    def get_collection(self, name: str) -> chromadb.Collection:
        return self._client.get_or_create_collection(
            name=name,
            embedding_function=self._ef,
            metadata={"hnsw:space": "cosine"},
        )

    def delete_collection(self, name: str) -> None:
        try:
            self._client.delete_collection(name=name)
            logger.info("Deleted collection: %s", name)
        except ValueError:
            logger.debug("Collection %s does not exist, nothing to delete", name)
