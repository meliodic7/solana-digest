from concurrent.futures import ThreadPoolExecutor, as_completed
from contextlib import contextmanager
from datetime import datetime, timezone
import html
import os
import random
import re
import time
from urllib.parse import quote
from zoneinfo import ZoneInfo

import logging

import requests
import streamlit as st

# Background threads call cached functions; Streamlit logs a harmless warning each time.
for _name in (
    "streamlit.runtime.scriptrunner_utils.script_run_context",
    "streamlit.runtime.scriptrunner.script_run_context",
):
    logging.getLogger(_name).setLevel(logging.ERROR)

API = "https://pro-api.coingecko.com/api/v3/onchain"
COINS_API = "https://pro-api.coingecko.com/api/v3"
APP_URL = "https://solana-digest.streamlit.app"
BASE58_RE = re.compile(r"^[1-9A-HJ-NP-Za-km-z]{32,44}$")

try:
    KEY = st.secrets["COINGECKO_API_KEY"]
except Exception:
    KEY = os.environ.get("COINGECKO_API_KEY")

st.set_page_config(page_title="Solana Daily Digest", layout="wide")

st.session_state.setdefault("lang", "English")
st.session_state.setdefault("theme", "Dark")

lang = st.session_state["lang"]
theme = st.session_state["theme"]


def toggle_theme():
    st.session_state["theme"] = "Soft" if st.session_state["theme"] == "Dark" else "Dark"


is_soft = theme == "Soft"

# ---------------------------------------------------------------------------
# Graffiti palette
#   Dark  = night wall (dark concrete, dark cards)
#   Soft  = daylight wall (light concrete like the reference, dark cards)
# ---------------------------------------------------------------------------
BG = "#c9c8c3" if is_soft else "#141415"          # wall
FG = "#101010" if is_soft else "#f2f2f2"          # text on the wall
CARD = "#111112" if is_soft else "#0b0b0c"        # dark spray-board cards
CARD_FG = "#f4f4f2"                               # text inside cards
CARD_MUTED = "#a5a5ab"
CLINE = "#2c2c30"                                 # dividers inside cards
EDGE = "#000000" if is_soft else "#2e2e31"        # card outline
LINE = "#050505" if is_soft else "#2e2e31"        # wall level dividers
MUTED = "#3a3a3a" if is_soft else "#9b9ba1"
PLACEHOLDER = "#8b8b92"
ACCENT = "#e5202f"                                # spray red
BTN_BG = "#f1f0ea"                                # torn paper chip
BTN_FG = "#0b0b0b"
CODE_BG = "#1a1a1c"
RADIO_BG = "#e9e8e2" if is_soft else "#1b1b1d"
POS_CLR = "#3ee37f"
NEG_CLR = "#ff4d57"
MED_CLR = "#f6a31b"
POS_PILL_BG = "rgba(62, 227, 127, 0.16)"
NEG_PILL_BG = "rgba(255, 77, 87, 0.18)"
HOVER_BG = "rgba(255, 255, 255, 0.05)"

st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Anton&family=Barlow:wght@400;500;600;700&family=Permanent+Marker&display=swap');
:root {{ --primary-color: {ACCENT}; }}

/* ---------- wall ---------- */
.stApp {{
    background-color: {BG};
    background-image:
        radial-gradient(circle at 100% 0%, rgba(229,32,47,0.28), transparent 28%),
        radial-gradient(circle at 0% 100%, rgba(229,32,47,0.16), transparent 30%),
        url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='220' height='220'><filter id='n'><feTurbulence type='fractalNoise' baseFrequency='.8' numOctaves='3' stitchTiles='stitch'/><feColorMatrix values='0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 .32 0'/></filter><rect width='100%' height='100%' filter='url(%23n)'/></svg>");
    background-attachment: fixed;
    font-family: 'Barlow', sans-serif;
}}
[data-testid="stHeader"] {{ background: transparent; pointer-events: none; }}
[data-testid="stToolbar"] {{ display: none; }}
.stApp p, .stApp label, .stApp h1, .stApp h2, .stApp h4,
.stApp div[data-testid="stCaptionContainer"] {{ color: {FG} !important; }}
.stApp input::placeholder {{ color: {PLACEHOLDER} !important; opacity: 1 !important; }}
.stApp .block-container {{ padding-top: 1rem !important; max-width: 1280px; }}
.stApp h4 {{ font-family: 'Permanent Marker', cursive !important; color: {ACCENT} !important; letter-spacing: 0.02em; }}

/* ---------- section tags (black torn labels) ---------- */
.stApp [data-testid="stHeading"] h3, .sec-tag {{
    display: inline-block; background: #0b0b0c; border: 2px solid #000; box-shadow: 3px 3px 0 {ACCENT};
    padding: 4px 16px; margin: 14px 0 8px; transform: rotate(-0.7deg);
    font-family: 'Barlow', sans-serif; font-weight: 700; font-size: 20px; letter-spacing: 0.01em;
}}
.stApp [data-testid="stHeading"] h3, .stApp [data-testid="stHeading"] h3 *, .sec-tag {{ color: #fff !important; }}
.sec-row {{ display: flex; align-items: center; flex-wrap: wrap; gap: 14px; margin-top: 6px; }}
.sec-sub {{ font-size: 15px; font-weight: 500; color: {FG}; }}
.eyebrow {{ font-size: 11px; letter-spacing: 0.14em; text-transform: uppercase; color: {MUTED} !important; margin: 0; line-height: 34px; white-space: nowrap; text-align: left !important; }}

/* ---------- banner ---------- */
.banner {{
    position: relative; overflow: hidden; display: flex; align-items: center; gap: 22px;
    min-height: 160px; padding: 24px 26px 46px; margin: 4px 0 8px;
    background:
        radial-gradient(circle at 88% 6%, rgba(229,32,47,0.85), transparent 34%),
        radial-gradient(circle at 6% 100%, rgba(229,32,47,0.7), transparent 30%),
        radial-gradient(rgba(255,255,255,0.06) 1px, transparent 1px) 0 0 / 7px 7px,
        #0d0d0e;
    border: 3px solid #000;
    clip-path: polygon(0 0,100% 0,100% 90%,97% 94%,94% 89%,90% 95%,86% 90%,82% 96%,78% 91%,73% 95%,69% 90%,64% 96%,60% 91%,55% 95%,50% 90%,45% 96%,41% 91%,36% 95%,31% 90%,26% 96%,22% 91%,17% 95%,12% 90%,7% 95%,3% 90%,0 94%);
}}
.mascot {{
    position: relative; flex: 0 0 auto; width: 98px; height: 98px; border-radius: 50%;
    display: flex; align-items: center; justify-content: center; font-size: 58px;
    background: #2a2a2d; border: 3px solid #000; box-shadow: 4px 4px 0 {ACCENT};
}}
.mascot .tape {{
    position: absolute; left: -22px; bottom: -6px; background: #0d0d0e; color: #fff; text-align: center;
    font-family: 'Permanent Marker', cursive; font-size: 11px; line-height: 1.15; padding: 3px 8px;
    border: 2px solid #fff; transform: rotate(-12deg);
}}
.banner-main {{ position: relative; z-index: 2; min-width: 0; }}
.banner-title {{
    font-family: 'Permanent Marker', cursive; font-size: clamp(30px, 6.2vw, 66px); line-height: 1.02;
    color: #fff; letter-spacing: 0.01em; transform: rotate(-1.5deg);
    text-shadow: 3px 3px 0 {ACCENT}, 5px 5px 0 #000;
}}
.banner-talia {{ font-family: 'Permanent Marker', cursive; font-size: 22px; color: #fff; transform: rotate(-6deg); display: inline-block; margin-left: 8px; text-shadow: 2px 2px 0 #000; }}
.banner-sub {{ color: #e8e8e8; font-size: 13.5px; margin-top: 14px; line-height: 1.4; max-width: 640px; }}
.drip {{ position: absolute; width: 6px; background: {ACCENT}; border-radius: 0 0 6px 6px; z-index: 1; }}

/* ---------- tabs (torn paper strips) ---------- */
.stApp [data-testid="stTabs"] [data-baseweb="tab-list"] {{ gap: 8px; flex-wrap: wrap; padding: 4px 2px 12px; }}
.stApp [data-testid="stTabs"] [data-baseweb="tab-highlight"], .stApp [data-testid="stTabs"] [data-baseweb="tab-border"] {{ display: none !important; }}
.stApp [data-testid="stTabs"] button[role="tab"] {{
    background: {BTN_BG} !important; border: 2px solid #000 !important; border-radius: 3px !important;
    padding: 4px 18px !important; height: auto !important; transform: skewX(-6deg); box-shadow: 3px 3px 0 rgba(0,0,0,0.6);
}}
.stApp [data-testid="stTabs"] button[role="tab"] p {{
    font-family: 'Anton', sans-serif !important; text-transform: uppercase; letter-spacing: 0.03em;
    font-size: 16px !important; font-weight: 400 !important; color: {BTN_FG} !important; margin: 0 !important;
}}
.stApp [data-testid="stTabs"] button[aria-selected="true"] {{ background: {ACCENT} !important; }}
.stApp [data-testid="stTabs"] button[aria-selected="true"] p {{ color: #fff !important; }}

/* ---------- buttons ---------- */
.stApp .stButton > button, .stApp [data-testid="stFormSubmitButton"] > button, .stApp [data-testid="stDownloadButton"] > button, .stApp [data-testid="stLinkButton"] a {{
    background: {BTN_BG} !important; border: 2px solid #000 !important; border-radius: 5px !important; padding: 0 12px !important;
    min-height: 34px !important; height: 34px !important; width: auto !important; display: inline-flex !important;
    align-items: center !important; justify-content: center !important; cursor: pointer !important;
    position: relative !important; z-index: 25 !important; box-shadow: 2px 2px 0 #000; transition: transform .08s;
}}
.stApp .stButton > button:hover, .stApp [data-testid="stFormSubmitButton"] > button:hover, .stApp [data-testid="stDownloadButton"] > button:hover, .stApp [data-testid="stLinkButton"] a:hover {{ transform: translate(1px, 1px); box-shadow: 1px 1px 0 #000; }}
.stApp .stButton > button p, .stApp [data-testid="stFormSubmitButton"] > button p, .stApp [data-testid="stDownloadButton"] > button p, .stApp [data-testid="stLinkButton"] a p {{
    color: {BTN_FG} !important; font-size: 12.5px !important; font-weight: 700 !important; margin: 0 !important; line-height: 1 !important; pointer-events: none !important;
}}
.stApp [data-testid="stFormSubmitButton"] > button {{ background: {ACCENT} !important; }}
.stApp [data-testid="stFormSubmitButton"] > button p {{ color: #fff !important; }}
.stApp [data-testid="stForm"] {{ border: 0 !important; padding: 0 !important; }}

/* ---------- inputs ---------- */
.stApp div[data-baseweb="input"], .stApp input, .stApp div[data-baseweb="select"] > div {{ background: {CARD} !important; color: {CARD_FG} !important; border-color: {CLINE} !important; }}
.stApp div[data-baseweb="input"] {{ border: 2px solid #000 !important; border-radius: 5px !important; }}
.stApp [data-testid="stRadio"] > div {{ background: {RADIO_BG}; border: 2px solid {EDGE}; border-radius: 6px; padding: 3px 10px; display: inline-flex; gap: 8px; }}
.stApp [data-baseweb="select"] > div, .stApp [data-baseweb="select"] > div > div {{ background: {CARD} !important; color: {CARD_FG} !important; border-color: {CLINE} !important; }}
.stApp [data-baseweb="select"] input {{ background: transparent !important; color: {CARD_FG} !important; }}
.stApp [data-baseweb="select"] svg {{ fill: {CARD_FG} !important; }}
.stApp [data-baseweb="tag"] {{ background: {ACCENT} !important; color: #fff !important; }}
.stApp [data-baseweb="tag"] span, .stApp [data-baseweb="tag"] svg {{ color: #fff !important; fill: #fff !important; }}
[data-baseweb="popover"] [data-baseweb="menu"], [data-baseweb="popover"] ul {{ background: {CARD} !important; }}
[data-baseweb="popover"] li, [data-baseweb="popover"] li * {{ background: {CARD} !important; color: {CARD_FG} !important; }}
[data-baseweb="popover"] li:hover, [data-baseweb="popover"] li:hover *, [data-baseweb="popover"] li[aria-selected="true"], [data-baseweb="popover"] li[aria-selected="true"] * {{ background: #26262a !important; }}
.stApp [data-testid="stMultiSelect"] > div > div {{ background: {CARD} !important; border-color: {CLINE} !important; }}
.stApp [data-testid="stMultiSelect"] div > span > span {{ background: {ACCENT} !important; color: #fff !important; }}
.stApp [data-testid="stMultiSelect"] div > span > span * {{ color: #fff !important; fill: #fff !important; }}
.stApp [data-testid="stMultiSelect"] button {{ color: {CARD_MUTED} !important; }}
.stApp [data-testid="stMultiSelect"] input {{ background: transparent !important; }}

/* ---------- KPI strip (coloured torn paper) ---------- */
.kpi-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(165px, 1fr)); gap: 14px; margin: 16px 0 20px; }}
.kpi {{ display: flex; align-items: center; gap: 10px; padding: 12px 14px; border: 2px solid #000; box-shadow: 3px 3px 0 rgba(0,0,0,0.6); transform: rotate(var(--r, 0deg)); }}
.kpi .ic {{ font-size: 28px; line-height: 1; }}
.kpi .lbl {{ font-size: 13px; font-weight: 500; }}
.kpi .val {{ font-size: 19px; font-weight: 700; line-height: 1.15; }}
.kpi.k1 {{ background: #0d0d0e; color: #fff; border-color: {POS_CLR}; box-shadow: 0 0 14px rgba(62,227,127,0.45); --r: -0.8deg; }}
.kpi.k2 {{ background: #3fbfe0; color: #041018; --r: 0.6deg; }}
.kpi.k3 {{ background: #d3202d; color: #fff; --r: -0.5deg; }}
.kpi.k4 {{ background: #f39a2b; color: #1a0d00; --r: 0.7deg; }}
.kpi.k5 {{ background: #f2d21f; color: #1a1500; --r: -0.6deg; }}

/* ---------- reality check / dark boards ---------- */
.reality-box {{
    position: relative; overflow: hidden; background: {CARD}; color: {CARD_FG}; border: 3px solid {EDGE};
    border-radius: 4px; padding: 14px 14px 14px; margin: 10px 0 14px; box-shadow: 4px 4px 0 rgba(0,0,0,0.55);
    background-image: radial-gradient(rgba(255,255,255,0.035) 1px, transparent 1px); background-size: 6px 6px;
}}
.reality-box::before {{ content: ''; position: absolute; left: 0; right: 0; top: 0; height: 4px; background: {ACCENT}; }}
.reality-title {{ font-size: 18px; font-weight: 700; color: {CARD_FG}; margin-bottom: 8px; }}
.stApp .reality-box p, .stApp .reality-stat {{ color: {CARD_FG} !important; font-size: 14.5px; font-weight: 500; margin: 0; line-height: 1.45; }}
.rcl {{ margin: 9px 0; }}
.rcl-line {{ display: flex; justify-content: space-between; font-size: 13.5px; margin-bottom: 4px; }}
.rc-bar {{ height: 6px; background: #2c2c30; border-radius: 3px; overflow: hidden; }}
.rc-bar > div {{ height: 100%; border-radius: 3px; }}
.rc-note {{ font-size: 11.5px; color: {CARD_MUTED} !important; margin-top: 10px; }}
.rc-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(140px, 1fr)); gap: 10px; margin-top: 8px; }}
.rc-card {{ background: {CARD}; color: {CARD_FG}; border: 3px solid {EDGE}; border-radius: 4px; padding: 9px 11px; box-shadow: 3px 3px 0 rgba(0,0,0,0.55); }}
.rc-num {{ font-size: 22px; font-weight: 700; line-height: 1.1; }}
.rc-lbl {{ font-size: 11.5px; color: {CARD_MUTED} !important; margin: 3px 0 2px; line-height: 1.3; }}
.side-title {{ font-size: 18px; font-weight: 700; margin-bottom: 8px; }}
.st-key-qwl, .st-key-sidegame {{
    background: {CARD}; color: {CARD_FG}; border: 3px solid {EDGE}; border-radius: 4px; padding: 12px 14px;
    margin: 12px 0; box-shadow: 4px 4px 0 rgba(0,0,0,0.55);
}}
.st-key-qwl *:not([style]), .st-key-sidegame *:not([style]) {{ color: {CARD_FG} !important; }}
.st-key-sidegame {{ border-color: {ACCENT}; }}
.stApp [data-testid="stExpander"] details {{
    background: {CARD} !important; border: 3px solid {EDGE} !important; border-radius: 4px !important; box-shadow: 4px 4px 0 rgba(0,0,0,0.55);
}}
.stApp [data-testid="stExpander"] summary {{ background: {CARD} !important; }}
.stApp [data-testid="stExpander"] *:not([style]) {{ color: {CARD_FG} !important; }}

/* ---------- chips (filter pills) ---------- */
.st-key-chips [data-testid="stRadio"] > div {{ background: transparent !important; border: 0 !important; padding: 0 !important; gap: 8px !important; flex-wrap: wrap; }}
.st-key-chips [data-testid="stRadio"] label {{ background: #0b0b0c; border: 2px solid #000; border-radius: 999px; padding: 2px 14px !important; margin: 0 !important; cursor: pointer; }}
.st-key-chips [data-testid="stRadio"] label > div:first-child {{ display: none !important; }}
.st-key-chips [data-testid="stRadio"] label p {{ color: #fff !important; font-size: 13px !important; font-weight: 500; margin: 0; }}
.st-key-chips [data-testid="stRadio"] label:has(input:checked) {{ background: {BTN_BG}; box-shadow: 0 0 0 2px {ACCENT}; }}
.st-key-chips [data-testid="stRadio"] label:has(input:checked) p {{ color: #0b0b0b !important; font-weight: 700; }}

/* ---------- token cards ---------- */
.grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(270px, 1fr)); gap: 22px 16px; padding-top: 10px; }}
.card, .box {{
    position: relative; background: {CARD}; color: {CARD_FG}; border: 3px solid {EDGE}; border-radius: 4px; padding: 14px 13px 10px;
    box-shadow: 4px 4px 0 rgba(0,0,0,0.55);
    background-image: radial-gradient(rgba(255,255,255,0.035) 1px, transparent 1px); background-size: 6px 6px;
}}
.card.lv-high {{ border-color: {NEG_CLR}; box-shadow: 4px 4px 0 rgba(0,0,0,0.55), inset 0 0 0 1px rgba(255,77,87,0.35); }}
.card.lv-medium {{ border-color: #6b4b12; }}
.box {{ margin-bottom: 10px; }}
.tag {{ position: absolute; top: -14px; right: 10px; font-family: 'Permanent Marker', cursive; font-size: 19px; transform: rotate(-5deg); text-shadow: 2px 2px 0 #000; pointer-events: none; white-space: nowrap; }}
.top {{ display: flex; align-items: center; gap: 10px; margin-bottom: 4px; }}
.logo {{ width: 34px; height: 34px; border-radius: 50%; object-fit: cover; flex-shrink: 0; border: 2px solid #000; }}
.ph {{ display: flex; align-items: center; justify-content: center; background: {CLINE}; font-size: 13px; font-weight: 700; }}
.nm {{ font-weight: 700; font-size: 16px; flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }}
.price-row {{ display: flex; align-items: baseline; gap: 8px; margin: 2px 0 8px; }}
.price-val {{ font-size: 18px; font-weight: 700; color: {CARD_FG}; }}
.chg-val {{ font-size: 15px; font-weight: 600; }}
.rpill {{ display: inline-block; font-size: 12.5px; font-weight: 600; padding: 3px 10px; border-radius: 4px; border: 1.5px solid; margin: 2px 0 6px; }}
details.whyd {{ margin: 2px 0 6px; }}
details.whyd > summary {{ list-style: none; cursor: pointer; }}
details.whyd > summary::-webkit-details-marker {{ display: none; }}
.why-body {{ margin-top: 4px; background: #1a1a1d; border: 1px solid {CLINE}; border-radius: 6px; padding: 7px 10px; font-size: 12.5px; line-height: 1.5; }}
.why-body b {{ display: block; margin-bottom: 2px; }}
.stats {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 6px; margin: 8px 0 6px; }}
.stat .k {{ font-size: 11.5px; color: {CARD_MUTED}; }}
.stat .v {{ font-size: 14.5px; font-weight: 700; }}
.row {{ display: flex; justify-content: space-between; font-size: 12px; padding: 1px 0; line-height: 1.5; }}
.lb {{ color: {CARD_MUTED} !important; font-size: 11.5px; }}
.auth-row {{ display: flex; flex-wrap: wrap; gap: 5px; margin: 6px 0 4px; }}
.auth-tag {{ font-size: 10.5px; font-weight: 600; padding: 2px 7px; border-radius: 4px; border: 1px solid {CLINE}; background: #1a1a1d; }}
.danger-pill {{ font-size: 10.5px; font-weight: 600; padding: 1px 6px; border-radius: 5px; background: #1a1a1d; border: 1px solid {CLINE}; }}
.card-foot {{ display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 6px; margin-top: 8px; padding-top: 7px; border-top: 1px solid {CLINE}; font-size: 11.5px; }}
.links-row {{ display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }}
.stApp a.chart {{ font-size: 12px; color: #ff6b73 !important; text-decoration: none; font-weight: 600; }}
.stApp a.chart:hover {{ text-decoration: underline; }}
.stApp a.ext-link {{ font-size: 12px; color: {CARD_MUTED} !important; text-decoration: none; }}
.stApp a.ext-link:hover {{ color: {CARD_FG} !important; text-decoration: underline; }}
.stApp code {{ background: {CODE_BG}; color: {CARD_FG}; border: 1px solid {CLINE}; font-size: 11px; word-break: break-all; user-select: all; }}
.stApp pre, .stApp pre code {{ background: {CODE_BG} !important; color: {CARD_FG} !important; }}
.stApp pre code span {{ color: {CARD_FG} !important; }}
.card summary, .card details {{ color: {CARD_FG}; }}

/* ---------- tables ---------- */
.an-scroll {{ overflow-x: auto; background: {CARD}; color: {CARD_FG}; border: 3px solid {EDGE}; border-radius: 4px; margin: 8px 0; box-shadow: 4px 4px 0 rgba(0,0,0,0.55); }}
.an-table, .an-table th, .an-table td {{ border-left: 0 !important; border-right: 0 !important; border-top: 0 !important; }}
.an-table {{ width: 100%; min-width: 560px; border-collapse: collapse; font-size: 12.5px; }}
.an-table th {{ text-align: left; font-size: 11px; font-weight: 600; color: {CARD_MUTED} !important; padding: 9px 10px; border-bottom: 1px solid {CLINE}; white-space: nowrap; }}
.an-table td {{ padding: 8px 10px; border-bottom: 1px solid {CLINE}; white-space: nowrap; }}
.an-table tr:last-child td {{ border-bottom: none; }}
.an-table th.num, .an-table td.num {{ text-align: right; }}
.cmp-svg {{ width: 100%; height: auto; display: block; }}
.legend {{ display: flex; flex-wrap: wrap; gap: 12px; font-size: 11.5px; margin: 4px 0 8px; }}
.legend i {{ display: inline-block; width: 10px; height: 10px; border-radius: 50%; margin-right: 5px; }}
.mkt-wrap {{ background: {CARD}; color: {CARD_FG}; border: 3px solid {EDGE}; border-radius: 4px; overflow: hidden; box-shadow: 4px 4px 0 rgba(0,0,0,0.55); }}
.mkt-table {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
.mkt-table th {{ text-align: left; font-size: 11px; font-weight: 600; color: {CARD_MUTED} !important; padding: 10px 12px; border-bottom: 1px solid {CLINE}; }}
.mkt-table th.num, .mkt-table td.num {{ text-align: right; }}
.mkt-table td {{ padding: 0; border-bottom: 1px solid {CLINE}; vertical-align: middle; }}
.mkt-table tr:last-child td {{ border-bottom: none; }}
.mkt-table tr:hover td {{ background: {HOVER_BG}; }}
.mkt-link {{ display: block; padding: 10px 12px; color: inherit !important; text-decoration: none !important; }}
.mkt-coin {{ display: flex; align-items: center; gap: 8px; min-width: 0; }}
.mkt-coin .sym {{ color: {CARD_MUTED} !important; font-size: 11px; margin-left: 4px; }}
.chg-pill {{ display: inline-block; padding: 2px 7px; border-radius: 5px; font-size: 11px; font-weight: 700; }}

/* ---------- header row / small forms stay on one line ---------- */
.st-key-hdr [data-testid="stHorizontalBlock"], .st-key-search_form [data-testid="stHorizontalBlock"], .st-key-wl_form [data-testid="stHorizontalBlock"],
.st-key-wallet_form [data-testid="stHorizontalBlock"], .st-key-qwl_form [data-testid="stHorizontalBlock"] {{
    display: flex !important; flex-direction: row !important; flex-wrap: nowrap !important; justify-content: space-between !important;
    align-items: center !important; gap: 6px !important; margin-bottom: 6px !important; position: relative !important; z-index: 20 !important; pointer-events: auto !important;
}}
.st-key-hdr [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:first-child, .st-key-search_form [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:first-child,
.st-key-wl_form [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:first-child, .st-key-wallet_form [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:first-child,
.st-key-qwl_form [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:first-child {{
    flex: 1 1 auto !important; min-width: 0 !important; display: flex !important; justify-content: flex-start !important; align-items: center !important; pointer-events: auto !important;
}}
.st-key-hdr [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:not(:first-child), .st-key-search_form [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:not(:first-child),
.st-key-wl_form [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:not(:first-child), .st-key-wallet_form [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:not(:first-child),
.st-key-qwl_form [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:not(:first-child) {{
    width: auto !important; min-width: 0 !important; flex: 0 0 auto !important; pointer-events: auto !important;
}}
.stApp [data-testid="stPopover"] {{ position: relative !important; z-index: 25 !important; pointer-events: auto !important; }}
.stApp [data-testid="stPopover"] > div, .stApp [data-testid="stPopover"] > div > button {{
    width: 38px !important; min-width: 38px !important; max-width: 38px !important; height: 34px !important; min-height: 34px !important; max-height: 34px !important;
    background: {BTN_BG} !important; border: 2px solid #000 !important; border-radius: 5px !important; padding: 0 !important; display: inline-flex !important;
    align-items: center !important; justify-content: center !important; white-space: nowrap !important; cursor: pointer !important; pointer-events: auto !important; box-shadow: 2px 2px 0 #000;
}}
.stApp [data-testid="stPopover"] > div > button > div {{ display: inline-flex !important; align-items: center !important; justify-content: center !important; width: auto !important; gap: 0 !important; pointer-events: none !important; }}
.stApp [data-testid="stPopover"] > div > button p {{ display: inline-block !important; color: {BTN_FG} !important; font-size: 17px !important; font-weight: 700 !important; line-height: 1 !important; margin: 0 !important; pointer-events: none !important; }}
.stApp [data-testid="stPopover"] > div > button [data-testid="stIconMaterial"], .stApp [data-testid="stPopover"] > div > button svg {{ display: none !important; }}
[data-testid="stPopoverBody"] {{
    background: {CARD} !important; border: 3px solid {EDGE} !important; border-radius: 6px !important; min-width: 190px !important; max-width: 230px !important;
    padding: 8px 10px !important; box-shadow: 6px 6px 0 rgba(0,0,0,0.5) !important;
}}
[data-testid="stPopoverBody"] [data-testid="stVerticalBlock"] {{ gap: 4px !important; }}
[data-testid="stPopoverBody"] p, [data-testid="stPopoverBody"] label {{ color: {CARD_FG} !important; font-size: 11px !important; }}
[data-testid="stPopoverBody"] [data-testid="stRadio"] > div {{ background: #1b1b1d !important; border-radius: 6px !important; padding: 2px 6px !important; gap: 5px !important; }}
[data-testid="stPopoverBody"] [data-testid="stRadio"] input[type="radio"]:checked + div,
[data-testid="stPopoverBody"] [data-testid="stRadio"] div[aria-checked="true"] > div:first-child,
[data-testid="stPopoverBody"] [data-testid="stRadio"] [aria-checked="true"] {{ background-color: {ACCENT} !important; border-color: {ACCENT} !important; }}
[data-testid="stPopoverBody"] [data-testid="stCheckbox"] input[type="checkbox"]:checked + div,
[data-testid="stPopoverBody"] [data-testid="stCheckbox"] div[aria-checked="true"] > div:first-child,
[data-testid="stPopoverBody"] [data-testid="stCheckbox"] [aria-checked="true"] {{ background-color: {ACCENT} !important; border-color: {ACCENT} !important; }}
[data-testid="stPopoverBody"] div[data-baseweb="select"] > div {{ min-height: 30px !important; height: 30px !important; border-radius: 6px !important; font-size: 11px !important; }}
[data-testid="stPopoverBody"] .stButton > button {{ min-height: 28px !important; height: 28px !important; padding: 0 10px !important; border-radius: 5px !important; }}
[data-testid="stPopoverBody"] .stButton > button p {{ font-size: 11px !important; color: {BTN_FG} !important; }}

.app-footer {{ text-align: center; color: {MUTED} !important; font-size: 13px; letter-spacing: 0.01em; margin: 36px 0 6px; padding-top: 16px; border-top: 3px dashed {LINE}; }}
.app-disc {{ text-align: center; color: {MUTED} !important; font-size: 11px; margin-bottom: 18px; }}

@media (max-width: 640px) {{
.banner {{ gap: 14px; padding: 18px 14px 40px; }}
.mascot {{ width: 70px; height: 70px; font-size: 40px; }}
.mascot .tape {{ display: none; }}
.banner-talia {{ display: none; }}
.eyebrow {{ font-size: 10px; letter-spacing: 0.1em; }}
.grid {{ grid-template-columns: repeat(2, minmax(0, 1fr)) !important; gap: 20px 8px !important; }}
.card {{ padding: 12px 8px 8px !important; }}
.card .logo {{ width: 24px; height: 24px; }}
.card .nm {{ font-size: 13px; }}
.card .price-val {{ font-size: 15px; }}
.card .stats {{ grid-template-columns: 1fr 1fr; }}
.card .row, .card .row .lb {{ font-size: 11px; }}
.card-foot {{ flex-direction: column; align-items: flex-start; gap: 4px; }}
.hide-sm {{ display: none; }}
.mkt-table th {{ padding: 8px 8px; font-size: 12px; }}
.mkt-link {{ padding: 8px 8px; font-size: 12px; }}
}}
</style>
""", unsafe_allow_html=True)

T = {
    "English": {
        "digest": "Digest", "game": "Risk Game", "about": "About",
        "subtitle": "Solana token analytics with danger scores, authority checks, and 24h pool health.",
        "gainers": "Top gainers", "losers": "Top losers", "hot_risk": "Risky tokens with heavy trading",
        "copy_x": "Copy X thread", "trending": "Trending tokens", "new": "New tokens",
        "new_note": "New tokens carry high risk and can drop fast. Always do your own checks before trading.",
        "top_mcap": "Top 10 Solana ecosystem coins",
        "mcap_note": "Click any coin to open price & trade details on CoinGecko.",
        "coin": "Coin", "mcap": "Market cap", "last7": "Last 7d",
        "watchlist": "Watchlist", "wl_input": "Paste Solana token mint address",
        "wl_add": "Add", "wl_remove": "Remove", "wl_clear": "Clear all", "wl_empty": "No tokens in watchlist yet.",
        "wl_full": "Watchlist limit is 20 tokens.",
        "wl_added": "Added to watchlist.", "wl_exists": "Already in watchlist.", "wl_invalid": "Enter a valid Solana address.",
        "wl_share": "Shareable watchlist URL",
        "wl_open": "Open share link",
        "wallet_lbl": "Or load tokens from a Solana wallet address",
        "wallet_btn": "Load wallet", "wallet_none": "No priced tokens found in this wallet.",
        "results": "Search results", "search_btn": "Search", "sort": "Sort by",
        "sorts": ["Default", "Volume", "Liquidity", "24h change", "Newest", "Danger score"],
        "price": "Price", "chg24": "24h", "liq": "Liquidity", "vol": "Volume 24h",
        "ratio": "Vol/Liq 24h",
        "age": "Pool age", "ca": "Contract", "chart": "Chart",
        "low": "Low risk", "medium": "Medium risk", "high": "High risk",
        "hide": "Hide junk tokens", "search": "Sniff Solana tokens, then click Search",
        "refresh": "Refresh", "refreshed": "Cache refreshed.",
        "updated": "Updated {t}. Cache TTL: 10 min.",
        "none": "No token found.", "head": "Solana daily market pulse:",
        "disclaimer": "Just for market info. Risk tags and danger scores are basic checks, not financial advice.",
        "nokey": "API key is not set.", "err": "Could not load data. Try again in a minute.",
        "rate_err": "Rate limit reached. Showing last cached data.",
        "help": "Did this token go up or down in the last 24 hours?",
        "right": "Right!", "wrong": "Wrong.", "score": "Score", "reset": "Reset",
        "info": "Danger Score (0-10) scales with pool liquidity, pool age, Vol/Liq ratio, and 24h price swing. Authority badges show whether Mint or Freeze power is ON or OFF.",
    },
    "Hinglish": {
        "digest": "Digest", "game": "Risk Game", "about": "About",
        "subtitle": "Solana token analytics: Danger Score, mint/freeze checks, aur 24h pool health.",
        "gainers": "Sabse zyada upar", "losers": "Sabse zyada neeche", "hot_risk": "Risky tokens jinme trading bahut hai",
        "copy_x": "X thread copy karo", "trending": "Trending tokens", "new": "Naye tokens",
        "new_note": "Naye tokens mein zyada risk hota hai aur price jaldi gir sakta hai. Trade se pehle khud check zaroor karein.",
        "top_mcap": "Top 10 Solana ecosystem coins",
        "mcap_note": "Price aur trade page dekhne ke liye kisi bhi coin par click karo.",
        "coin": "Coin", "mcap": "Market cap", "last7": "7d chart",
        "watchlist": "Watchlist", "wl_input": "Solana token ka mint address paste karo",
        "wl_add": "Add karo", "wl_remove": "Hatao", "wl_clear": "Sab hatao", "wl_empty": "Watchlist abhi khali hai.",
        "wl_full": "Watchlist mein maximum 20 tokens aa sakte hain.",
        "wl_added": "Watchlist mein add ho gaya.", "wl_exists": "Ye pehle se watchlist mein hai.", "wl_invalid": "Sahi Solana address daalo.",
        "wl_share": "Shareable watchlist URL",
        "wl_open": "Share link kholo",
        "wallet_lbl": "Ya kisi Solana wallet address ke tokens dekho",
        "wallet_btn": "Wallet load karo", "wallet_none": "Is wallet mein koi tracked token nahi mila.",
        "results": "Search results", "search_btn": "Search", "sort": "Sort karo",
        "sorts": ["Default", "Volume", "Liquidity", "24h change", "Sabse naye", "Danger score"],
        "price": "Price", "chg24": "24h", "liq": "Liquidity", "vol": "Volume 24h",
        "ratio": "Vol/Liq 24h",
        "age": "Pool age", "ca": "Contract", "chart": "Chart",
        "low": "Kam risk", "medium": "Medium risk", "high": "Zyada risk",
        "hide": "Kachra tokens chhupao", "search": "Koi bhi Solana token likho, phir Search dabao",
        "refresh": "Refresh", "refreshed": "Cache refresh ho gaya.",
        "updated": "{t} pe update hua. Cache TTL: 10 min.",
        "none": "Koi token nahi mila.", "head": "Solana aaj ka market pulse:",
        "disclaimer": "Sirf market info ke liye. Risk tags aur danger scores basic checks hain, financial advice nahi.",
        "nokey": "API key set nahi hai.", "err": "Data load nahi hua. Ek minute baad try karo.",
        "rate_err": "API limit hit hui hai. Purana cached data dikhaya ja raha hai.",
        "help": "Pichhle 24 ghante mein ye token upar gaya ya neeche?",
        "right": "Sahi!", "wrong": "Galat.", "score": "Score", "reset": "Reset",
        "info": "Danger Score (0-10) liquidity, pool age, Vol/Liq ratio aur 24h move ke hisaab se badhta hai. Authority badges Mint ya Freeze ON/OFF dikhate hain.",
    },
}
L = T[lang]
L["stock_note"] = (
    "These tokens track stock prices. They are not real shares."
    if lang == "English"
    else "Ye tokens stock price follow karte hain. Ye asli shares nahi hain."
)

L.update({
    "analyst": "Analyst",
    "an_title": "Analyst screener" if lang == "English" else "Analyst screener",
    "an_note": (
        "Sort, filter and download the data behind the Digest."
        if lang == "English"
        else "Digest ke peeche ka data sort, filter aur download karo."
    ),
    "an_minliq": "Min liquidity" if lang == "English" else "Kam se kam liquidity",
    "an_maxdanger": "Max danger score" if lang == "English" else "Max danger score",
    "an_csv": "Download CSV" if lang == "English" else "CSV download karo",
    "an_basic": (
        "Mint/Freeze and holder checks are included only for the first few tokens, so other scores are a basic version."
        if lang == "English"
        else "Mint/Freeze aur holder check sirf pehle kuch tokens ke liye hai, baaki scores basic version hain."
    ),
    "an_empty": "No tokens match these filters." if lang == "English" else "In filters se koi token nahi mila.",
    "an_token": "Token",
    "an_danger": "Danger",
    "cmp_title": "Compare tokens" if lang == "English" else "Tokens compare karo",
    "cmp_pick": "Pick up to 3 tokens" if lang == "English" else "3 tokens tak chuno",
    "cmp_chart": (
        "Last 3 days, price change from the start (%)"
        if lang == "English"
        else "Pichhle 3 din, shuru se price change (%)"
    ),
    "cmp_none": (
        "Pick at least 2 tokens to compare."
        if lang == "English"
        else "Compare ke liye kam se kam 2 tokens chuno."
    ),
    "cmp_move3": "3-day move" if lang == "English" else "3 din ka move",
    "cmp_auth": "Mint / Freeze",
    "mk_cap": "Crypto market cap" if lang == "English" else "Crypto market cap",
    "mk_chg": "Market 24h change" if lang == "English" else "Market 24h change",
    "mk_btc": "BTC dominance",
    "show_api": "Show API sources" if lang == "English" else "API sources dikhao",
    "gt": "GeckoTerminal score",
    "top10": "Top 10 holders",
    "rc_fell": "Fell 50%+ from 3-day high" if lang == "English" else "3 din ke high se 50%+ gire",
    "rc_risky": "Risky tokens" if lang == "English" else "Risky tokens",
    "rc_thin": "Thin pools" if lang == "English" else "Patle pools",
    "rc_avg": "Average danger score" if lang == "English" else "Average danger score",
    "rc_note": (
        "Little money in the pool means the price can swing fast."
        if lang == "English"
        else "Pool mein paisa kam ho to price jaldi upar-neeche ho sakta hai."
    ),
    "post_x": "Post on X" if lang == "English" else "X pe post karo",
    "wl_examples": "Try 3 example tokens" if lang == "English" else "3 example tokens try karo",
    "g_risk": "Safe / Risky",
    "g_pump": "Pump / Dump",
    "g_help_risk": (
        "Check the clues. Is this token safe or risky?"
        if lang == "English"
        else "Clues dekho. Ye token safe hai ya risky?"
    ),
    "g_safe": "Safe",
    "g_risky": "Risky",
    "g_streak": "Streak",
    "g_best": "Best",
    "g_acc": "accuracy" if lang == "English" else "sahi",
    "g_rank": (
        ["Rug Radar Pro", "Sharp eyes", "Still learning"]
        if lang == "English"
        else ["Rug Radar Pro", "Tez nazar", "Abhi seekh rahe ho"]
    ),
    "loading": "Loading market data..." if lang == "English" else "Market data load ho raha hai...",
    "stale": (
        "Live data unavailable right now. Showing last saved data."
        if lang == "English"
        else "Live data abhi nahi mil raha. Last saved data dikha rahe hain."
    ),
    "wl_hint": (
        "Paste a token mint address (32-44 characters), not a wallet address. Press Add."
        if lang == "English"
        else "Token ka mint address paste karo (32-44 characters), wallet address nahi. Phir Add dabao."
    ),
    "wallet_err": (
        "Could not read this wallet right now. Try again in a minute."
        if lang == "English"
        else "Abhi ye wallet read nahi ho paya. Ek minute baad try karo."
    ),
    # ---- new strings for the graffiti layout ----
    "tagline": "No rug pulls on our watch! 🦎" if lang == "English" else "Hamare watch pe rug pull nahi! 🦎",
    "chips": (
        ["All", "Big Volume", "Fresh Pools", "Danger High", "Safest"]
        if lang == "English"
        else ["Sab", "Zyada Volume", "Naye Pools", "Zyada Danger", "Sabse Safe"]
    ),
    "kpi_tracked": "Tracked Pools" if lang == "English" else "Tracked Pools",
    "kpi_danger": "Danger Zone" if lang == "English" else "Danger Zone",
    "kpi_thin": "Thin Pools" if lang == "English" else "Patle Pools",
    "kpi_high": "High Risk" if lang == "English" else "Zyada Risk",
    "why_click": "Click for Why" if lang == "English" else "Wajah dekho",
    "why_t": "Why {d}/10?" if lang == "English" else "Kyun {d}/10?",
    "movers": "24h Movers" if lang == "English" else "24h Movers",
    "qwl": "Quick Watchlist" if lang == "English" else "Quick Watchlist",
    "qwl_ph": "Paste token mint..." if lang == "English" else "Token mint paste karo...",
    "rg_t": "Risk Game:",
    "rg_q": "Can you spot the rug?" if lang == "English" else "Rug pull pehchan sakte ho?",
    "rg_go": "Open the Risk Game tab" if lang == "English" else "Risk Game tab kholo",
    "rc_title": "Talia's Reality Check" if lang == "English" else "Talia ka Asli Haal",
})

EXAMPLE_MINTS = [
    "DezXAZ8z7PnrnRJjz3wXBoRgixCa6xjnB7YaB1pPB263",
    "EKpQGSJtjMFqKZ9KQanSqYXRcF8fBopzLHYxdM65zcjm",
    "JUPyiwrYJFskUPiHa7hkeR8VUtAeFoSYbKedZNsDvCN",
]

STOCKS = [
    "XsDoVfqeBukxuZHWhdvWHBhgEHjGNst4MLodqsJHzoB",
    "Xsc9qvGR1efVDFGLrVsmkzv3qi45LTBjeUKSPmx9qEh",
    "XsoCS1TfEyfFhfvj8EtZ528L3CaKBDBRqRapnBbDF2W",
]


def is_valid_sol_address(addr):
    return bool(addr and BASE58_RE.match(addr.strip()))


def is_authority_active(val):
    if val is None or val is False:
        return False
    if isinstance(val, str):
        s = val.strip().lower()
        return s not in ("", "none", "null", "false", "0", "revoked")
    if isinstance(val, dict):
        return bool(val)
    return bool(val)


def sync_watchlist_url(mints):
    val = ",".join(mints[:20])
    if val:
        if st.query_params.get("wl") != val:
            st.query_params["wl"] = val
    elif "wl" in st.query_params:
        del st.query_params["wl"]


def build_share_url(mints):
    return f"{APP_URL}/?wl=" + ",".join(mints[:20])


def try_add_mint(mint_input):
    """Shared by the Watchlist tab and the Quick Watchlist box."""
    wl = st.session_state["watchlist"]
    if not is_valid_sol_address(mint_input):
        st.warning(L["wl_invalid"])
    elif mint_input in wl:
        st.info(L["wl_exists"])
    elif len(wl) >= 20:
        st.warning(L["wl_full"])
    else:
        wl.append(mint_input)
        st.session_state.pop("_wl_cache_key", None)
        sync_watchlist_url(wl)
        st.success(L["wl_added"])


if "watchlist" not in st.session_state:
    raw_wl = st.query_params.get("wl", "")
    _wl_init = []
    for _m in str(raw_wl).split(","):
        _m = _m.strip()
        if is_valid_sol_address(_m) and _m not in _wl_init:
            _wl_init.append(_m)
    st.session_state["watchlist"] = _wl_init[:20]

with st.container(key="hdr"):
    hdr_l, hdr_theme, hdr_menu = st.columns([6, 1, 1])

    with hdr_l:
        st.markdown('<div class="eyebrow">DATA BY COINGECKO API</div>', unsafe_allow_html=True)

    with hdr_theme:
        st.button("🌙 / ☀️", key="theme_btn", on_click=toggle_theme)

    with hdr_menu:
        with st.popover("≡"):
            picked_lang = st.radio(
                "Language",
                ["English", "Hinglish"],
                index=0 if lang == "English" else 1,
                horizontal=True,
            )
            if picked_lang != lang:
                st.session_state["lang"] = picked_lang
                st.rerun()
            order = st.selectbox(L["sort"], range(6), format_func=lambda i: L["sorts"][i])
            hide = st.checkbox(L["hide"], value=True)
            show_api = st.checkbox(L["show_api"], value=True)
            zones = {
                "India (IST)": "Asia/Kolkata",
                "UTC": "UTC",
                "London": "Europe/London",
                "Paris / Amsterdam": "Europe/Paris",
                "Dubai": "Asia/Dubai",
                "New York": "America/New_York",
                "Tokyo": "Asia/Tokyo",
            }
            zone = st.selectbox("Time zone", list(zones))

            def do_refresh():
                get_pools.clear()
                get_token_info.clear()
                from_peak.clear()
                get_top_mcap.clear()
                fetch_stamp.clear()
                for k in ("_wl_cache_key", "_wl_cache_rows"):
                    st.session_state.pop(k, None)
                st.toast(L["refreshed"])

            st.button(L["refresh"], on_click=do_refresh)

st.markdown(
    '<div class="banner">'
    '<div class="drip" style="left:24%;top:62%;height:34px"></div>'
    '<div class="drip" style="left:47%;top:66%;height:48px"></div>'
    '<div class="drip" style="left:71%;top:60%;height:30px"></div>'
    '<div class="mascot">🦎<div class="tape">Long Tail<br>Hackathon</div></div>'
    '<div class="banner-main">'
    '<div class="banner-title">Solana Daily Digest<span class="banner-talia">Talia</span></div>'
    f'<div class="banner-sub">{html.escape(L["subtitle"])}</div>'
    '</div>'
    '</div>',
    unsafe_allow_html=True,
)

if not KEY:
    st.error(L["nokey"])
    st.stop()


def safe(s):
    return html.escape(str(s or "")).replace("$", "&#36;")


def display_name(val):
    s = str(val or "").strip()
    return html.escape(s).replace("$", "&#36;") if s else "?"


@st.cache_data(ttl=600, show_spinner=False)
def fetch_stamp():
    return time.time()


@st.cache_resource
def last_good():
    return {}


@contextmanager
def guard():
    try:
        yield
    except Exception:
        st.caption(L["err"])


@st.cache_resource
def get_http():
    s = requests.Session()
    s.headers.update({"x-cg-pro-api-key": KEY})
    return s


def api_get_json(url, params=None):
    sess = get_http()
    for attempt in range(2):
        try:
            r = sess.get(url, params=params, timeout=10)
            if r.status_code in (429, 502, 503, 504) and attempt < 1:
                time.sleep(0.5)
                continue
            r.raise_for_status()
            return r.json()
        except requests.RequestException:
            if attempt < 1:
                time.sleep(0.5)
                continue
            raise


def api_err_msg(exc):
    if isinstance(exc, requests.HTTPError) and exc.response is not None and exc.response.status_code == 429:
        return L["rate_err"]
    return L["err"]


@st.cache_data(ttl=600, show_spinner=False)
def get_pools(path, query=None):
    params = {"include": "base_token"}
    if query:
        params.update({"query": query, "network": "solana"})
    js = api_get_json(f"{API}/{path}", params=params)
    imgs = {}
    for t in js.get("included", []):
        url = (t.get("attributes") or {}).get("image_url")
        if isinstance(url, str) and url.startswith("http"):
            imgs[t.get("id")] = url
    rows = []
    for p in js.get("data", []):
        a = p.get("attributes") or {}
        ch = (a.get("price_change_percentage") or {}).get("h24")
        rel = (p.get("relationships") or {}).get("base_token") or {}
        tok = (rel.get("data") or {}).get("id") or ""
        rows.append({
            "name": a.get("name"),
            "price": float(a.get("base_token_price_usd") or 0),
            "ch": float(ch) if ch is not None else None,
            "liq": float(a.get("reserve_in_usd") or 0),
            "vol": float((a.get("volume_usd") or {}).get("h24") or 0),
            "img": imgs.get(tok),
            "pool": a.get("address") or "",
            "token": tok.replace("solana_", "", 1),
            "born": a.get("pool_created_at") or "",
        })
    return rows


@st.cache_data(ttl=900, show_spinner=False)
def get_token_info(mint):
    if not mint:
        return {}
    js = api_get_json(f"{API}/networks/solana/tokens/{mint}/info")
    a = ((js.get("data") or {}).get("attributes")) or {}
    dist = ((a.get("holders") or {}).get("distribution_percentage")) or {}
    top10 = None
    for key in ("top_10", "top10"):
        try:
            if dist.get(key) is not None:
                top10 = float(dist[key])
                break
        except (TypeError, ValueError):
            pass
    try:
        gt = float(a.get("gt_score")) if a.get("gt_score") is not None else None
    except (TypeError, ValueError):
        gt = None
    return {
        "mint_on": is_authority_active(a.get("mint_authority")),
        "freeze_on": is_authority_active(a.get("freeze_authority")),
        "top10": top10,
        "gt": gt,
    }


def prefetch_all(tr_rows, nw_rows):
    """Fire every API call the Digest tab needs in ONE parallel round,
    so the code below finds everything already cached."""
    jobs = []
    for r in tr_rows[:3] + nw_rows[:2]:
        if r.get("token"):
            jobs.append((get_token_info, r["token"]))
    for r in tr_rows[:4]:
        if r.get("pool"):
            jobs.append((from_peak, r["pool"]))
    for m in STOCKS:
        jobs.append((fetch_token_best_pool, m))
    seen, uniq = set(), []
    for fn, arg in jobs:
        if (fn.__name__, arg) not in seen:
            seen.add((fn.__name__, arg))
            uniq.append((fn, arg))
    if not uniq:
        return
    with ThreadPoolExecutor(max_workers=8) as ex:
        futs = [ex.submit(fn, arg) for fn, arg in uniq]
        for f in futs:
            try:
                f.result()
            except Exception:
                pass


def enrich_selected_tokens(rows, limit=3):
    targets = [r["token"] for r in rows[:limit] if r.get("token")]
    unique_mints = list(dict.fromkeys(targets))
    if not unique_mints:
        return rows
    info_map = {}
    with ThreadPoolExecutor(max_workers=4) as ex:
        futs = {ex.submit(get_token_info, m): m for m in unique_mints}
        for fut in as_completed(futs):
            m = futs[fut]
            try:
                info_map[m] = fut.result()
            except Exception:
                info_map[m] = {}
    out = []
    for r in rows:
        item = dict(r)
        if r.get("token") in info_map:
            item["info"] = info_map[r["token"]]
        out.append(item)
    return out


@st.cache_data(ttl=600, show_spinner=False)
def get_top_mcap():
    data = api_get_json(
        f"{COINS_API}/coins/markets",
        params={
            "vs_currency": "usd",
            "category": "solana-ecosystem",
            "order": "market_cap_desc",
            "per_page": 10,
            "page": 1,
            "sparkline": "true",
        },
    )
    out = []
    for c in data:
        prices = ((c.get("sparkline_in_7d") or {}).get("price")) or []
        out.append({
            "id": c.get("id") or "",
            "rank": c.get("market_cap_rank"),
            "name": c.get("name"),
            "symbol": str(c.get("symbol") or "").upper(),
            "price": float(c.get("current_price") or 0),
            "ch": c.get("price_change_percentage_24h"),
            "mcap": float(c.get("market_cap") or 0),
            "vol": float(c.get("total_volume") or 0),
            "img": c.get("image"),
            "spark": prices[-28:] if prices else [],
        })
    return out


@st.cache_data(ttl=1800, show_spinner=False)
def get_ohlcv(pool):
    """Hourly closes for the last 72h: list of (timestamp, close)."""
    if not pool:
        return []
    js = api_get_json(
        f"{API}/networks/solana/pools/{pool}/ohlcv/hour",
        params={"limit": 72},
    )
    candles = (((js.get("data") or {}).get("attributes") or {}).get("ohlcv_list")) or []
    return sorted(
        (float(c[0]), float(c[4])) for c in candles if len(c) >= 5 and c[0] >= time.time() - 72 * 3600
    )


@st.cache_data(ttl=1800, show_spinner=False)
def from_peak(pool):
    closes = [c for _, c in get_ohlcv(pool)]
    if len(closes) < 2 or max(closes) <= 0:
        return None
    return (closes[-1] / max(closes) - 1) * 100


@st.cache_data(ttl=600, show_spinner=False)
def get_global():
    js = api_get_json(f"{COINS_API}/global")
    d = js.get("data") or {}
    return {
        "mcap": float((d.get("total_market_cap") or {}).get("usd") or 0),
        "chg": d.get("market_cap_change_percentage_24h_usd"),
        "btc": (d.get("market_cap_percentage") or {}).get("btc"),
    }


def age_hours(born):
    try:
        start = datetime.fromisoformat(born.replace("Z", "+00:00"))
        if start.tzinfo is None:
            start = start.replace(tzinfo=timezone.utc)
        return max(0.0, (datetime.now(timezone.utc) - start).total_seconds() / 3600)
    except Exception:
        return 999.0


def vol_liq_ratio(r):
    liq = r.get("liq") or 0.0
    vol = r.get("vol") or 0.0
    return (vol / liq) if liq > 0 else 0.0


def danger_score(r):
    pts = 0.0
    ch = r.get("ch") or 0.0
    liq = r.get("liq") or 0.0
    hrs = age_hours(r.get("born") or "")
    ratio = vol_liq_ratio(r)
    info = r.get("info") or {}

    if liq < 10000:
        pts += 2.0
    elif liq < 25000:
        pts += 1.5
    elif liq < 75000:
        pts += 1.0

    if hrs < 6:
        pts += 2.0
    elif hrs < 24:
        pts += 1.5
    elif hrs < 72:
        pts += 1.0

    if ratio >= 40:
        pts += 2.5
    elif ratio >= 20:
        pts += 2.0
    elif ratio >= 10:
        pts += 1.2

    if ch <= -70 or abs(ch) >= 500:
        pts += 2.0
    elif ch <= -40 or abs(ch) >= 150:
        pts += 1.2
    elif ch <= -20 or abs(ch) >= 60:
        pts += 0.6

    if info.get("mint_on") or info.get("freeze_on"):
        pts += 1.0

    top10 = info.get("top10")
    if top10 is not None:
        if top10 >= 80:
            pts += 2.0
        elif top10 >= 60:
            pts += 1.0

    return min(10, int(round(pts)))


def assess(r):
    d = danger_score(r)
    if d >= 6:
        return "high"
    if d >= 3:
        return "medium"
    return "low"


def danger_reasons(r):
    en = lang == "English"
    liq = r.get("liq") or 0.0
    hrs = age_hours(r.get("born") or "")
    ratio = vol_liq_ratio(r)
    ch = r.get("ch") or 0.0
    info = r.get("info") or {}
    out = []
    if liq < 75000:
        out.append(f"Low liquidity (&#36;{liq:,.0f})" if en else f"Kam liquidity (&#36;{liq:,.0f})")
    if hrs < 24:
        out.append("Very new pool" if en else "Bahut naya pool")
    elif hrs < 72:
        out.append("New pool (under 3 days)" if en else "Naya pool (3 din se kam)")
    if ratio >= 10:
        out.append(f"Volume is {ratio:.0f}x liquidity" if en else f"Volume liquidity se {ratio:.0f}x zyada")
    if ch <= -20 or abs(ch) >= 60:
        out.append(f"Big 24h move ({ch:+.0f}%)" if en else f"24h mein bada move ({ch:+.0f}%)")
    if (info.get("top10") or 0) >= 60:
        out.append(
            f"Top 10 holders own {info['top10']:.0f}%"
            if en
            else f"Top 10 holders ke paas {info['top10']:.0f}%"
        )
    if info.get("mint_on") or info.get("freeze_on"):
        out.append("Mint/Freeze authority is ON" if en else "Mint/Freeze authority ON hai")
    if not out:
        out.append(
            "Deep liquidity, older pool, normal volume"
            if en
            else "Achhi liquidity, purana pool, normal volume"
        )
    return out


def digest_metrics(rows):
    high_risk = [r for r in rows if assess(r) == "high"]
    thin = [r for r in rows if vol_liq_ratio(r) > 10]
    traps = [
        r for r in rows
        if danger_score(r) >= 6 and (r.get("vol") or 0) >= 100000 and vol_liq_ratio(r) > 10
    ]
    return {
        "total": len(rows),
        "high_risk": high_risk,
        "thin": thin,
        "traps": traps,
    }


def reality_check(rows, metrics):
    en = lang == "English"
    sample = [r for r in rows[:4] if r.get("pool")]
    if not rows:
        st.caption(L["none"])
        return

    falls = []
    if sample:
        with ThreadPoolExecutor(max_workers=4) as ex:
            futures = {ex.submit(from_peak, r["pool"]): str(r["name"] or "?") for r in sample}
            for fut in as_completed(futures):
                name = futures[fut]
                try:
                    drop = fut.result()
                except Exception:
                    continue
                if drop is not None:
                    falls.append((drop, name))

    falls.sort(key=lambda f: f[0])
    bad = sum(1 for d, _ in falls if d <= -50)

    total = metrics["total"]

    def metric_row(num, den_txt, label, ratio, color):
        pct = max(0, min(100, round(ratio * 100)))
        return (
            '<div class="rcl">'
            f'<div class="rcl-line"><span>{label}</span><b style="color:{color}">{num}{den_txt}</b></div>'
            f'<div class="rc-bar"><div style="width:{pct}%;background:{color}"></div></div>'
            '</div>'
        )

    def level_clr(ratio):
        return NEG_CLR if ratio >= 0.5 else MED_CLR if ratio >= 0.25 else POS_CLR

    cards = []
    if falls:
        ratio = bad / len(falls)
        cards.append(metric_row(bad, f"/{len(falls)}", L["rc_fell"], ratio, level_clr(ratio)))
    n_high = len(metrics["high_risk"])
    n_thin = len(metrics["thin"])
    if total:
        cards.append(metric_row(n_high, f"/{total}", L["rc_risky"], n_high / total, level_clr(n_high / total)))
        cards.append(metric_row(n_thin, f"/{total}", L["rc_thin"], n_thin / total, level_clr(n_thin / total)))
        avg = sum(danger_score(r) for r in rows) / len(rows)
        avg_clr = NEG_CLR if avg >= 6 else MED_CLR if avg >= 3 else POS_CLR
        cards.append(metric_row(f"{avg:.1f}", "/10", L["rc_avg"], avg / 10, avg_clr))

    st.markdown(
        f'<div class="reality-box">'
        f'<div class="reality-title">{L["rc_title"]}</div>'
        f'{"".join(cards)}'
        f'<div class="rc-note">{L["rc_note"]}</div>'
        f'</div>',
        unsafe_allow_html=True,
    )

    traps = metrics["traps"]
    if traps:
        with st.expander(f"{L['hot_risk']} ({len(traps)})"):
            for r in traps[:6]:
                d_sc = danger_score(r)
                trade_txt = (
                    f"traded &#36;{r['vol']:,.0f}, pool has only &#36;{r['liq']:,.0f}"
                    if en
                    else f"trading &#36;{r['vol']:,.0f}, pool mein sirf &#36;{r['liq']:,.0f}"
                )
                st.markdown(
                    f"<p><b>{display_name(r['name'])}</b> — Danger {d_sc}/10 · {trade_txt}</p>",
                    unsafe_allow_html=True,
                )

    if falls:
        with st.expander("Biggest falls in the last 3 days" if en else "3 din mein sabse zyada gire"):
            for d, name in falls[:5]:
                fall_txt = f"{d:.0f}% from the high" if en else f"ooche price se {d:.0f}%"
                st.markdown(f"<p><b>{display_name(name)}</b>: {fall_txt}</p>", unsafe_allow_html=True)

    st.caption(
        "Based on the trending tokens. Falls are checked on 4 of them."
        if en
        else "Trending tokens par based hai. Girawat sirf 4 par check hoti hai."
    )
    api_tag("onchain pool ohlcv (hourly candles)")


def age(born):
    try:
        start = datetime.fromisoformat(born.replace("Z", "+00:00"))
        if start.tzinfo is None:
            start = start.replace(tzinfo=timezone.utc)
    except Exception:
        return "-"
    mins = max(0, int((datetime.now(timezone.utc) - start).total_seconds() // 60))
    if mins < 60:
        return f"{mins} min"
    if mins < 1440:
        return f"{mins // 60} h"
    return f"{mins // 1440} d"


def fmt_price(p):
    if p <= 0:
        return "0"
    if p >= 1000:
        return f"{p:,.2f}"
    if p >= 1:
        return f"{p:.4f}".rstrip("0").rstrip(".")
    return f"{p:.6g}"


def fmt_compact(n):
    if n >= 1e12:
        return f"&#36;{n / 1e12:.2f}T"
    if n >= 1e9:
        return f"&#36;{n / 1e9:.2f}B"
    if n >= 1e6:
        return f"&#36;{n / 1e6:.1f}M"
    return f"&#36;{n:,.0f}"


def sparkline_svg(vals, positive):
    if len(vals) < 2:
        return ""
    lo, hi = min(vals), max(vals)
    span = (hi - lo) or 1.0
    w, h = 76, 22
    pts = []
    for i, v in enumerate(vals):
        x = (i / (len(vals) - 1)) * w
        y = h - 2 - ((v - lo) / span) * (h - 4)
        pts.append(f"{x:.1f},{y:.1f}")
    stroke = POS_CLR if positive else NEG_CLR
    return (
        f'<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}" fill="none">'
        f'<polyline points="{" ".join(pts)}" stroke="{stroke}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/>'
        f'</svg>'
    )


def line(label, value, color=None):
    style = f' style="color:{color}"' if color else ""
    return f'<div class="row"><span class="lb">{label}</span><b{style}>{value}</b></div>'


def ticker_of(name):
    s = str(name or "?").split("/")[0].strip() or "?"
    return s[:10]


def card(r, game=False):
    nm_esc = display_name(r["name"])
    first_ch = display_name(str(r["name"] or "?").strip()[:1])
    if r["img"]:
        logo = (
            f'<img class="logo" src="{html.escape(r["img"])}" '
            f'onerror="this.style.display=\'none\'">'
        )
    else:
        logo = f'<div class="logo ph">{first_ch}</div>'

    lv = None if game else assess(r)
    cls = "card" if game else f"card lv-{lv}"
    tag = ""
    if not game:
        tag_clr = {"low": POS_CLR, "medium": MED_CLR, "high": NEG_CLR}[lv]
        tag = f'<div class="tag" style="color:{tag_clr}">{display_name(ticker_of(r["name"]))}</div>'

    out = f'<div class="{cls}">{tag}<div class="top">{logo}<div class="nm">{nm_esc}</div></div>'

    ch = r["ch"]
    if game or ch is None:
        out += line(L["price"], "&#36;" + fmt_price(r["price"]))
    else:
        chg_color = POS_CLR if ch >= 0 else NEG_CLR
        out += (
            f'<div class="price-row">'
            f'<span class="price-val">&#36;{fmt_price(r["price"])}</span>'
            f'<span class="chg-val" style="color:{chg_color}">({ch:+.1f}%)</span>'
            f'</div>'
        )

    if not game:
        d_sc = danger_score(r)
        risk_color = {"low": POS_CLR, "medium": MED_CLR, "high": NEG_CLR}[lv]
        pill_style = (
            f"color:{risk_color};border-color:{risk_color};"
            f"background:color-mix(in srgb, {risk_color} 14%, transparent)"
        )
        if lv == "low":
            out += f'<div class="rpill" style="{pill_style}">Danger {d_sc}/10 · {L[lv]}</div>'
        else:
            reasons = "".join(f"<div>• {x}</div>" for x in danger_reasons(r))
            out += (
                '<details class="whyd">'
                f'<summary><span class="rpill" style="{pill_style}">Danger {d_sc}/10 ▾ {L["why_click"]}</span></summary>'
                f'<div class="why-body"><b>{L["why_t"].format(d=d_sc)}</b>{reasons}</div>'
                '</details>'
            )

    out += (
        '<div class="stats">'
        f'<div class="stat"><div class="k">{L["liq"]}</div><div class="v">{fmt_compact(r["liq"])}</div></div>'
        f'<div class="stat"><div class="k">Vol</div><div class="v">{fmt_compact(r["vol"])}</div></div>'
        f'<div class="stat"><div class="k">Age</div><div class="v">{age(r["born"])}</div></div>'
        '</div>'
    )

    ratio = vol_liq_ratio(r)
    ratio_lbl = f"{ratio:.1f}x" + (" · Thin" if ratio > 10 else "")
    ratio_clr = MED_CLR if ratio > 10 else None
    out += line(L["ratio"], ratio_lbl, ratio_clr)

    info = r.get("info") or {}
    if info.get("gt") is not None:
        out += line(L["gt"], f"{info['gt']:.0f}/100")
    if info.get("top10") is not None:
        t10 = info["top10"]
        out += line(L["top10"], f"{t10:.0f}%", NEG_CLR if t10 >= 60 else None)
    if "mint_on" in info or "freeze_on" in info:
        m_on = bool(info.get("mint_on"))
        f_on = bool(info.get("freeze_on"))
        m_clr = NEG_CLR if m_on else POS_CLR
        f_clr = NEG_CLR if f_on else POS_CLR
        m_txt = "Mint ON" if m_on else "Mint OFF"
        f_txt = "Freeze ON" if f_on else "Freeze OFF"
        out += (
            f'<div class="auth-row">'
            f'<span class="auth-tag" style="color:{m_clr}">{m_txt}</span>'
            f'<span class="auth-tag" style="color:{f_clr}">{f_txt}</span>'
            f'</div>'
        )

    if not game:
        mint = html.escape(r["token"])
        chart_url = "https://www.geckoterminal.com/solana/pools/" + html.escape(r["pool"])
        rug_url = f"https://rugcheck.xyz/tokens/{mint}"
        solscan_url = f"https://solscan.io/token/{mint}"
        out += (
            f'<div class="card-foot">'
            f'<details><summary>{L["ca"]}</summary><code>{safe(r["token"])}</code></details>'
            f'<div class="links-row">'
            f'<a class="chart" href="{chart_url}" target="_blank" rel="noopener noreferrer">{L["chart"]}</a>'
            f'<a class="ext-link" href="{rug_url}" target="_blank" rel="noopener noreferrer">RugCheck</a>'
            f'<a class="ext-link" href="{solscan_url}" target="_blank" rel="noopener noreferrer">Solscan</a>'
            f'</div>'
            f'</div>'
        )
    return out + "</div>"


def render_mcap_table(coins):
    rows_html = []
    for c in coins:
        if c["img"]:
            logo = (
                f'<img class="logo" src="{html.escape(c["img"])}" '
                f'onerror="this.style.display=\'none\'">'
            )
        else:
            logo = f'<div class="logo ph">{safe(str(c["symbol"] or "?")[:1])}</div>'

        ch = c["ch"]
        pos = (ch or 0) >= 0
        if ch is not None:
            fg = POS_CLR if pos else NEG_CLR
            bg = POS_PILL_BG if pos else NEG_PILL_BG
            chg_cell = f'<span class="chg-pill" style="color:{fg};background:{bg}">{ch:+.1f}%</span>'
        else:
            chg_cell = "-"

        spark = sparkline_svg(c.get("spark") or [], pos)
        rank = safe(c.get("rank") or "-")
        coin_url = (
            f"https://www.coingecko.com/en/coins/{html.escape(c['id'])}"
            if c.get("id")
            else "https://www.coingecko.com"
        )
        link_open = f'<a class="mkt-link" href="{coin_url}" target="_blank" rel="noopener noreferrer">'
        link_close = "</a>"
        rows_html.append(
            f"<tr>"
            f"<td>{link_open}{rank}{link_close}</td>"
            f"<td>{link_open}<div class='mkt-coin'>{logo}<div><b>{safe(c['name'])}</b><span class='sym'>{safe(c['symbol'])}</span></div></div>{link_close}</td>"
            f"<td class='num'>{link_open}<b>&#36;{fmt_price(c['price'])}</b>{link_close}</td>"
            f"<td class='num'>{link_open}{chg_cell}{link_close}</td>"
            f"<td class='num hide-sm'>{link_open}{fmt_compact(c['vol'])}{link_close}</td>"
            f"<td class='num'>{link_open}{fmt_compact(c['mcap'])}{link_close}</td>"
            f"<td class='num hide-sm'>{link_open}{spark}{link_close}</td>"
            f"</tr>"
        )

    table_html = (
        f'<div class="mkt-wrap"><table class="mkt-table">'
        f"<thead><tr>"
        f"<th>#</th>"
        f"<th>{L['coin']}</th>"
        f"<th class='num'>{L['price']}</th>"
        f"<th class='num'>{L['chg24']}</th>"
        f"<th class='num hide-sm'>{L['vol']}</th>"
        f"<th class='num'>{L['mcap']}</th>"
        f"<th class='num hide-sm'>{L['last7']}</th>"
        f"</tr></thead>"
        f"<tbody>{''.join(rows_html)}</tbody>"
        f"</table></div>"
    )
    st.markdown(table_html, unsafe_allow_html=True)


def show(rows, order=0):
    if not rows:
        st.caption(L["none"])
        return
    if order == 5:
        rows = sorted(rows, key=danger_score, reverse=True)
    else:
        keys = {1: "vol", 2: "liq", 3: "ch", 4: "born"}
        if order in keys:
            k = keys[order]
            empty = "" if k == "born" else float("-inf")
            rows = sorted(
                rows,
                key=lambda r: r[k] if r[k] is not None else empty,
                reverse=True,
            )
    st.markdown('<div class="grid">' + "".join(card(r) for r in rows) + "</div>", unsafe_allow_html=True)


def apply_chip(rows, i):
    if i == 1:
        return sorted(rows, key=lambda r: r["vol"], reverse=True)
    if i == 2:
        return [r for r in rows if age_hours(r.get("born") or "") < 168]
    if i == 3:
        return [r for r in rows if danger_score(r) >= 6]
    if i == 4:
        return [r for r in rows if danger_score(r) <= 2]
    return rows


def fetch_token_best_pool(mint):
    try:
        rows = get_pools(f"networks/solana/tokens/{mint}/pools")
    except Exception:
        return None
    mine = [r for r in rows if r["token"] == mint]
    return max(mine, key=lambda r: r["liq"]) if mine else (rows[0] if rows else None)


def fetch_tokens_parallel(mints):
    unique_mints = list(dict.fromkeys(m for m in mints if m))
    if not unique_mints:
        return []
    found_map = {}
    with ThreadPoolExecutor(max_workers=min(4, len(unique_mints))) as ex:
        futs = {ex.submit(fetch_token_best_pool, m): m for m in unique_mints}
        for fut in as_completed(futs):
            m = futs[fut]
            try:
                row = fut.result()
                if row:
                    found_map[m] = row
            except Exception:
                continue
    return [found_map[m] for m in unique_mints if m in found_map]


def fetch_wallet_mints(wallet_addr):
    last_exc = None
    for attempt in range(2):
        try:
            r = requests.post(
                "https://api.mainnet-beta.solana.com",
                json={
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "getTokenAccountsByOwner",
                    "params": [
                        wallet_addr,
                        {"programId": "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA"},
                        {"encoding": "jsonParsed"},
                    ],
                },
                timeout=8,
            )
            r.raise_for_status()
            accounts = (((r.json().get("result") or {}).get("value")) or [])
            mints = []
            for item in accounts:
                info = ((((item.get("account") or {}).get("data") or {}).get("parsed") or {}).get("info")) or {}
                amt = float(((info.get("tokenAmount") or {}).get("uiAmount")) or 0)
                mint = info.get("mint") or ""
                if amt > 0 and is_valid_sol_address(mint):
                    mints.append(mint)
            return list(dict.fromkeys(mints))[:8]
        except Exception as exc:
            last_exc = exc
            if attempt == 0:
                time.sleep(0.4)
    if last_exc:
        raise last_exc
    return []


def pick_game_row(pool, seen_tokens, current_pool=None):
    if current_pool:
        for r in pool:
            if r.get("pool") == current_pool:
                return r
    seen_set = set(seen_tokens or [])
    unseen = [r for r in pool if r.get("token") and r.get("token") not in seen_set]
    if not unseen:
        st.session_state["game_seen"] = []
        unseen = pool
    return random.choice(unseen) if unseen else None


def pick_risk_row(rows, seen_tokens, current_pool=None):
    if current_pool:
        for r in rows:
            if r.get("pool") == current_pool:
                return r
    clear = [r for r in rows if danger_score(r) <= 2 or danger_score(r) >= 5]
    cand = clear or rows
    seen_set = set(seen_tokens or [])
    unseen = [r for r in cand if r.get("token") not in seen_set]
    if not unseen:
        st.session_state["game_seen"] = []
        unseen = cand
    want_risky = random.random() < 0.5
    side = [r for r in unseen if (danger_score(r) >= 5) == want_risky]
    pick = side or unseen
    return random.choice(pick) if pick else None


def answer_game(mode, guess, row):
    ss = st.session_state
    if mode == "risk":
        ok = guess == (danger_score(row) >= 5)
    else:
        ok = guess == ((row.get("ch") or 0) > 0)
    ss["rounds"] += 1
    ss["score"] += int(ok)
    ss["streak"] = ss["streak"] + 1 if ok else 0
    ss["best"] = max(ss["best"], ss["streak"])
    ss["last"] = {"mode": mode, "ok": ok, "row": row}
    seen = list(ss.get("game_seen") or [])
    key = row.get("token") or row.get("pool")
    if key and key not in seen:
        seen.append(key)
    ss["game_seen"] = seen
    ss["game_current_pool"] = None


def reset_game():
    ss = st.session_state
    ss["score"] = 0
    ss["rounds"] = 0
    ss["streak"] = 0
    ss["best"] = 0
    ss["last"] = None
    ss["game_seen"] = []
    ss["game_current_pool"] = None


stamp = fetch_stamp()
backup = last_good()
rate_limited = False
failed = False
any_err = None
results = {}

with st.spinner(L["loading"]):
    with ThreadPoolExecutor(max_workers=4) as ex:
        futs = {
            "trending": ex.submit(get_pools, "networks/solana/trending_pools"),
            "new": ex.submit(get_pools, "networks/solana/new_pools"),
            "mcap": ex.submit(get_top_mcap),
            "global": ex.submit(get_global),
        }
        for key, fut in futs.items():
            try:
                data = fut.result()
                if data:
                    backup[key] = data
                results[key] = data
            except Exception as exc:
                msg = api_err_msg(exc)
                if msg == L["rate_err"] and key != "global":
                    rate_limited = True
                if key not in ("mcap", "global"):
                    failed = True
                    any_err = msg
                results[key] = backup.get(key) or []

trending, new, mcap_coins = results["trending"], results["new"], results["mcap"]
global_stats = results.get("global") or {}

if not trending and not new and any_err:
    st.error(any_err)
    st.stop()
elif rate_limited:
    st.caption(L["rate_err"])
elif failed:
    st.caption(L["stale"])


def not_junk(r):
    return r["liq"] >= 5000 and r["vol"] >= 1000


def not_junk_new(r):
    return r["liq"] >= 1000 or r["vol"] >= 500


def api_tag(text):
    if show_api:
        st.caption(f"Source: CoinGecko API · {text}")


def compare_svg(series, colors):
    """series: list of (label, [(ts, close), ...]) -> inline SVG, rebased to 0% at the start."""
    W, H, PL, PR, PT, PB = 600, 250, 46, 12, 12, 24
    lines, lo, hi, t0, t1 = [], 0.0, 0.0, None, None
    for label, pts in series:
        base = pts[0][1]
        if base <= 0:
            continue
        pct = [(t, (c / base - 1) * 100) for t, c in pts]
        lines.append((label, pct))
        lo, hi = min(lo, min(p for _, p in pct)), max(hi, max(p for _, p in pct))
        t0 = pct[0][0] if t0 is None else min(t0, pct[0][0])
        t1 = pct[-1][0] if t1 is None else max(t1, pct[-1][0])
    if not lines or t1 is None or t1 <= t0:
        return ""
    span = (hi - lo) or 1.0
    lo -= span * 0.08
    hi += span * 0.08
    span = hi - lo

    def X(t):
        return PL + (t - t0) / (t1 - t0) * (W - PL - PR)

    def Y(v):
        return PT + (hi - v) / span * (H - PT - PB)

    out = [f'<svg class="cmp-svg" viewBox="0 0 {W} {H}" xmlns="http://www.w3.org/2000/svg" role="img">']
    out.append(f'<rect x="0" y="0" width="{W}" height="{H}" fill="{CARD}" rx="4"/>')
    for v in (hi, (hi + lo) / 2, lo):
        out.append(f'<line x1="{PL}" x2="{W - PR}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" stroke="{CLINE}" stroke-width="1"/>')
        out.append(f'<text x="{PL - 6}" y="{Y(v) + 4:.1f}" text-anchor="end" font-size="11" fill="{CARD_MUTED}">{v:+.0f}%</text>')
    if lo < 0 < hi:
        out.append(f'<line x1="{PL}" x2="{W - PR}" y1="{Y(0):.1f}" y2="{Y(0):.1f}" stroke="{CARD_MUTED}" stroke-width="1" stroke-dasharray="4 4"/>')
    out.append(f'<text x="{PL}" y="{H - 6}" font-size="11" fill="{CARD_MUTED}">{"3 days ago" if lang == "English" else "3 din pehle"}</text>')
    out.append(f'<text x="{W - PR}" y="{H - 6}" text-anchor="end" font-size="11" fill="{CARD_MUTED}">{"now" if lang == "English" else "abhi"}</text>')
    for (label, pct), col in zip(lines, colors):
        pts = " ".join(f"{X(t):.1f},{Y(p):.1f}" for t, p in pct)
        out.append(f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="2.4" stroke-linejoin="round" stroke-linecap="round"/>')
    out.append("</svg>")
    return "".join(out)


def _num(v, f="{:,.0f}"):
    return f.format(v) if v is not None else "-"


def analyst_rows():
    info_map = {}
    for r in list(tr) + list(nw):
        if r.get("token") and r.get("info"):
            info_map[r["token"]] = r["info"]
    seen, out = set(), []
    for r in list(tr) + list(nw):
        key = r.get("pool") or r.get("token")
        if not key or key in seen:
            continue
        seen.add(key)
        item = dict(r)
        if r.get("token") in info_map and not item.get("info"):
            item["info"] = info_map[r["token"]]
        item["danger"] = danger_score(item)
        item["ratio"] = vol_liq_ratio(item)
        item["hrs"] = age_hours(item.get("born") or "")
        out.append(item)
    return out


def kpi_html(rows, total_pools, metrics):
    total = metrics["total"]
    n_high = len(metrics["high_risk"])
    n_thin = len(metrics["thin"])
    pct_high = round(100 * n_high / total) if total else 0
    avg = (sum(danger_score(r) for r in rows) / len(rows)) if rows else 0.0

    if global_stats.get("mcap"):
        gchg = global_stats.get("chg")
        chg_html = ""
        if gchg is not None:
            gclr = POS_CLR if gchg >= 0 else NEG_CLR
            chg_html = f' <span style="color:{gclr};font-size:14px">({gchg:+.1f}%)</span>'
        mcap_val = fmt_compact(global_stats["mcap"]) + chg_html
    else:
        mcap_val = "-"

    def cell(cls, icon, label, value):
        return (
            f'<div class="kpi {cls}"><div class="ic">{icon}</div>'
            f'<div><div class="lbl">{label}</div><div class="val">{value}</div></div></div>'
        )

    return (
        '<div class="kpi-grid">'
        + cell("k1", "🚀", L["mk_cap"], mcap_val)
        + cell("k2", "🔗", L["kpi_tracked"], f"{total_pools} Pools")
        + cell("k3", "💀", L["kpi_danger"], f'{pct_high}% {L["kpi_high"]}')
        + cell("k4", "🚧", L["kpi_thin"], f"{n_thin} Pools")
        + cell("k5", "🚦", L["rc_avg"].replace("Average", "Avg"), f"{avg:.1f} / 10")
        + "</div>"
    )


tr, nw = [], []
tab1, tab_an, tab4, tab2, tab3 = st.tabs(
    [L["digest"], L["analyst"], L["watchlist"], L["game"], L["about"]]
)

with tab1:
    with st.form("search_form", clear_on_submit=False):
        sc1, sc2 = st.columns([5, 1])
        q = sc1.text_input(
            L["search"],
            placeholder="🔍  " + L["search"],
            label_visibility="collapsed",
        ).strip()
        submitted = sc2.form_submit_button(L["search_btn"])

    when = datetime.fromtimestamp(float(stamp), ZoneInfo(zones[zone]))
    st.caption(L["updated"].format(t=f"{when:%H:%M} {zone}"))

    tr_base = [r for r in trending if not hide or not_junk(r)]
    nw_base = [r for r in new if not hide or not_junk_new(r)]
    prefetch_all(tr_base, nw_base)
    tr = enrich_selected_tokens(tr_base, limit=3)
    nw = enrich_selected_tokens(nw_base, limit=2)
    metrics = digest_metrics(tr)

    with guard():
        st.markdown(kpi_html(tr, len(trending) + len(new), metrics), unsafe_allow_html=True)
        api_tag("global, onchain trending_pools, new_pools")

    if submitted:
        st.session_state["search_q"] = q
    sq = st.session_state.get("search_q", "")
    if sq:
        st.subheader(L["results"])
        api_tag("onchain search/pools")
        try:
            found = get_pools("search/pools", sq)
            best = {}
            for r in sorted(found, key=lambda r: r["liq"], reverse=True):
                if not hide or not_junk(r):
                    best.setdefault(r["token"], r)
            show(enrich_selected_tokens(list(best.values()), limit=6), order)
        except Exception as exc:
            st.error(api_err_msg(exc))

    colL, colR = st.columns([2.15, 1], gap="large")

    # ---------------- left: pools ----------------
    with colL:
        st.markdown(
            f'<div class="sec-row"><span class="sec-tag">🔥 {L["trending"]}</span>'
            f'<span class="sec-sub">{L["tagline"]}</span></div>',
            unsafe_allow_html=True,
        )
        api_tag("onchain trending_pools, token info")
        with st.container(key="chips"):
            chip = st.radio(
                "filter",
                range(5),
                format_func=lambda i: L["chips"][i],
                horizontal=True,
                key="chip_pick",
                label_visibility="collapsed",
            )
        show(apply_chip(tr, chip), order)

        st.subheader(L["new"])
        st.caption(L["new_note"])
        api_tag("onchain new_pools")
        show(nw, order)

        st.subheader("Tokenized stocks (xStocks)")
        st.caption(L["stock_note"])
        api_tag("onchain token pools")
        try:
            show(fetch_tokens_parallel(STOCKS))
        except Exception:
            st.caption(L["err"])

        st.subheader(L["top_mcap"])
        st.caption(L["mcap_note"])
        api_tag("coins/markets")
        if mcap_coins:
            with guard():
                render_mcap_table(mcap_coins)
        else:
            st.caption(L["none"])

    # ---------------- right: sidebar boards ----------------
    with colR:
        with guard():
            reality_check(tr, metrics)

        moved = sorted([r for r in tr if r["ch"] is not None], key=lambda r: r["ch"])
        gain = [r for r in reversed(moved) if r["ch"] > 0][:5]
        lose = [r for r in moved if r["ch"] < 0][:5]
        st.markdown(f'<div class="sec-tag">{L["movers"]}</div>', unsafe_allow_html=True)
        for title, rows in ((L["gainers"], gain), (L["losers"], lose)):
            with st.expander(title):
                if not rows:
                    st.caption(L["none"])
                for r in rows:
                    st.markdown(
                        f"<p><b>{display_name(r['name'])}</b> {r['ch']:+.1f}% · Danger {danger_score(r)}/10 ({L[assess(r)]})</p>",
                        unsafe_allow_html=True,
                    )

        with st.container(key="qwl"):
            st.markdown(f'<div class="side-title">{L["qwl"]}</div>', unsafe_allow_html=True)
            with st.form("qwl_form", clear_on_submit=True):
                qc1, qc2 = st.columns([4, 1])
                qmint = qc1.text_input(
                    L["qwl"],
                    placeholder=L["qwl_ph"],
                    label_visibility="collapsed",
                ).strip()
                qsubmit = qc2.form_submit_button(L["wl_add"])
            if qsubmit:
                try_add_mint(qmint)

        with st.container(key="sidegame"):
            st.markdown(
                f'<div class="side-title">{L["rg_t"]}<br>{L["rg_q"]}</div>'
                f'<div style="font-size:12.5px">🎮 {L["rg_go"]}</div>',
                unsafe_allow_html=True,
            )

        top_movers = sorted(moved, key=lambda r: abs(r["ch"]), reverse=True)[:3]
        riskiest = max(tr, key=danger_score) if tr else None

        def plain_why(r):
            rs = danger_reasons(r)
            return rs[0].replace("&#36;", "$") if rs else ""

        en_t = lang == "English"
        snap = (
            f"Digest snapshot ({metrics['total']} pools): {len(metrics['high_risk'])}/{metrics['total']} look very risky, "
            f"{len(metrics['thin'])}/{metrics['total']} trade a lot with little money in the pool."
            if en_t
            else f"Digest snapshot ({metrics['total']} pools): {len(metrics['high_risk'])}/{metrics['total']} bahut risky, "
            f"{len(metrics['thin'])}/{metrics['total']} mein trading bahut hai par pool mein paisa kam."
        )
        t1_lines = [f"1/3 {L['head']}", snap]
        t2_lines = ["2/3 Top 24h movers on Solana:" if en_t else "2/3 Solana ke sabse bade 24h movers:"]
        for r in top_movers:
            nm_txt = str(r["name"] or "").strip() or "?"
            why = plain_why(r)
            t2_lines.append(
                f"- {nm_txt}: {r['ch']:+.1f}% | Danger {danger_score(r)}/10" + (f" | {why}" if why else "")
            )
        t3_lines = ["3/3 " + ("Risk note:" if en_t else "Risk note:")]
        if riskiest:
            r_txt = str(riskiest["name"] or "").strip() or "?"
            why = plain_why(riskiest)
            t3_lines.append(
                (f"Highest danger right now: {r_txt} ({danger_score(riskiest)}/10)" if en_t
                 else f"Abhi sabse zyada danger: {r_txt} ({danger_score(riskiest)}/10)")
                + (f", {why.lower()}." if why else ".")
            )
        t3_lines.append(
            "Check liquidity and authorities before you trade. Data by CoinGecko API (@coingecko_api)."
            if en_t
            else "Trade se pehle liquidity aur authorities check karo. Data by CoinGecko API (@coingecko_api)."
        )
        t3_lines.append(f"Generated by Solana Daily Digest: {APP_URL}")

        thread_text = "\n".join(t1_lines) + "\n\n" + "\n".join(t2_lines) + "\n\n" + "\n".join(t3_lines)
        first_tweet = "\n".join([L["head"], snap, "Data by CoinGecko API (@coingecko_api)"])
        x_url = "https://x.com/intent/post?text=" + quote(first_tweet) + "&url=" + quote(APP_URL)
        with st.expander(L["copy_x"]):
            st.code(thread_text, language=None)
            st.link_button(L["post_x"], x_url)

with tab_an:
    st.subheader(L["an_title"])
    st.caption(L["an_note"])

    if global_stats.get("mcap"):
        gchg = global_stats.get("chg")
        gclr = POS_CLR if (gchg or 0) >= 0 else NEG_CLR
        st.markdown(
            '<div class="rc-grid">'
            f'<div class="rc-card"><div class="rc-num">{fmt_compact(global_stats["mcap"])}</div><div class="rc-lbl">{L["mk_cap"]}</div></div>'
            + (
                f'<div class="rc-card"><div class="rc-num" style="color:{gclr}">{gchg:+.1f}%</div><div class="rc-lbl">{L["mk_chg"]}</div></div>'
                if gchg is not None
                else ""
            )
            + (
                f'<div class="rc-card"><div class="rc-num">{global_stats["btc"]:.1f}%</div><div class="rc-lbl">{L["mk_btc"]}</div></div>'
                if global_stats.get("btc") is not None
                else ""
            )
            + "</div>",
            unsafe_allow_html=True,
        )
        api_tag("global")

    with guard():
        rows_an = analyst_rows()
        min_liq = st.selectbox(L["an_minliq"], [0, 10000, 25000, 75000, 250000], format_func=lambda v: "any" if v == 0 else f"{v:,}+")
        max_dg = st.slider(L["an_maxdanger"], 0, 10, 10)
        sort_i = st.selectbox(L["sort"], range(5), format_func=lambda i: [L["vol"], L["liq"], L["chg24"], L["an_danger"], L["age"]][i], key="an_sort")

        flt = [r for r in rows_an if r["liq"] >= min_liq and r["danger"] <= max_dg]
        keyf = [
            lambda r: r["vol"],
            lambda r: r["liq"],
            lambda r: r["ch"] if r["ch"] is not None else -1e18,
            lambda r: r["danger"],
            lambda r: -r["hrs"],
        ][sort_i]
        flt = sorted(flt, key=keyf, reverse=True)

        if not flt:
            st.caption(L["an_empty"])
        else:
            body = []
            for r in flt:
                ch = r["ch"]
                ch_txt = "-" if ch is None else f"{ch:+.1f}%"
                ch_clr = CARD_MUTED if ch is None else (POS_CLR if ch >= 0 else NEG_CLR)
                dg = r["danger"]
                dg_clr = NEG_CLR if dg >= 6 else MED_CLR if dg >= 3 else POS_CLR
                body.append(
                    "<tr>"
                    f'<td><b>{display_name(r["name"])}</b></td>'
                    f'<td class="num">&#36;{fmt_price(r["price"])}</td>'
                    f'<td class="num" style="color:{ch_clr}">{ch_txt}</td>'
                    f'<td class="num">{fmt_compact(r["liq"])}</td>'
                    f'<td class="num">{fmt_compact(r["vol"])}</td>'
                    f'<td class="num">{r["ratio"]:.1f}x</td>'
                    f'<td class="num">{age(r.get("born") or "")}</td>'
                    f'<td class="num" style="color:{dg_clr};font-weight:700">{dg}/10</td>'
                    "</tr>"
                )
            st.markdown(
                '<div class="an-scroll"><table class="an-table"><thead><tr>'
                f'<th>{L["an_token"]}</th><th class="num">{L["price"]}</th><th class="num">{L["chg24"]}</th>'
                f'<th class="num">{L["liq"]}</th><th class="num">{L["vol"]}</th><th class="num">{L["ratio"]}</th>'
                f'<th class="num">{L["age"]}</th><th class="num">{L["an_danger"]}</th>'
                "</tr></thead><tbody>" + "".join(body) + "</tbody></table></div>",
                unsafe_allow_html=True,
            )
            st.caption(L["an_basic"])
            api_tag("onchain trending_pools, new_pools")

            stamp_txt = datetime.fromtimestamp(float(stamp), timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
            csv_lines = ["token,price_usd,change_24h_pct,liquidity_usd,volume_24h_usd,vol_liq_ratio,pool_age_hours,danger_score,pool,mint,source,fetched_at"]
            for r in flt:
                nm = str(r["name"] or "").replace('"', "'")
                csv_lines.append(
                    f'"{nm}",{r["price"]},{"" if r["ch"] is None else round(r["ch"], 2)},{round(r["liq"], 2)},'
                    f'{round(r["vol"], 2)},{round(r["ratio"], 2)},{round(r["hrs"], 1)},{r["danger"]},'
                    f'{r["pool"]},{r["token"]},Data by CoinGecko API,{stamp_txt}'
                )
            st.download_button(
                L["an_csv"],
                "\n".join(csv_lines),
                file_name="solana_digest_screener.csv",
                mime="text/csv",
                key="an_csv_btn",
            )

    st.subheader(L["cmp_title"])
    with guard():
        pool_rows = [r for r in rows_an if r.get("pool")]
        labels, seen_l = {}, {}
        for r in pool_rows:
            base = str(r["name"] or "?").strip() or "?"
            seen_l[base] = seen_l.get(base, 0) + 1
            lab = base if seen_l[base] == 1 else f"{base} #{seen_l[base]}"
            labels[lab] = r
        opts = list(labels)
        if "cmp_pick" not in st.session_state:
            st.session_state["cmp_pick"] = opts[:3]
        st.session_state["cmp_pick"] = [x for x in st.session_state["cmp_pick"] if x in labels][:3]
        picked = st.multiselect(L["cmp_pick"], opts, key="cmp_pick", max_selections=3)

        if len(picked) < 2:
            st.caption(L["cmp_none"])
        else:
            chosen_rows = enrich_selected_tokens([labels[p] for p in picked], limit=3)
            palette = [NEG_CLR, MED_CLR, "#3fbfe0"]
            series, used = [], []
            with ThreadPoolExecutor(max_workers=3) as ex:
                futs = {p: ex.submit(get_ohlcv, labels[p]["pool"]) for p in picked}
                for p in picked:
                    try:
                        pts = futs[p].result()
                    except Exception:
                        pts = []
                    if len(pts) >= 2:
                        series.append((p, pts))
                        used.append(p)
            svg = compare_svg(series, palette)
            st.caption(L["cmp_chart"])
            if svg:
                legend = "".join(
                    f'<span><i style="background:{palette[i]}"></i>{display_name(p)}</span>' for i, p in enumerate(used)
                )
                st.markdown(f'<div class="legend">{legend}</div>{svg}', unsafe_allow_html=True)
            else:
                st.caption(L["err"])
            api_tag("onchain pool ohlcv, token info")

            move3 = {}
            for p, pts in series:
                move3[p] = (pts[-1][1] / pts[0][1] - 1) * 100 if pts[0][1] > 0 else None

            def cmp_row(label, fn):
                cells = "".join(f'<td class="num">{fn(i, p)}</td>' for i, p in enumerate(picked))
                return f"<tr><td>{label}</td>{cells}</tr>"

            def dg_cell(i, p):
                d = danger_score(chosen_rows[i])
                clr = NEG_CLR if d >= 6 else MED_CLR if d >= 3 else POS_CLR
                return f'<span style="color:{clr};font-weight:700">{d}/10</span>'

            def auth_cell(i, p):
                inf = chosen_rows[i].get("info") or {}
                if "mint_on" not in inf and "freeze_on" not in inf:
                    return "-"
                return ("Mint ON" if inf.get("mint_on") else "Mint OFF") + " / " + ("Freeze ON" if inf.get("freeze_on") else "Freeze OFF")

            def t10_cell(i, p):
                t = (chosen_rows[i].get("info") or {}).get("top10")
                return "-" if t is None else f"{t:.0f}%"

            def gt_cell(i, p):
                g = (chosen_rows[i].get("info") or {}).get("gt")
                return "-" if g is None else f"{g:.0f}/100"

            def mv_cell(i, p):
                m = move3.get(p)
                return "-" if m is None else f"{m:+.1f}%"

            head_cells = "".join(f'<th class="num">{display_name(p)}</th>' for p in picked)
            rows_html = "".join(
                [
                    cmp_row(L["an_danger"], dg_cell),
                    cmp_row(L["liq"], lambda i, p: fmt_compact(labels[p]["liq"])),
                    cmp_row(L["vol"], lambda i, p: fmt_compact(labels[p]["vol"])),
                    cmp_row(L["ratio"], lambda i, p: f'{vol_liq_ratio(labels[p]):.1f}x'),
                    cmp_row(L["age"], lambda i, p: age(labels[p].get("born") or "")),
                    cmp_row(L["chg24"], lambda i, p: "-" if labels[p]["ch"] is None else f'{labels[p]["ch"]:+.1f}%'),
                    cmp_row(L["cmp_move3"], mv_cell),
                    cmp_row(L["top10"], t10_cell),
                    cmp_row(L["cmp_auth"], auth_cell),
                    cmp_row(L["gt"], gt_cell),
                ]
            )
            st.markdown(
                f'<div class="an-scroll"><table class="an-table"><thead><tr><th></th>{head_cells}</tr></thead>'
                f"<tbody>{rows_html}</tbody></table></div>",
                unsafe_allow_html=True,
            )

with tab4:
    st.subheader(L["watchlist"])
    with st.form("wl_form", clear_on_submit=True):
        ic1, ic2 = st.columns([4, 1])
        mint_input = ic1.text_input(
            L["wl_input"],
            placeholder=L["wl_input"],
            label_visibility="collapsed",
        ).strip()
        wl_submit = ic2.form_submit_button(L["wl_add"])
    st.caption(L["wl_hint"])
    if wl_submit:
        try_add_mint(mint_input)

    with st.form("wallet_form", clear_on_submit=True):
        wc1, wc2 = st.columns([4, 1])
        wallet_input = wc1.text_input(
            L["wallet_lbl"],
            placeholder=L["wallet_lbl"],
            label_visibility="collapsed",
        ).strip()
        wallet_submit = wc2.form_submit_button(L["wallet_btn"])
    if wallet_submit:
        if not is_valid_sol_address(wallet_input):
            st.warning(L["wl_invalid"])
        else:
            try:
                w_mints = fetch_wallet_mints(wallet_input)
                if not w_mints:
                    st.info(L["wallet_none"])
                else:
                    for wm in w_mints:
                        if wm not in st.session_state["watchlist"] and len(st.session_state["watchlist"]) < 20:
                            st.session_state["watchlist"].append(wm)
                    st.session_state.pop("_wl_cache_key", None)
                    sync_watchlist_url(st.session_state["watchlist"])
                    st.rerun()
            except Exception:
                st.error(L["wallet_err"])

    wl_mints = list(st.session_state["watchlist"])
    if not wl_mints:
        st.session_state.pop("_wl_cache_key", None)
        st.session_state.pop("_wl_cache_rows", None)
        st.caption(L["wl_empty"])
        if st.button(L["wl_examples"], key="wl_examples_btn"):
            for m in EXAMPLE_MINTS:
                if m not in st.session_state["watchlist"]:
                    st.session_state["watchlist"].append(m)
            st.session_state.pop("_wl_cache_key", None)
            sync_watchlist_url(st.session_state["watchlist"])
            st.rerun()
    else:
        share_url = build_share_url(wl_mints)
        st.caption(L["wl_share"])
        st.code(share_url, language=None)
        st.link_button(L["wl_open"], share_url)

        cache_key = ",".join(wl_mints)
        if st.session_state.get("_wl_cache_key") != cache_key:
            st.session_state["_wl_cache_key"] = cache_key
            st.session_state["_wl_cache_rows"] = fetch_tokens_parallel(wl_mints)

        show(st.session_state.get("_wl_cache_rows") or [], order)
        st.markdown("---")

        if st.button(L["wl_clear"], key="wl_clear_all"):
            st.session_state["watchlist"] = []
            st.session_state.pop("_wl_cache_key", None)
            st.session_state.pop("_wl_cache_rows", None)
            sync_watchlist_url([])
            st.rerun()

        for idx_m, m in enumerate(wl_mints):
            rc1, rc2 = st.columns([5, 1])
            rc1.code(m)
            if rc2.button(L["wl_remove"], key=f"rm_{idx_m}_{m[:8]}"):
                st.session_state["watchlist"] = [x for x in st.session_state["watchlist"] if x != m]
                st.session_state.pop("_wl_cache_key", None)
                st.session_state.pop("_wl_cache_rows", None)
                sync_watchlist_url(st.session_state["watchlist"])
                st.rerun()

with tab2:
    ss = st.session_state
    ss.setdefault("score", 0)
    ss.setdefault("rounds", 0)
    ss.setdefault("streak", 0)
    ss.setdefault("best", 0)
    ss.setdefault("last", None)
    ss.setdefault("game_seen", [])
    ss.setdefault("game_current_pool", None)

    mode = st.radio(
        "Mode",
        ["risk", "pump"],
        format_func=lambda m: L["g_risk"] if m == "risk" else L["g_pump"],
        horizontal=True,
        key="game_mode",
        on_change=reset_game,
        label_visibility="collapsed",
    )
    st.caption(L["g_help_risk"] if mode == "risk" else L["help"])

    sc_col, rst_col = st.columns([4, 1])
    sc_col.write(
        f"{L['score']}: {ss['score']} / {ss['rounds']} · "
        f"{L['g_streak']}: {ss['streak']} · {L['g_best']}: {ss['best']}"
    )
    rst_col.button(L["reset"], key="game_reset_btn", on_click=reset_game)

    if ss["rounds"] >= 5:
        acc = ss["score"] / ss["rounds"]
        rank = L["g_rank"][0] if acc >= 0.8 else L["g_rank"][1] if acc >= 0.5 else L["g_rank"][2]
        st.caption(f"{rank} · {acc * 100:.0f}% {L['g_acc']}")

    last = ss["last"]
    if last:
        r0 = last["row"]
        clr = POS_CLR if last["ok"] else NEG_CLR
        word = L["right"] if last["ok"] else L["wrong"]
        if last["mode"] == "risk":
            d0 = danger_score(r0)
            verdict = L["g_risky"] if d0 >= 5 else L["g_safe"]
            body = (
                f"{display_name(r0['name'])}: Danger {d0}/10 &rarr; <b>{verdict}</b><br>"
                f"<span class='lb'>{' · '.join(danger_reasons(r0))}</span>"
            )
        else:
            c0 = r0.get("ch") or 0.0
            c_clr = POS_CLR if c0 >= 0 else NEG_CLR
            body = f"{display_name(r0['name'])} 24h: <b style='color:{c_clr}'>{c0:+.1f}%</b>"
        st.markdown(
            f'<div class="reality-box"><div class="reality-title" style="color:{clr}">{word}</div>'
            f'<p class="reality-stat">{body}</p></div>',
            unsafe_allow_html=True,
        )

    if mode == "risk":
        seen_t, game_pool = set(), []
        for r in trending + new:
            t = r.get("token")
            if t and t not in seen_t and r["liq"] > 0:
                seen_t.add(t)
                game_pool.append(r)
    else:
        game_pool = [r for r in trending + new if r["ch"] and not_junk(r)]

    if len(game_pool) < 3:
        st.info(L["none"])
    else:
        if mode == "risk":
            chosen = pick_risk_row(game_pool, ss.get("game_seen") or [], ss.get("game_current_pool"))
            if chosen:
                chosen = enrich_selected_tokens([chosen], limit=1)[0]
        else:
            chosen = pick_game_row(game_pool, ss.get("game_seen") or [], ss.get("game_current_pool"))
        if chosen:
            ss["game_current_pool"] = chosen.get("pool")
            st.markdown(card(chosen, game=True), unsafe_allow_html=True)
            b1, b2 = st.columns(2)
            if mode == "risk":
                b1.button(L["g_safe"], key="g_safe_btn", on_click=answer_game, args=("risk", False, chosen))
                b2.button(L["g_risky"], key="g_risky_btn", on_click=answer_game, args=("risk", True, chosen))
            else:
                b1.button("Pump", key="g_pump_btn", on_click=answer_game, args=("pump", True, chosen))
                b2.button("Dump", key="g_dump_btn", on_click=answer_game, args=("pump", False, chosen))

with tab3:
    en_a = lang == "English"

    st.markdown("#### " + ("The problem" if en_a else "Problem kya hai"))
    st.write(
        "New Solana tokens appear every minute, and many are rug pulls. Beginners only see the price. "
        "They don't see that the pool has very little money, or that the creator can still mint more tokens."
        if en_a
        else "Solana pe har minute naye tokens aate hain, aur kaafi rug pull hote hain. Beginners sirf price dekhte hain. "
        "Unhe pata nahi chalta ki pool mein paisa bahut kam hai, ya creator abhi bhi naye tokens bana sakta hai."
    )

    st.markdown("#### " + ("What this app does" if en_a else "Ye app kya karta hai"))
    st.write(
        "It gives every token a Danger Score from 0 to 10 and shows the reasons in plain words, "
        "so you can check a token in a few seconds before you trade."
        if en_a
        else "Ye har token ko 0 se 10 ka Danger Score deta hai aur saaf shabdon mein wajah dikhata hai, "
        "taaki trade se pehle kuch second mein token check kar sako."
    )

        st.markdown("#### " + ("How the Danger Score is built" if en_a else "Danger Score kaise banta hai"))
    score_rows = [
        ("Pool liquidity under 10k / 25k / 75k USD", "2 / 1.5 / 1"),
        ("Pool age under 6h / 24h / 72h", "2 / 1.5 / 1"),
        ("24h volume is 10x / 20x / 40x the liquidity", "1.2 / 2 / 2.5"),
        ("Big 24h price move", "0.6 to 2"),
        ("Mint or Freeze authority is ON", "1"),
        ("Top 10 holders own 60% / 80% or more", "1 / 2"),
    ]
    table_md = "| Check | Points |\n|---|---|\n"
    for chk, pts in score_rows:
        table_md += "| " + chk + " | " + pts + " |\n"
    st.markdown(table_md)
    st.caption(
        "Total is rounded and capped at 10. 0-2 low risk, 3-5 medium, 6-10 high. "
        "Holder data is used when CoinGecko has it for the token."
        if en_a
        else "Total round hota hai aur 10 pe ruk jata hai. 0-2 kam risk, 3-5 medium, 6-10 zyada risk. "
        "Holder data tab use hota hai jab CoinGecko ke paas wo token ke liye ho."
    )

    st.markdown("#### " + ("Where the data comes from" if en_a else "Data kahan se aata hai"))
    st.markdown(
        "- **CoinGecko API (onchain):** `trending_pools`, `new_pools`, `search/pools`, token pools, token info, pool OHLCV\n"
        "- **CoinGecko API:** `coins/markets` for the top 10 Solana coins, `global` for the market strip\n"
        "- **Solana:** pool data, Mint/Freeze authority, holders, wallet tokens (public Solana RPC)"
    )

    st.markdown("#### Limits")
    st.write(
        "The score is a simple rule-based check, not a guarantee and not financial advice. "
        "Mint/Freeze and holder checks run only for the first few tokens in each list, to stay inside API limits."
        if en_a
        else "Score ek simple rule-based check hai, guarantee nahi aur financial advice nahi. "
        "Mint/Freeze aur holder check har list ke pehle kuch tokens par hi chalta hai, taaki API limit na toote."
    )

    st.markdown("#### " + ("Ideas for next" if en_a else "Aage ke ideas"))
    st.markdown(
        "- Holder and authority checks for more tokens\n"
        "- LP lock check\n"
        "- Price alerts on your watchlist"
        if en_a
        else "- Zyada tokens ke liye holder aur authority check\n"
        "- LP lock check\n"
        "- Watchlist pe price alerts"
    )
    st.caption("Built for the Long Tail hackathon by CoinGecko API and Superteam.")

st.markdown(
    '<div class="app-footer">Data by <a href="https://www.coingecko.com/en/api" target="_blank" rel="noopener noreferrer" style="color:inherit">CoinGecko API</a> · Built on Solana</div>',
    unsafe_allow_html=True,
)
st.markdown(f'<div class="app-disc">{safe(L["disclaimer"])}</div>', unsafe_allow_html=True)
