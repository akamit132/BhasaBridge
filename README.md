# BhashaBridge 🌉

A voice-first translator for two people who do not share a language. Choose a language
for each person, tap the mic, speak, **confirm the recognised words**, and the other
person reads and hears the translation. Built for India: 11 languages
(Hindi, Tamil, Bengali, Telugu, Marathi, Gujarati, Kannada, Malayalam, Punjabi, Urdu, English).

## How it works
1. Person A and Person B each pick the language they speak.
2. The speaker taps the mic and talks. The mic shrinks and the recognised words appear.
3. The speaker confirms ("Yes, send"), fixes the words, or speaks again.
4. The translation is shown in large text and played aloud. The turn passes to the other person.

If there is no microphone, use **Type instead** at the bottom of the screen.

## Run it (no API keys needed)
```
python -m venv .venv
.\.venv\Scripts\Activate.ps1      # Windows PowerShell (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt
streamlit run app.py
```
Open http://localhost:3000. Use Python 3.11 or 3.12.

## Run it with Docker
```
docker compose up --build
```
Open http://localhost:3000. No `.env` file is needed; `.env.example` lists optional settings.

## What it depends on (be aware)
- Speech recognition (`SpeechRecognition`), translation (`deep-translator`) and voice
  (`gTTS`) all call **free, unofficial Google endpoints**. They need internet, have no
  uptime guarantee and can be rate-limited.
- Your voice and text are sent to Google services to do this. BhashaBridge does not save
  recordings: audio is held in memory only for recognition. We cannot verify what Google
  does with it.
- The microphone works only on `localhost` or an HTTPS page.
- The speaker's language is chosen by hand. Automatic spoken-language detection is not
  available through these free services.
- Translations are machine-generated and can be wrong. For health, money or safety,
  ask the other person to repeat the key details.

## Tests
`python -m unittest discover -s tests` (offline, uses fake services).

## Project layout
`app.py` (screen), `bhashabridge/` (speech, translation, voice, languages, config),
`Dockerfile`, `docker-compose.yml`, `.streamlit/config.toml`, `.env.example`.
Some older modules (`demo_data.py`, `safety.py`, `ui_components.py`) from an earlier
version of the screen are not used by the current screen.
