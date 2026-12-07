"""Loading, validating, cleaning and exporting the vocabulary dataset (Pandas only)."""
from __future__ import annotations

import io
from dataclasses import dataclass, field

import pandas as pd

from config.settings import DATA_PATH, LEARNED_VALUES, LEVELS, REQUIRED_COLUMNS

_YES = {"yes", "y", "true", "1", "learned"}
_NO = {"no", "n", "false", "0", "unlearned"}


@dataclass
class ValidationResult:
    df: pd.DataFrame | None = None
    errors: list[str] = field(default_factory=list)     # fatal: dataset cannot be used
    warnings: list[str] = field(default_factory=list)   # non-fatal: rows fixed or skipped
    skipped_rows: pd.DataFrame | None = None

    @property
    def ok(self) -> bool:
        return not self.errors and self.df is not None


def validate_dataframe(raw: pd.DataFrame) -> ValidationResult:
    """Validate a raw DataFrame and return a clean one with the 5 required columns."""
    res = ValidationResult()
    if raw is None or raw.empty:
        res.errors.append("The file is empty. Please upload a CSV that contains vocabulary rows.")
        return res

    df = raw.copy()
    df.columns = [str(c).strip().lower().replace(" ", "_") for c in df.columns]
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        res.errors.append(
            f"Missing required column(s): {', '.join(missing)}. "
            f"The CSV must contain exactly these columns: {', '.join(REQUIRED_COLUMNS)}."
        )
        return res

    df = df[REQUIRED_COLUMNS].copy()
    for col in REQUIRED_COLUMNS:
        df[col] = df[col].astype("string").str.strip()

    problems = pd.Series("", index=df.index, dtype="object")

    def flag(mask, text):
        problems.loc[mask] = problems.loc[mask] + text + "; "

    for col in ["word", "part_of_speech", "meaning", "level"]:
        flag(df[col].isna() | (df[col] == ""), f"missing {col}")

    # Normalise level (case-insensitive) and flag anything else.
    level_map = {lv.lower(): lv for lv in LEVELS}
    df["level"] = df["level"].str.lower().map(level_map).astype("object").where(lambda s: s.notna(), df["level"])
    flag(df["level"].notna() & ~df["level"].isin(LEVELS) & (df["level"] != ""),
         f"invalid level (use {', '.join(LEVELS)})")

    # Learned: empty -> "No" (warning); unknown value -> row skipped.
    learned_lower = df["learned"].str.lower()
    empty_learned = learned_lower.isna() | (learned_lower == "")
    df["learned"] = learned_lower.map(lambda v: "Yes" if v in _YES else ("No" if v in _NO else None))
    flag(~empty_learned & df["learned"].isna(), "invalid learned value (use Yes or No)")
    n_fixed = int(empty_learned.sum())
    df.loc[empty_learned, "learned"] = "No"
    if n_fixed:
        res.warnings.append(f"{n_fixed} row(s) had no 'learned' value and were set to 'No'.")

    bad = problems != ""
    if bad.any():
        skipped = raw.loc[bad.index[bad]].copy()
        skipped.insert(0, "problem", problems[bad].str.rstrip("; "))
        skipped.insert(0, "csv_row", [i + 2 for i in skipped.index])  # +2: header line + 1-based
        res.skipped_rows = skipped.reset_index(drop=True)
        res.warnings.append(f"{int(bad.sum())} invalid row(s) were skipped (details below).")
    df = df[~bad].copy()

    before = len(df)
    df["word"] = df["word"].astype(str)
    df = df.drop_duplicates(subset=["word", "meaning"], keep="first")
    if len(df) < before:
        res.warnings.append(f"{before - len(df)} duplicate row(s) (same word and meaning) were removed.")

    if df.empty:
        res.errors.append("No valid vocabulary rows were found after validation.")
        return res
    for col in REQUIRED_COLUMNS:
        df[col] = df[col].astype(str)
    res.df = df.reset_index(drop=True)
    return res


def parse_uploaded_csv(file_like) -> ValidationResult:
    """Read an uploaded CSV safely; never raises."""
    res = ValidationResult()
    name = getattr(file_like, "name", "uploaded file")
    if not str(name).lower().endswith(".csv"):
        res.errors.append(f"'{name}' is not a .csv file. Please upload a CSV file.")
        return res
    try:
        content = file_like.getvalue() if hasattr(file_like, "getvalue") else file_like.read()
        if isinstance(content, bytes):
            if not content.strip():
                res.errors.append("The file is empty. Please upload a CSV that contains vocabulary rows.")
                return res
            try:
                text = content.decode("utf-8-sig")
            except UnicodeDecodeError:
                text = content.decode("latin-1")
        else:
            text = str(content)
        raw = pd.read_csv(io.StringIO(text), dtype=str, keep_default_na=False, na_values=[""])
    except pd.errors.EmptyDataError:
        res.errors.append("The file is empty or has no header row.")
        return res
    except pd.errors.ParserError as exc:
        res.errors.append(f"The file is not valid CSV content ({exc}).")
        return res
    except Exception as exc:  # unexpected: keep the app alive
        res.errors.append(f"Could not read the file: {exc}")
        return res
    return validate_dataframe(raw)


def load_sample_dataset() -> pd.DataFrame:
    res = validate_dataframe(pd.read_csv(DATA_PATH, dtype=str, keep_default_na=False, na_values=[""]))
    if not res.ok:
        raise RuntimeError("Bundled sample dataset is invalid: " + " ".join(res.errors))
    return res.df


def to_csv_bytes(df: pd.DataFrame) -> bytes:
    """Serialise exactly the five required columns (re-uploadable without errors)."""
    return df[REQUIRED_COLUMNS].to_csv(index=False).encode("utf-8")


def mark_learned(df: pd.DataFrame, row_id: int) -> tuple[pd.DataFrame, bool]:
    """Set learned='Yes' for one row. Returns (df, changed). No-op if invalid or already learned."""
    if row_id not in df.index:
        return df, False
    if df.at[row_id, "learned"] == "Yes":
        return df, False
    df = df.copy()
    df.at[row_id, "learned"] = "Yes"
    return df, True
