"""Prompt-improvement experiment (needs a real GROQ_API_KEY; makes live API calls).

v1 = prompts/experiments/example_sentences_v1.txt  (initial prompt)
v2 = prompts/example_sentences.txt                 (v1 + ONE change: the explicit
     "Both sentences MUST use the word in the CSV meaning. Do NOT use any other sense" rule)

Usage:  python scripts/prompt_experiment.py
Writes: docs/prompt_experiment_results.md  (review the sentences yourself, then copy the verdict into README/test-log)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from string import Template  # noqa: E402

from config.settings import PROMPT_DIR, get_model  # noqa: E402
from modules.data_handler import load_sample_dataset  # noqa: E402
from modules.groq_client import AIServiceError, call_json, get_client, meaning_similarity  # noqa: E402

WORDS = [("Bank", 0), ("Bank", 1), ("Deliberate", 0), ("Capable", 0), ("Brief", 0), ("Swiftly", 0)]


def main():
    df = load_sample_dataset()
    client = get_client()
    v1 = Template((PROMPT_DIR / "experiments" / "example_sentences_v1.txt").read_text(encoding="utf-8"))
    v2 = Template((PROMPT_DIR / "example_sentences.txt").read_text(encoding="utf-8"))
    lines = [f"# Prompt experiment results\n\nModel: `{get_model()}`\n",
             "| Word (meaning) | Prompt | Sentence 1 | Sentence 2 | AI-stated meaning | Similarity to CSV meaning | Human check (fill in) |",
             "|---|---|---|---|---|---|---|"]
    for word, nth in WORDS:
        row = df[df["word"] == word].iloc[nth]
        for label, tpl in (("v1", v1), ("v2", v2)):
            p = tpl.safe_substitute(word=row["word"], part_of_speech=row["part_of_speech"],
                                    meaning=row["meaning"], level=row["level"])
            try:
                d = call_json(p, client)
                sim = round(meaning_similarity(str(d.get("meaning_used", "")), row["meaning"]), 2)
                cells = [d.get("sentence_1", ""), d.get("sentence_2", ""), d.get("meaning_used", ""), str(sim)]
            except AIServiceError as e:
                cells = [f"ERROR: {e.user_message}", "", "", ""]
            lines.append(f"| {word} ({row['meaning'][:35]}...) | {label} | " + " | ".join(c.replace('|', '/') for c in cells) + " | |")
    out = Path(__file__).resolve().parent.parent / "docs" / "prompt_experiment_results.md"
    out.parent.mkdir(exist_ok=True)
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("Wrote", out)


if __name__ == "__main__":
    main()
