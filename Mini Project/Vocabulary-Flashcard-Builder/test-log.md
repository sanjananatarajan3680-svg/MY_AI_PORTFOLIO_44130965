# Test Log

**Legend:** ✅ executed and passed · ⏳ pending (not executed). Executed on 2026-12-07 with
`pytest -v` → **22 passed in 2.12 s** (Python 3.12, Streamlit 1.68.0, Pandas 3.0.6, groq 1.7.0).
Also executed: `python -m compileall` (syntax OK) and a headless `streamlit run` (health endpoint and root returned HTTP 200).

**Important:** the sandbox used to build this project could not reach api.groq.com and had no API key, so every AI test
below uses a **fake Groq client with scripted replies**. They prove the app's validation/error logic, not the real model's quality.

## Required test cases
| TC | Input | Expected | Actual | Result |
|---|---|---|---|---|
| 1 | CSV with valid header + row (`basic`, `no` in lower case) | Accepted; level → `Basic`, learned → `No` | Accepted and normalised | ✅ Pass (`test_tc01`) |
| 2 | (a) 0-byte file (b) header only | Friendly "file is empty" error, no crash | Error returned for both | ✅ Pass (`test_tc02`) |
| 3 | CSV with only `word,meaning`; also a `.txt` file | Error naming missing columns; wrong format rejected. Rows with bad level / blank word / bad learned value are skipped and reported | As expected; 3 of 4 bad rows reported, valid row kept | ✅ Pass (`test_tc03`, `test_invalid_rows…`) |
| 4 | Bundled `data/word_list.csv` | ≥ 60 unique words, 3 levels, 5 columns, Yes/No only, several POS | 69 unique words (70 rows) | ✅ Pass (`test_tc04`) |
| 5 | Filter each of Basic / Intermediate / Advanced | Row counts match Pandas counts | Matched | ✅ Pass (`test_tc05`) |
| 6 | Mark row learned, mark again, invalid id, filter Learned/Unlearned, CSV download → re-upload | Single update only; counts and % correct; round-trip keeps progress | As expected | ✅ Pass (`test_tc06`, `test_download_roundtrip…`) |
| 7 | "Bank" (financial meaning) with scripted AI replies: correct sense / river sense / river then correct | OK / flagged UNVERIFIED after one retry / recovers on retry | As expected | ✅ Pass – **mocked AI** (`test_tc07_*`) |
| 8 | Search "Resilent", "ephemerel", "zzzzqq" | No match; suggests Resilient / Ephemeral; no suggestion for nonsense | As expected | ✅ Pass (`test_tc08`) |
| 9 | Scripted 401, 429, connection error, empty reply, malformed JSON, retired model, no key | Friendly typed errors, no tracebacks; fallback model used when first is gone | As expected | ✅ Pass – **mocked SDK errors** (`test_tc09`, `test_missing_api_key`, `test_model_unavailable…`) |
| 10 | Quiz for "Tenacious" with scripted AI JSON; plus bad keys (wrong answer, answer leaked in sentence, no blank, too few distractors) | 4 unique options, key = dataset word, Python score 100% / 0%; untrustworthy questions rejected | As expected | ✅ Pass – **mocked AI** (`test_tc10`, `test_quiz_rejects…`, `test_quiz_no_duplicate…`) |

## Additional executed tests
| Test | Result |
|---|---|
| Synonym JSON cleaning (dedupe, no word both synonym and antonym, missing keys rejected) | ✅ |
| Every page renders with no exception (Streamlit `AppTest`, no API key) | ✅ |
| Flashcard flip → Mark as Learned → Next → Flip; state survives reruns | ✅ |

## Pending (not executed – need your key, browser or accounts)
| Item | How |
|---|---|
| ⏳ Live Groq calls (examples, synonyms/antonyms, quiz) with the real model | Add key to `.env`, run the app, use AI Word Assistant and Quiz |
| ⏳ Real-world "Bank" test (both Bank rows) | AI Word Assistant → pick each Bank row |
| ⏳ Prompt experiment (v1 vs v2) | `python scripts/prompt_experiment.py`; record verdict in README §15 |
| ⏳ 10-word synonym check against a trusted dictionary | `python scripts/synonym_check.py`, verify by hand |
| ⏳ Manual browser check of look and layout on desktop and phone; file-upload widget in a real browser | `streamlit run app.py` |
| ⏳ Streamlit Community Cloud deployment and test with Secrets | README §17 |


## Learning UI upgrade validation (2026-12-07)

- Added Daily Challenge, Word of the Day, Saved Words, Weak Words, and a light/dark appearance toggle.
- Existing flashcard, CSV, AI validation and quiz scoring modules were retained.
- Python syntax compilation: **passed for all project Python files**.
- Pytest in the current editing runtime: **18 passed; 5 could not run** because this runtime does not have `streamlit` and `groq` installed. Re-run the full suite after `pip install -r requirements-dev.txt`.
- Browser/mobile visual testing has not been performed in this editing runtime.
- Daily challenge completion, bookmarks, weak-word counts and theme choice are session-only. Persistent accounts/storage are not implemented.
- The bundled vocabulary file remains 70 rows / 69 unique headwords. The 2,000-word dataset is still pending; no placeholder or fabricated rows were added.
