"""BhashaBridge: simple two-person voice translator (Streamlit).

Run with:  streamlit run app.py

Flow: pick two languages -> the speaker taps the mic -> sees the recognised words
-> confirms (or edits) -> the translation is shown and spoken aloud -> the other
person's turn. Starts with no API key. Needs internet for speech, translation and
voice (free, unofficial Google endpoints with no guarantee of availability).
"""
from __future__ import annotations

import streamlit as st

from bhashabridge.config import load_settings
from bhashabridge.languages import NAMES, code, lang_for_speech
from bhashabridge.models import ServiceError
from bhashabridge.speech import transcribe
from bhashabridge.translation import translate_text
from bhashabridge.tts import synthesize

SETTINGS = load_settings()
st.set_page_config(page_title="BhashaBridge", page_icon="🌉", layout="centered")


def init_state() -> None:
    defaults = {
        "lang_a": "Hindi (हिन्दी)", "lang_b": "Tamil (தமிழ்)", "speaker": "A",
        "nonce": 0, "heard": None, "error": None, "result": None, "history": [],
    }
    for key, value in defaults.items():
        st.session_state.setdefault(key, value)


def inject_css(big_mic: bool) -> None:
    zoom = 1.9 if big_mic else 1.0
    st.markdown(
        f"""<style>
#MainMenu, footer, header {{visibility: hidden;}}
.block-container {{padding-top: 1.2rem; max-width: 640px;}}
.logo {{text-align:center; font-size:2.1rem; font-weight:800; margin-bottom:.1rem;}}
.tag {{text-align:center; opacity:.65; margin-bottom:.8rem;}}
.turn {{text-align:center; font-weight:700; margin:.5rem 0;}}
div[data-testid="stAudioInput"] {{zoom: {zoom};}}
.card {{border-radius:16px; padding:16px 18px; margin:10px 0;
        border:1px solid rgba(128,128,128,.35); background:#fff;}}
.big {{font-size:1.7rem; line-height:1.4; font-weight:600;}}
.small {{font-size:.85rem; opacity:.65;}}
div.stButton > button {{width:100%; border-radius:14px; padding:.7rem 0; font-size:1.05rem;}}
</style>""",
        unsafe_allow_html=True,
    )


def next_turn() -> None:
    st.session_state.nonce += 1
    st.session_state.heard = None
    st.session_state.error = None


def send(text: str, who: str, src: str, dst: str) -> None:
    """Translate confirmed text, build the voice, store it and pass the turn."""
    s = st.session_state
    try:
        out = translate_text(text, code(src), code(dst), SETTINGS.max_chars)
    except ServiceError as exc:
        s.error = exc.user_message
        return
    audio, audio_error = None, None
    try:
        audio = synthesize(out, code(dst))
    except ServiceError as exc:  # still show the text if the voice fails
        audio_error = exc.user_message
    s.result = {"who": who, "src_text": text, "out": out, "audio": audio,
                "audio_error": audio_error, "src_lang": src, "dst_lang": dst,
                "played": False}
    s.history.append(s.result)
    s.speaker = "B" if who == "A" else "A"
    next_turn()


def show_result() -> None:
    res = st.session_state.result
    if not res:
        return
    st.markdown(
        f'<div class="card"><div class="small">Person {res["who"]} said '
        f'({res["src_lang"]}): {res["src_text"]}</div>'
        f'<div class="big">{res["out"]}</div>'
        f'<div class="small">{res["dst_lang"]}</div></div>',
        unsafe_allow_html=True,
    )
    if res["audio"]:
        st.audio(res["audio"], format="audio/mp3", autoplay=not res["played"])
        res["played"] = True
    elif res["audio_error"]:
        st.info(res["audio_error"])


def show_history() -> None:
    past = st.session_state.history[:-1]
    if not past:
        return
    with st.expander(f"Earlier in this conversation ({len(past)})"):
        for item in reversed(past):
            st.markdown(f"**Person {item['who']}** ({item['src_lang']}): {item['src_text']}  \n"
                        f"→ {item['out']}")
    if st.button("Clear conversation"):
        st.session_state.history = []
        st.session_state.result = None
        next_turn()
        st.rerun()


def listen(audio_file, speaker_lang: str) -> None:
    s = st.session_state
    with st.spinner("Listening to what you said..."):
        try:
            rec = transcribe(audio_file.getvalue(), lang_for_speech(speaker_lang))
            s.heard = rec.text
        except ServiceError as exc:
            s.error = exc.user_message


def main() -> None:
    init_state()
    s = st.session_state
    inject_css(big_mic=s.heard is None)

    st.markdown('<div class="logo">🌉 BhashaBridge</div>', unsafe_allow_html=True)
    st.markdown('<div class="tag">Speak in your language. Be understood in theirs.</div>',
                unsafe_allow_html=True)

    col_a, col_b = st.columns(2)
    col_a.selectbox("Person A speaks", NAMES, key="lang_a")
    col_b.selectbox("Person B speaks", NAMES, key="lang_b")
    if s.lang_a == s.lang_b:
        st.warning("Please choose two different languages.")
        return

    who = s.speaker
    speaker_lang = s.lang_a if who == "A" else s.lang_b
    listener_lang = s.lang_b if who == "A" else s.lang_a

    show_result()
    st.markdown(f'<div class="turn">Person {who}: tap the mic and speak in '
                f'{speaker_lang}</div>', unsafe_allow_html=True)

    audio = st.audio_input("Tap to speak", key=f"mic_{s.nonce}",
                           label_visibility="collapsed")
    if audio is not None and s.heard is None and s.error is None:
        listen(audio, speaker_lang)
        st.rerun()

    if s.error:
        st.error(s.error)
        if st.button("🎤 Speak again"):
            next_turn()
            st.rerun()

    if s.heard is not None:
        st.markdown("**Did we hear you correctly?**")
        edited = st.text_area("Recognised words (you can fix them)", s.heard,
                              key=f"edit_{s.nonce}", label_visibility="collapsed")
        yes, again = st.columns(2)
        if yes.button("✅ Yes, send", type="primary") and edited.strip():
            send(edited.strip(), who, speaker_lang, listener_lang)
            st.rerun()
        if again.button("🎤 Speak again"):
            next_turn()
            st.rerun()

    with st.expander("No microphone? Type instead"):
        typed = st.text_input("Type a sentence", key=f"typed_{s.nonce}")
        if st.button("Translate typed text") and typed.strip():
            send(typed.strip(), who, speaker_lang, listener_lang)
            st.rerun()

    show_history()
    st.markdown(
        '<div class="small" style="text-align:center;margin-top:1rem">'
        "Voice and text are processed by Google services. Recordings are kept in memory "
        "only and are not saved by this app. Translations are machine-generated and can "
        "be wrong: for health, money or safety, ask the other person to repeat the key "
        "details.</div>", unsafe_allow_html=True)


main()
