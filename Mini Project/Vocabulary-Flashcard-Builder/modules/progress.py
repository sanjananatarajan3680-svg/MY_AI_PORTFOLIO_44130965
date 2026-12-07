"""All statistics are computed with Pandas - never with the LLM."""
from __future__ import annotations

import pandas as pd

from config.settings import LEVELS


def overall_stats(df: pd.DataFrame) -> dict:
    total = int(len(df))
    learned = int((df["learned"] == "Yes").sum())
    pct = round(learned / total * 100, 1) if total else 0.0   # (Learned / Total) x 100
    return {"total": total, "learned": learned, "unlearned": total - learned, "percent": pct}


def level_stats(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for level in LEVELS:
        sub = df[df["level"] == level]
        total = int(len(sub))
        learned = int((sub["learned"] == "Yes").sum())
        rows.append({
            "Level": level, "Total": total, "Learned": learned, "Unlearned": total - learned,
            "Completion %": round(learned / total * 100, 1) if total else 0.0,
        })
    return pd.DataFrame(rows)


def level_distribution(df: pd.DataFrame) -> pd.Series:
    return df["level"].value_counts().reindex(LEVELS, fill_value=0)
