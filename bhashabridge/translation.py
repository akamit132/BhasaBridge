"""Text translation with automatic fallbacks (no API key needed).

PRIVACY: the text is sent to online translation services. The UI discloses this
before use. Only the error type is ever logged or shown, never the text itself.

Free, unofficial endpoints can rate-limit or block an IP address, so we try three
independent routes in order and use the first that works:
    1. Google Translate through the `deep-translator` library
    2. Google's "gtx" web endpoint (a different URL, called directly)
    3. MyMemory's free public API (a different company)
"""
from __future__ import annotations

import logging

from .models import ServiceError

log = logging.getLogger("bhashabridge.translation")

TIMEOUT = 10  # seconds per request


def _via_deep_translator(text: str, source: str, target: str) -> str:
    from deep_translator import GoogleTranslator

    return GoogleTranslator(source=source, target=target).translate(text)


def _via_google_gtx(text: str, source: str, target: str) -> str:
    import requests

    resp = requests.get(
        "https://translate.googleapis.com/translate_a/single",
        params={"client": "gtx", "sl": source, "tl": target, "dt": "t", "q": text},
        headers={"User-Agent": "Mozilla/5.0"},
        timeout=TIMEOUT,
    )
    resp.raise_for_status()
    data = resp.json()
    return "".join(part[0] for part in data[0] if part and part[0])


def _via_mymemory(text: str, source: str, target: str) -> str:
    import requests

    resp = requests.get(
        "https://api.mymemory.translated.net/get",
        params={"q": text, "langpair": f"{source}|{target}"},
        timeout=TIMEOUT,
    )
    resp.raise_for_status()
    data = resp.json()
    if int(data.get("responseStatus", 0)) != 200:
        raise RuntimeError("MyMemory returned an error status")
    return data["responseData"]["translatedText"]


# Tried in this order. Kept as a list so tests can replace it.
BACKENDS = [
    ("Google (library)", _via_deep_translator),
    ("Google (direct)", _via_google_gtx),
    ("MyMemory", _via_mymemory),
]


def translate_text(text: str, source: str, target: str, max_chars: int = 500) -> str:
    """Translate `text` from `source` to `target` (short codes such as "hi", "ta")."""
    cleaned = (text or "").strip()
    if not cleaned:
        raise ServiceError("translation", "There are no words to translate yet.")
    if source == target:
        raise ServiceError(
            "translation", "The two languages are the same. Choose different languages."
        )
    if len(cleaned) > max_chars:
        raise ServiceError(
            "translation",
            f"That is too long to translate at once ({len(cleaned)} characters, "
            f"limit {max_chars}). Please say or type a shorter sentence.",
        )

    failures: list[str] = []
    for name, backend in BACKENDS:
        try:
            result = backend(cleaned, source, target)
        except ImportError:
            failures.append(f"{name}: library missing")
            continue
        except Exception as exc:  # each library raises its own error types
            log.warning("Translation backend %s failed: %s", name, type(exc).__name__)
            failures.append(f"{name}: {type(exc).__name__}")
            continue
        if result and str(result).strip():
            return str(result).strip()
        failures.append(f"{name}: empty result")

    raise ServiceError(
        "translation",
        "Translation failed. Check your internet connection and try again. If you "
        "are on a VPN, college or office network, try a phone hotspot. Nothing was "
        "added to the conversation. (Tried: " + "; ".join(failures) + ")",
    )
