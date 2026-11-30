
from google import genai
from google.genai import errors, types

from src.config import GEMINI_API_KEY, GEMINI_MODEL


client = genai.Client(api_key=GEMINI_API_KEY)


def generate_response(prompt: str) -> str:
    """Generate a response using the Gemini API."""

    if not isinstance(prompt, str) or not prompt.strip():
        raise ValueError("Prompt cannot be empty.")

    try:
        response = client.models.generate_content(
            model=GEMINI_MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(
                max_output_tokens=1200,
            ),
        )

    except errors.APIError as error:
        status_code = getattr(error, "code", "unknown")

        if status_code in (401, 403):
            raise RuntimeError(
                "Gemini authentication failed. Check your API key."
            ) from error

        if status_code == 429:
            print("\n--- GEMINI RATE LIMIT ---")
            print("Error:", str(error))
            print("--- END DIAGNOSTICS ---\n")

            raise RuntimeError(
                "Gemini rate limit exceeded. Check your API quota."
            ) from error

        raise RuntimeError(
            f"Gemini API returned an error (HTTP {status_code})."
        ) from error

    result = response.text

    if not isinstance(result, str) or not result.strip():
        raise RuntimeError("Gemini returned an empty response.")

    return result
