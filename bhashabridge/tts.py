"""Text-to-speech.

PRIVACY: the text is sent to Google's text-to-speech endpoint through `gTTS`
(no API key). The returned MP3 is synthetic speech, built in memory only; nothing is
written to disk. Only the error type is logged.
"""
from __future__ import annotations

import io
import logging

from .models import ServiceError

log = logging.getLogger("bhashabridge.tts")


def synthesize(text: str, language_code: str) -> bytes:
    """Return MP3 bytes that speak `text` in the given language ("hi" or "ta")."""
    cleaned = (text or "").strip()
    if not cleaned:
        raise ServiceError("tts", "There is nothing to speak.")

    try:
        from gtts import gTTS
    except ImportError:
        raise ServiceError(
            "unavailable",
            "The voice library is not installed. Run 'pip install -r requirements.txt' "
            "and restart the app. You can still read the translation.",
        ) from None

    buffer = io.BytesIO()
    try:
        gTTS(text=cleaned, lang=language_code).write_to_fp(buffer)
    except Exception as exc:  # gTTS raises several different error types
        log.warning("Text-to-speech failed: %s", type(exc).__name__)
        raise ServiceError(
            "tts",
            "We could not create the voice. Check your internet connection and tap "
            "Replay to try again. You can still read the translation.",
        ) from None

    data = buffer.getvalue()
    if not data:
        raise ServiceError("tts", "The voice service returned no audio. Tap Replay to retry.")
    return data
