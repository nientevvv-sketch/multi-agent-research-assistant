
from io import BytesIO

import pymupdf
import requests


def extract_pdf_text(
    url: str,
    max_length: int = 20000,
) -> str:
    """Download a PDF and extract its text with page numbers."""

    if not isinstance(url, str) or not url.strip():
        raise ValueError("PDF URL cannot be empty.")

    if (
        isinstance(max_length, bool)
        or not isinstance(max_length, int)
        or max_length <= 0
    ):
        raise ValueError("max_length must be a positive integer.")

    headers = {
        "User-Agent": "MultiAgentResearchAssistant/1.0"
    }

    try:
        response = requests.get(
            url.strip(),
            headers=headers,
            timeout=30,
        )
        response.raise_for_status()

        content_type = response.headers.get("Content-Type", "").lower()

        if (
            "pdf" not in content_type
            and not response.content.startswith(b"%PDF")
        ):
            raise ValueError("URL does not contain a valid PDF file.")

        extracted_pages = []
        total_length = 0

        with pymupdf.open(
            stream=BytesIO(response.content),
            filetype="pdf",
        ) as document:

            if document.page_count == 0:
                raise ValueError("PDF document is empty.")

            for page_number, page in enumerate(document, start=1):
                page_text = page.get_text("text").strip()

                if not page_text:
                    continue

                remaining = max_length - total_length

                if remaining <= 0:
                    break

                page_content = (
                    f"[Page {page_number}]\n"
                    f"{page_text}"
                )

                page_content = page_content[:remaining]
                extracted_pages.append(page_content)
                total_length += len(page_content)

        if not extracted_pages:
            return "No extractable text found in the PDF."

        return "\n\n".join(extracted_pages)

    except requests.RequestException as error:
        raise RuntimeError(
            f"Failed to download PDF: {error}"
        ) from error

    except pymupdf.FileDataError as error:
        raise RuntimeError(
            f"Failed to read PDF document: {error}"
        ) from error
