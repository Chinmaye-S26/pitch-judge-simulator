# 🎤 Pitch Judge Simulator

An AI app where you pitch your idea to a **panel of four AI judges**, answer their tough questions,
and get a **score, coaching, and a rewritten pitch**. Built with Python + Streamlit.

## Features

| Feature | What it does |
|---|---|
| **Pitch Check** | Instant, no-AI analysis: missing sections, buzzwords, hedging, numbers, speaking time |
| **4 AI judges** | Technical, Investor, Social Impact, Devil's Advocate, each with a different personality |
| **Difficulty levels** | Friendly / Tough / Brutal (changes both questions and scoring) |
| **Live coaching** | Score, feedback and a tip after every answer (or **Exam mode** to hide scores) |
| **Answer timer** | Countdown bar for each answer, like a real stage |
| **Hint button** | Ask the coach how to structure your answer |
| **Judges speak** | Optional browser text-to-speech reads each question aloud |
| **Final verdict** | Overall score, radar chart, panel comments, strengths, fixes |
| **Improved pitch** | A rewritten 60-second pitch plus 5 questions to prepare for |
| **Progress tracking** | Every run is saved; see your score improve over time |
| **Download report** | Markdown report of the whole session |
| **Works offline** | No API key? An offline engine keeps the demo running |

## Quick start

You need **Python 3.10 or newer** (check with `python --version`).

**Windows:** double-click `run.bat`

**Mac / Linux:**
```bash
bash run.sh
```

**Or manually:**
```bash
python -m venv .venv
.venv\Scripts\activate        # Mac/Linux: source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

The app opens at http://localhost:8501. If it asks for an email in the terminal, just press Enter.

## Turn on real AI (free)

The app works without a key (Offline demo engine), but the real AI judges ask much smarter,
pitch-specific questions. Use **one** of these:

1. **Google Gemini (free):** get a key at https://aistudio.google.com/app/apikey
2. **Groq (free):** get a key at https://console.groq.com/keys
3. **Anthropic Claude (paid):** https://console.anthropic.com

Then either paste the key in the sidebar (**⚙️ AI engine**) and press **Test connection**,
or copy `.env.example` to `.env` and put the key there.

The app finds the best available model for your key automatically. You can type a model name in the sidebar to override it.

## 2-minute demo script (for your teacher)

1. Open the app, click **Load sample: GreenBin (rough draft)** → **Run pitch check**.
   Show the low score and the red flags (buzzwords, "everyone", no numbers).
2. Click **Edit my pitch** → **Load sample: RTI Buddy (strong draft)** → **Run pitch check**. Score jumps.
3. **Enter the judging room.** Answer 2-3 questions (try one weak answer, like "maybe I think it will work", to show the low score and coaching tip). Use **Hint** once.
4. Click **End and get verdict**. Show the radar chart, the improved pitch, and the questions to prepare.
5. Open **📈 My Progress** to show history, and **🧠 How it works** to explain the AI concepts.

Tip: for the live demo, use Gemini or Groq mode if you have internet, and keep Offline mode as the backup.

## How it works (for the viva)

```
Pitch form → Pitch Check (rules) → Judge engine (LLM) → Live scoring → Final report
```

- **Persona prompting:** each judge has a name, focus and style (`judges.py`).
- **Structured output:** the AI must reply in JSON, which the app parses and validates (`brain.py`, `llm.py`).
- **Conversation memory:** the full transcript is sent each turn, so questions never repeat.
- **Rubric scoring:** relevance, specificity, honesty, structure, conviction, calibrated by difficulty.
- **Prompt-injection guard:** the student's text is treated as data inside `<pitch>` / `<answer>` tags.
- **Graceful fallback:** if the AI call fails, the offline engine takes over for that step (`offline.py`).
- **One AI call per turn:** it reacts, scores, coaches and asks the next question in a single request.

### Likely viva questions

- **Why JSON output?** So the app can read the score and question reliably instead of parsing free text.
- **What is prompt engineering here?** Personas, rubric, difficulty calibration, output schema, injection guard.
- **What if the AI is down?** The offline rule-based engine takes over, and a warning is shown.
- **How do you stop the AI from inventing facts?** The prompt says to use only facts from the candidate's pitch, and the rewrite marks gaps as `[add number]`.
- **Limitations?** Scores are coaching guidance, not a prediction of real results. No speech input yet.
- **Future scope?** Speech-to-text answers, video presence analysis, judge personas per hackathon theme.

## Project structure

```
app.py          Streamlit screens (setup, pitch check, judging room, verdict, progress, about)
brain.py        Prompts + validation + fallback logic
llm.py          Gemini / Groq / Claude client (plain REST calls)
offline.py      Offline engine: question banks and heuristic scoring
analyzer.py     Local pitch check
judges.py       Judge personas, difficulty levels, scoring criteria
ui.py           CSS theme, chat bubbles, radar chart, timer
storage.py      Saves practice history to data/sessions.json
samples.py      Two sample pitches
```

## Troubleshooting

- **"API key was rejected":** re-copy the key without spaces, and pick the matching engine.
- **"Rate limit or free quota reached":** wait a minute (free tiers have per-minute limits) or switch engine.
- **Page looks plain / white:** make sure you run `streamlit run app.py` from inside this folder so `.streamlit/config.toml` is loaded.
- **No voice:** use Chrome, turn on **Judges speak the questions**, and click **🔊 Hear question**.
- **Port in use:** `streamlit run app.py --server.port 8600`

*Your pitch text is sent to the AI provider you choose. Don't paste private or confidential information.*
