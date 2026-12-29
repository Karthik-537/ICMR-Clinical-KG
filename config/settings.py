"""Configuration settings for Medical Knowledge Graph application."""

import os
from pathlib import Path
from typing import Optional
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()


class Settings:
    """Application configuration settings."""

    # Base paths
    BASE_DIR: Path = Path(__file__).parent.parent
    DATA_DIR: Path = BASE_DIR / "data"
    SOURCE_DIR: Path = DATA_DIR / "source"
    EXTRACTED_DIR: Path = DATA_DIR / "extracted"

    # LlamaCloud API
    LLAMA_CLOUD_API_KEY: str = os.getenv("LLAMA_CLOUD_API_KEY", "")

    # Google Gemini API
    GOOGLE_API_KEY: str = os.getenv("GOOGLE_API_KEY", "")
    GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-2.0-flash-exp")

    # Neo4j Configuration
    NEO4J_URI: str = os.getenv("NEO4J_URI", "bolt://localhost:7687")
    NEO4J_USER: str = os.getenv("NEO4J_USER", "neo4j")
    NEO4J_PASSWORD: str = os.getenv("NEO4J_PASSWORD", "")
    NEO4J_DATABASE: str = os.getenv("NEO4J_DATABASE", "neo4j")
    NEO4J_READONLY_USER: str = os.getenv("NEO4J_READONLY_USER", "medical_reader_user")

    # Logging
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
    LOG_FILE: Optional[str] = os.getenv("LOG_FILE")

    # Processing
    BATCH_SIZE: int = int(os.getenv("BATCH_SIZE", "100"))
    MAX_RETRIES: int = int(os.getenv("MAX_RETRIES", "3"))

    # LLM Settings
    LLM_TEMPERATURE: float = 0.0
    LLM_TOP_K: int = 10

    def __init__(self):
        """Initialize settings and create necessary directories."""
        self.SOURCE_DIR.mkdir(parents=True, exist_ok=True)
        self.EXTRACTED_DIR.mkdir(parents=True, exist_ok=True)

        if self.LOG_FILE:
            log_path = Path(self.LOG_FILE)
            log_path.parent.mkdir(parents=True, exist_ok=True)

    def validate(self) -> bool:
        """Validate that required configuration is present."""
        errors = []

        if not self.LLAMA_CLOUD_API_KEY:
            errors.append("LLAMA_CLOUD_API_KEY is not set")

        if not self.GOOGLE_API_KEY:
            errors.append("GOOGLE_API_KEY is not set")

        if not self.NEO4J_URI:
            errors.append("NEO4J_URI is not set")

        if not self.NEO4J_USER:
            errors.append("NEO4J_USER is not set")

        if not self.NEO4J_PASSWORD:
            errors.append("NEO4J_PASSWORD is not set")

        if errors:
            print("Configuration validation errors:")
            for error in errors:
                print(f"  - {error}")
            return False

        return True


# Global settings instance
settings = Settings()
