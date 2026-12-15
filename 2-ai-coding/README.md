# AI Coding Evidence

## Project context
This coding example is based on the AI-Powered Vocabulary Flashcard Builder in `Mini_Project/Vocabulary_Flashcard_builder/`. The app uses Python, Streamlit, Pandas and the Groq API.

## AI-assisted code
The example below shows a safer way to check whether a generated sentence contains the requested vocabulary word. It uses a word boundary rather than accepting any token that merely starts with a similar prefix.

```python
import re

def sentence_contains_word(sentence: str, word: str) -> bool:
    # Match the complete word, case-insensitively.
    pattern = rf"(?<![A-Za-z]){re.escape(word)}(?![A-Za-z])"
    return re.search(pattern, sentence, flags=re.IGNORECASE) is not None
```

## Bug found in the existing implementation
The existing `sentence_contains_word()` in `modules/groq_client.py` derives a short stem and accepts any token that starts with that stem. This can produce a false positive. For example, when the requested word is `art`, the unrelated word `article` can be accepted because it starts with `art`.

## Fix
Use a complete-word boundary check, as shown above. This prevents `art` from matching `article`.

## Reproduction and retest
| Requested word | Sentence | Existing prefix check | Fixed whole-word check |
|---|---|---:|---:|
| art | She studied art at college. | Pass | Pass |
| art | She read an article at college. | Pass (false positive) | Reject |
| bank | I deposited money at the bank. | Pass | Pass |
| bank | The river bank was muddy. | Pass | Pass |

These are focused logic examples, not a claim that a full live Groq session was executed.

## How the bug was found
I inspected the existing `sentence_contains_word()` implementation and noticed that it uses `startswith()` on a shortened stem. I then tested a word that is also the prefix of another word (`art` / `article`) to expose the false positive.

## Limitation
The fixed function checks the exact written word. It does not accept inflected forms such as `banks`, `banking` or `painted` automatically. If inflected forms are required, they should be handled explicitly and tested for each supported part of speech.
