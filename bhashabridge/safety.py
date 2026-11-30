"""Confidence handling and detection of potentially critical content.

The keyword check is a deliberately simple heuristic. It only decides whether to show
an extra "please confirm the key details" reminder; it never blocks a message and it
is not a medical, legal or safety classifier.
"""
from __future__ import annotations

import re

LOW = "low"
OK = "ok"
UNKNOWN = "unknown"


def assess_confidence(confidence: float | None, threshold: float) -> str:
    """Classify a recogniser score. None means the service gave no score."""
    if confidence is None:
        return UNKNOWN
    return LOW if confidence < threshold else OK


CATEGORY_LABELS = {
    "medical": "health or medicine",
    "emergency": "an emergency",
    "legal": "police or legal matters",
    "money": "money or prices",
    "numbers": "numbers",
}

# Lower-case keywords in Hindi, Tamil and English. Short or very common words
# (for example the Hindi word for "ahead") are left out to avoid false alarms.
_KEYWORDS: dict[str, tuple[str, ...]] = {
    "medical": (
        "दवा", "दवाई", "डॉक्टर", "अस्पताल", "दर्द", "बीमार", "एलर्जी",
        "மருந்து", "மருத்துவர்", "டாக்டர்", "மருத்துவமனை", "வலி", "நோய்", "ஒவ்வாமை",
        "doctor", "medicine", "hospital", "allergy",
    ),
    "emergency": (
        "बचाओ", "एम्बुलेंस", "एंबुलेंस", "आपातकाल",
        "காப்பாற்றுங்கள்", "ஆம்புலன்ஸ்", "ஆபத்து",
        "emergency", "ambulance",
    ),
    "legal": (
        "पुलिस", "वकील", "कानून", "शिकायत", "अदालत",
        "காவல்", "போலீஸ்", "வழக்கறிஞர்", "சட்டம்", "புகார்", "நீதிமன்றம்",
        "police", "lawyer",
    ),
    "money": (
        "कीमत", "पैसे", "रुपये", "रुपए", "भुगतान",
        "ரூபாய்", "பணம்", "விலை", "கட்டணம்",
        "rupees", "price", "payment",
    ),
}

_DIGITS = re.compile(r"[0-9०-९௦-௯]")


def detect_critical(text: str) -> list[str]:
    """Return category keys (see CATEGORY_LABELS) that the text seems to touch."""
    lowered = (text or "").casefold()
    found = [
        category
        for category, words in _KEYWORDS.items()
        if any(word.casefold() in lowered for word in words)
    ]
    if _DIGITS.search(lowered):
        found.append("numbers")
    return found


def describe_categories(categories: list[str]) -> str:
    """Turn category keys into a readable phrase, e.g. 'money or prices and numbers'."""
    labels = [CATEGORY_LABELS[c] for c in categories if c in CATEGORY_LABELS]
    if not labels:
        return ""
    if len(labels) == 1:
        return labels[0]
    return ", ".join(labels[:-1]) + " and " + labels[-1]
