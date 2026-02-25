from pathlib import Path

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    discord_token: str = ""
    llm_base_url: str = "http://localhost:11434/v1"
    llm_model: str = "gemma3:4b"
    fooocus_api_url: str = "http://127.0.0.1:8888"
    chroma_persist_dir: str = "./data/chroma_db"
    profiles_dir: str = "./data/profiles"
    embedding_model: str = "all-MiniLM-L6-v2"
    observer_interval: int = 10
    conversation_history_limit: int = 10
    llm_timeout: int = 60

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}

    @property
    def chroma_path(self) -> Path:
        return Path(self.chroma_persist_dir)

    @property
    def profiles_path(self) -> Path:
        return Path(self.profiles_dir)


settings = Settings()
