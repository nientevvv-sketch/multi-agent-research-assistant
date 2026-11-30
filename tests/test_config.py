
import os
import pytest
import importlib
from unittest.mock import patch


def test_gemini_model_is_not_empty():
    with patch("dotenv.load_dotenv"):
        with patch.dict(os.environ, {
            "GEMINI_API_KEY": "test-key",
            "GEMINI_MODEL": "gemini-3.5-flash-lite",
        }, clear=True):
            from src import config
            importlib.reload(config)

            assert isinstance(config.GEMINI_MODEL, str)
            assert len(config.GEMINI_MODEL.strip()) > 0


def test_gemini_api_key_exists():
    with patch("dotenv.load_dotenv"):
        with patch.dict(os.environ, {
            "GEMINI_API_KEY": "test-key",
        }, clear=True):
            from src import config
            importlib.reload(config)

            assert config.GEMINI_API_KEY is not None
            assert len(config.GEMINI_API_KEY.strip()) > 0


def test_missing_api_key_raises_value_error():
    with patch("dotenv.load_dotenv"):
        with patch.dict(os.environ, {}, clear=True):
            from src import config

            with pytest.raises(ValueError):
                importlib.reload(config)
