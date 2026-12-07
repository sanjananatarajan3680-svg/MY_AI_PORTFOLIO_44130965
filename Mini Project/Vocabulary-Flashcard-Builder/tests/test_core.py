"""Offline tests. Groq is replaced by a fake client, so NO real API call is made here."""
import io
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from modules import progress as prog                                    # noqa: E402
from modules import quiz as qz                                          # noqa: E402
from modules.data_handler import (load_sample_dataset, mark_learned, parse_uploaded_csv,   # noqa: E402
                                  to_csv_bytes, validate_dataframe)
from modules import groq_client as gc                                   # noqa: E402
from modules.vocabulary import filter_words, suggest_words              # noqa: E402


def upload(text: str, name="test.csv"):
    b = io.BytesIO(text.encode())
    b.name = name
    return b


class FakeClient:
    """Mimics groq.Groq().chat.completions.create(); replies come from a list of strings/exceptions."""
    def __init__(self, replies):
        self.replies, self.calls = list(replies), 0
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

    def _create(self, **kw):
        self.calls += 1
        r = self.replies.pop(0)
        if isinstance(r, Exception):
            raise r
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=r))])


# TC1 ---------------------------------------------------------------
def test_tc01_valid_csv_upload():
    res = parse_uploaded_csv(upload("word,part_of_speech,meaning,level,learned\nHappy,Adjective,Feeling joy,basic,no\n"))
    assert res.ok and res.df.iloc[0]["level"] == "Basic" and res.df.iloc[0]["learned"] == "No"


# TC2 ---------------------------------------------------------------
def test_tc02_empty_csv():
    assert not parse_uploaded_csv(upload("")).ok
    r = parse_uploaded_csv(upload("word,part_of_speech,meaning,level,learned\n"))
    assert not r.ok and "empty" in r.errors[0].lower()


# TC3 ---------------------------------------------------------------
def test_tc03_missing_columns_and_wrong_format():
    r = parse_uploaded_csv(upload("word,meaning\nHappy,joy\n"))
    assert not r.ok and "part_of_speech" in r.errors[0] and "level" in r.errors[0]
    assert not parse_uploaded_csv(upload("hello", name="notes.txt")).ok


def test_invalid_rows_are_reported_not_crashing():
    csv = ("word,part_of_speech,meaning,level,learned\nGood,Adjective,fine,Expert,No\n,Noun,x,Basic,No\n"
           "Ok,Adjective,fine,Basic,maybe\nFine,Adjective,nice,Basic,\n")
    r = parse_uploaded_csv(upload(csv))
    assert r.ok and list(r.df["word"]) == ["Fine"] and len(r.skipped_rows) == 3


# TC4 ---------------------------------------------------------------
def test_tc04_sample_dataset_has_60_plus_words():
    df = load_sample_dataset()
    assert df["word"].str.lower().nunique() >= 60
    assert set(df["level"]) == {"Basic", "Intermediate", "Advanced"}
    assert set(df["learned"]) <= {"Yes", "No"}
    assert list(df.columns) == ["word", "part_of_speech", "meaning", "level", "learned"]
    assert {"Noun", "Verb", "Adjective", "Adverb"} <= set(df["part_of_speech"])


# TC5 ---------------------------------------------------------------
def test_tc05_level_filtering():
    df = load_sample_dataset()
    for lv in ["Basic", "Intermediate", "Advanced"]:
        v = filter_words(df, level=lv)
        assert len(v) == (df["level"] == lv).sum() > 0 and set(v["level"]) == {lv}


# TC6 ---------------------------------------------------------------
def test_tc06_learned_unlearned_filtering_and_progress():
    df = load_sample_dataset()
    df, changed = mark_learned(df, 0)
    assert changed and df.at[0, "learned"] == "Yes"
    _, again = mark_learned(df, 0)
    assert not again                                    # no duplicate update
    assert mark_learned(df, 99999)[1] is False          # invalid id
    assert len(filter_words(df, status="Learned")) == 1
    assert len(filter_words(df, status="Unlearned")) == len(df) - 1
    s = prog.overall_stats(df)
    assert s["learned"] == 1 and s["percent"] == round(1 / len(df) * 100, 1)


def test_download_roundtrip_preserves_progress():
    df, _ = mark_learned(load_sample_dataset(), 3)
    res = parse_uploaded_csv(upload(to_csv_bytes(df).decode()))
    assert res.ok and res.df.equals(df) and res.df.at[3, "learned"] == "Yes"


# TC7 ---------------------------------------------------------------
GOOD_BANK = json.dumps({"word": "Bank", "csv_meaning": "x", "meaning_used": "a financial institution that manages money",
                        "sentence_1": "I deposited my salary into the bank on Friday.",
                        "sentence_2": "The bank approved her loan application quickly."})
RIVER_BANK = json.dumps({"word": "Bank", "csv_meaning": "x", "meaning_used": "the land beside a river",
                         "sentence_1": "The children played near the river bank.",
                         "sentence_2": "We walked along the bank at sunset."})
BANK_MEANING = "A financial institution that accepts and manages money"


def test_tc07_bank_meaning_consistency_ok():
    out = gc.generate_examples("Bank", "Noun", BANK_MEANING, "Basic", FakeClient([GOOD_BANK]))
    assert out["status"] == "ok" and len(out["sentences"]) == 2


def test_tc07_bank_wrong_meaning_is_flagged_after_retry():
    c = FakeClient([RIVER_BANK, RIVER_BANK])
    out = gc.generate_examples("Bank", "Noun", BANK_MEANING, "Basic", c)
    assert out["status"] == "mismatch" and "UNVERIFIED" in out["warning"] and c.calls == 2


def test_tc07_retry_can_recover():
    out = gc.generate_examples("Bank", "Noun", BANK_MEANING, "Basic", FakeClient([RIVER_BANK, GOOD_BANK]))
    assert out["status"] == "ok" and out["attempts"] == 2


def test_bank_rows_are_distinct_in_dataset():
    assert len(load_sample_dataset().query("word == 'Bank'")) == 2


# TC8 ---------------------------------------------------------------
def test_tc08_misspelt_word_suggestions():
    df = load_sample_dataset()
    assert filter_words(df, query="Resilent").empty
    assert "Resilient" in suggest_words(df, "Resilent")
    assert "Ephemeral" in suggest_words(df, "ephemerel")
    assert suggest_words(df, "zzzzqq") == []


# TC9 ---------------------------------------------------------------
def test_tc09_api_errors_and_bad_json(monkeypatch):
    import groq, httpx
    req = httpx.Request("POST", "https://api.groq.com/x")

    def resp(code): return httpx.Response(code, request=req)
    cases = {"auth": groq.AuthenticationError("bad", response=resp(401), body=None),
             "rate_limit": groq.RateLimitError("slow", response=resp(429), body=None),
             "network": groq.APIConnectionError(request=req)}
    for kind, exc in cases.items():
        with pytest.raises(gc.AIServiceError) as e:
            gc.call_json("hi", FakeClient([exc]))
        assert e.value.kind == kind and "Traceback" not in e.value.user_message
    with pytest.raises(gc.AIServiceError) as e:                      # empty twice (json mode + plain)
        gc.call_json("hi", FakeClient(["", ""] * 3))
    assert e.value.kind == "empty"
    with pytest.raises(gc.AIServiceError) as e:
        gc.call_json("hi", FakeClient(["not json at all"] * 6))
    assert e.value.kind == "bad_json"
    assert gc.parse_json_response('```json\n{"a": 1}\n```') == {"a": 1}


def test_missing_api_key(monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.setattr(gc, "get_api_key", lambda: None)
    with pytest.raises(gc.AIServiceError) as e:
        gc.get_client()
    assert e.value.kind == "no_key"


def test_model_unavailable_falls_back(monkeypatch):
    import groq, httpx
    req = httpx.Request("POST", "https://api.groq.com/x")
    nf = groq.NotFoundError("gone", response=httpx.Response(404, request=req), body=None)
    out = gc.call_json("hi", FakeClient([nf, '{"ok": true}']))
    assert out == {"ok": True}


def test_synonym_validation():
    ok = gc.generate_syn_ant("Happy", "Adjective", "feeling joy", FakeClient(
        ['{"word":"Happy","synonyms":["joyful","Cheerful","glad","Happy"],"antonyms":["sad","Joyful","unhappy"]}']))
    assert ok["synonyms"] == ["Joyful", "Cheerful", "Glad"] and ok["antonyms"] == ["Sad", "Unhappy"]
    with pytest.raises(gc.AIServiceError):
        gc.generate_syn_ant("Happy", "Adjective", "feeling joy", FakeClient(['{"word":"Happy"}']))


# TC10 --------------------------------------------------------------
def q_json(sentence="Despite many setbacks she remained ______ and never gave up.", ans="Tenacious",
           d=("Lazy", "Careless", "Fragile")):
    return json.dumps({"sentence": sentence, "correct_answer": ans, "distractors": list(d)})


def test_tc10_quiz_generation_and_scoring():
    df = load_sample_dataset()
    rows = df[df["word"] == "Tenacious"]
    qs, fails = qz.build_quiz(df, rows, FakeClient([q_json()]), seed=1)
    assert not fails and len(qs) == 1
    q = qs[0]
    assert len(q["options"]) == 4 and len(set(q["options"])) == 4 and q["answer"] in q["options"]
    assert q["options"][qz.LETTERS.index(q["answer_letter"])] == "Tenacious"
    assert "persistent" in q["explanation"]            # explanation uses the CSV meaning
    good = qz.score_quiz(qs, {0: "Tenacious"})
    bad = qz.score_quiz(qs, {0: "Lazy"})
    none = qz.score_quiz(qs, {})
    assert (good["correct"], good["percent"]) == (1, 100.0) and bad["correct"] == 0 and none["correct"] == 0


def test_quiz_rejects_untrustworthy_answer_keys():
    df = load_sample_dataset()
    rng = __import__("random").Random(0)
    base = dict(df[df.word == "Tenacious"].iloc[0])
    wrong_key = json.loads(q_json(ans="Lazy"))
    assert qz.validate_question(wrong_key, "Tenacious", "Adjective", df, rng) is None
    leaks = json.loads(q_json(sentence="She was ______ and tenacious."))
    assert qz.validate_question(leaks, "Tenacious", "Adjective", df, rng) is None
    no_blank = json.loads(q_json(sentence="No blank here."))
    assert qz.validate_question(no_blank, "Tenacious", "Adjective", df, rng) is None
    few = json.loads(q_json(d=("Lazy",)))             # tops up from dataset, still 4 unique options
    q = qz.validate_question(few, "Tenacious", "Adjective", df, rng)
    assert q and len(set(o.lower() for o in q["options"])) == 4


def test_quiz_no_duplicate_words_and_level_filter():
    df = load_sample_dataset()
    rows = qz.pick_quiz_rows(df, 20, "Advanced", seed=3)
    assert rows["word"].is_unique and set(rows["level"]) == {"Advanced"}
    assert len(qz.pick_quiz_rows(df, 500)) <= qz.MAX_QUIZ_QUESTIONS


# ---- UI smoke tests (Streamlit AppTest, no browser, no API) -------------------------------
def test_ui_every_page_renders_without_exceptions(monkeypatch):
    from streamlit.testing.v1 import AppTest
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    root = str(Path(__file__).resolve().parent.parent / "app.py")
    at = AppTest.from_file(root, default_timeout=30).run()
    assert not at.exception
    for page in ["Daily Challenge", "Vocabulary Library", "Flashcards", "Saved Words", "Weak Words",
                 "AI Word Assistant", "Quiz", "Learning Progress", "Download Dataset", "Dashboard"]:
        at.session_state["page"] = page
        at.run()
        assert not at.exception, f"{page}: {at.exception}"


def test_ui_flashcard_flip_next_and_mark_learned(monkeypatch):
    from streamlit.testing.v1 import AppTest
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    root = str(Path(__file__).resolve().parent.parent / "app.py")
    at = AppTest.from_file(root, default_timeout=30).run()
    at.session_state["page"] = "Flashcards"
    at.run()
    btn = lambda label: next(b for b in at.button if label in b.label)
    btn("Flip").click().run()
    assert at.session_state["fc_flipped"] is True
    btn("Mark as Learned").click().run()
    assert (at.session_state["df"]["learned"] == "Yes").sum() == 1
    btn("Next").click().run()
    assert at.session_state["fc_index"] == 1 and at.session_state["fc_flipped"] is False
    btn("Flip").click().run()                              # rerun must not reset the card
    at.run()
    assert at.session_state["fc_index"] == 1 and at.session_state["fc_flipped"] is True


def test_ui_dashboard_buttons_navigate(monkeypatch):
    from streamlit.testing.v1 import AppTest
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    root = str(Path(__file__).resolve().parent.parent / "app.py")
    at = AppTest.from_file(root, default_timeout=30).run()
    at.button(key="dash_review").click().run()
    assert not at.exception and at.session_state["page"] == "Flashcards"
    assert at.session_state["fc_mode"] == "Unlearned words"
    at.session_state["page"] = "Dashboard"
    at.run()
    at.button(key="chip_adv").click().run()
    assert at.session_state["fc_level"] == "Advanced" and at.session_state["page"] == "Flashcards"
    assert {at.session_state["df"].loc[i, "level"] for i in at.session_state["fc_deck"]} == {"Advanced"}
    at.session_state["page"] = "Dashboard"
    at.run()
    at.text_input(key="top_search").set_value("resil").run()
    assert at.session_state["page"] == "Vocabulary Library" and at.session_state["lib_q"] == "resil"
