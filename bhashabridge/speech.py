"""Speech recognition.

Audio is handled strictly in memory: it is wrapped in a BytesIO, recognised, and the
references are dropped. Nothing is written to disk and nothing is logged except the
type of an error.

PRIVACY: `recognize_google` sends the audio to Google's web speech service. The UI
tells the user this before any recording is processed.
"""
from __future__ import annotations

import io
import logging

from .config import Language
from .models import Recognition, ServiceError

log = logging.getLogger("bhashabridge.speech")


def parse_recognition_result(result, language_code: str) -> tuple[str, float | None]:
    """Pull (text, confidence) out of the recogniser's raw answer.

    Confidence is returned only when the service really supplied a number between
    0 and 1. Otherwise it is None: we never invent a score.
    """
    alternatives = result.get("alternative") if isinstance(result, dict) else None
    for alt in alternatives or []:
        if not isinstance(alt, dict):
            continue
        text = str(alt.get("transcript", "")).strip()
        if not text:
            continue
        raw = alt.get("confidence")
        confidence = float(raw) if isinstance(raw, (int, float)) and 0 <= raw <= 1 else None
        return text, confidence
    raise ServiceError(
        "recognition",
        "We could not make out any words. Please move closer to the microphone and "
        "speak again.",
    )


def transcribe(audio_bytes: bytes, language: Language) -> Recognition:
    """Turn a WAV recording into text in the selected language."""
    if not audio_bytes:
        raise ServiceError("recognition", "The recording was empty. Please try again.")

    try:
        import speech_recognition as sr
    except ImportError:
        raise ServiceError(
            "unavailable",
            "The speech recognition library is not installed. Run "
            "'pip install -r requirements.txt', or type your words instead.",
        ) from None

    recognizer = sr.Recognizer()
    audio = None
    try:
        try:
            with sr.AudioFile(io.BytesIO(audio_bytes)) as source:
                audio = recognizer.record(source)
        except (ValueError, EOFError, OSError):
            log.warning("Could not read the recording")
            raise ServiceError(
                "recognition",
                "We could not read that recording. Please record again.",
            ) from None

        try:
            raw = recognizer.recognize_google(
                audio, language=language.stt_code, show_all=True
            )
        except sr.RequestError:
            log.warning("Speech service unreachable")
            raise ServiceError(
                "unavailable",
                "We could not reach the speech recognition service. Check your "
                "internet connection, or type your words instead.",
            ) from None
        except sr.UnknownValueError:
            raise ServiceError(
                "recognition",
                "We could not understand that. Please speak again, a little slower "
                "and closer to the microphone.",
            ) from None
    finally:
        audio = None  # drop our reference to the decoded audio

    text, confidence = parse_recognition_result(raw, language.code)
    return Recognition(
        text=text,
        heard=text,
        language=language.code,
        confidence=confidence,
        source="voice",
    )
