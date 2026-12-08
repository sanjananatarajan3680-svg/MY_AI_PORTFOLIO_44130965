"""AI-Powered Vocabulary Flashcard Builder - Streamlit entry point (run: streamlit run app.py)."""
from __future__ import annotations

import html
import io
import logging
import random
from datetime import datetime

import pandas as pd
import streamlit as st

from config.settings import LEVELS, MAX_QUIZ_QUESTIONS, REQUIRED_COLUMNS, STYLE_PATH, get_api_key, get_model
from modules import flashcards as fc
from modules import progress as prog
from modules import quiz as qz
from modules.data_handler import load_sample_dataset, mark_learned, parse_uploaded_csv, to_csv_bytes
from modules.groq_client import AIServiceError, generate_examples, generate_syn_ant
from modules.vocabulary import filter_words, suggest_words, word_label

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(levelname)s %(message)s")
logger = logging.getLogger("vocab.app")

PAGES = ["Dashboard", "Vocabulary Library", "Flashcards", "AI Word Assistant", "Quiz",
         "Learning Progress", "Download Dataset"]

st.set_page_config(page_title="AI Vocabulary Flashcard Builder", page_icon="📘", layout="wide")


# ------------------------------------------------------------------ state helpers
def init_state():
    defaults = {"page": "Dashboard", "df_version": 0, "selected_ids": set(), "sel_version": 0,
                "ai_cache": {}, "activity": [], "data_source": "Bundled sample dataset (word_list.csv)",
                "fc_deck": [], "fc_index": 0, "fc_flipped": False, "fc_sig": None, "fc_seed": None,
                "quiz": None, "quiz_id": 0, "quiz_result": None}
    for k, v in defaults.items():
        st.session_state.setdefault(k, v)
    if "df" not in st.session_state:
        try:
            st.session_state.df = load_sample_dataset()
        except Exception as exc:
            logger.exception("Could not load sample dataset")
            st.error(f"The bundled sample dataset could not be loaded: {exc}")
            st.stop()


def log_activity(msg: str):
    st.session_state.activity.insert(0, f"{datetime.now():%H:%M:%S} - {msg}")
    del st.session_state.activity[30:]


def go(page: str):
    st.session_state.page = page


def esc(x) -> str:
    return html.escape(str(x))


# ------------------------------------------------------------------ AI helpers (cached per word)
def cached_ai(kind: str, row: pd.Series, builder, force: bool = False):
    """Returns (data, error_message). Results are cached in session state (no secrets stored)."""
    key = (kind, row["word"], row["part_of_speech"], row["meaning"], row["level"])
    cache = st.session_state.ai_cache
    if force:
        cache.pop(key, None)
    if key in cache:
        return cache[key], None
    try:
        with st.spinner(f"Asking the AI about '{row['word']}'..."):
            data = builder()
        cache[key] = data
        return data, None
    except AIServiceError as err:
        return None, err.user_message
    except Exception:
        logger.exception("Unexpected AI failure")
        return None, "Something unexpected went wrong while contacting the AI. Please try again."


def get_examples(row, force=False):
    return cached_ai("examples", row, lambda: generate_examples(
        row["word"], row["part_of_speech"], row["meaning"], row["level"]), force)


def get_syn_ant(row, force=False):
    return cached_ai("synant", row, lambda: generate_syn_ant(
        row["word"], row["part_of_speech"], row["meaning"]), force)


def api_key_warning() -> bool:
    if not get_api_key():
        st.warning("No Groq API key is configured, so AI features are unavailable. Add GROQ_API_KEY to a "
                   "`.env` file (local) or Streamlit Cloud Secrets (deployed). Everything else still works.")
        return False
    return True


def render_examples(data: dict):
    if data["status"] != "ok":
        st.markdown(f"<div class='warnbox'>⚠️ {esc(data['warning'])}</div>", unsafe_allow_html=True)
    else:
        st.caption("✅ Meaning check passed (AI-stated meaning matches the dataset meaning).")
    for i, s in enumerate(data["sentences"], 1):
        st.markdown(f"**{i}.** {s}")


def render_syn_ant(data: dict):
    a, b = st.columns(2)
    a.markdown("**Synonyms**")
    a.markdown(" ".join(f"<span class='pill'>{esc(s)}</span>" for s in data["synonyms"]) or "_none_",
               unsafe_allow_html=True)
    b.markdown("**Antonyms**")
    b.markdown(" ".join(f"<span class='pill purple'>{esc(s)}</span>" for s in data["antonyms"]) or "_none found_",
               unsafe_allow_html=True)


# ------------------------------------------------------------------ pages
def open_deck(mode: str, level: str):
    """Jump to the Flashcards page with a preset deck (used by dashboard cards and chips)."""
    st.session_state.fc_mode, st.session_state.fc_level, st.session_state.page = mode, level, "Flashcards"


def top_search():
    st.session_state.lib_q = st.session_state.top_search
    st.session_state.top_search = ""
    st.session_state.page = "Vocabulary Library"


def render_dashboard():
    df = st.session_state.df
    s = prog.overall_stats(df)
    c1, c2 = st.columns([3, 2])
    c1.text_input("Search", key="top_search", on_change=top_search, placeholder="🔍  Search a word and press Enter",
                  label_visibility="collapsed")
    c2.markdown(f"<div style='text-align:right;padding-top:.4rem'><span class='pill'>AI: {esc(get_model())}</span>"
                f"<span class='pill purple'>{'key ready' if get_api_key() else 'no API key'}</span></div>",
                unsafe_allow_html=True)
    st.markdown("## Dashboard")
    st.caption("Build your vocabulary for aptitude tests, verbal ability rounds and placement interviews.")

    a, b = st.columns(2)
    with a.container(key="card_mint_total"):
        st.markdown(f"<div class='card-label'>Total vocabulary</div><div class='card-big'>{s['total']}</div>"
                    f"<div class='card-sub'>{s['learned']} learned · {s['percent']}% complete · "
                    + " · ".join(f"{k}: {v}" for k, v in prog.level_distribution(df).items()) + "</div>", unsafe_allow_html=True)
        st.button("View vocabulary", key="dash_view", on_click=go, args=("Vocabulary Library",))
    with b.container(key="card_mint_review"):
        st.markdown(f"<div class='card-label'>Words to review</div><div class='card-big'>{s['unlearned']}</div>"
                    f"<div class='card-sub'>Words you have not marked as learned yet. Revisit them regularly.</div>",
                    unsafe_allow_html=True)
        st.button("Review now", key="dash_review", on_click=open_deck, args=("Unlearned words", "All"))

    c1, c2, c3 = st.columns(3)
    with c1.container(key="card_lav"):
        st.markdown("<div class='card-icon'>▶️</div><div class='card-title'>Study vocabulary</div>", unsafe_allow_html=True)
        st.button("Start", key="dash_study", on_click=open_deck, args=("All words", "All"))
    with c2.container(key="card_peach"):
        st.markdown("<div class='card-icon'>❓</div><div class='card-title'>Take a quiz</div>", unsafe_allow_html=True)
        st.button("Start", key="dash_quiz", on_click=go, args=("Quiz",))
    with c3.container(key="card_actions"):
        st.button("＋  Upload CSV", key="dash_upload", on_click=go, args=("Vocabulary Library",))
        st.button("✨  AI Word Assistant", key="dash_ai", on_click=go, args=("AI Word Assistant",))
        st.button("📈  Learning progress", key="dash_prog", on_click=go, args=("Learning Progress",))
        st.button("⬇️  Export CSV", key="dash_export", on_click=go, args=("Download Dataset",))

    st.markdown("### Study decks")
    st.caption("Pick a deck and start flipping cards.")
    chips = [("all", "All words", ("All words", "All")), ("basic", "Basic", ("All words", "Basic")),
             ("inter", "Intermediate", ("All words", "Intermediate")), ("adv", "Advanced", ("All words", "Advanced")),
             ("unl", "Unlearned only", ("Unlearned words", "All"))]
    cols = st.columns(len(chips))
    for col, (k, label, args) in zip(cols, chips):
        col.button(label, key=f"chip_{k}", on_click=open_deck, args=args, width="stretch")

    st.write("")
    left, right = st.columns(2)
    with left:
        st.markdown("### Difficulty distribution")
        st.bar_chart(prog.level_distribution(df), color="#1fbf86")
    with right:
        st.markdown("### Recent activity")
        st.progress(min(s["percent"] / 100, 1.0), text=f"{s['learned']} of {s['total']} words learned")
        if st.session_state.activity:
            for a_ in st.session_state.activity[:6]:
                st.markdown(f"- {esc(a_)}")
        else:
            st.caption("No activity yet. Flip a flashcard or take a quiz to get started.")
    st.caption(f"Data source: {st.session_state.data_source}")


def render_library():
    st.header("Vocabulary Library")
    with st.expander("⬆️ Upload your own vocabulary CSV", expanded=False):
        st.caption(f"Required columns: {', '.join(REQUIRED_COLUMNS)}. Levels: {', '.join(LEVELS)}. Learned: Yes/No.")
        up = st.file_uploader("Choose a CSV file", type=None, key=f"uploader_{st.session_state.df_version}")
        if up is not None:
            res = parse_uploaded_csv(up)
            for e in res.errors:
                st.error(e)
            for w in res.warnings:
                st.warning(w)
            if res.skipped_rows is not None:
                st.dataframe(res.skipped_rows, hide_index=True)
            if res.ok:
                st.success(f"Valid file: {len(res.df)} usable words found.")
                st.dataframe(res.df, hide_index=True)
                if st.button("Use this dataset", type="primary"):
                    st.session_state.df = res.df
                    st.session_state.data_source = f"Uploaded file ({up.name})"
                    st.session_state.df_version += 1
                    st.session_state.selected_ids = set()
                    st.session_state.ai_cache = {}
                    log_activity(f"Loaded dataset {up.name} ({len(res.df)} words)")
                    st.rerun()
        if st.button("Reset to bundled sample dataset"):
            st.session_state.df = load_sample_dataset()
            st.session_state.data_source = "Bundled sample dataset (word_list.csv)"
            st.session_state.df_version += 1
            st.session_state.selected_ids = set()
            st.rerun()

    df = st.session_state.df
    c1, c2, c3 = st.columns([2, 1, 1])
    q = c1.text_input("Search words or meanings", key="lib_q", placeholder="e.g. resilient")
    level = c2.selectbox("Level", ["All"] + LEVELS, key="lib_level")
    status = c3.selectbox("Status", ["All", "Learned", "Unlearned"], key="lib_status")
    view = filter_words(df, q, level, status)
    selected = st.session_state.selected_ids
    st.caption(f"Showing {len(view)} of {len(df)} words · {len(selected)} selected for flashcards/quiz")
    if view.empty:
        st.info("No words match your filters.")
        hints = suggest_words(df, q) if q else []
        if hints:
            st.write("Did you mean: " + ", ".join(f"**{h}**" for h in hints) + "?")
        return
    b1, b2, _ = st.columns([1, 1, 3])
    if b1.button("Select all shown"):
        st.session_state.selected_ids = set(selected) | set(view.index)
        st.session_state.sel_version += 1
        st.rerun()
    if b2.button("Clear selection"):
        st.session_state.selected_ids = set()
        st.session_state.sel_version += 1
        st.rerun()
    table = view[REQUIRED_COLUMNS].copy()
    table.insert(0, "select", table.index.isin(selected))
    key = f"lib_ed_{st.session_state.df_version}_{st.session_state.sel_version}_{q}_{level}_{status}"
    edited = st.data_editor(table, hide_index=True, key=key, disabled=REQUIRED_COLUMNS,
                            column_config={"select": st.column_config.CheckboxColumn("Select")})
    chosen = set(edited.index[edited["select"]])
    st.session_state.selected_ids = (set(selected) - set(view.index)) | chosen


def render_flashcards():
    st.header("Flashcards")
    df = st.session_state.df
    c1, c2, c3, c4 = st.columns([2, 2, 1, 1])
    mode = c1.selectbox("Study", ["All words", "Unlearned words", "Selected words"], key="fc_mode")
    level = c2.selectbox("Difficulty", ["All"] + LEVELS, key="fc_level")
    c3.write("")
    if c3.button("🔀 Shuffle", width="stretch"):
        st.session_state.fc_seed = random.randint(1, 10 ** 6)
    c4.write("")
    if c4.button("Original order", width="stretch"):
        st.session_state.fc_seed = None
    sel = st.session_state.selected_ids
    sig = (mode, level, st.session_state.df_version, st.session_state.fc_seed,
           tuple(sorted(sel)) if mode == "Selected words" else ())
    if sig != st.session_state.fc_sig:   # rebuild only when the deck settings change
        st.session_state.fc_deck = fc.build_deck(df, mode, level, sel, st.session_state.fc_seed is not None,
                                                 st.session_state.fc_seed)
        st.session_state.fc_index, st.session_state.fc_flipped, st.session_state.fc_sig = 0, False, sig
    deck = [i for i in st.session_state.fc_deck if i in df.index]
    if not deck:
        st.info("No cards in this deck. " + ("Select words in the Vocabulary Library first."
                if mode == "Selected words" else "Try a different deck or difficulty."))
        return
    idx = fc.clamp_index(st.session_state.fc_index, len(deck))
    st.session_state.fc_index = idx
    row_id = deck[idx]
    row = df.loc[row_id]
    st.progress((idx + 1) / len(deck), text=f"Card {idx + 1} of {len(deck)}")

    def _prev(): st.session_state.fc_index = fc.prev_index(st.session_state.fc_index, len(deck)); st.session_state.fc_flipped = False
    def _next(): st.session_state.fc_index = fc.next_index(st.session_state.fc_index, len(deck)); st.session_state.fc_flipped = False
    def _flip(): st.session_state.fc_flipped = not st.session_state.fc_flipped
    def _learn():
        new_df, changed = mark_learned(st.session_state.df, row_id)
        if changed:
            st.session_state.df = new_df
            log_activity(f"Marked '{row['word']}' as learned")

    if not st.session_state.fc_flipped:
        st.markdown(f"""<div class='flash'><span class='pill'>{esc(row['part_of_speech'])}</span>
            <span class='pill purple'>{esc(row['level'])}</span>
            <div class='word'>{esc(row['word'])}</div><p style='color:#6b7692'>Think of the meaning, then flip the card.</p></div>""",
                    unsafe_allow_html=True)
    else:
        ex, ex_err = (None, None)
        syn, syn_err = (None, None)
        if get_api_key():
            ex, ex_err = get_examples(row)
            syn, syn_err = get_syn_ant(row)
        parts = [f"<div class='flash back'><b style='font-size:1.4rem;color:#1b2a5c'>{esc(row['word'])}</b> "
                 f"<span class='pill'>{esc(row['part_of_speech'])}</span>",
                 f"<h4>Meaning</h4><p>{esc(row['meaning'])}</p>"]
        if ex:
            flag = "" if ex["status"] == "ok" else " <span class='pill' style='background:#fff0d0'>unverified</span>"
            parts.append(f"<h4>Examples{flag}</h4><ul>" + "".join(f"<li>{esc(s)}</li>" for s in ex["sentences"]) + "</ul>")
        if syn:
            parts.append(f"<h4>Synonyms</h4><p>{esc(', '.join(syn['synonyms']) or '-')}</p>"
                         f"<h4>Antonyms</h4><p>{esc(', '.join(syn['antonyms']) or '-')}</p>")
        parts.append("</div>")
        st.markdown("".join(parts), unsafe_allow_html=True)
        if not get_api_key():
            st.caption("Add a Groq API key to see AI examples, synonyms and antonyms on the back of the card.")
        for err in (ex_err, syn_err):
            if err:
                st.warning(err)
        if ex and ex["status"] != "ok":
            st.warning(ex["warning"])
    n1, n2, n3, n4 = st.columns(4)
    n1.button("◀ Previous", on_click=_prev, disabled=idx == 0, width="stretch")
    n2.button("🔄 Flip card", on_click=_flip, type="primary", width="stretch")
    n3.button("Next ▶", on_click=_next, disabled=idx == len(deck) - 1, width="stretch")
    if row["learned"] == "Yes":
        n4.button("✓ Learned", disabled=True, width="stretch")
    elif st.session_state.fc_flipped:
        n4.button("Mark as Learned", on_click=_learn, width="stretch")
    else:
        n4.button("Mark as Learned", disabled=True, width="stretch", help="Flip the card first")


def render_assistant():
    st.header("AI Word Assistant")
    st.caption("Generate example sentences, synonyms and antonyms for any word in your dataset. "
               "AI output is helpful but **not dictionary-verified**.")
    df = st.session_state.df
    if not api_key_warning():
        return
    row_id = st.selectbox("Choose a word", list(df.index), format_func=lambda i: word_label(df.loc[i]), key="assist_word")
    row = df.loc[row_id]
    st.markdown(f"<div class='card'><b>{esc(row['word'])}</b> <span class='pill'>{esc(row['part_of_speech'])}</span>"
                f"<span class='pill purple'>{esc(row['level'])}</span><br>{esc(row['meaning'])}</div>", unsafe_allow_html=True)
    t1, t2 = st.tabs(["Example sentences", "Synonyms & antonyms"])
    with t1:
        if st.button("Generate example sentences", key="gen_ex"):
            st.session_state[f"show_ex_{row_id}"] = True
            force = True
        else:
            force = False
        if st.session_state.get(f"show_ex_{row_id}"):
            data, err = get_examples(row, force)
            if data:
                render_examples(data)
                if force:
                    log_activity(f"Generated examples for '{row['word']}'")
            else:
                st.error(err)
    with t2:
        if st.button("Generate synonyms & antonyms", key="gen_sa"):
            st.session_state[f"show_sa_{row_id}"] = True
            force = True
        else:
            force = False
        if st.session_state.get(f"show_sa_{row_id}"):
            data, err = get_syn_ant(row, force)
            if data:
                render_syn_ant(data)
            else:
                st.error(err)


def render_quiz():
    st.header("Fill-in-the-Blank Quiz")
    df = st.session_state.df
    quiz = st.session_state.quiz
    if quiz is None:
        c1, c2, c3 = st.columns(3)
        source = c1.selectbox("Words from", ["All words", "Selected words", "Unlearned words only"])
        level = c2.selectbox("Difficulty level", ["All"] + LEVELS, key="quiz_level")
        n = c3.slider("Number of questions", 1, MAX_QUIZ_QUESTIONS, 5)
        if not api_key_warning():
            return
        if st.button("Generate quiz", type="primary"):
            sel = st.session_state.selected_ids if source == "Selected words" else None
            if source == "Selected words" and not sel:
                st.warning("You have not selected any words. Choose some in the Vocabulary Library first.")
                return
            rows = qz.pick_quiz_rows(df, n, level, source == "Unlearned words only", sel)
            if rows.empty:
                st.warning("No words match these settings. Try another level or source.")
                return
            bar = st.progress(0.0, text="Generating questions...")
            try:
                questions, failures = qz.build_quiz(df, rows, progress=bar.progress)
            except AIServiceError as err:
                bar.empty()
                st.error(err.user_message)
                return
            except Exception:
                logger.exception("Quiz generation failed")
                bar.empty()
                st.error("Quiz generation failed unexpectedly. Please try again.")
                return
            bar.empty()
            if not questions:
                st.error("The AI could not produce any valid questions. Please try again.")
                return
            if failures:
                st.warning("Skipped words whose questions failed validation: " + ", ".join(failures))
            st.session_state.quiz = questions
            st.session_state.quiz_id += 1
            st.session_state.quiz_result = None
            log_activity(f"Generated a {len(questions)}-question quiz")
            st.rerun()
        st.caption("Each question is built from your dataset meaning; the answer key is checked against the word itself.")
        return

    qid = st.session_state.quiz_id
    result = st.session_state.quiz_result
    if result is None:
        with st.form("quiz_form"):
            for i, q in enumerate(quiz):
                st.markdown(f"**Q{i + 1}.** {esc(q['sentence'])}")
                st.radio("Choose an answer", [f"{qz.LETTERS[j]}. {o}" for j, o in enumerate(q["options"])],
                         index=None, key=f"qa_{qid}_{i}", label_visibility="collapsed")
            submitted = st.form_submit_button("Submit Quiz", type="primary")
        if submitted:
            answers = {}
            for i, q in enumerate(quiz):
                pick = st.session_state.get(f"qa_{qid}_{i}")
                answers[i] = pick.split(". ", 1)[1] if pick else None
            st.session_state.quiz_result = qz.score_quiz(quiz, answers)
            r = st.session_state.quiz_result
            log_activity(f"Quiz score {r['correct']}/{r['total']} ({r['percent']}%)")
            st.rerun()
    else:
        st.success(f"Score: {result['correct']} / {result['total']}  ({result['percent']}%)")
        for q, d in zip(quiz, result["details"]):
            mark = "<span class='ok'>✔ Correct</span>" if d["correct"] else "<span class='bad'>✘ Incorrect</span>"
            yours = d["chosen"] or "no answer"
            st.markdown(f"<div class='q-card'><b>Q{d['index'] + 1}.</b> {esc(q['sentence'])}<br>{mark} · "
                        f"Your answer: {esc(yours)} · Correct answer: <b>{esc(q['answer_letter'])}. {esc(q['answer'])}</b>"
                        f"<br><span style='color:#6b7692'>{esc(q['explanation'])}</span></div>", unsafe_allow_html=True)
    if st.button("Start a new quiz"):
        st.session_state.quiz, st.session_state.quiz_result = None, None
        st.rerun()


def render_progress():
    st.header("Learning Progress")
    df = st.session_state.df
    s = prog.overall_stats(df)
    cols = st.columns(4)
    for col, (label, val) in zip(cols, [("Total", s["total"]), ("Learned", s["learned"]),
                                        ("Unlearned", s["unlearned"]), ("Completion", f"{s['percent']}%")]):
        col.metric(label, val)
    st.progress(min(s["percent"] / 100, 1.0), text=f"Completion = {s['learned']} / {s['total']} × 100 = {s['percent']}%")
    ls = prog.level_stats(df)
    st.subheader("Level-wise statistics")
    st.dataframe(ls, hide_index=True)
    st.bar_chart(ls.set_index("Level")[["Learned", "Unlearned"]], color=["#3b5fb0", "#c9b8f0"])


def render_download():
    st.header("Download Dataset")
    df = st.session_state.df
    data = to_csv_bytes(df)
    chk = io.BytesIO(data)
    chk.name = "updated_word_list.csv"
    check = parse_uploaded_csv(chk)
    st.caption("Your latest learned/unlearned progress is included. The file can be re-uploaded without errors.")
    st.download_button("⬇️ Download updated_word_list.csv", data=data, file_name="updated_word_list.csv",
                       mime="text/csv", type="primary")
    if check.ok and len(check.df) == len(df):
        st.success("Re-upload check passed: this file validates cleanly.")
    else:
        st.warning("Re-upload check found a problem with the current data.")
    st.dataframe(df[REQUIRED_COLUMNS], hide_index=True)


# ------------------------------------------------------------------ main
def main():
    init_state()
    if STYLE_PATH.exists():
        st.markdown(f"<style>{STYLE_PATH.read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)
    icons = {"Dashboard": "🏠", "Vocabulary Library": "📚", "Flashcards": "🃏", "AI Word Assistant": "✨",
             "Quiz": "❓", "Learning Progress": "📈", "Download Dataset": "⬇️"}
    with st.sidebar:
        st.markdown("<div class='brand'><div class='logo'>V</div><div class='name'>Vocab<br><small>Flashcard Builder</small></div></div>",
                    unsafe_allow_html=True)
        st.radio("Navigation", PAGES, key="page", label_visibility="collapsed", format_func=lambda p: f"{icons[p]}  {p}")
        s = prog.overall_stats(st.session_state.df)
        st.markdown(f"<div class='side-card'>Learned<br><b>{s['learned']} / {s['total']}</b></div>", unsafe_allow_html=True)
        st.progress(min(s["percent"] / 100, 1.0), text=f"{s['percent']}% complete")
        st.caption("AI: " + ("✅ API key configured" if get_api_key() else "⚠️ no API key"))
    {"Dashboard": render_dashboard, "Vocabulary Library": render_library, "Flashcards": render_flashcards,
     "AI Word Assistant": render_assistant, "Quiz": render_quiz, "Learning Progress": render_progress,
     "Download Dataset": render_download}[st.session_state.page]()


main()
