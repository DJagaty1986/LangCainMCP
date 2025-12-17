"""
Configuration management for the Sales Enablement AI application.
"""
import os
from typing import Optional
from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Application
    app_name: str = "Sales Enablement AI"
    app_version: str = "1.0.0"
    debug: bool = False
    log_level: str = "INFO"

    # API
    api_prefix: str = "/api/v1"
    cors_origins: list[str] = ["*"]

    # Hugging Face / LLM
    huggingface_api_token: Optional[str] = None
    llm_model_name: str = "meta-llama/Meta-Llama-3-8B-Instruct"
    llm_max_tokens: int = 2048
    llm_temperature: float = 0.7
    llm_timeout: int = 120

    # Snowflake
    snowflake_account: Optional[str] = None
    snowflake_user: Optional[str] = None
    snowflake_password: Optional[str] = None
    snowflake_warehouse: str = "COMPUTE_WH"
    snowflake_database: str = "SALES_ENABLEMENT"
    snowflake_schema: str = "PUBLIC"
    snowflake_role: Optional[str] = None

    # Vector Database (ChromaDB)
    chroma_persist_dir: str = "./data/chroma_db"
    chroma_collection_name: str = "sales_documents"

    # Document paths
    documents_dir: str = "./data/pdfs"

    # Guardrails
    input_max_length: int = 5000
    output_max_length: int = 10000
    blocked_topics: list[str] = [
        "personal_attacks",
        "illegal_activities",
        "competitor_sabotage"
    ]

    # Agent settings
    agent_max_iterations: int = 10
    agent_timeout: int = 300

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()


# Convenience function to get settings
settings = get_settings()
