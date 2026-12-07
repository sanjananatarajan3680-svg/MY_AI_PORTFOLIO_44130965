"""Generate synonyms for 10 words so YOU can verify them against a dictionary (e.g. Oxford, Merriam-Webster).

Usage:  python scripts/synonym_check.py     (needs GROQ_API_KEY)
Writes: docs/synonym_verification.md with an empty 'Dictionary verdict' column to fill in by hand.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from modules.data_handler import load_sample_dataset  # noqa: E402
from modules.groq_client import AIServiceError, generate_syn_ant, get_client  # noqa: E402

WORDS = ["Abundant", "Candid", "Diligent", "Eloquent", "Frugal", "Meticulous", "Obsolete", "Prudent", "Reluctant", "Vague"]

if __name__ == "__main__":
    df, client = load_sample_dataset(), get_client()
    rows = ["# Synonym verification (manual)\n", "| Word | AI synonyms | AI antonyms | Dictionary source used | Dictionary verdict (fill in) |", "|---|---|---|---|---|"]
    for w in WORDS:
        r = df[df["word"] == w].iloc[0]
        try:
            d = generate_syn_ant(w, r["part_of_speech"], r["meaning"], client)
            rows.append(f"| {w} | {', '.join(d['synonyms'])} | {', '.join(d['antonyms'])} | | |")
        except AIServiceError as e:
            rows.append(f"| {w} | ERROR: {e.user_message} | | | |")
    out = Path(__file__).resolve().parent.parent / "docs" / "synonym_verification.md"
    out.parent.mkdir(exist_ok=True)
    out.write_text("\n".join(rows) + "\n", encoding="utf-8")
    print("Wrote", out)
