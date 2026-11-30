"""Configuration, language definitions and user-facing policy text.

Nothing in this module needs an API key. Every environment variable is optional
and has a safe default, so the app always starts.
"""
from __future__ import annotations

import os
from dataclasses import dataclass

try:  # python-dotenv is a convenience only; the app works without a .env file.
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:  # pragma: no cover - depends on the local environment
    pass


@dataclass(frozen=True)
class Language:
    """One supported language plus the short prompts shown in that language."""

    code: str  # short code used by translation and text-to-speech ("hi", "ta")
    stt_code: str  # BCP-47 tag used by speech recognition ("hi-IN", "ta-IN")
    name: str  # English name
    native: str  # name written in its own script
    css: str  # CSS colour class used by the message cards
    # Confirmation-screen text, written in the speaker's own language so the
    # screen does not depend on reading English.
    ask_correct: str
    btn_yes: str
    btn_again: str
    btn_edit: str
    btn_listen: str
    edit_label: str
    btn_use_words: str
    mic_label: str


HINDI = Language(
    code="hi",
    stt_code="hi-IN",
    name="Hindi",
    native="हिन्दी",
    css="hindi",
    ask_correct="क्या हमने सही सुना?",
    btn_yes="हाँ, सही है",
    btn_again="फिर से बोलिए",
    btn_edit="शब्द बदलिए",
    btn_listen="सुनिए",
    edit_label="शब्द सुधारिए",
    btn_use_words="ये शब्द इस्तेमाल करें",
    mic_label="बोलने के लिए माइक दबाइए",
)

TAMIL = Language(
    code="ta",
    stt_code="ta-IN",
    name="Tamil",
    native="தமிழ்",
    css="tamil",
    ask_correct="நாங்கள் சரியாகக் கேட்டோமா?",
    btn_yes="ஆம், சரி",
    btn_again="மீண்டும் பேசுங்கள்",
    btn_edit="சொற்களைத் திருத்து",
    btn_listen="கேளுங்கள்",
    edit_label="சொற்களைத் திருத்துங்கள்",
    btn_use_words="இந்தச் சொற்களைப் பயன்படுத்து",
    mic_label="பேச மைக்கை அழுத்துங்கள்",
)

LANGUAGES: dict[str, Language] = {HINDI.code: HINDI, TAMIL.code: TAMIL}


def other_language(code: str) -> str:
    """Return the code of the other supported language."""
    return TAMIL.code if code == HINDI.code else HINDI.code


# ---------------------------------------------------------------------------
# Settings (all optional environment variables)
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class Settings:
    online_services: bool  # False disables every network call (demo text only)
    min_confidence: float  # below this, we ask the speaker to try again
    max_chars: int  # longest text we will send for translation


def _env_bool(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def _env_float(name: str, default: float) -> float:
    try:
        value = float(os.getenv(name, default))
    except (TypeError, ValueError):
        return default
    return value if 0.0 <= value <= 1.0 else default


def _env_int(name: str, default: int) -> int:
    try:
        value = int(os.getenv(name, default))
    except (TypeError, ValueError):
        return default
    return value if value > 0 else default


def load_settings() -> Settings:
    """Read settings from the environment each time (easy to test)."""
    return Settings(
        online_services=_env_bool("BB_ONLINE_SERVICES", True),
        min_confidence=_env_float("BB_MIN_CONFIDENCE", 0.6),
        max_chars=_env_int("BB_MAX_CHARS", 500),
    )


# ---------------------------------------------------------------------------
# Policy text shown to the user
# ---------------------------------------------------------------------------
TAGLINE = "Every language deserves to be heard."

PRIVACY_NOTICE = (
    "Your audio is not saved by BhashaBridge. Audio may be temporarily processed "
    "to provide speech recognition or translation. If an external service is used, "
    "audio may be sent to that provider for processing. Please avoid sharing "
    "sensitive information."
)

TRANSLATION_DISCLAIMER = (
    "Translations are machine-generated and can be wrong, especially with accents, "
    "dialects, slang or mixed languages. Treat them as help, not as verified facts."
)

CRITICAL_TIP = (
    "This may involve health, safety, legal or money details. Ask the other person "
    "to say the key details back, and do not rely on this translation alone."
)

CONSENT_LABEL = (
    "I understand that my voice and text are sent to Google services to recognise "
    "speech, translate and speak. I will avoid sensitive information."
)

SERVICE_DISCLOSURE = """\
**What leaves your device in Live mode**

- **Speech recognition:** your recording is sent over the internet to Google's web
  speech recognition service (through the `SpeechRecognition` library). BhashaBridge
  does not save it, but it cannot see or verify what Google does with it.
- **Translation:** the confirmed text is sent to Google Translate (through
  `deep-translator`).
- **Voice playback:** translated text, and the recognised text if you tap *Listen*,
  is sent to Google's text-to-speech (through `gTTS`). The returned voice is
  synthetic, not your recording, and is kept in server memory for this session only.
- These are free, unofficial endpoints with no accuracy, privacy or availability
  guarantee. They are fine for a prototype, not for production.
- Live mode does **not** work offline.

**What BhashaBridge itself does**

- Your recording is held in memory only long enough to recognise it, then dropped.
  It is never written to disk, never added to the conversation history and never
  written to logs.
- Streamlit keeps an uploaded recording in server memory until the microphone widget
  is replaced. BhashaBridge replaces the widget straight after each recording, but it
  cannot prove when the memory is physically cleared.
- No account, login, name or email is requested. Streamlit usage statistics are off.
- The conversation lives only in this browser session. *Clear conversation* removes it.
"""
