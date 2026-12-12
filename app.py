from concurrent.futures import ThreadPoolExecutor, as_completed
from contextlib import contextmanager
from datetime import datetime, timezone
import html
import logging
import os
import random
import re
import time
from urllib.parse import quote
from zoneinfo import ZoneInfo

import requests
import streamlit as st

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

BG = "#e8e6e1" if is_soft else "#0b0c0e"
FG = "#141416" if is_soft else "#f4f4f5"
CARD = "#f5f4f0" if is_soft else "#14161a"
LINE = "#c4c0b6" if is_soft else "#2a2e35"
MUTED = "#4b4944" if is_soft else "#9ca3af"
PLACEHOLDER = "#6c6962" if is_soft else "#71717a"
ACCENT = "#dc2626" if is_soft else "#ef4444"
ACCENT_ALT = "#1d4ed8" if is_soft else "#38bdf8"
BTN_BG = "#dcd9d0" if is_soft else "#1b1e24"
BTN_FG = "#141416" if is_soft else "#f4f4f5"
CODE_BG = "#e2dfd7" if is_soft else "#1f232a"
POS_CLR = "#15803d" if is_soft else "#4ade80"
NEG_CLR = "#b91c1c" if is_soft else "#f87171"
MED_CLR = "#b45309" if is_soft else "#facc15"
POS_PILL_BG = "rgba(21, 128, 61, 0.14)" if is_soft else "rgba(74, 222, 128, 0.14)"
NEG_PILL_BG = "rgba(185, 28, 28, 0.14)" if is_soft else "rgba(248, 113, 113, 0.16)"
HOVER_BG = "rgba(20, 20, 22, 0.04)" if is_soft else "rgba(255, 255, 255, 0.03)"
GRUNGE_BG = (
    "repeating-linear-gradient(135deg, rgba(220,38,38,0.04) 0px, rgba(220,38,38,0.04) 2px, transparent 2px, transparent 10px)"
    if is_soft
    else "repeating-linear-gradient(135deg, rgba(239,68,68,0.045) 0px, rgba(239,68,68,0.045) 2px, transparent 2px, transparent 11px)"
)

st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@500;600;700&family=Inter:wght@400;500;600;700&display=swap');
:root {{ --primary-color: {ACCENT}; }}

@keyframes fadeSlideUp {{
  from {{ opacity: 0; transform: translateY(8px); }}
  to {{ opacity: 1; transform: translateY(0); }}
}}
@keyframes subtlePulse {{
  0%, 100% {{ box-shadow: 0 0 0 0 rgba(239, 68, 68, 0.25); }}
  50% {{ box-shadow: 0 0 14px 1px rgba(239, 68, 68, 0.18); }}
}}
@keyframes revealDrop {{
  from {{ opacity: 0; transform: translateY(-4px); }}
  to {{ opacity: 1; transform: translateY(0); }}
}}
@keyframes barSweep {{
  from {{ transform: scaleX(0); transform-origin: left; }}
  to {{ transform: scaleX(1); transform-origin: left; }}
}}

.stApp {{
  background-color: {BG};
  background-image: {GRUNGE_BG};
  font-family: 'Inter', sans-serif;
  transition: background-color 0.25s ease, color 0.25s ease;
}}
[data-testid="stHeader"] {{ background: transparent; pointer-events: none; }}
[data-testid="stToolbar"] {{ display: none; }}
.stApp, .stApp p, .stApp span, .stApp label, .stApp h1, .stApp h2, .stApp h3,
.stApp div[data-testid="stCaptionContainer"] {{ color: {FG} !important; }}
.stApp input::placeholder {{ color: {PLACEHOLDER} !important; opacity: 1 !important; }}

.grunge-banner {{
  background: {CARD};
  border: 1px solid {LINE};
  border-left: 4px solid {ACCENT};
  border-radius: 6px;
  padding: 12px 16px;
  margin: 6px 0 12px;
  animation: fadeSlideUp 0.35s ease-out both;
}}
.eyebrow {{
  font-size: 10.5px; letter-spacing: 0.15em; text-transform: uppercase;
  color: {ACCENT} !important; font-weight: 700; margin: 0; line-height: 30px; white-space: nowrap;
}}
.hero {{
  font-family: 'Space Grotesk', sans-serif;
  font-size: clamp(28px, 4.4vw, 44px); line-height: 1.04; font-weight: 700;
  letter-spacing: -0.02em; text-transform: uppercase; margin: 2px 0 4px; color: {FG};
}}
.hero .accent {{
  color: {ACCENT} !important;
  border-bottom: 2px solid {ACCENT};
  padding-bottom: 1px;
}}
.hero-sub {{ font-size: 12.5px; color: {MUTED} !important; margin: 0; line-height: 1.35; }}

.kpi-strip {{
  display: grid; grid-template-columns: repeat(5, minmax(0, 1fr));
  gap: 8px; margin: 8px 0 12px;
  animation: fadeSlideUp 0.4s ease-out both;
}}
.kpi-card {{
  background: {CARD}; border: 1px solid {LINE}; border-top: 2px solid {ACCENT};
  border-radius: 6px; padding: 9px 11px; min-width: 0;
  transition: transform 0.2s ease, border-color 0.2s ease;
}}
.kpi-card:hover {{ transform: translateY(-2px); border-color: {ACCENT}; }}
.kpi-lbl {{
  font-size: 10px; text-transform: uppercase; letter-spacing: 0.06em;
  color: {MUTED} !important; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
}}
.kpi-val {{ font-family: 'Space Grotesk', sans-serif; font-size: 17px; font-weight: 700; line-height: 1.2; color: {FG}; margin-top: 2px; }}
.kpi-sub {{ font-size: 10px; color: {MUTED} !important; margin-top: 2px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}

.sec-hdr {{
  display: flex; align-items: baseline; justify-content: space-between;
  gap: 8px; margin: 14px 0 6px; padding-bottom: 4px; border-bottom: 1px solid {LINE};
}}
.sec-title {{
  font-family: 'Space Grotesk', sans-serif; font-size: 15px; font-weight: 700;
  text-transform: uppercase; letter-spacing: 0.03em; color: {FG}; margin: 0;
}}
.sec-meta {{ font-size: 10.5px; color: {MUTED} !important; }}

.stApp .stButton > button,
.stApp [data-testid="stFormSubmitButton"] > button,
.stApp [data-testid="stDownloadButton"] > button {{
  background: {BTN_BG} !important; border: 1px solid {LINE} !important;
  border-radius: 6px !important; padding: 0 11px !important;
  min-height: 30px !important; height: 30px !important; width: auto !important;
  display: inline-flex !important; align-items: center !important; justify-content: center !important;
  cursor: pointer !important; position: relative !important; z-index: 25 !important;
  transition: transform 0.16s ease, border-color 0.16s ease, background-color 0.16s ease !important;
}}
.stApp .stButton > button:hover,
.stApp [data-testid="stFormSubmitButton"] > button:hover,
.stApp [data-testid="stDownloadButton"] > button:hover {{
  transform: translateY(-1px) !important; border-color: {ACCENT} !important;
}}
.stApp .stButton > button p,
.stApp [data-testid="stFormSubmitButton"] > button p,
.stApp [data-testid="stDownloadButton"] > button p {{
  color: {BTN_FG} !important; font-size: 11.5px !important; font-weight: 600 !important;
  margin: 0 !important; line-height: 1 !important; pointer-events: none !important;
}}

.stApp div[data-baseweb="input"], .stApp input, .stApp div[data-baseweb="select"] > div {{
  background: {CARD} !important; color: {FG} !important; border-color: {LINE} !important;
  border-radius: 6px !important; min-height: 30px !important;
}}
.stApp input {{ font-size: 12px !important; padding-top: 4px !important; padding-bottom: 4px !important; }}
.stApp [data-testid="stForm"] {{
  padding: 6px 8px !important; border-radius: 6px !important;
  background: {CARD} !important; border: 1px solid {LINE} !important;
}}

.stApp [data-testid="stRadio"] > div {{
  background: {BG}; border: 1px solid {LINE}; border-radius: 6px;
  padding: 2px 6px; display: inline-flex; gap: 6px;
}}
.stApp [data-testid="stTabs"] [data-baseweb="tab-list"] {{ gap: 16px; }}
.stApp [data-testid="stTabs"] button {{
  padding-left: 0 !important; padding-right: 0 !important;
  font-family: 'Space Grotesk', sans-serif !important; font-weight: 600 !important;
  text-transform: uppercase !important; font-size: 12px !important; letter-spacing: 0.04em !important;
  transition: color 0.18s ease !important;
}}
.stApp [data-testid="stTabs"] button[aria-selected="true"] {{
  color: {ACCENT} !important; border-bottom-color: {ACCENT} !important;
}}

.reality-box {{
  position: relative; overflow: hidden; background: {CARD}; border: 1px solid {LINE};
  border-top: 3px solid {ACCENT} !important; border-radius: 6px;
  padding: 10px 12px; margin: 6px 0 10px;
  animation: fadeSlideUp 0.35s ease-out both;
}}
.reality-title {{
  font-family: 'Space Grotesk', sans-serif; font-size: 13px; font-weight: 700;
  text-transform: uppercase; letter-spacing: 0.04em; color: {FG}; margin-bottom: 5px;
}}
.reality-stat {{ font-size: 13px; font-weight: 500; color: {FG}; margin: 0; line-height: 1.4; }}

.grid {{
  display: grid; grid-template-columns: repeat(auto-fill, minmax(255px, 1fr)); gap: 9px;
}}
.card, .box {{
  background: {CARD}; border: 1px solid {LINE}; border-radius: 6px; padding: 9px 10px;
  min-width: 0;
  transition: transform 0.2s ease, border-color 0.2s ease, box-shadow 0.2s ease;
}}
.card:hover {{
  transform: translateY(-2px);
  border-color: {ACCENT};
  box-shadow: 0 6px 18px rgba(0, 0, 0, 0.28);
}}
.box {{ margin-bottom: 8px; }}
.top {{ display: flex; align-items: center; gap: 6px; margin-bottom: 4px; }}
.logo {{ width: 20px; height: 20px; border-radius: 4px; object-fit: cover; flex-shrink: 0; }}
.ph {{
  display: flex; align-items: center; justify-content: center;
  background: {LINE}; font-size: 10px; font-weight: 700;
}}
.nm {{
  font-family: 'Space Grotesk', sans-serif; font-weight: 700; font-size: 12.5px;
  flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
}}
.risk-row {{
  display: flex; justify-content: space-between; align-items: center;
  gap: 4px; margin-bottom: 4px; flex-wrap: wrap;
}}
.risk-txt {{ font-size: 10.5px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.03em; }}
.verdict-pill {{
  font-size: 10px; font-weight: 600; padding: 1px 6px; border-radius: 4px;
  background: {BTN_BG}; border: 1px solid {LINE}; white-space: nowrap;
}}
.danger-details {{ margin: 3px 0 5px; }}
.danger-summary {{
  list-style: none; cursor: pointer; display: inline-flex; align-items: center; gap: 4px;
  font-size: 10.5px; font-weight: 700; padding: 2px 7px; border-radius: 4px;
  background: {BTN_BG}; border: 1px solid {LINE}; user-select: none;
  transition: border-color 0.16s ease, transform 0.16s ease;
}}
.danger-summary:hover {{ border-color: {ACCENT}; transform: translateY(-1px); }}
.danger-summary::-webkit-details-marker {{ display: none; }}
.reason-box {{
  margin-top: 4px; padding: 6px 8px; border-radius: 4px;
  background: {BG}; border: 1px solid {LINE}; border-left: 2px solid {ACCENT};
  font-size: 10.5px; line-height: 1.4;
  animation: revealDrop 0.2s ease-out both;
}}
.reason-box ul {{ margin: 3px 0 0 14px; padding: 0; }}
.reason-box li {{ margin-bottom: 2px; }}

.rc-grid {{
  display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 6px; margin-top: 6px;
}}
.rc-card {{
  background: {BG}; border: 1px solid {LINE}; border-radius: 6px; padding: 7px 8px; min-width: 0;
}}
.rc-num {{ font-family: 'Space Grotesk', sans-serif; font-size: 16px; font-weight: 700; line-height: 1.15; }}
.rc-num small {{ font-size: 10.5px; font-weight: 500; opacity: 0.65; margin-left: 2px; }}
.rc-lbl {{ font-size: 10.5px; color: {MUTED} !important; margin: 2px 0 4px; line-height: 1.25; }}
.rc-bar {{ height: 4px; background: {LINE}; border-radius: 2px; overflow: hidden; }}
.rc-bar > div {{ height: 100%; border-radius: 2px; animation: barSweep 0.55s ease-out both; }}
.rc-note {{ font-size: 10.5px; color: {MUTED} !important; margin-top: 6px; }}

.mover-item {{
  display: flex; align-items: center; justify-content: space-between;
  gap: 6px; padding: 4px 0; border-bottom: 1px solid {LINE}; font-size: 11.5px;
  transition: padding-left 0.16s ease;
}}
.mover-item:hover {{ padding-left: 3px; }}
.mover-item:last-child {{ border-bottom: none; }}

.stApp [data-baseweb="select"] > div, .stApp [data-baseweb="select"] > div > div {{
  background: {CARD} !important; color: {FG} !important; border-color: {LINE} !important;
}}
.stApp [data-baseweb="select"] input {{ background: transparent !important; color: {FG} !important; }}
.stApp [data-baseweb="tag"] {{ background: {ACCENT} !important; color: #ffffff !important; }}
.stApp [data-baseweb="tag"] span, .stApp [data-baseweb="tag"] svg {{ color: #ffffff !important; fill: #ffffff !important; }}
[data-baseweb="popover"] [data-baseweb="menu"], [data-baseweb="popover"] ul {{ background: {CARD} !important; }}
[data-baseweb="popover"] li, [data-baseweb="popover"] li * {{ background: {CARD} !important; color: {FG} !important; }}
[data-baseweb="popover"] li:hover, [data-baseweb="popover"] li:hover *,
[data-baseweb="popover"] li[aria-selected="true"], [data-baseweb="popover"] li[aria-selected="true"] * {{
  background: {BTN_BG} !important;
}}
.stApp [data-testid="stMultiSelect"] > div > div {{ background: {CARD} !important; border-color: {LINE} !important; }}
.stApp [data-testid="stMultiSelect"] div > span > span {{ background: {ACCENT} !important; color: #ffffff !important; }}
.stApp [data-testid="stMultiSelect"] div > span > span * {{ color: #ffffff !important; fill: #ffffff !important; }}
.stApp [data-testid="stMultiSelect"] button {{ color: {MUTED} !important; }}
.stApp [data-testid="stMultiSelect"] input {{ background: transparent !important; }}

.an-scroll {{
  overflow-x: auto; background: {CARD}; border: 1px solid {LINE};
  border-radius: 6px; margin: 6px 0;
}}
.an-table, .an-table th, .an-table td {{
  border-left: 0 !important; border-right: 0 !important; border-top: 0 !important;
}}
.an-table {{ width: 100%; min-width: 540px; border-collapse: collapse; font-size: 12px; }}
.an-table th {{
  text-align: left; font-size: 10.5px; font-weight: 600; text-transform: uppercase;
  color: {MUTED} !important; padding: 7px 9px; border-bottom: 1px solid {LINE}; white-space: nowrap;
}}
.an-table td {{ padding: 6px 9px; border-bottom: 1px solid {LINE}; white-space: nowrap; }}
.an-table tr:last-child td {{ border-bottom: none; }}
.an-table tr:hover td {{ background: {HOVER_BG}; }}
.an-table th.num, .an-table td.num {{ text-align: right; }}
.cmp-svg {{ width: 100%; height: auto; display: block; }}
.legend {{ display: flex; flex-wrap: wrap; gap: 10px; font-size: 11px; margin: 4px 0 6px; }}
.legend i {{ display: inline-block; width: 9px; height: 9px; border-radius: 2px; margin-right: 4px; }}

.auth-row {{ display: flex; flex-wrap: wrap; gap: 4px; margin: 4px 0 2px; }}
.auth-tag {{
  font-size: 9.5px; font-weight: 600; padding: 1px 5px; border-radius: 4px;
  border: 1px solid {LINE}; background: {BTN_BG};
}}
.price-row {{ display: flex; justify-content: space-between; align-items: baseline; margin: 2px 0 4px; }}
.price-val {{ font-family: 'Space Grotesk', sans-serif; font-size: 13px; font-weight: 700; color: {FG}; }}
.chg-val {{ font-size: 11px; font-weight: 700; }}
.row {{
  display: flex; justify-content: space-between; align-items: center; gap: 6px;
  font-size: 11px; padding: 0.5px 0; line-height: 1.35;
}}
.row b {{ white-space: nowrap; }}
.lb {{ color: {MUTED} !important; font-size: 10.5px; white-space: nowrap; }}
.card-foot {{
  display: flex; justify-content: space-between; align-items: center;
  flex-wrap: wrap; gap: 4px; margin-top: 6px; padding-top: 5px;
  border-top: 1px solid {LINE}; font-size: 10.5px;
}}
.card-foot summary {{ cursor: pointer; font-size: 10.5px; }}
.links-row {{ display: flex; align-items: center; gap: 6px; flex-wrap: wrap; }}
.mkt-wrap {{ background: {CARD}; border: 1px solid {LINE}; border-radius: 6px; overflow: hidden; }}
.mkt-table {{ width: 100%; border-collapse: collapse; font-size: 12px; }}
.mkt-table th {{
  text-align: left; font-size: 10.5px; font-weight: 600; text-transform: uppercase;
  color: {MUTED} !important; padding: 8px 10px; border-bottom: 1px solid {LINE};
}}
.mkt-table th.num, .mkt-table td.num {{ text-align: right; }}
.mkt-table td {{ padding: 0; border-bottom: 1px solid {LINE}; vertical-align: middle; }}
.mkt-table tr:last-child td {{ border-bottom: none; }}
.mkt-table tr:hover td {{ background: {HOVER_BG}; }}
.mkt-link {{ display: block; padding: 7px 10px; color: inherit !important; text-decoration: none !important; }}
.mkt-coin {{ display: flex; align-items: center; gap: 7px; min-width: 0; }}
.mkt-coin .sym {{ color: {MUTED} !important; font-size: 10.5px; margin-left: 4px; }}
.chg-pill {{ display: inline-block; padding: 1px 6px; border-radius: 4px; font-size: 10.5px; font-weight: 600; }}
.stApp code {{
  background: {CODE_BG}; color: {FG}; border: 1px solid {LINE};
  font-size: 10.5px; word-break: break-all; user-select: all; border-radius: 4px;
}}
.stApp a.chart {{ font-size: 10.5px; color: {ACCENT_ALT} !important; text-decoration: none; font-weight: 600; }}
.stApp a.chart:hover {{ text-decoration: underline; }}
.stApp a.ext-link {{ font-size: 10.5px; color: {MUTED} !important; text-decoration: none; }}
.stApp a.ext-link:hover {{ color: {FG} !important; text-decoration: underline; }}
.stApp .block-container {{
  padding-top: 0.75rem !important; max-width: 100% !important;
  padding-left: 1.5rem !important; padding-right: 1.5rem !important;
}}

.stApp [data-testid="stHorizontalBlock"] {{
  display: flex !important; flex-direction: row !important; flex-wrap: nowrap !important;
  justify-content: space-between !important; align-items: flex-start !important;
  gap: 8px !important; margin-bottom: 6px !important;
  position: relative !important; z-index: 20 !important; pointer-events: auto !important;
}}
.stApp [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] {{
  min-width: 0 !important;
}}
.stApp [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:first-child {{
  flex: 1 1 auto !important; min-width: 0 !important;
  display: flex !important; flex-direction: column !important; align-items: stretch !important;
}}

.stApp [data-testid="stPopover"] > div,
.stApp [data-testid="stPopover"] > div > button {{
  width: 32px !important; min-width: 32px !important; max-width: 32px !important;
  height: 30px !important; min-height: 30px !important; max-height: 30px !important;
  background: {BTN_BG} !important; border: 1px solid {LINE} !important;
  border-radius: 6px !important; padding: 0 !important;
  display: inline-flex !important; align-items: center !important; justify-content: center !important;
  animation: subtlePulse 3.5s infinite;
}}
.stApp [data-testid="stPopover"] > div > button p {{
  display: inline-block !important; color: {BTN_FG} !important;
  font-size: 14px !important; font-weight: 700 !important; line-height: 1 !important; margin: 0 !important;
}}
.stApp [data-testid="stPopover"] > div > button [data-testid="stIconMaterial"],
.stApp [data-testid="stPopover"] > div > button svg {{ display: none !important; }}
[data-testid="stPopoverBody"] {{
  background: {CARD} !important; border: 1px solid {LINE} !important;
  border-radius: 6px !important; width: 190px !important; min-width: 190px !important; max-width: 190px !important;
  padding: 5px 7px !important; box-shadow: 0 8px 20px rgba(0, 0, 0, 0.45) !important;
  animation: revealDrop 0.18s ease-out both;
}}
[data-testid="stPopoverBody"] p, [data-testid="stPopoverBody"] label {{
  color: {FG} !important; font-size: 10.5px !important;
}}
[data-testid="stPopoverBody"] div[data-baseweb="select"] > div {{
  min-height: 26px !important; height: 26px !important; font-size: 10.5px !important;
}}
[data-testid="stPopoverBody"] .stButton > button {{
  min-height: 24px !important; height: 24px !important; padding: 0 8px !important;
}}

.stApp [data-testid="stExpander"] details,
.stApp [data-testid="stExpander"] summary {{
  background: {CARD} !important; border-color: {LINE}; border-radius: 6px;
}}
.app-footer {{
  text-align: center; color: {MUTED} !important; font-size: 12px;
  margin: 28px 0 4px; padding-top: 12px; border-top: 1px solid {LINE};
}}
.app-disc {{
  text-align: center; color: {MUTED} !important; font-size: 10.5px; margin-bottom: 14px;
}}

@media (max-width: 900px) {{
  .stApp .block-container {{ padding-left: 0.75rem !important; padding-right: 0.75rem !important; }}
  .kpi-strip {{ grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 6px; }}
  .stApp [data-testid="stHorizontalBlock"] {{
    flex-wrap: wrap !important;
  }}
}}

@media (max-width: 640px) {{
  .eyebrow {{ font-size: 9.5px; letter-spacing: 0.08em; }}
  .grid {{ grid-template-columns: repeat(2, minmax(0, 1fr)) !important; gap: 7px !important; }}
  .rc-grid {{ grid-template-columns: repeat(2, minmax(0, 1fr)) !important; }}
  .card {{ padding: 8px !important; }}
  .nm {{ font-size: 11.5px; }}
  .row {{ font-size: 10px; gap: 3px; }}
  .lb {{ font-size: 9.5px; }}
  .card-foot {{ flex-direction: column; align-items: flex-start; gap: 3px; }}
  .hide-sm {{ display: none; }}
  .mkt-table th {{ padding: 7px 6px; font-size: 11px; }}
  .mkt-link {{ padding: 7px 6px; font-size: 11px; }}
}}
</style>
""", unsafe_allow_html=True)

T = {
    "English": {
        "digest": "Digest", "game": "Game", "about": "About",
        "subtitle": "Solana token analytics with danger scores, authority checks, and 24h pool health.",
        "gainers": "Top gainers", "losers": "Top losers", "hot_risk": "Risky tokens with heavy trading",
        "copy_x": "Copy X thread", "trending": "Trending tokens", "new": "New tokens",
        "new_note": "New tokens carry high risk and can drop fast. Always do your own checks before trading.",
        "top_mcap": "Top 10 Solana ecosystem coins",
        "mcap_note": "Click any coin to open price and trade details on CoinGecko.",
        "coin": "Coin", "mcap": "Market cap", "last7": "Last 7d",
        "watchlist": "Watchlist", "wl_input": "Paste Solana token mint address",
        "wl_add": "Add", "wl_remove": "Remove", "wl_clear": "Clear all", "wl_empty": "No tokens in watchlist yet.",
        "wl_full": "Watchlist limit is 20 tokens.",
        "wl_added": "Added to watchlist.", "wl_exists": "Already in watchlist.", "wl_invalid": "Enter a valid Solana address.",
        "wl_share": "Shareable watchlist URL",
        "wl_open": "Open share link",
        "wallet_lbl": "Or load tokens from a Solana wallet address",
        "wallet_btn": "Load wallet", "wallet_none": "No priced tokens found in this wallet.",
        "results": "Search results", "clear_search": "Clear", "search_btn": "Search",
        "sort": "Sort by",
        "sorts": ["Default", "Volume", "Liquidity", "24h change", "Newest", "Danger score"],
        "price": "Price", "chg24": "24h", "liq": "Liquidity", "vol": "Volume 24h",
        "ratio": "Vol/Liq 24h", "age": "Pool age", "ca": "Contract", "chart": "Chart",
        "low": "Low risk", "medium": "Medium risk", "high": "High risk",
        "take_low": "Safer profile", "take_med": "Watch closely", "take_high": "High rug risk",
        "hide": "Hide junk tokens", "search": "Search any Solana token...",
        "refresh": "Refresh", "refreshed": "Cache refreshed.",
        "updated": "Updated {t} · 10m cache",
        "none": "No token found.", "head": "Solana daily market pulse:",
        "disclaimer": "Just for market info. Risk tags and danger scores are basic checks, not financial advice.",
        "nokey": "API key is not set.", "err": "Could not load data. Try again in a minute.",
        "rate_err": "Rate limit reached. Showing last cached data.",
        "help": "Did this token go up or down in the last 24 hours?",
        "right": "Right!", "wrong": "Wrong.", "score": "Score", "reset": "Reset",
        "info": "Danger Score (0-10) scales with pool liquidity, pool age, Vol/Liq ratio, and 24h price swing.",
    },
    "Hinglish": {
        "digest": "Digest", "game": "Game", "about": "About",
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
        "results": "Search results", "clear_search": "Clear", "search_btn": "Search",
        "sort": "Sort karo",
        "sorts": ["Default", "Volume", "Liquidity", "24h change", "Sabse naye", "Danger score"],
        "price": "Price", "chg24": "24h", "liq": "Liquidity", "vol": "Volume 24h",
        "ratio": "Vol/Liq 24h", "age": "Pool age", "ca": "Contract", "chart": "Chart",
        "low": "Kam risk", "medium": "Medium risk", "high": "Zyada risk",
        "take_low": "Thoda safer", "take_med": "Dhyan se dekho", "take_high": "High risk",
        "hide": "Kachra tokens chhupao", "search": "Koi bhi Solana token search karo...",
        "refresh": "Refresh", "refreshed": "Cache refresh ho gaya.",
        "updated": "{t} pe update hua · 10m cache",
        "none": "Koi token nahi mila.", "head": "Solana aaj ka market pulse:",
        "disclaimer": "Sirf market info ke liye. Risk tags aur danger scores basic checks hain, financial advice nahi.",
        "nokey": "API key set nahi hai.", "err": "Data load nahi hua. Ek minute baad try karo.",
        "rate_err": "API limit hit hui hai. Purana cached data dikhaya ja raha hai.",
        "help": "Pichhle 24 ghante mein ye token upar gaya ya neeche?",
        "right": "Sahi!", "wrong": "Galat.", "score": "Score", "reset": "Reset",
        "info": "Danger Score (0-10) liquidity, pool age, Vol/Liq ratio aur 24h move ke hisaab se badhta hai.",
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
    "an_title": "Analyst screener",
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
    "rc_risky": "Look very risky" if lang == "English" else "Bahut risky lagte hain",
    "rc_thin": "Little money in pool" if lang == "English" else "Pool mein paisa kam",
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
        "RPC rate-limited or busy right now. Try again in a minute."
        if lang == "English"
        else "RPC abhi busy ya rate-limited hai. Ek minute baad try karo."
    ),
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


if "watchlist" not in st.session_state:
    raw_wl = st.query_params.get("wl", "")
    _wl_init = []
    for _m in str(raw_wl).split(","):
        _m = _m.strip()
        if is_valid_sol_address(_m) and _m not in _wl_init:
            _wl_init.append(_m)
    st.session_state["watchlist"] = _wl_init[:20]

hdr_l, hdr_theme, hdr_menu = st.columns([6, 1, 1])

with hdr_l:
    st.markdown('<div class="eyebrow">DATA BY COINGECKO API</div>', unsafe_allow_html=True)

with hdr_theme:
    st.button("Theme", key="theme_btn", on_click=toggle_theme)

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
            get_global.clear()
            get_stocks_batch.clear()
            fetch_stamp.clear()
            for k in ("_wl_cache_key", "_wl_cache_rows", "game_enriched_pool", "game_enriched_key"):
                st.session_state.pop(k, None)
            st.toast(L["refreshed"])

        st.button(L["refresh"], on_click=do_refresh)

st.markdown(
    '<div class="grunge-banner">'
    '<div class="hero">Solana <span class="accent">Daily digest</span></div>'
    f'<p class="hero-sub">{html.escape(L["subtitle"])}</p>'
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


def fetch_token_best_pool(mint):
    try:
        rows = get_pools(f"networks/solana/tokens/{mint}/pools")
    except Exception:
        return None
    mine = [r for r in rows if r["token"] == mint]
    return max(mine, key=lambda r: r["liq"]) if mine else (rows[0] if rows else None)


@st.cache_data(ttl=600, show_spinner=False)
def get_stocks_batch(mints):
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


def prefetch_all(tr_rows, nw_rows):
    jobs = []
    for r in tr_rows[:3] + nw_rows[:2]:
        if r.get("token"):
            jobs.append((get_token_info, r["token"]))
    for r in tr_rows[:4]:
        if r.get("pool"):
            jobs.append((from_peak, r["pool"]))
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


def takeaway_label(lv):
    if lv == "high":
        return L["take_high"]
    if lv == "medium":
        return L["take_med"]
    return L["take_low"]


def danger_reasons_simple(r):
    liq = r.get("liq") or 0.0
    hrs = age_hours(r.get("born") or "")
    ratio = vol_liq_ratio(r)
    ch = r.get("ch") or 0.0
    info = r.get("info") or {}
    reasons = []

    if liq < 10000:
        reasons.append(f"Very low money in pool (${liq:,.0f}). Price can jump or crash easily.")
    elif liq < 25000:
        reasons.append(f"Low money in pool (${liq:,.0f}). Small trades move price a lot.")
    elif liq < 75000:
        reasons.append(f"Moderate pool money (${liq:,.0f}).")

    if hrs < 6:
        reasons.append("Pool is less than 6 hours old. Very early and untested.")
    elif hrs < 24:
        reasons.append("Pool is less than 1 day old.")
    elif hrs < 72:
        reasons.append("Pool is under 3 days old.")

    if ratio >= 20:
        reasons.append(f"Trading volume is {ratio:.0f}x higher than pool money. Often short-term hype.")
    elif ratio >= 10:
        reasons.append(f"Trading volume is {ratio:.0f}x higher than pool money.")

    if ch <= -50:
        reasons.append(f"Price dropped {abs(ch):.0f}% in 24 hours.")
    elif abs(ch) >= 150:
        reasons.append(f"Huge 24h price swing ({ch:+.0f}%).")
    elif abs(ch) >= 60:
        reasons.append(f"Big 24h price move ({ch:+.0f}%).")

    if info.get("mint_on"):
        reasons.append("Creator can still mint more tokens (Mint authority is ON).")
    if info.get("freeze_on"):
        reasons.append("Creator can freeze token transfers (Freeze authority is ON).")

    top10 = info.get("top10")
    if top10 is not None and top10 >= 60:
        reasons.append(f"Top 10 wallets hold {top10:.0f}% of supply.")

    if not reasons:
        reasons.append("Pool has decent liquidity, age, and steady trading compared to risky tokens.")
    return reasons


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

    title_lbl = "Reality check" if en else "Asli haal"
    total = metrics["total"]

    def metric_card(num, den_txt, label, ratio, color):
        pct = max(0, min(100, round(ratio * 100)))
        return (
            '<div class="rc-card">'
            f'<div class="rc-num" style="color:{color}">{num}<small>{den_txt}</small></div>'
            f'<div class="rc-lbl">{label}</div>'
            f'<div class="rc-bar"><div style="width:{pct}%;background:{color}"></div></div>'
            '</div>'
        )

    def level_clr(ratio):
        return NEG_CLR if ratio >= 0.5 else MED_CLR if ratio >= 0.25 else POS_CLR

    cards = []
    if falls:
        ratio = bad / len(falls)
        cards.append(metric_card(bad, f"/{len(falls)}", L["rc_fell"], ratio, level_clr(ratio)))
    n_high = len(metrics["high_risk"])
    n_thin = len(metrics["thin"])
    if total:
        cards.append(metric_card(n_high, f"/{total}", L["rc_risky"], n_high / total, level_clr(n_high / total)))
        cards.append(metric_card(n_thin, f"/{total}", L["rc_thin"], n_thin / total, level_clr(n_thin / total)))
        avg = sum(danger_score(r) for r in rows) / len(rows)
        avg_clr = NEG_CLR if avg >= 6 else MED_CLR if avg >= 3 else POS_CLR
        cards.append(metric_card(f"{avg:.1f}", "/10", L["rc_avg"], avg / 10, avg_clr))

    st.markdown(
        f'<div class="reality-box">'
        f'<div class="reality-title">{title_lbl}</div>'
        f'<div class="rc-grid">{"".join(cards)}</div>'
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
        return f"{mins}m"
    if mins < 1440:
        return f"{mins // 60}h"
    return f"{mins // 1440}d"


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
    w, h = 72, 20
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

    out = f'<div class="card"><div class="top">{logo}<div class="nm">{nm_esc}</div></div>'
    if not game:
        lv = assess(r)
        d_sc = danger_score(r)
        risk_color = {"low": POS_CLR, "medium": MED_CLR, "high": NEG_CLR}[lv]
        reasons_items = "".join(
            f"<li>{html.escape(item).replace('$', '&#36;')}</li>" for item in danger_reasons_simple(r)
        )
        out += (
            f'<div class="risk-row">'
            f'<span class="risk-txt" style="color:{risk_color}">{L[lv]}</span>'
            f'<span class="verdict-pill">{takeaway_label(lv)}</span>'
            f'</div>'
            f'<details class="danger-details">'
            f'<summary class="danger-summary" style="color:{risk_color}">Danger {d_sc}/10</summary>'
            f'<div class="reason-box"><b>Why {d_sc}/10?</b><ul>{reasons_items}</ul></div>'
            f'</details>'
        )

    ch = r["ch"]
    if game or ch is None:
        out += line(L["price"], "&#36;" + fmt_price(r["price"]))
    else:
        chg_color = POS_CLR if ch >= 0 else NEG_CLR
        out += (
            f'<div class="price-row">'
            f'<span class="price-val">&#36;{fmt_price(r["price"])}</span>'
            f'<span class="chg-val" style="color:{chg_color}">{ch:+.1f}%</span>'
            f'</div>'
        )

    out += line(L["liq"], "&#36;" + f"{r['liq']:,.0f}")
    out += line(L["vol"], "&#36;" + f"{r['vol']:,.0f}")

    ratio = vol_liq_ratio(r)
    ratio_lbl = f"{ratio:.1f}x" + (" · Thin" if ratio > 10 else "")
    ratio_clr = MED_CLR if ratio > 10 else None
    out += line(L["ratio"], ratio_lbl, ratio_clr)
    out += line(L["age"], age(r["born"]))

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
    W, H, PL, PR, PT, PB = 600, 240, 46, 12, 12, 24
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
    for v in (hi, (hi + lo) / 2, lo):
        out.append(f'<line x1="{PL}" x2="{W - PR}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" stroke="{LINE}" stroke-width="1"/>')
        out.append(f'<text x="{PL - 6}" y="{Y(v) + 4:.1f}" text-anchor="end" font-size="11" fill="{MUTED}">{v:+.0f}%</text>')
    if lo < 0 < hi:
        out.append(f'<line x1="{PL}" x2="{W - PR}" y1="{Y(0):.1f}" y2="{Y(0):.1f}" stroke="{MUTED}" stroke-width="1" stroke-dasharray="4 4"/>')
    out.append(f'<text x="{PL}" y="{H - 6}" font-size="11" fill="{MUTED}">{"3 days ago" if lang == "English" else "3 din pehle"}</text>')
    out.append(f'<text x="{W - PR}" y="{H - 6}" text-anchor="end" font-size="11" fill="{MUTED}">{"now" if lang == "English" else "abhi"}</text>')
    for (label, pct), col in zip(lines, colors):
        pts = " ".join(f"{X(t):.1f},{Y(p):.1f}" for t, p in pct)
        out.append(f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>')
    out.append("</svg>")
    return "".join(out)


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


tr_base = [r for r in trending if not hide or not_junk(r)]
nw_base = [r for r in new if not hide or not_junk_new(r)]
prefetch_all(tr_base, nw_base)
tr = enrich_selected_tokens(tr_base, limit=3)
nw = enrich_selected_tokens(nw_base, limit=2)
metrics = digest_metrics(tr)

when = datetime.fromtimestamp(float(stamp), ZoneInfo(zones[zone]))
avg_d = (sum(danger_score(r) for r in tr) / len(tr)) if tr else 0.0
high_pct = ((len(metrics["high_risk"]) / len(tr)) * 100) if tr else 0.0
mcap_val = fmt_compact(global_stats.get("mcap") or 0) if global_stats.get("mcap") else "-"
gchg_val = global_stats.get("chg")
gchg_txt = f"{gchg_val:+.1f}%" if gchg_val is not None else "24h live"

st.markdown(
    '<div class="kpi-strip">'
    f'<div class="kpi-card"><div class="kpi-lbl">{L["mk_cap"]}</div><div class="kpi-val">{mcap_val}</div><div class="kpi-sub">{gchg_txt}</div></div>'
    f'<div class="kpi-card"><div class="kpi-lbl">Tracked pools</div><div class="kpi-val">{len(tr)}</div><div class="kpi-sub">{L["updated"].format(t=f"{when:%H:%M} {zone}")}</div></div>'
    f'<div class="kpi-card"><div class="kpi-lbl">{L["rc_risky"]}</div><div class="kpi-val" style="color:{NEG_CLR if high_pct >= 40 else MED_CLR}">{high_pct:.0f}%</div><div class="kpi-sub">{len(metrics["high_risk"])}/{len(tr) or 1}</div></div>'
    f'<div class="kpi-card"><div class="kpi-lbl">{L["rc_thin"]}</div><div class="kpi-val" style="color:{MED_CLR}">{len(metrics["thin"])}</div><div class="kpi-sub">Vol/Liq &gt; 10x</div></div>'
    f'<div class="kpi-card"><div class="kpi-lbl">{L["rc_avg"]}</div><div class="kpi-val" style="color:{NEG_CLR if avg_d >= 6 else MED_CLR if avg_d >= 3 else POS_CLR}">{avg_d:.1f}/10</div><div class="kpi-sub">0 to 10 scale</div></div>'
    '</div>',
    unsafe_allow_html=True,
)

tab1, tab_an, tab4, tab2, tab3 = st.tabs(
    [L["digest"], L["analyst"], L["watchlist"], L["game"], L["about"]]
)

with tab1:
    with st.form("search_form", clear_on_submit=False):
        sc1, sc2, sc3 = st.columns([7, 1, 1])
        q = sc1.text_input(
            L["search"],
            placeholder=L["search"],
            label_visibility="collapsed",
        ).strip()
        submitted = sc2.form_submit_button(L["search_btn"])
        cleared = sc3.form_submit_button(L["clear_search"])

    if submitted:
        st.session_state["search_q"] = q
        st.rerun()
    if cleared:
        st.session_state["search_q"] = ""
        st.rerun()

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

    main_col, side_col = st.columns([2.2, 1], gap="medium")

    moved = sorted([r for r in tr if r["ch"] is not None], key=lambda r: r["ch"])
    gain = [r for r in reversed(moved) if r["ch"] > 0][:5]
    lose = [r for r in moved if r["ch"] < 0][:5]

    with main_col:
        st.markdown(
            f'<div class="sec-hdr"><h3 class="sec-title">{L["trending"]}</h3><span class="sec-meta">{len(tr)} tokens</span></div>',
            unsafe_allow_html=True,
        )
        api_tag("onchain trending_pools, token info")
        show(tr, order)

        st.markdown(
            f'<div class="sec-hdr"><h3 class="sec-title">{L["new"]}</h3><span class="sec-meta">{len(nw)} tokens</span></div>',
            unsafe_allow_html=True,
        )
        st.caption(L["new_note"])
        api_tag("onchain new_pools")
        show(nw, order)

        st.markdown(
            '<div class="sec-hdr"><h3 class="sec-title">Tokenized stocks (xStocks)</h3><span class="sec-meta">Solana</span></div>',
            unsafe_allow_html=True,
        )
        st.caption(L["stock_note"])
        api_tag("onchain token pools")
        try:
            show(get_stocks_batch(tuple(STOCKS)))
        except Exception:
            st.caption(L["err"])

        st.markdown(
            f'<div class="sec-hdr"><h3 class="sec-title">{L["top_mcap"]}</h3><span class="sec-meta">CoinGecko</span></div>',
            unsafe_allow_html=True,
        )
        st.caption(L["mcap_note"])
        api_tag("coins/markets")
        if mcap_coins:
            with guard():
                render_mcap_table(mcap_coins)
        else:
            st.caption(L["none"])

    with side_col:
        with guard():
            reality_check(tr, metrics)

        movers_html = ['<div class="box"><div class="reality-title">24h Movers</div>']
        for label_m, m_rows, is_gain in ((L["gainers"], gain, True), (L["losers"], lose, False)):
            movers_html.append(f'<div style="font-size:11px;font-weight:700;text-transform:uppercase;margin:6px 0 3px;">{label_m}</div>')
            if not m_rows:
                movers_html.append(f'<div class="lb">{L["none"]}</div>')
            for r in m_rows[:3]:
                c_val = r["ch"] or 0.0
                c_clr = POS_CLR if is_gain else NEG_CLR
                movers_html.append(
                    f'<div class="mover-item">'
                    f'<span><b>{display_name(r["name"])}</b> · <span class="lb">D {danger_score(r)}/10</span></span>'
                    f'<b style="color:{c_clr}">{c_val:+.1f}%</b>'
                    f'</div>'
                )
        movers_html.append("</div>")
        st.markdown("".join(movers_html), unsafe_allow_html=True)

        top_movers = sorted(moved, key=lambda r: abs(r["ch"]), reverse=True)[:3]
        riskiest = max(tr, key=danger_score) if tr else None

        def plain_why(r):
            rs = danger_reasons_simple(r)
            return rs[0] if rs else ""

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
                + (f", {why.lower()}" if why else "")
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
                ch_clr = MUTED if ch is None else (POS_CLR if ch >= 0 else NEG_CLR)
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
                    f'<td class="num" style="color:{dg_clr};font-weight:600">{dg}/10</td>'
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
            by_label = {p: chosen_rows[idx] for idx, p in enumerate(picked)}
            palette = [ACCENT, ACCENT_ALT, MED_CLR]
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
                cells = "".join(f'<td class="num">{fn(p)}</td>' for p in picked)
                return f"<tr><td>{label}</td>{cells}</tr>"

            def dg_cell(p):
                d = danger_score(by_label.get(p) or labels[p])
                clr = NEG_CLR if d >= 6 else MED_CLR if d >= 3 else POS_CLR
                return f'<span style="color:{clr};font-weight:600">{d}/10</span>'

            def auth_cell(p):
                inf = (by_label.get(p) or {}).get("info") or {}
                if "mint_on" not in inf and "freeze_on" not in inf:
                    return "-"
                return ("Mint ON" if inf.get("mint_on") else "Mint OFF") + " / " + ("Freeze ON" if inf.get("freeze_on") else "Freeze OFF")

            def t10_cell(p):
                t = ((by_label.get(p) or {}).get("info") or {}).get("top10")
                return "-" if t is None else f"{t:.0f}%"

            def gt_cell(p):
                g = ((by_label.get(p) or {}).get("info") or {}).get("gt")
                return "-" if g is None else f"{g:.0f}/100"

            def mv_cell(p):
                m = move3.get(p)
                return "-" if m is None else f"{m:+.1f}%"

            head_cells = "".join(f'<th class="num">{display_name(p)}</th>' for p in picked)
            rows_html = "".join(
                [
                    cmp_row(L["an_danger"], dg_cell),
                    cmp_row(L["liq"], lambda p: fmt_compact(labels[p]["liq"])),
                    cmp_row(L["vol"], lambda p: fmt_compact(labels[p]["vol"])),
                    cmp_row(L["ratio"], lambda p: f'{vol_liq_ratio(labels[p]):.1f}x'),
                    cmp_row(L["age"], lambda p: age(labels[p].get("born") or "")),
                    cmp_row(L["chg24"], lambda p: "-" if labels[p]["ch"] is None else f'{labels[p]["ch"]:+.1f}%'),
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
        ic1, ic2 = st.columns([5, 1])
        mint_input = ic1.text_input(
            L["wl_input"],
            placeholder=L["wl_input"],
            label_visibility="collapsed",
        ).strip()
        wl_submit = ic2.form_submit_button(L["wl_add"])
    st.caption(L["wl_hint"])
    if wl_submit:
        if not is_valid_sol_address(mint_input):
            st.warning(L["wl_invalid"])
        elif mint_input in st.session_state["watchlist"]:
            st.info(L["wl_exists"])
        elif len(st.session_state["watchlist"]) >= 20:
            st.warning(L["wl_full"])
        else:
            st.session_state["watchlist"].append(mint_input)
            st.session_state.pop("_wl_cache_key", None)
            sync_watchlist_url(st.session_state["watchlist"])
            st.rerun()

    with st.form("wallet_form", clear_on_submit=True):
        wc1, wc2 = st.columns([5, 1])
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
            st.session_state["_wl_cache_rows"] = get_stocks_batch(tuple(wl_mints))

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
                f"<span class='lb'>{' · '.join(danger_reasons_simple(r0))}</span>"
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
                tok_key = chosen.get("token") or chosen.get("pool")
                if ss.get("game_enriched_key") != tok_key:
                    chosen = enrich_selected_tokens([chosen], limit=1)[0]
                    ss["game_enriched_key"] = tok_key
                    ss["game_enriched_row"] = chosen
                else:
                    chosen = ss.get("game_enriched_row") or chosen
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
    st.markdown(
        "| Check | Points |\n|---|---|\n"
        "| Pool liquidity under 10k / 25k / 75k USD | 2 / 1.5 / 1 |\n"
        "| Pool age under 6h / 24h / 72h | 2 / 1.5 / 1 |\n"
        "| 24h volume is 10x / 20x / 40x the liquidity | 1.2 / 2 / 2.5 |\n"
        "| Big 24h price move | 0.6 to 2 |\n"
        "| Mint or Freeze authority is ON | 1 |\n"
        "| Top 10 holders own 60% / 80% or more | 1 / 2 |"
    )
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

    st.markdown("#### " + ("Limits" if en_a else "Limits"))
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
