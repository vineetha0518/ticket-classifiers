"""
classifier.py
--------------
Wraps all interaction with the Google Gemini API (via the official
`google-genai` SDK) for the ticket classification task.

This module is intentionally decoupled from Streamlit -- it can be
imported and unit-tested (or reused in a CLI / API backend) without any
UI dependency.
"""

import os
import logging
from typing import Optional

from dotenv import load_dotenv
from google import genai
from google.genai import types

from prompt import SYSTEM_PROMPT
from utils import pre_validate, extract_json

# --------------------------------------------------------------------------
# Setup
# --------------------------------------------------------------------------

load_dotenv()  # reads GOOGLE_API_KEY (and optional GEMINI_MODEL) from .env

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

DEFAULT_MODEL = "gemini-2.5-flash"


class ClassifierError(Exception):
    """Raised for any recoverable error in the classification pipeline."""


def _get_client() -> genai.Client:
    """
    Build and return a Gemini API client using the key stored in the
    environment (loaded from .env). Never hardcode the key.
    """
    api_key = os.getenv("GOOGLE_API_KEY")
    if not api_key:
        raise ClassifierError(
            "GOOGLE_API_KEY is not set. Copy .env.example to .env and add "
            "your Google AI Studio API key."
        )
    return genai.Client(api_key=api_key)


def classify_ticket(ticket_text: str, model: Optional[str] = None) -> dict:
    """
    Classify a single support ticket and return a dict.

    On success, the dict matches the schema described in prompt.py, e.g.:
        {
            "category": "Billing",
            "priority": "High",
            "sentiment": "Negative",
            "summary": "...",
            "department": "Finance",
            "response": "...",
            "confidence": "98%"
        }

    On failure (invalid input, API error, malformed response), the dict
    always contains an "error" key with a human-readable message, e.g.:
        {"error": "Input is not a valid customer support ticket."}
    """
    # 1. Cheap local validation first -- avoids wasting API calls on
    #    obviously empty/too-long/gibberish input.
    is_valid, message = pre_validate(ticket_text)
    if not is_valid:
        return {"error": message}

    model_name = model or os.getenv("GEMINI_MODEL", DEFAULT_MODEL)

    try:
        client = _get_client()

        response = client.models.generate_content(
            model=model_name,
            contents=[ticket_text],
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_PROMPT,
                temperature=0,          # deterministic output
                top_p=1,
                top_k=1,
                max_output_tokens=1024,
                response_mime_type="application/json",
            ),
        )

        raw_text = response.text
        result = extract_json(raw_text)
        return result

    except ClassifierError:
        raise
    except Exception as exc:  # noqa: BLE001 - we want to surface any API issue
        logger.exception("Gemini API call failed")
        return {"error": f"Something went wrong while contacting the AI model: {exc}"}


def classify_ticket_safe(ticket_text: str, model: Optional[str] = None) -> dict:
    """
    Same as classify_ticket, but never raises -- always returns a dict,
    even ClassifierError (e.g. missing API key) is converted to an
    {"error": ...} payload. This is the function the Streamlit app should
    call directly.
    """
    try:
        return classify_ticket(ticket_text, model=model)
    except ClassifierError as exc:
        return {"error": str(exc)}
