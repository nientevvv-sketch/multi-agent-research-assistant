
import pytest
from unittest.mock import MagicMock, patch

from google.genai import errors

from src.llm_client import generate_response
from src.config import GEMINI_MODEL


def test_generate_response_returns_text():
    mock_response = MagicMock()
    mock_response.text = "Привет! Я искусственный интеллект."

    with patch(
        "src.llm_client.client.models.generate_content",
        return_value=mock_response,
    ):
        result = generate_response("Привет!")

    assert result == "Привет! Я искусственный интеллект."


def test_generate_response_rejects_empty_prompt():
    with pytest.raises(ValueError):
        generate_response("")

    with pytest.raises(ValueError):
        generate_response("   ")


def test_generate_response_calls_api():
    mock_response = MagicMock()
    mock_response.text = "Тестовый ответ"

    with patch(
        "src.llm_client.client.models.generate_content",
        return_value=mock_response,
    ) as mock_create:

        prompt = "Напиши код на Python"
        generate_response(prompt)

        mock_create.assert_called_once()

        call_kwargs = mock_create.call_args.kwargs

        assert call_kwargs["model"] == GEMINI_MODEL
        assert call_kwargs["contents"] == prompt
        assert call_kwargs["config"].max_output_tokens == 1200


def test_generate_response_rejects_empty_api_response():
    mock_response = MagicMock()
    mock_response.text = "   "

    with patch(
        "src.llm_client.client.models.generate_content",
        return_value=mock_response,
    ):
        with pytest.raises(RuntimeError, match="empty response"):
            generate_response("Test prompt")


def test_generate_response_handles_rate_limit_error():
    error = errors.APIError(
        429,
        {"error": {"code": 429, "message": "Rate limit exceeded"}},
    )

    with patch(
        "src.llm_client.client.models.generate_content",
        side_effect=error,
    ):
        with pytest.raises(RuntimeError, match="rate limit exceeded"):
            generate_response("Test prompt")


def test_generate_response_handles_authentication_error():
    error = errors.APIError(
        401,
        {"error": {"code": 401, "message": "Invalid API key"}},
    )

    with patch(
        "src.llm_client.client.models.generate_content",
        side_effect=error,
    ):
        with pytest.raises(RuntimeError, match="authentication failed"):
            generate_response("Test prompt")


def test_generate_response_handles_connection_error():
    error = errors.APIError(
        503,
        {"error": {"code": 503, "message": "Service unavailable"}},
    )

    with patch(
        "src.llm_client.client.models.generate_content",
        side_effect=error,
    ):
        with pytest.raises(RuntimeError, match="HTTP 503"):
            generate_response("Test prompt")
