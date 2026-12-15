import re


def sentence_contains_word(sentence: str, word: str) -> bool:
    """Return True only when the complete requested word appears."""
    pattern = rf"(?<![A-Za-z]){re.escape(word)}(?![A-Za-z])"
    return re.search(pattern, sentence, flags=re.IGNORECASE) is not None


if __name__ == "__main__":
    cases = [
        ("She studied art at college.", "art", True),
        ("She read an article at college.", "art", False),
        ("I deposited money at the bank.", "bank", True),
        ("The river bank was muddy.", "bank", True),
    ]

    passed = 0
    for sentence, word, expected in cases:
        actual = sentence_contains_word(sentence, word)
        status = "PASS" if actual == expected else "FAIL"
        print(f"{status}: word={word!r}, sentence={sentence!r}, result={actual}")
        passed += actual == expected

    print(f"\n{passed}/{len(cases)} focused checks passed")
