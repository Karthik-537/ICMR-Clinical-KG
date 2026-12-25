"""Tests for configuration settings."""

import os
import pytest
from pathlib import Path
from config.settings import Settings


class TestSettings:
    """Test Settings class."""

    def test_settings_initialization(self):
        """Test that settings initializes correctly."""
        settings = Settings()
        assert settings.BASE_DIR.exists()
        assert settings.DATA_DIR.exists()
        assert settings.SOURCE_DIR.exists()
        assert settings.EXTRACTED_DIR.exists()

    def test_settings_has_required_attributes(self):
        """Test that settings has all required attributes."""
        settings = Settings()
        assert hasattr(settings, "LLAMA_CLOUD_API_KEY")
        assert hasattr(settings, "GOOGLE_API_KEY")
        assert hasattr(settings, "NEO4J_URI")
        assert hasattr(settings, "NEO4J_USER")
        assert hasattr(settings, "NEO4J_PASSWORD")
        assert hasattr(settings, "NEO4J_DATABASE")
        assert hasattr(settings, "GEMINI_MODEL")
        assert hasattr(settings, "BATCH_SIZE")
        assert hasattr(settings, "MAX_RETRIES")

    def test_settings_from_env(self, monkeypatch):
        """Test that settings loads from environment variables."""
        monkeypatch.setenv("LLAMA_CLOUD_API_KEY", "test_key")
        monkeypatch.setenv("GOOGLE_API_KEY", "test_gemini_key")
        monkeypatch.setenv("NEO4J_URI", "bolt://localhost:7687")
        monkeypatch.setenv("NEO4J_USER", "neo4j")
        monkeypatch.setenv("NEO4J_PASSWORD", "test_password")
        monkeypatch.setenv("NEO4J_DATABASE", "test_db")

        # Create new settings instance that will read from env
        import config.settings
        import importlib
        importlib.reload(config.settings)
        settings = config.settings.Settings()

        assert settings.LLAMA_CLOUD_API_KEY == "test_key"
        assert settings.GOOGLE_API_KEY == "test_gemini_key"
        assert settings.NEO4J_URI == "bolt://localhost:7687"
        assert settings.NEO4J_USER == "neo4j"
        assert settings.NEO4J_PASSWORD == "test_password"
        assert settings.NEO4J_DATABASE == "test_db"

    def test_validate_missing_keys(self, monkeypatch):
        """Test validation fails with missing keys."""
        monkeypatch.setenv("LLAMA_CLOUD_API_KEY", "")
        monkeypatch.setenv("GOOGLE_API_KEY", "")
        monkeypatch.setenv("NEO4J_URI", "")
        monkeypatch.setenv("NEO4J_USER", "")
        monkeypatch.setenv("NEO4J_PASSWORD", "")

        # Create new settings instance that will read from env
        import config.settings
        import importlib
        importlib.reload(config.settings)
        settings = config.settings.Settings()

        assert settings.validate() is False

    def test_validate_with_keys(self, monkeypatch):
        """Test validation succeeds with all keys."""
        monkeypatch.setenv("LLAMA_CLOUD_API_KEY", "test_key")
        monkeypatch.setenv("GOOGLE_API_KEY", "test_key")
        monkeypatch.setenv("NEO4J_URI", "bolt://localhost:7687")
        monkeypatch.setenv("NEO4J_USER", "neo4j")
        monkeypatch.setenv("NEO4J_PASSWORD", "test_password")

        # Create new settings instance that will read from env
        import config.settings
        import importlib
        importlib.reload(config.settings)
        settings = config.settings.Settings()

        assert settings.validate() is True
