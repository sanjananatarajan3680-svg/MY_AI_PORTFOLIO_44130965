# AI-Powered Vocabulary Flashcard Builder

Generative AI Mini Project **AI-31** · Streamlit + Pandas + Groq

## 1. Project overview
A web app that helps students build English vocabulary for aptitude tests, verbal-ability rounds, placement
interviews and competitive exams. Users load a vocabulary CSV, browse and filter it, study with flip-style flashcards,
generate AI example sentences, synonyms and antonyms, take fill-in-the-blank quizzes, track progress and download the
updated dataset.

## 2. Problem statement
Learners often memorise word lists without seeing words in context, and generic AI-generated examples can silently use
the *wrong meaning* of a word (e.g. "river bank" for "bank = financial institution"). This project adds meaning
validation and answer-key validation so AI output is checked instead of blindly trusted.

## 3. Objectives
Upload/validate CSV · manage and filter words · AI examples/synonyms/antonyms · quizzes · flashcards · progress tracking ·
CSV export · deployable on Streamlit Community Cloud.

## 4. Features
| Area | What it does |
|---|---|
| Dashboard | Totals, learned/unlearned, completion %, level distribution, recent activity, word of the day, saved/weak-word counters, daily goal snapshot |
| Daily Challenge | Daily rotating word set, adjustable 5–30 word goal, completion tracking |
| Saved Words | Bookmark vocabulary from flashcards and review the saved list |
| Weak Words | Tracks incorrect quiz answers and prioritises words that need revision |
| Appearance | Sidebar light/dark mode toggle |
| Vocabulary Library | CSV upload with validation, search ("Did you mean…" for misspellings), filter by level and learned status, select words for study |
| Flashcards | Front/back flip, previous/next, shuffle, unlearned-only, by level, *Mark as Learned*; state kept in `st.session_state` |
| AI Word Assistant | Two example sentences (meaning-validated), synonyms and antonyms |
| Quiz | Choose count/level/source, MCQ fill-in-the-blank, Python-side scoring, explanations from CSV meanings |
| Learning Progress | Overall and per-level statistics + charts |
| Download Dataset | `updated_word_list.csv` with learned status, with a re-upload validation check |

## 5. Technology stack
Python · Streamlit · Pandas · Groq Python SDK · python-dotenv · CSV storage · GitHub · Streamlit Community Cloud.

## 6. Dataset
`data/word_list.csv` – 70 rows / 69 unique words (Basic, Intermediate, Advanced; nouns, verbs, adjectives, adverbs,
a conjunction and prepositions). "Bank" appears twice with two different meanings to test contextual understanding.
It was written for this project from general dictionary knowledge (`scripts/make_dataset.py`); the meanings are short
paraphrased definitions and have **not** been formally cross-checked against a specific dictionary edition.

### Learning-feature scope

Daily challenge completion, bookmarks, weak-word counts, and theme preference currently use Streamlit session state. They reset when the browser session is lost or the app restarts. Persistent per-user streaks and cross-device progress require authentication plus durable storage (for example, a database); this version does not claim that functionality.

The bundled dataset remains the original 70 rows (69 unique headwords, because `Bank` has two senses). The requested 2,000-word curated dataset is **not included in this upgrade**. Do not treat generated placeholders as real vocabulary content; integrate a licensed, reviewed dataset before presenting the app as having 2,000 verified words.

## 7. Folder structure
```
Vocabulary-Flashcard-Builder/
├── app.py                      # Streamlit UI and navigation
├── requirements.txt / requirements-dev.txt
├── .env.example  .gitignore  .streamlit/{config.toml, secrets.toml.example}
├── config/settings.py          # paths, model name, thresholds, secret loading
├── data/word_list.csv          # bundled sample dataset
├── prompts/                    # example_sentences.txt, example_sentences_strict.txt (retry),
│   │                           # synonyms_antonyms.txt, quiz_generation.txt
│   └── experiments/example_sentences_v1.txt
├── modules/                    # data_handler, groq_client, vocabulary, flashcards, quiz, progress
├── assets/style.css
├── scripts/                    # make_dataset, prompt_experiment, synonym_check
├── tests/test_core.py          # 22 offline tests (fake Groq client, Streamlit AppTest)
├── docs/                       # outputs of the live experiment scripts (created when you run them)
├── README.md  test-log.md
```
`.env` is intentionally **not** in the repo (it is git-ignored); you create it from `.env.example`.

## 8. Installation
```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## 9. Environment variables
```bash
cp .env.example .env             # then edit .env
```
```
GROQ_API_KEY=your_real_key_from_console.groq.com
# GROQ_MODEL=openai/gpt-oss-120b   (optional override)
```
Lookup order: environment/.env → Streamlit secrets. The key is read on the server only and never shown in the UI.

## 10. Groq API integration
`modules/groq_client.py` uses the official `groq` SDK (`client.chat.completions.create`, JSON mode, 45 s timeout, SDK
retries). Only the word, part of speech, meaning and level are sent – never the CSV. Handled: missing/invalid key,
rate limit, network error, retired/unavailable model (falls back to `FALLBACK_MODELS`), empty reply, malformed JSON.
**Model:** `openai/gpt-oss-120b` (fallback `openai/gpt-oss-20b`), set once in `config/settings.py`. Groq retired
`llama-3.3-70b-versatile` and `llama-3.1-8b-instant` on 16 Aug 2026 for free/developer tiers, so I did not use them.
Model availability changes often – check <https://console.groq.com/docs/models> and change `DEFAULT_MODEL` if needed.

## 11. Run
```bash
streamlit run app.py
```
Works without a key too (library, flashcard fronts, progress, download); AI features show a clear message instead.

## 12. AI workflow
1. **Examples** – prompt (word, POS, CSV meaning, level) → JSON `{meaning_used, sentence_1, sentence_2}` → checks: two distinct
   sentences, each contains the word, AI-stated meaning overlaps the CSV meaning (stemmed content-word overlap ≥ 0.34).
   On failure → one retry with `example_sentences_strict.txt` → still failing → shown with an **UNVERIFIED** warning.
2. **Synonyms/antonyms** – JSON validated, cleaned (dedupe, no word listed as both, ≤5 each).
3. **Quiz** – one question per word. The answer key is always the dataset word: AI questions are rejected if the AI's
   `correct_answer` differs, the blank is missing/duplicated, or the sentence contains the target word. Distractors are
   deduplicated and topped up from same-part-of-speech dataset words. Scoring is plain Python.
4. Results are cached per (word, POS, meaning, level) in session state to avoid repeat API calls.

## 13. Prompts
Stored in `prompts/` (see folder structure), loaded with `string.Template`.

## 14. Testing
See [`test-log.md`](test-log.md). 22 offline tests pass (`pip install -r requirements-dev.txt && pytest -v`). **No live
Groq call has been made yet** – live checks are listed as pending there.

## 15. Prompt improvement experiment
- **v1 (initial):** `prompts/experiments/example_sentences_v1.txt` – asks for two example sentences with the supplied meaning fields.
- **Single change (v2):** add the rule *"Both sentences MUST use the word in the meaning given as CSV meaning. Do NOT use any other sense."* (`prompts/example_sentences.txt`).
- **Test words:** Bank (financial), Bank (river), Deliberate, Capable, Brief, Swiftly via `python scripts/prompt_experiment.py`.
- **Status: NOT YET RUN** – it needs a live Groq key. The script writes both outputs side by side to
  `docs/prompt_experiment_results.md`. **Result: pending – I am not recording an outcome I have not observed.**
  After running it, paste your verdict here.

## 16. Responsible AI checks
| Check | Status |
|---|---|
| Offensive content avoided | Prompts require clean, school-appropriate output (not machine-filtered; review output) |
| Minimal data sent | Implemented – one word + POS + meaning + level per call |
| No personal data sent | Implemented – dataset contains only vocabulary; prompts forbid personal names |
| Meaning validation | Implemented + unit-tested with a fake client (Bank river vs bank money) |
| Quiz answer-key validation | Implemented + unit-tested |
| 10 synonym checks vs a trusted dictionary | **Pending** – run `python scripts/synonym_check.py`, verify by hand, fill in `docs/synonym_verification.md` |
| Uncertain output labelled | UI says AI output is not dictionary-verified; mismatches are shown as UNVERIFIED |
Known limitation: the meaning check is a lexical-overlap heuristic, so it can wrongly flag a good answer or miss a subtle one.

## 17. Deploy to Streamlit Community Cloud
1. Create a GitHub repo and push (`git init && git add . && git commit -m "Vocabulary Flashcard Builder" && git branch -M main && git remote add origin <URL> && git push -u origin main`). Confirm `.env` is not committed.
2. Go to <https://share.streamlit.io> → **Create app** → pick the repo, branch `main`, main file `app.py`.
3. **Advanced settings → Secrets**: `GROQ_API_KEY = "your_real_key"` (optionally `GROQ_MODEL = "..."`).
4. Deploy, then open the app and run the checklist in `test-log.md`.

## 18. Upgrade notes

The learning UI now includes a daily challenge, word of the day, saved-word bookmarks, quiz-derived weak-word tracking, and a light/dark appearance toggle. Existing flashcards, AI validation, quiz answer-key validation, upload validation and CSV export have been retained.

## 19. Links
- GitHub repository: `<add your repository URL here>`
- Live application: `<add your Streamlit app URL here after you deploy>`
