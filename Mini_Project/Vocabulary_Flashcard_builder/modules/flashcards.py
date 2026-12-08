"""Flashcard deck building and card-state helpers (state lives in st.session_state)."""
from __future__ import annotations

import random

import pandas as pd

from config.settings import LEVELS


def build_deck(df: pd.DataFrame, mode: str, level: str = "All", selected_ids: set | None = None,
               shuffle: bool = False, seed: int | None = None) -> list[int]:
    """Return a list of row ids (a snapshot, so marking a card learned does not remove it mid-study)."""
    sub = df
    if mode == "Selected words":
        sub = sub[sub.index.isin(selected_ids or set())]
    elif mode == "Unlearned words":
        sub = sub[sub["learned"] == "No"]
    if level in LEVELS:
        sub = sub[sub["level"] == level]
    ids = list(sub.index)
    if shuffle:
        random.Random(seed).shuffle(ids)
    return ids


def clamp_index(index: int, deck_len: int) -> int:
    if deck_len <= 0:
        return 0
    return max(0, min(index, deck_len - 1))


def next_index(index: int, deck_len: int) -> int:
    return clamp_index(index + 1, deck_len)


def prev_index(index: int, deck_len: int) -> int:
    return clamp_index(index - 1, deck_len)
