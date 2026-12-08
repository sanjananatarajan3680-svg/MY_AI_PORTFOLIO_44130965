"""Groq API integration: client, JSON parsing, validation and the three AI features.

Only the word and the columns needed for the task are ever sent to the API (never the whole CSV).
"""
from __future__ import annotations

import json
import logging
import re
from string import Template

from config.settings import (FALLBACK_MODELS, MAX_TOKENS, MEANING_MATCH_THRESHOLD, PROMPT_DIR,
                             REQUEST_TIMEOUT, TEMPERATURE, get_api_key, get_model)

logger = logging.getLogger("vocab.groq")

_STOP = set("a an the of to in on at for and or is are be being been that which who whom with by from as it its "
            "this these those into than then very more most some any not no one".split())


class AIServiceError(Exception):
    """Any AI failure, carrying a message that is safe to show to the user."""

    def __init__(self, user_message: str, kind: str = "error"):
        super().__init__(user_message)
        self.user_message = user_message
        self.kind = kind


# ------------------------------------------------------------------ client + low-level call
def get_client():
    key = get_api_key()
    if not key:
        raise AIServiceError("No Groq API key found. Add GROQ_API_KEY to your .env file (local) or to "
                             "Streamlit Cloud Secrets (deployed).", "no_key")
    try:
        from groq import Groq
    except ImportError as exc:  # pragma: no cover
        raise AIServiceError("The 'groq' package is not installed. Run: pip install -r requirements.txt") from exc
    return Groq(api_key=key, timeout=REQUEST_TIMEOUT, max_retries=2)


def load_prompt(name: str) -> Template:
    return Template((PROMPT_DIR / f"{name}.txt").read_text(encoding="utf-8"))


def parse_json_response(text: str | None) -> dict:
    """Extract a JSON object from model output (tolerates code fences / chatter)."""
    if not text or not text.strip():
        raise AIServiceError("The AI returned an empty response. Please try again.", "empty")
    cleaned = re.sub(r"```(?:json)?", "", text).strip()
    start, end = cleaned.find("{"), cleaned.rfind("}")
    if start == -1 or end <= start:
        raise AIServiceError("The AI response was not valid JSON. Please try again.", "bad_json")
    try:
        data = json.loads(cleaned[start:end + 1])
    except json.JSONDecodeError as exc:
        raise AIServiceError("The AI response was malformed JSON. Please try again.", "bad_json") from exc
    if not isinstance(data, dict):
        raise AIServiceError("The AI response had an unexpected structure.", "bad_json")
    return data


def _translate_api_error(exc: Exception) -> AIServiceError:
    """Map Groq SDK exceptions to friendly messages (no tracebacks, no secrets)."""
    import groq
    logger.warning("Groq API error: %s", type(exc).__name__)
    if isinstance(exc, groq.AuthenticationError):
        return AIServiceError("The Groq API key was rejected. Please check GROQ_API_KEY.", "auth")
    if isinstance(exc, groq.PermissionDeniedError):
        return AIServiceError("Access to this Groq model or feature was denied for your account.", "denied")
    if isinstance(exc, groq.RateLimitError):
        return AIServiceError("Groq rate limit reached. Wait a minute and try again.", "rate_limit")
    if isinstance(exc, groq.NotFoundError):
        return AIServiceError("The configured Groq model is not available.", "model")
    if isinstance(exc, groq.APIConnectionError):
        return AIServiceError("Could not reach Groq. Check your internet connection and try again.", "network")
    if isinstance(exc, groq.BadRequestError):
        return AIServiceError("Groq rejected the request (the model may be unavailable or retired).", "bad_request")
    if isinstance(exc, groq.APIStatusError):
        return AIServiceError(f"Groq service error (status {getattr(exc, 'status_code', '?')}). Try again later.", "server")
    return AIServiceError("Unexpected AI error. Please try again.", "error")


def call_json(prompt: str, client=None) -> dict:
    """Send one prompt and return parsed JSON. Falls back to alternative models if one is unavailable."""
    client = client or get_client()
    models = [get_model()] + [m for m in FALLBACK_MODELS if m != get_model()]
    last: AIServiceError | None = None
    for model in models:
        for use_json_mode in (True, False):
            kwargs = dict(model=model, messages=[
                {"role": "system", "content": "You are a precise English vocabulary assistant. Reply with JSON only."},
                {"role": "user", "content": prompt}], temperature=TEMPERATURE, max_tokens=MAX_TOKENS)
            if use_json_mode:
                kwargs["response_format"] = {"type": "json_object"}
            try:
                resp = client.chat.completions.create(**kwargs)
                content = resp.choices[0].message.content if resp.choices else None
                return parse_json_response(content)
            except AIServiceError as err:          # empty / malformed output
                last = err
                if err.kind in ("empty", "bad_json") and use_json_mode:
                    continue                       # retry once without JSON mode
                break
            except Exception as exc:               # SDK errors
                last = _translate_api_error(exc)
                if last.kind == "bad_request" and use_json_mode:
                    continue                       # maybe JSON mode unsupported -> retry plain
                if last.kind in ("model", "bad_request", "denied"):
                    break                          # try the next model
                raise last from exc                # auth / rate limit / network: do not retry other models
    raise last or AIServiceError("The AI request failed. Please try again.")


# ------------------------------------------------------------------ validation helpers
def _tokens(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-z]+", (text or "").lower()) if w not in _STOP and len(w) > 2}


def _stem(w: str) -> str:
    for suf in ("ingly", "edly", "ing", "ed", "ly", "es", "s", "ion", "ment"):
        if w.endswith(suf) and len(w) - len(suf) >= 4:
            return w[: -len(suf)]
    return w


def meaning_similarity(a: str, b: str) -> float:
    """Overlap (0..1) between two meanings, on stemmed content words."""
    ta, tb = {_stem(t) for t in _tokens(a)}, {_stem(t) for t in _tokens(b)}
    if not ta or not tb:
        return 0.0
    return len(ta & tb) / min(len(ta), len(tb))


def sentence_contains_word(sentence: str, word: str) -> bool:
    w = word.lower()
    stem = w[:-1] if w.endswith("e") else w
    stem = stem[: max(4, len(stem) - 2)] if len(stem) > 6 else stem
    return any(tok.startswith(stem) for tok in re.findall(r"[a-z]+", sentence.lower()))


# ------------------------------------------------------------------ Feature 1: example sentences
def generate_examples(word: str, pos: str, meaning: str, level: str, client=None) -> dict:
    """Return {'sentences': [s1, s2], 'meaning_used': str, 'status': 'ok'|'mismatch', 'warning': str}."""
    attempts = ["example_sentences", "example_sentences_strict"]
    last_issue = ""
    result = None
    for i, name in enumerate(attempts):
        prompt = load_prompt(name).safe_substitute(word=word, part_of_speech=pos, meaning=meaning, level=level)
        data = call_json(prompt, client)
        s1, s2 = str(data.get("sentence_1", "")).strip(), str(data.get("sentence_2", "")).strip()
        used = str(data.get("meaning_used", "")).strip()
        if not s1 or not s2 or s1.lower() == s2.lower():
            last_issue = "The AI did not return two distinct example sentences."
            continue
        sim = meaning_similarity(used, meaning)
        issues = []
        if sim < MEANING_MATCH_THRESHOLD:
            issues.append(f"the AI's stated meaning ('{used}') does not match the dataset meaning")
        for s in (s1, s2):
            if not sentence_contains_word(s, word):
                issues.append("a sentence does not contain the word")
                break
        result = {"sentences": [s1, s2], "meaning_used": used, "similarity": round(sim, 2),
                  "attempts": i + 1}
        if not issues:
            result.update(status="ok", warning="")
            return result
        last_issue = "; ".join(issues)
    if result is None:
        raise AIServiceError(last_issue or "Example generation failed.", "invalid")
    result.update(status="mismatch", warning=(
        f"Meaning check failed after retry: {last_issue}. Treat these sentences as UNVERIFIED."))
    return result


# ------------------------------------------------------------------ Feature 2: synonyms & antonyms
def _clean_word_list(items, word: str) -> list[str]:
    out, seen = [], {word.lower()}
    for it in items if isinstance(items, list) else []:
        s = str(it).strip().strip(".").title()
        if s and len(s.split()) <= 2 and s.lower() not in seen:
            out.append(s)
            seen.add(s.lower())
    return out[:5]


def generate_syn_ant(word: str, pos: str, meaning: str, client=None) -> dict:
    prompt = load_prompt("synonyms_antonyms").safe_substitute(word=word, part_of_speech=pos, meaning=meaning)
    data = call_json(prompt, client)
    if "synonyms" not in data or "antonyms" not in data:
        raise AIServiceError("The AI response was missing synonyms or antonyms. Please try again.", "invalid")
    syn, ant = _clean_word_list(data["synonyms"], word), _clean_word_list(data["antonyms"], word)
    ant = [a for a in ant if a not in syn]  # a word cannot be both
    if not syn:
        raise AIServiceError("The AI did not return usable synonyms. Please try again.", "invalid")
    return {"word": word, "synonyms": syn, "antonyms": ant}


# ------------------------------------------------------------------ Feature 3: quiz question
def generate_quiz_question(word: str, pos: str, meaning: str, level: str, client=None) -> dict:
    """Return a validated raw question: {'sentence', 'correct_answer', 'distractors'}."""
    prompt = load_prompt("quiz_generation").safe_substitute(word=word, part_of_speech=pos, meaning=meaning, level=level)
    data = call_json(prompt, client)
    return {"sentence": str(data.get("sentence", "")).strip(),
            "correct_answer": str(data.get("correct_answer", "")).strip(),
            "distractors": data.get("distractors", [])}
