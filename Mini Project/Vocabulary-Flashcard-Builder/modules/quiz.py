"""Quiz building, answer-key validation and scoring. Scoring is done in Python, never by the LLM."""
from __future__ import annotations

import random

import pandas as pd

from config.settings import MAX_QUIZ_QUESTIONS
from modules.groq_client import AIServiceError, generate_quiz_question, sentence_contains_word

BLANK = "______"
LETTERS = ["A", "B", "C", "D"]


def validate_question(raw: dict, word: str, pos: str, df: pd.DataFrame, rng: random.Random) -> dict | None:
    """Return a finished question dict, or None if the AI output cannot be trusted.

    The answer key is NEVER taken from the AI: it is always the dataset word itself.
    """
    sentence = raw.get("sentence", "")
    if sentence.count(BLANK) != 1:
        sentence = sentence.replace("____", BLANK) if sentence.count("____") == 1 else sentence
        if sentence.count(BLANK) != 1:
            return None
    if raw.get("correct_answer", "").strip().lower() != word.lower():
        return None                                   # AI disagrees with the dataset -> reject
    if sentence_contains_word(sentence.replace(BLANK, " "), word):
        return None                                   # the sentence would give the answer away
    options, seen = [], {word.lower()}
    for d in raw.get("distractors", []) if isinstance(raw.get("distractors"), list) else []:
        d = str(d).strip().title()
        if d and len(d.split()) <= 2 and d.lower() not in seen:
            options.append(d)
            seen.add(d.lower())
    options = options[:3]
    if len(options) < 3:   # top up with same-POS dataset words (never the target word itself)
        pool = df[(df["part_of_speech"] == pos) & (df["word"].str.lower() != word.lower())]["word"].unique().tolist()
        rng.shuffle(pool)
        for w in pool:
            if w.lower() not in seen and len(options) < 3:
                options.append(w)
                seen.add(w.lower())
    if len(options) < 3:
        return None
    choices = options + [word.title()]
    rng.shuffle(choices)
    return {"sentence": sentence, "options": choices, "answer": word.title(),
            "answer_letter": LETTERS[choices.index(word.title())], "word": word}


def pick_quiz_rows(df: pd.DataFrame, n: int, level: str = "All", only_unlearned: bool = False,
                   selected_ids: set | None = None, seed: int | None = None) -> pd.DataFrame:
    sub = df
    if selected_ids:
        sub = sub[sub.index.isin(selected_ids)]
    if level in ("Basic", "Intermediate", "Advanced"):
        sub = sub[sub["level"] == level]
    if only_unlearned:
        sub = sub[sub["learned"] == "No"]
    sub = sub.drop_duplicates(subset=["word"])        # no duplicate questions for the same word
    n = max(0, min(int(n), len(sub), MAX_QUIZ_QUESTIONS))
    return sub.sample(n=n, random_state=seed) if n else sub.iloc[0:0]


def build_quiz(df: pd.DataFrame, rows: pd.DataFrame, client=None, progress=None, seed: int | None = None):
    """Generate one validated question per row. Returns (questions, failures)."""
    rng = random.Random(seed)
    questions, failures = [], []
    for i, (row_id, row) in enumerate(rows.iterrows()):
        q = None
        for _attempt in range(2):                     # one retry if validation fails
            try:
                raw = generate_quiz_question(row["word"], row["part_of_speech"], row["meaning"], row["level"], client)
            except AIServiceError as err:
                if err.kind in ("auth", "no_key", "rate_limit", "network"):
                    raise                              # whole-quiz problems: stop and tell the user
                continue
            q = validate_question(raw, row["word"], row["part_of_speech"], df, rng)
            if q:
                break
        if q:
            q.update(row_id=int(row_id), meaning=row["meaning"], explanation=
                     f"'{row['word']}' ({row['part_of_speech']}) means: {row['meaning']}.")
            questions.append(q)
        else:
            failures.append(row["word"])
        if progress:
            progress((i + 1) / len(rows))
    return questions, failures


def score_quiz(questions: list[dict], answers: dict[int, str | None]) -> dict:
    """answers maps question index -> chosen option text (or None)."""
    details, correct = [], 0
    for i, q in enumerate(questions):
        chosen = answers.get(i)
        ok = chosen is not None and chosen.lower() == q["answer"].lower()
        correct += ok
        details.append({"index": i, "chosen": chosen, "correct": ok})
    total = len(questions)
    return {"correct": correct, "total": total, "percent": round(correct / total * 100, 1) if total else 0.0,
            "details": details}
