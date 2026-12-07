"""Searching and filtering the vocabulary table with Pandas."""
from __future__ import annotations

import difflib

import pandas as pd

from config.settings import LEVELS


def filter_words(df: pd.DataFrame, query: str = "", level: str = "All", status: str = "All") -> pd.DataFrame:
    out = df
    if level in LEVELS:
        out = out[out["level"] == level]
    if status == "Learned":
        out = out[out["learned"] == "Yes"]
    elif status == "Unlearned":
        out = out[out["learned"] == "No"]
    q = (query or "").strip()
    if q:
        out = out[out["word"].str.contains(q, case=False, regex=False)
                  | out["meaning"].str.contains(q, case=False, regex=False)]
    return out


def suggest_words(df: pd.DataFrame, query: str, n: int = 3, cutoff: float = 0.7) -> list[str]:
    """'Did you mean...' suggestions for misspelt searches."""
    q = (query or "").strip().lower()
    if not q:
        return []
    words = sorted(set(df["word"].str.lower()))
    return [w.title() for w in difflib.get_close_matches(q, words, n=n, cutoff=cutoff)]


def word_label(row: pd.Series) -> str:
    return f"{row['word']} ({row['part_of_speech']}) - {row['meaning'][:55]}"
