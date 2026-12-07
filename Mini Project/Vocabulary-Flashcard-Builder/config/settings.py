"""Central configuration. Change the Groq model name HERE (or via the GROQ_MODEL setting)."""
import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")  # local development only; .env is git-ignored

# ---- Paths (always relative to the project, never to a local machine path) ----
DATA_PATH = BASE_DIR / "data" / "word_list.csv"
PROMPT_DIR = BASE_DIR / "prompts"
STYLE_PATH = BASE_DIR / "assets" / "style.css"

# ---- Dataset schema ----
REQUIRED_COLUMNS = ["word", "part_of_speech", "meaning", "level", "learned"]
LEVELS = ["Basic", "Intermediate", "Advanced"]
LEARNED_VALUES = ["Yes", "No"]

# ---- Groq model (single place to change) ----
# llama-3.3-70b-versatile / llama-3.1-8b-instant were deprecated on 16 Aug 2026 for free and
# developer tiers, so the default is a GPT-OSS model that Groq recommends as their replacement.
# Verify against https://console.groq.com/docs/models before deploying.
DEFAULT_MODEL = "openai/gpt-oss-120b"
FALLBACK_MODELS = ["openai/gpt-oss-20b"]  # tried in order if the main model is unavailable
TEMPERATURE = 0.4
MAX_TOKENS = 2000       # generous: reasoning models spend part of this on hidden reasoning
REQUEST_TIMEOUT = 45    # seconds

# ---- Quality thresholds ----
MEANING_MATCH_THRESHOLD = 0.34  # min similarity between AI-reported meaning and CSV meaning
MAX_QUIZ_QUESTIONS = 20


def _streamlit_secret(name: str):
    """Read a Streamlit secret without crashing when no secrets file exists."""
    try:
        import streamlit as st
        return st.secrets.get(name)
    except Exception:
        return None


def get_setting(name: str, default=None):
    """Environment variable first (.env), then Streamlit Cloud secrets, then default."""
    return os.getenv(name) or _streamlit_secret(name) or default


def get_api_key():
    key = get_setting("GROQ_API_KEY")
    if not key or str(key).strip() in ("", "your_groq_api_key_here"):
        return None
    return str(key).strip()


def get_model() -> str:
    return get_setting("GROQ_MODEL", DEFAULT_MODEL)
