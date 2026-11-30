"""Scripted demo conversations (Hindi traveller, Tamil shopkeeper).

These sentences and translations are WRITTEN IN ADVANCE. Demo mode replays them so a
full conversation can be shown without a microphone or internet. They are not live
recognition or live AI translation, and the UI says so. A native speaker should review
the wording before any real-world use.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Turn:
    lang: str  # language the line is spoken in: "hi" or "ta"
    text: str
    translation: str


@dataclass(frozen=True)
class Scenario:
    id: str
    icon: str
    title: str
    summary: str
    turns: tuple[Turn, ...]


# In the demo the Hindi speaker is the traveller and the Tamil speaker the shopkeeper.
DEMO_ROLES = {"hi": ("a", "Traveller"), "ta": ("b", "Shopkeeper")}

SCENARIOS: tuple[Scenario, ...] = (
    Scenario(
        id="water",
        icon="💧",
        title="Asking for drinking water",
        summary="A traveller asks a shopkeeper for water.",
        turns=(
            Turn("hi", "नमस्ते, क्या मुझे पीने का पानी मिल सकता है?",
                 "வணக்கம், எனக்கு குடிக்கத் தண்ணீர் கிடைக்குமா?"),
            Turn("ta", "ஆமாம், ஒரு நிமிடம் காத்திருங்கள். குளிர்ந்த தண்ணீர் வேண்டுமா, சாதாரண தண்ணீர் வேண்டுமா?",
                 "हाँ, एक मिनट रुकिए। ठंडा पानी चाहिए या सामान्य पानी?"),
            Turn("hi", "सामान्य पानी दे दीजिए, धन्यवाद।",
                 "சாதாரண தண்ணீர் கொடுங்கள், நன்றி."),
            Turn("ta", "இதோ உங்கள் தண்ணீர். வேறு ஏதாவது வேண்டுமா?",
                 "यह रहा आपका पानी। और कुछ चाहिए?"),
        ),
    ),
    Scenario(
        id="directions",
        icon="🧭",
        title="Asking for directions",
        summary="A traveller asks the way to the bus stand.",
        turns=(
            Turn("hi", "माफ़ कीजिए, बस स्टैंड कहाँ है?",
                 "மன்னிக்கவும், பேருந்து நிலையம் எங்கே இருக்கிறது?"),
            Turn("ta", "நேராகப் போய், இரண்டாவது சந்திப்பில் வலது பக்கம் திரும்புங்கள்.",
                 "सीधे जाइए और दूसरे चौराहे पर दाएँ मुड़िए।"),
            Turn("hi", "यहाँ से कितनी दूर है? क्या मैं पैदल जा सकता हूँ?",
                 "இங்கிருந்து எவ்வளவு தூரம்? நான் நடந்து போகலாமா?"),
            Turn("ta", "பத்து நிமிடம் நடந்தால் போதும்.",
                 "दस मिनट पैदल चलना काफ़ी है।"),
        ),
    ),
    Scenario(
        id="price",
        icon="🏷️",
        title="Asking the price",
        summary="A traveller asks the price of an item and bargains politely.",
        turns=(
            Turn("hi", "यह कितने का है?",
                 "இதன் விலை என்ன?"),
            Turn("ta", "இதன் விலை நூற்று இருபது ரூபாய்.",
                 "इसकी कीमत एक सौ बीस रुपये है।"),
            Turn("hi", "थोड़ा कम हो सकता है क्या? मैं दो ले लूँगा।",
                 "கொஞ்சம் குறைக்க முடியுமா? நான் இரண்டு வாங்குகிறேன்."),
            Turn("ta", "இரண்டு வாங்கினால் இருநூறு ரூபாய்க்குத் தருகிறேன்.",
                 "दो लेने पर मैं दो सौ रुपये में दे दूँगा।"),
        ),
    ),
    Scenario(
        id="help",
        icon="🆘",
        title="Asking for help",
        summary="A traveller has lost a phone and asks for help.",
        turns=(
            Turn("hi", "मुझे मदद चाहिए, मेरा फ़ोन खो गया है।",
                 "எனக்கு உதவி வேண்டும், என் தொலைபேசி தொலைந்துவிட்டது."),
            Turn("ta", "கவலைப்பட வேண்டாம். கடைசியாக எங்கே பார்த்தீர்கள்?",
                 "चिंता मत कीजिए। आपने इसे आख़िरी बार कहाँ देखा था?"),
            Turn("hi", "शायद बस में छूट गया। क्या आप पुलिस को फ़ोन कर सकते हैं?",
                 "பேருந்தில் விட்டுவிட்டேன் என்று நினைக்கிறேன். நீங்கள் காவல்துறைக்கு போன் செய்ய முடியுமா?"),
            Turn("ta", "சரி, நான் உடனே போன் செய்கிறேன். உங்கள் பெயரைச் சொல்லுங்கள்.",
                 "ठीक है, मैं अभी फ़ोन करता हूँ। अपना नाम बताइए।"),
        ),
    ),
)


def get_scenario(scenario_id: str) -> Scenario:
    """Look up a scenario by id, falling back to the first one."""
    for scenario in SCENARIOS:
        if scenario.id == scenario_id:
            return scenario
    return SCENARIOS[0]
