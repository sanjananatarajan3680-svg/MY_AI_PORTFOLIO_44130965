"""Colourful, kid-friendly theme for the Vocabulary Flashcard Builder.

Usage in app.py (right after st.set_page_config(...)):

    from ui_theme import apply_theme
    apply_theme()
"""
import streamlit as st

_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Baloo+2:wght@500;700;800&family=Nunito:wght@400;600;700&display=swap');

:root {
    --purple: #7C3AED;
    --pink:   #FF5FA2;
    --orange: #FF9F1C;
    --yellow: #FFD23F;
    --green:  #22C55E;
    --blue:   #38BDF8;
    --ink:    #2D1B69;
}

/* ---------- Page background ---------- */
html, body, [data-testid="stAppViewContainer"], [data-testid="stApp"] {
    font-family: 'Nunito', sans-serif !important;
    color: var(--ink);
}
[data-testid="stAppViewContainer"] {
    background:
        radial-gradient(circle at 8% 12%,  rgba(255, 210, 63, .35) 0, transparent 28%),
        radial-gradient(circle at 92% 18%, rgba(255, 95, 162, .28) 0, transparent 30%),
        radial-gradient(circle at 80% 90%, rgba(56, 189, 248, .30) 0, transparent 32%),
        radial-gradient(circle at 10% 88%, rgba(34, 197, 94, .25)  0, transparent 30%),
        #FFF9F0;
}
[data-testid="stHeader"] { background: transparent; }

/* ---------- Headings ---------- */
h1, h2, h3, h4 {
    font-family: 'Baloo 2', cursive !important;
    letter-spacing: .3px;
}
h1 {
    font-size: 3rem !important;
    font-weight: 800 !important;
    background: linear-gradient(90deg, var(--purple), var(--pink), var(--orange));
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
}
h2, h3 { color: var(--purple) !important; }

/* ---------- Sidebar ---------- */
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #FFE5F1 0%, #E8E0FF 50%, #D6F3FF 100%);
    border-right: 4px dashed var(--pink);
}
[data-testid="stSidebar"] label {
    font-family: 'Baloo 2', cursive;
    font-size: 1.05rem;
    font-weight: 700;
    padding: 6px 10px;
    border-radius: 14px;
    transition: transform .15s ease, background .15s ease;
}
[data-testid="stSidebar"] label:hover {
    background: rgba(255, 255, 255, .8);
    transform: translateX(6px) scale(1.03);
}

/* ---------- Buttons ---------- */
.stButton > button, .stDownloadButton > button, [data-testid="stFormSubmitButton"] > button {
    font-family: 'Baloo 2', cursive;
    font-size: 1.05rem;
    font-weight: 700;
    color: #fff !important;
    background: linear-gradient(135deg, var(--pink), var(--orange)) !important;
    border: 3px solid #fff !important;
    border-radius: 999px !important;
    padding: .55rem 1.6rem !important;
    box-shadow: 0 6px 0 rgba(124, 58, 237, .35), 0 10px 20px rgba(255, 95, 162, .35);
    transition: transform .12s ease, box-shadow .12s ease;
}
.stButton > button:hover, .stDownloadButton > button:hover {
    transform: translateY(-3px) rotate(-1deg) scale(1.04);
    box-shadow: 0 9px 0 rgba(124, 58, 237, .35), 0 14px 24px rgba(255, 95, 162, .45);
}
.stButton > button:active {
    transform: translateY(4px);
    box-shadow: 0 2px 0 rgba(124, 58, 237, .35);
}

/* ---------- Metric / stat cards ---------- */
[data-testid="stMetric"] {
    background: #fff;
    border: 4px solid var(--yellow);
    border-radius: 24px;
    padding: 16px 20px;
    box-shadow: 0 8px 0 rgba(255, 159, 28, .35);
    transition: transform .2s ease;
}
[data-testid="stMetric"]:hover { transform: translateY(-4px) rotate(1deg); }
[data-testid="stMetricValue"] {
    font-family: 'Baloo 2', cursive;
    font-weight: 800;
    color: var(--pink);
}

/* ---------- Columns get rotating candy colours ---------- */
[data-testid="stHorizontalBlock"] > div:nth-child(4n+1) [data-testid="stMetric"] { border-color: var(--blue);   box-shadow: 0 8px 0 rgba(56,189,248,.35); }
[data-testid="stHorizontalBlock"] > div:nth-child(4n+2) [data-testid="stMetric"] { border-color: var(--green);  box-shadow: 0 8px 0 rgba(34,197,94,.35); }
[data-testid="stHorizontalBlock"] > div:nth-child(4n+3) [data-testid="stMetric"] { border-color: var(--pink);   box-shadow: 0 8px 0 rgba(255,95,162,.35); }
[data-testid="stHorizontalBlock"] > div:nth-child(4n+4) [data-testid="stMetric"] { border-color: var(--purple); box-shadow: 0 8px 0 rgba(124,58,237,.35); }

/* ---------- Bordered containers / expanders / tabs ---------- */
[data-testid="stVerticalBlockBorderWrapper"] {
    border-radius: 24px;
}
[data-testid="stExpander"] {
    border: 3px solid var(--blue);
    border-radius: 20px;
    background: #fff;
}
button[data-baseweb="tab"] {
    font-family: 'Baloo 2', cursive;
    font-weight: 700;
    font-size: 1.05rem;
}
button[data-baseweb="tab"][aria-selected="true"] { color: var(--pink); }

/* ---------- Inputs ---------- */
[data-testid="stTextInput"] input, [data-baseweb="select"] > div {
    border: 3px solid var(--purple) !important;
    border-radius: 999px !important;
    background: #fff !important;
    font-weight: 600;
}
[data-testid="stTextInput"] input:focus {
    border-color: var(--pink) !important;
    box-shadow: 0 0 0 4px rgba(255, 95, 162, .25) !important;
}

/* ---------- Progress bar ---------- */
[data-testid="stProgress"] > div > div > div {
    background: linear-gradient(90deg, var(--green), var(--yellow), var(--orange), var(--pink), var(--purple)) !important;
    border-radius: 999px;
}

/* ---------- Tables / dataframes ---------- */
[data-testid="stDataFrame"] {
    border: 4px solid var(--purple);
    border-radius: 20px;
    overflow: hidden;
}

/* ---------- Alerts ---------- */
[data-testid="stAlert"] { border-radius: 20px; border-width: 3px; }

/* ---------- Gentle floating animation for hero cards ---------- */
@keyframes floaty { 0%,100% { transform: translateY(0); } 50% { transform: translateY(-6px); } }
.fun-float { animation: floaty 3.5s ease-in-out infinite; }

/* ---------- Reusable helper classes ---------- */
.fun-card {
    border-radius: 28px;
    padding: 22px 26px;
    border: 4px solid #fff;
    box-shadow: 0 10px 0 rgba(45, 27, 105, .12), 0 16px 30px rgba(45, 27, 105, .12);
    margin-bottom: 18px;
}
.fun-card.c-purple { background: linear-gradient(135deg, #C4B5FD, #F9A8D4); }
.fun-card.c-sun    { background: linear-gradient(135deg, #FFE066, #FFB703); }
.fun-card.c-mint   { background: linear-gradient(135deg, #86EFAC, #67E8F9); }
.fun-card.c-candy  { background: linear-gradient(135deg, #FDA4AF, #FDBA74); }
.fun-badge {
    display: inline-block;
    padding: 4px 14px;
    border-radius: 999px;
    background: #fff;
    color: var(--purple);
    font-family: 'Baloo 2', cursive;
    font-weight: 700;
    font-size: .9rem;
}
</style>
"""


def apply_theme() -> None:
    """Inject the colourful theme. Call once, right after st.set_page_config()."""
    st.markdown(_CSS, unsafe_allow_html=True)


def fun_card(title: str, body: str, color: str = "purple", badge: str = "") -> None:
    """Render a big colourful card. color: purple | sun | mint | candy."""
    badge_html = f'<span class="fun-badge">{badge}</span>' if badge else ""
    st.markdown(
        f'<div class="fun-card fun-float c-{color}">{badge_html}'
        f'<h2 style="margin:.4rem 0 0 0;color:#2D1B69 !important;">{title}</h2>'
        f'<p style="font-size:1.15rem;font-weight:600;margin:.2rem 0 0 0;">{body}</p></div>',
        unsafe_allow_html=True,
    )
