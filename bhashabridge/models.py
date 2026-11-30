"""Plain data containers shared by the UI and the service modules."""
from __future__ import annotations

from dataclasses import dataclass, field


class ServiceError(Exception):
    """A recoverable problem that should be explained to the user.

    kind is one of: "recognition", "translation", "tts", "unavailable".
    user_message is written for the end user: it says what happened and what to
    try next, and never includes the user's audio or text.
    """

    def __init__(self, kind: str, user_message: str):
        super().__init__(user_message)
        self.kind = kind
        self.user_message = user_message


@dataclass
class Recognition:
    """A sentence waiting to be confirmed (spoken, typed, or a scripted demo line)."""

    text: str  # the words as they currently stand (may have been edited)
    heard: str  # the words exactly as first recognised or typed
    language: str  # language code of the speaker
    confidence: float | None  # None when the recogniser gives no score
    source: str  # "voice", "text" or "demo"
    person: str = "a"  # "a" or "b"
    label: str = "Person A"
    demo_translation: str | None = None  # only set for scripted demo lines


@dataclass
class Message:
    """One finished turn in the conversation (kept in session memory only).

    Note: the user's own recording is never stored here. `audio` is the synthetic
    voice of the translation, which is regenerated if it is missing.
    """

    id: int
    person: str
    label: str
    speaker_lang: str
    target_lang: str
    recognized_text: str  # what the recogniser (or keyboard) first produced
    text: str  # the confirmed words that were translated
    translation: str
    source: str  # "voice", "text" or "demo"
    confidence: float | None
    is_demo: bool
    critical: list[str] = field(default_factory=list)
    audio: bytes | None = None
    audio_error: str | None = None

    @property
    def edited(self) -> bool:
        return self.text.strip() != self.recognized_text.strip()
