"""Languages offered on the main screen (11 languages, no API key needed).

Each entry gives the short code for translation/voice and the BCP-47 tag for
speech recognition. `lang_for_speech` returns a small object that the existing
speech module accepts (it only reads `.code` and `.stt_code`).
"""
from __future__ import annotations

from types import SimpleNamespace

# display name -> (short code, speech-recognition code)
LANGS: dict[str, tuple[str, str]] = {
    "Hindi (हिन्दी)": ("hi", "hi-IN"),
    "Tamil (தமிழ்)": ("ta", "ta-IN"),
    "Bengali (বাংলা)": ("bn", "bn-IN"),
    "Telugu (తెలుగు)": ("te", "te-IN"),
    "Marathi (मराठी)": ("mr", "mr-IN"),
    "Gujarati (ગુજરાતી)": ("gu", "gu-IN"),
    "Kannada (ಕನ್ನಡ)": ("kn", "kn-IN"),
    "Malayalam (മലയാളം)": ("ml", "ml-IN"),
    "Punjabi (ਪੰਜਾਬੀ)": ("pa", "pa-IN"),
    "Urdu (اردو)": ("ur", "ur-IN"),
    "English": ("en", "en-IN"),
}
NAMES = list(LANGS)


def code(name: str) -> str:
    return LANGS[name][0]


def lang_for_speech(name: str) -> SimpleNamespace:
    short, stt = LANGS[name]
    return SimpleNamespace(code=short, stt_code=stt, name=name)
