"""Offline unit tests. Run from the project folder with:

    python -m unittest discover -s tests -v

The network libraries are replaced by tiny fakes, so these tests need no internet,
no microphone and no Streamlit.
"""
from __future__ import annotations

import os
import sys
import types
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from bhashabridge import demo_data, ui_components as ui  # noqa: E402
from bhashabridge.config import HINDI, LANGUAGES, TAMIL, load_settings, other_language  # noqa: E402
from bhashabridge.models import Message, Recognition, ServiceError  # noqa: E402
from bhashabridge.safety import LOW, OK, UNKNOWN, assess_confidence, detect_critical  # noqa: E402
from bhashabridge.speech import parse_recognition_result, transcribe  # noqa: E402
from bhashabridge import translation as translation_module  # noqa: E402
from bhashabridge.translation import translate_text  # noqa: E402
from bhashabridge.tts import synthesize  # noqa: E402


class ConfigTests(unittest.TestCase):
    def test_other_language(self):
        self.assertEqual(other_language("hi"), "ta")
        self.assertEqual(other_language("ta"), "hi")

    def test_language_codes(self):
        self.assertEqual(HINDI.stt_code, "hi-IN")
        self.assertEqual(TAMIL.stt_code, "ta-IN")

    def test_settings_defaults_and_bad_values(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            s = load_settings()
            self.assertTrue(s.online_services)
            self.assertEqual(s.min_confidence, 0.6)
        with mock.patch.dict(
            os.environ, {"BB_MIN_CONFIDENCE": "banana", "BB_MAX_CHARS": "-4", "BB_ONLINE_SERVICES": "0"}
        ):
            s = load_settings()
            self.assertFalse(s.online_services)
            self.assertEqual(s.min_confidence, 0.6)
            self.assertEqual(s.max_chars, 500)


class ConfidenceTests(unittest.TestCase):
    def test_levels(self):
        self.assertEqual(assess_confidence(None, 0.6), UNKNOWN)
        self.assertEqual(assess_confidence(0.3, 0.6), LOW)
        self.assertEqual(assess_confidence(0.9, 0.6), OK)

    def test_parse_with_confidence(self):
        raw = {"alternative": [{"transcript": "नमस्ते", "confidence": 0.87}]}
        self.assertEqual(parse_recognition_result(raw, "hi"), ("नमस्ते", 0.87))

    def test_parse_without_confidence_is_none_not_invented(self):
        raw = {"alternative": [{"transcript": "வணக்கம்"}]}
        self.assertEqual(parse_recognition_result(raw, "ta"), ("வணக்கம்", None))

    def test_parse_ignores_out_of_range_confidence(self):
        raw = {"alternative": [{"transcript": "hello", "confidence": 7}]}
        self.assertIsNone(parse_recognition_result(raw, "hi")[1])

    def test_parse_empty_raises(self):
        for raw in ([], {}, None, {"alternative": []}, {"alternative": [{"transcript": " "}]}):
            with self.assertRaises(ServiceError):
                parse_recognition_result(raw, "hi")


class CriticalDetectionTests(unittest.TestCase):
    def test_categories(self):
        self.assertIn("medical", detect_critical("मुझे डॉक्टर चाहिए"))
        self.assertIn("legal", detect_critical("நான் காவல் நிலையம் போக வேண்டும்"))
        self.assertIn("money", detect_critical("इसकी कीमत क्या है"))
        self.assertIn("numbers", detect_critical("Room 12"))

    def test_plain_sentence_not_flagged(self):
        self.assertEqual(detect_critical("सीधे जाइए और आगे मुड़िए"), [])
        self.assertEqual(detect_critical(""), [])


class FakeSR(types.ModuleType):
    """Minimal stand-in for the speech_recognition package."""

    class RequestError(Exception):
        pass

    class UnknownValueError(Exception):
        pass

    def __init__(self, result=None, error=None, bad_audio=False):
        super().__init__("speech_recognition")
        outer = self
        outer._result, outer._error, outer._bad = result, error, bad_audio

        class AudioFile:
            def __init__(self, fileobj):
                if outer._bad:
                    raise ValueError("not audio")
                self.fileobj = fileobj

            def __enter__(self):
                return self

            def __exit__(self, *exc):
                return False

        class Recognizer:
            def record(self, source):
                return b"decoded"

            def recognize_google(self, audio, language=None, show_all=False):
                outer.last_language = language
                if outer._error:
                    raise outer._error
                return outer._result

        self.AudioFile, self.Recognizer = AudioFile, Recognizer


class TranscribeTests(unittest.TestCase):
    def run_transcribe(self, fake, data=b"RIFFxxxx"):
        with mock.patch.dict(sys.modules, {"speech_recognition": fake}):
            return transcribe(data, HINDI)

    def test_success_uses_selected_language(self):
        fake = FakeSR(result={"alternative": [{"transcript": "पानी चाहिए", "confidence": 0.9}]})
        rec = self.run_transcribe(fake)
        self.assertEqual(rec.text, "पानी चाहिए")
        self.assertEqual(rec.confidence, 0.9)
        self.assertEqual(rec.source, "voice")
        self.assertEqual(fake.last_language, "hi-IN")

    def test_empty_recording(self):
        with self.assertRaises(ServiceError):
            self.run_transcribe(FakeSR(), data=b"")

    def test_service_unreachable_is_reported_as_unavailable(self):
        fake = FakeSR(error=FakeSR.RequestError("down"))
        with self.assertRaises(ServiceError) as ctx:
            self.run_transcribe(fake)
        self.assertEqual(ctx.exception.kind, "unavailable")

    def test_unrecognised_speech(self):
        fake = FakeSR(error=FakeSR.UnknownValueError())
        with self.assertRaises(ServiceError) as ctx:
            self.run_transcribe(fake)
        self.assertEqual(ctx.exception.kind, "recognition")

    def test_unreadable_audio(self):
        with self.assertRaises(ServiceError):
            self.run_transcribe(FakeSR(bad_audio=True))

    def test_library_missing(self):
        with mock.patch.dict(sys.modules, {"speech_recognition": None}):
            with self.assertRaises(ServiceError) as ctx:
                transcribe(b"abc", HINDI)
        self.assertEqual(ctx.exception.kind, "unavailable")


class TranslationTests(unittest.TestCase):
    def setUp(self):
        # Keep the original tests offline: only the library route is active.
        patcher = mock.patch.object(
            translation_module, "BACKENDS", translation_module.BACKENDS[:1]
        )
        patcher.start()
        self.addCleanup(patcher.stop)

    @staticmethod
    def fake_module(translate):
        module = types.ModuleType("deep_translator")

        class GoogleTranslator:
            def __init__(self, source, target):
                self.source, self.target = source, target

            def translate(self, text):
                return translate(self, text)

        module.GoogleTranslator = GoogleTranslator
        return module

    def test_success(self):
        fake = self.fake_module(lambda self, text: f"{self.source}->{self.target}:{text}")
        with mock.patch.dict(sys.modules, {"deep_translator": fake}):
            self.assertEqual(translate_text(" पानी ", "hi", "ta"), "hi->ta:पानी")

    def test_validation_errors(self):
        with self.assertRaises(ServiceError):
            translate_text("   ", "hi", "ta")
        with self.assertRaises(ServiceError):
            translate_text("x", "hi", "hi")
        with self.assertRaises(ServiceError):
            translate_text("x" * 11, "hi", "ta", max_chars=10)

    def test_service_failure_does_not_leak_text(self):
        def boom(self, text):
            raise RuntimeError(f"secret {text}")

        with mock.patch.dict(sys.modules, {"deep_translator": self.fake_module(boom)}):
            with self.assertRaises(ServiceError) as ctx:
                translate_text("private words", "hi", "ta")
        self.assertNotIn("private", ctx.exception.user_message)
        self.assertEqual(ctx.exception.kind, "translation")

    def test_empty_result(self):
        with mock.patch.dict(sys.modules, {"deep_translator": self.fake_module(lambda s, t: "")}):
            with self.assertRaises(ServiceError):
                translate_text("hello", "hi", "ta")


class TranslationFallbackTests(unittest.TestCase):
    """If Google blocks the first route, the next routes are tried in order."""

    def run_chain(self, backends, text="private words"):
        with mock.patch.object(translation_module, "BACKENDS", backends):
            return translate_text(text, "hi", "ta")

    def test_second_route_used_when_first_is_blocked(self):
        def blocked(text, s, t):
            raise RuntimeError(f"too many requests {text}")

        chain = [("one", blocked), ("two", lambda text, s, t: "ok-two")]
        self.assertEqual(self.run_chain(chain), "ok-two")

    def test_third_route_used_when_two_fail(self):
        def blocked(text, s, t):
            raise RuntimeError("blocked")

        chain = [("one", blocked), ("two", blocked), ("three", lambda text, s, t: "ok-three")]
        self.assertEqual(self.run_chain(chain), "ok-three")

    def test_all_routes_fail_reports_types_not_text(self):
        def blocked(text, s, t):
            raise RuntimeError(f"secret {text}")

        with self.assertRaises(ServiceError) as ctx:
            self.run_chain([("one", blocked), ("two", blocked)])
        message = ctx.exception.user_message
        self.assertIn("RuntimeError", message)
        self.assertNotIn("private", message)

    def test_gtx_parser_joins_sentence_parts(self):
        class Resp:
            def raise_for_status(self):
                pass

            def json(self):
                return [[["வணக்கம் ", "hello "], ["உலகம்", "world"]], None, "hi"]

        fake_requests = types.ModuleType("requests")
        fake_requests.get = lambda *a, **k: Resp()
        with mock.patch.dict(sys.modules, {"requests": fake_requests}):
            self.assertEqual(translation_module._via_google_gtx("x", "hi", "ta"), "வணக்கம் உலகம்")

    def test_mymemory_parser_and_error_status(self):
        class Resp:
            def __init__(self, data):
                self.data = data

            def raise_for_status(self):
                pass

            def json(self):
                return self.data

        good = {"responseStatus": 200, "responseData": {"translatedText": "நன்றி"}}
        bad = {"responseStatus": 403, "responseData": {"translatedText": "x"}}
        fake_requests = types.ModuleType("requests")
        with mock.patch.dict(sys.modules, {"requests": fake_requests}):
            fake_requests.get = lambda *a, **k: Resp(good)
            self.assertEqual(translation_module._via_mymemory("x", "hi", "ta"), "நன்றி")
            fake_requests.get = lambda *a, **k: Resp(bad)
            with self.assertRaises(RuntimeError):
                translation_module._via_mymemory("x", "hi", "ta")


class TtsTests(unittest.TestCase):
    @staticmethod
    def fake_gtts(write=b"MP3DATA", fail=False):
        module = types.ModuleType("gtts")

        class gTTS:
            def __init__(self, text, lang):
                self.lang = lang

            def write_to_fp(self, fp):
                if fail:
                    raise OSError("network")
                fp.write(write)

        module.gTTS = gTTS
        return module

    def test_success_returns_bytes(self):
        with mock.patch.dict(sys.modules, {"gtts": self.fake_gtts()}):
            self.assertEqual(synthesize("வணக்கம்", "ta"), b"MP3DATA")

    def test_failure_is_explained(self):
        with mock.patch.dict(sys.modules, {"gtts": self.fake_gtts(fail=True)}):
            with self.assertRaises(ServiceError) as ctx:
                synthesize("வணக்கம்", "ta")
        self.assertEqual(ctx.exception.kind, "tts")

    def test_empty_audio_is_error(self):
        with mock.patch.dict(sys.modules, {"gtts": self.fake_gtts(write=b"")}):
            with self.assertRaises(ServiceError):
                synthesize("hi", "hi")


class DemoDataTests(unittest.TestCase):
    def test_has_required_scenarios(self):
        ids = {s.id for s in demo_data.SCENARIOS}
        self.assertTrue({"water", "directions", "price", "help"} <= ids)

    def test_turns_are_complete_and_alternate(self):
        for scenario in demo_data.SCENARIOS:
            self.assertGreaterEqual(len(scenario.turns), 4)
            previous = None
            for turn in scenario.turns:
                self.assertIn(turn.lang, LANGUAGES)
                self.assertTrue(turn.text.strip() and turn.translation.strip())
                self.assertNotEqual(turn.lang, previous, scenario.id)
                previous = turn.lang

    def test_unknown_scenario_falls_back(self):
        self.assertEqual(demo_data.get_scenario("nope").id, demo_data.SCENARIOS[0].id)


class UiEscapingTests(unittest.TestCase):
    def make_message(self, text):
        return Message(
            id=1, person="a", label="Person A", speaker_lang="hi", target_lang="ta",
            recognized_text="original", text=text, translation="<img src=x>", source="text",
            confidence=None, is_demo=False,
        )

    def test_message_card_escapes_html_and_shows_edit(self):
        card = ui.message_card_html(self.make_message("<script>alert(1)</script>"))
        self.assertNotIn("<script>", card)
        self.assertNotIn("<img", card)
        self.assertIn("Corrected", card)
        self.assertIn("original", card)

    def test_confirm_card_never_shows_confidence_when_unknown(self):
        rec = Recognition(text="x", heard="x", language="hi", confidence=None, source="voice")
        card = ui.confirm_card_html(rec, HINDI, UNKNOWN, [], False)
        self.assertNotIn("%", card)
        self.assertIn("no confidence score", card)

    def test_confirm_card_low_confidence_warns(self):
        rec = Recognition(text="x", heard="x", language="hi", confidence=0.31, source="voice")
        card = ui.confirm_card_html(rec, HINDI, LOW, [], False)
        self.assertIn("31%", card)
        self.assertIn("speak again", card)

    def test_demo_is_labelled(self):
        self.assertIn("not live", ui.mode_banner_html("demo"))


if __name__ == "__main__":
    unittest.main()
