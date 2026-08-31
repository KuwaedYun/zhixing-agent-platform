from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file="../.env", extra="ignore")
    model_base_url: str = "http://localhost:11434/v1"
    model_api_key: str = "ollama"
    model_name: str = "qwen3:8b"
    embed_model: str = "qwen3-embedding:0.6b"
    embed_dimensions: int = 1024
    qdrant_url: str = "http://localhost:6333"
    qdrant_collection: str = "enterprise_kb"
    rerank_endpoint: str | None = None
    rerank_model: str = "Qwen3-Reranker-0.6B"
    business_api_url: str = "http://localhost:8400"
    max_retries: int = 2
    default_department: str = "GENERAL"


settings = Settings()
