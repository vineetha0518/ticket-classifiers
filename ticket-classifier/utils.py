"""
utils.py
--------
Small, reusable helper functions:

- Pre-flight input validation (before we even call the Gemini API, to save
  quota and give instant feedback for obviously-bad input).
- JSON extraction/cleanup helpers (in case the model wraps its answer in
  markdown fences despite being told not to).
- Formatting helpers used by the Streamlit UI.
"""

import json
import re
from typing import Optional, Tuple

# --------------------------------------------------------------------------
# Constants
# --------------------------------------------------------------------------

MIN_LENGTH = 3          # anything shorter than this is almost certainly noise
MAX_LENGTH = 6000       # hard cap to protect API quota / latency
GIBBERISH_VOWEL_RATIO_THRESHOLD = 0.15  # very low vowel ratio => likely gibberish


def is_empty_input(text: str) -> bool:
    """Return True if the text is empty or whitespace-only."""
    return text is None or text.strip() == ""


def is_too_short(text: str) -> bool:
    """Return True if the text is shorter than the minimum meaningful length."""
    return len(text.strip()) < MIN_LENGTH


def is_too_long(text: str) -> bool:
    """Return True if the text exceeds the maximum allowed length."""
    return len(text) > MAX_LENGTH


def looks_like_gibberish(text: str) -> bool:
    """
    Very lightweight heuristic to catch obvious keyboard-mashing before
    spending an API call on it. This is intentionally conservative -- it
    only flags text that is almost certainly not real language. The final,
    authoritative gibberish check still happens inside the Gemini prompt.
    """
    cleaned = re.sub(r"[^a-zA-Z]", "", text)
    if len(cleaned) < 6:
        return False  # too short to judge reliably, let the model decide

    vowels = sum(1 for ch in cleaned.lower() if ch in "aeiou")
    ratio = vowels / len(cleaned)
    return ratio < GIBBERISH_VOWEL_RATIO_THRESHOLD


def pre_validate(text: str) -> Tuple[bool, Optional[str]]:
    """
    Run cheap, local validation checks before calling the API.

    Returns:
        (is_valid, error_message). If is_valid is False, error_message
        explains why, and the caller should skip the API call entirely.
    """
    if is_empty_input(text):
        return False, "Please enter a support ticket before analyzing."

    if is_too_short(text):
        return False, "Input is too short to be a valid support ticket."

    if is_too_long(text):
        return False, (
            f"Input is too long ({len(text)} characters). "
            f"Please shorten it to under {MAX_LENGTH} characters."
        )

    if looks_like_gibberish(text):
        return False, "Input is not a valid customer support ticket."

    return True, None


def extract_json(raw_text: str) -> dict:
    """
    Safely extract a JSON object from the model's raw text response.

    Gemini is instructed to return raw JSON only, but this function is a
    defensive fallback in case the model wraps the JSON in markdown code
    fences (```json ... ```) or adds stray whitespace/text around it.

    Raises:
        ValueError: if no valid JSON object could be parsed.
    """
    if raw_text is None:
        raise ValueError("Empty response from model.")

    text = raw_text.strip()

    # Strip markdown code fences if present.
    fence_match = re.search(r"```(?:json)?\s*(.*?)\s*```", text, re.DOTALL)
    if fence_match:
        text = fence_match.group(1).strip()

    # As a last resort, find the first '{' and last '}' and slice between them.
    if not text.startswith("{"):
        start = text.find("{")
        end = text.rfind("}")
        if start != -1 and end != -1 and end > start:
            text = text[start:end + 1]

    try:
        return json.loads(text)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Model did not return valid JSON: {exc}") from exc


def pretty_json(data: dict) -> str:
    """Return a nicely-indented JSON string for display / copying."""
    return json.dumps(data, indent=2, ensure_ascii=False)


PRIORITY_COLORS = {
    "Low": "#4CAF50",
    "Medium": "#FFC107",
    "High": "#FF7043",
    "Critical": "#E53935",
}

SENTIMENT_EMOJIS = {
    "Positive": "😊",
    "Neutral": "😐",
    "Negative": "😠",
}


def priority_color(priority: str) -> str:
    """Return a hex color used to visually badge a priority level."""
    return PRIORITY_COLORS.get(priority, "#9E9E9E")


def sentiment_emoji(sentiment: str) -> str:
    """Return an emoji representing a sentiment label."""
    return SENTIMENT_EMOJIS.get(sentiment, "")
