"""HTML builders for the custom BhashaBridge look.

Every piece of user-supplied or recognised text goes through html.escape before it is
placed in markup. Snippets are built without blank lines or indentation so Streamlit's
markdown renderer keeps them as plain HTML.
"""
from __future__ import annotations

import html
from functools import lru_cache
from pathlib import Path

from .config import (
    CRITICAL_TIP,
    LANGUAGES,
    PRIVACY_NOTICE,
    TAGLINE,
    TRANSLATION_DISCLAIMER,
    Language,
)
from .models import Message, Recognition
from .safety import LOW, UNKNOWN, describe_categories

_CSS_PATH = Path(__file__).resolve().parent.parent / "assets" / "style.css"

_LOGO_SVG = (
    '<svg viewBox="0 0 48 48" width="46" height="46" aria-hidden="true">'
    '<rect width="48" height="48" rx="14" fill="rgba(255,255,255,0.16)"/>'
    '<path d="M7 31 Q24 8 41 31" fill="none" stroke="#fff" stroke-width="3" '
    'stroke-linecap="round"/>'
    '<path d="M5 31 H43" stroke="#fff" stroke-width="3" stroke-linecap="round"/>'
    '<path d="M15 24 V31 M24 20 V31 M33 24 V31" stroke="#fff" stroke-width="2" '
    'stroke-linecap="round"/>'
    '<path d="M14 37 H34" stroke="rgba(255,255,255,0.55)" stroke-width="2" '
    'stroke-linecap="round"/>'
    "</svg>"
)


def esc(value: object) -> str:
    return html.escape(str(value), quote=True)


@lru_cache(maxsize=1)
def _read_css() -> str:
    try:
        return _CSS_PATH.read_text(encoding="utf-8")
    except OSError:
        return ""  # the app still works, just with Streamlit's default look


def css_block() -> str:
    return f"<style>{_read_css()}</style>"


def header_html() -> str:
    return (
        '<header class="bb-header">'
        f'<div class="bb-logo">{_LOGO_SVG}</div>'
        '<div class="bb-brand">'
        '<h1 class="bb-title">BhashaBridge</h1>'
        f'<p class="bb-tagline">{esc(TAGLINE)}</p>'
        "</div>"
        '<div class="bb-pair" aria-label="Hindi and Tamil">'
        '<span lang="hi">हिन्दी</span><span class="bb-swap-glyph" aria-hidden="true">⇄</span>'
        '<span lang="ta">தமிழ்</span>'
        "</div>"
        "</header>"
        '<p class="bb-intro">Talk across Hindi and Tamil. Speak, check the words we '
        "heard, then listen to the translation.</p>"
    )


_STATUS = {
    "ready": "Ready to listen: tap the microphone",
    "recognising": "Recognising your speech",
    "translating": "Translating",
    "speaking": "Preparing the voice",
    "confirm": "Waiting for you to confirm",
}


def status_pill_html(state: str) -> str:
    label = _STATUS.get(state, _STATUS["ready"])
    busy = " bb-busy" if state in {"recognising", "translating", "speaking"} else ""
    return (
        f'<div class="bb-status bb-status-{esc(state)}{busy}" role="status" aria-live="polite">'
        f'<span class="bb-dot"></span>{esc(label)}</div>'
    )


def mode_banner_html(mode: str) -> str:
    if mode == "demo":
        return (
            '<div class="bb-mode bb-mode-demo"><strong>Demo mode</strong>'
            "<span>Pre-written sample conversations. These translations were written "
            "in advance; they are not live speech recognition or live AI translation."
            "</span></div>"
        )
    return (
        '<div class="bb-mode bb-mode-live"><strong>Live mode</strong>'
        "<span>Uses internet services (Google) to recognise, translate and speak. "
        "It does not work offline.</span></div>"
    )


def notice_html(kind: str, text: str) -> str:
    """kind: info, warn, error or success."""
    role = "alert" if kind in {"error", "warn"} else "status"
    return f'<div class="bb-notice bb-notice-{esc(kind)}" role="{role}">{esc(text)}</div>'


def empty_state_html(mode: str) -> str:
    hint = (
        "Pick a situation below and play the first line."
        if mode == "demo"
        else "Choose whose turn it is, then tap the microphone and speak."
    )
    return (
        '<div class="bb-empty"><div class="bb-empty-icon" aria-hidden="true">💬</div>'
        f"<p>Your conversation will appear here.</p><p class=\"bb-muted\">{esc(hint)}</p></div>"
    )


def _critical_html(categories: list[str]) -> str:
    if not categories:
        return ""
    return (
        '<div class="bb-critical"><strong>This mentions '
        f"{esc(describe_categories(categories))}.</strong> {esc(CRITICAL_TIP)}</div>"
    )


def message_card_html(msg: Message) -> str:
    src: Language = LANGUAGES[msg.speaker_lang]
    tgt: Language = LANGUAGES[msg.target_lang]
    side = "left" if msg.person == "a" else "right"
    chips = [f'<span class="bb-chip">{esc(msg.label)} speaks {esc(src.name)}</span>']
    if msg.is_demo:
        chips.append('<span class="bb-chip bb-chip-demo">Demo line</span>')
    if msg.source == "text":
        chips.append('<span class="bb-chip">Typed</span>')
    if msg.edited:
        chips.append('<span class="bb-chip bb-chip-edit">Corrected</span>')

    edited_note = ""
    if msg.edited:
        edited_note = (
            '<div class="bb-note">You changed the words. They were first recognised as: '
            f'<span lang="{esc(src.code)}">{esc(msg.recognized_text)}</span></div>'
        )
    audio_note = ""
    if msg.audio is None and msg.audio_error:
        audio_note = f'<div class="bb-note">{esc(msg.audio_error)}</div>'

    return (
        f'<article class="bb-msg bb-{side} bb-lang-{esc(src.css)}">'
        f'<div class="bb-chips">{"".join(chips)}</div>'
        f'<div class="bb-said" lang="{esc(src.code)}">{esc(msg.text)}</div>'
        f"{edited_note}"
        f'<div class="bb-to">In {esc(tgt.name)}</div>'
        f'<div class="bb-translation" lang="{esc(tgt.code)}">{esc(msg.translation)}</div>'
        f"{_critical_html(msg.critical)}{audio_note}"
        "</article>"
    )


def confirm_card_html(
    rec: Recognition,
    lang: Language,
    level: str,
    categories: list[str],
    correcting: bool,
) -> str:
    """The large, uncluttered confirmation screen content."""
    notes = []
    if correcting:
        notes.append(
            ("info", "Change the words if needed, then translate again. "
                     "Your original words stay visible on the message.")
        )
    elif rec.source == "demo":
        notes.append(
            ("info", "Demo line: pre-written, not recognised from your voice.")
        )
    elif rec.source == "voice":
        if level == LOW and rec.confidence is not None:
            notes.append(
                ("warn", f"We are not sure we heard this correctly "
                         f"(recogniser confidence {rec.confidence:.0%}). "
                         "Please speak again, slowly and clearly.")
            )
        elif level == UNKNOWN:
            notes.append(
                ("info", "The speech service gave no confidence score, so please "
                         "check the words yourself.")
            )
        elif rec.confidence is not None:
            notes.append(
                ("info", f"Recogniser confidence: {rec.confidence:.0%}. "
                         "Please still check the words.")
            )
    elif rec.source == "text":
        notes.append(("info", "Check your words, then translate."))

    notes_html = "".join(notice_html(kind, text) for kind, text in notes)
    low_class = " bb-confirm-low" if (level == LOW and not correcting and rec.source == "voice") else ""
    return (
        f'<section class="bb-confirm bb-lang-{esc(lang.css)}{low_class}">'
        f'<div class="bb-confirm-q" lang="{esc(lang.code)}">{esc(lang.ask_correct)}'
        '<span class="bb-confirm-en">Did we hear you right?</span></div>'
        f'<div class="bb-confirm-text" lang="{esc(lang.code)}">{esc(rec.text)}</div>'
        f"{notes_html}{_critical_html(categories)}"
        "</section>"
    )


def demo_line_html(lang: Language, label: str, text: str, step: int, total: int) -> str:
    return (
        f'<section class="bb-confirm bb-lang-{esc(lang.css)}">'
        f'<div class="bb-chips"><span class="bb-chip">Next line {step} of {total}</span>'
        f'<span class="bb-chip">{esc(label)} speaks {esc(lang.name)}</span></div>'
        f'<div class="bb-said" lang="{esc(lang.code)}">{esc(text)}</div>'
        "</section>"
    )


def footer_html() -> str:
    return (
        f'<div class="bb-privacy"><strong>Privacy.</strong> {esc(PRIVACY_NOTICE)}</div>'
        f'<div class="bb-disclaimer">{esc(TRANSLATION_DISCLAIMER)}</div>'
    )
