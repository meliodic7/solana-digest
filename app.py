from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
import html
import os
import random
import re
import time
from zoneinfo import ZoneInfo

import requests
import streamlit as st

PRO_ONCHAIN_API = "https://pro-api.coingecko.com/api/v3/onchain"
PRO_COINS_API = "https://pro-api.coingecko.com/api/v3"
DEMO_ONCHAIN_API = "https://api.coingecko.com/api/v3/onchain"
DEMO_COINS_API = "https://api.coingecko.com/api/v3"

APP_URL = "https://solana-digest.streamlit.app"
BASE58_RE = re.compile(r"^[1-9A-HJ-NP-Za-km-z]{32,44}$")

try:
    KEY = str(st.secrets.get("COINGECKO_API_KEY", "")).strip()
except Exception:
    KEY = ""

if not KEY:
    KEY = str(os.environ.get("COINGECKO_API_KEY", "")).strip()

st.set_page_config(page_title="Solana Daily Digest", layout="wide")

st.session_state.setdefault("lang", "English")
st.session_state.setdefault("theme", "Dark")
st.session_state.setdefault("last_fetched_at", time.time())
st.session_state.setdefault("game_score", 0)
st.session_state.setdefault("game_round", 0)
st.session_state.setdefault("game_feedback", None)
st.session_state.setdefault("wallet_tokens", [])

lang = st.session_state["lang"]
theme = st.session_state["theme"]


def toggle_theme():
    st.session_state["theme"] = "Soft" if st.session_state["theme"] == "Dark" else "Dark"


is_soft = theme == "Soft"

BG = "#f4f3ef" if is_soft else "#08090a"
FG = "#18181b" if is_soft else "#f3f4f6"
CARD = "#fbfaf8" if is_soft else "#111316"
LINE = "#d6d3c9" if is_soft else "#22252a"
MUTED = "#57534e" if is_soft else "#7c828a"
PLACEHOLDER = "#78716c" if is_soft else "#6b7280"
ACCENT = "#2563eb" if is_soft else "#34d399"
BTN_BG = "#e7e5dd" if is_soft else "#14171b"
BTN_FG = "#18181b" if is_soft else "#f3f4f6"
CODE_BG = "#efede6" if is_soft else "#181b20"
POS_CLR = "#15803d" if is_soft else "#34d399"
NEG_CLR = "#b91c1c" if is_soft else "#ef4444"
MED_CLR = "#b45309" if is_soft else "#eab308"
POS_PILL_BG = "rgba(21, 128, 61, 0.12)" if is_soft else "rgba(52, 211, 153, 0.12)"
NEG_PILL_BG = "rgba(185, 28, 28, 0.12)" if is_soft else "rgba(239, 68, 68, 0.14)"
HOVER_BG = "rgba(24, 24, 27, 0.03)" if is_soft else "rgba(255, 255, 255, 0.02)"

st.markdown(
    f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&display=swap');
:root {{ --primary-color: {ACCENT}; }}
.stApp {{ background: {BG}; font-family: 'Inter', sans-serif; }}
[data-testid="stHeader"] {{ background: transparent; pointer-events: none; }}
[data-testid="stToolbar"] {{ display: none; }}
.stApp, .stApp p, .stApp span, .stApp label, .stApp h1, .stApp h2, .stApp h3,
.stApp div[data-testid="stCaptionContainer"] {{ color: {FG} !important; }}
.stApp input::placeholder {{ color: {PLACEHOLDER} !important; opacity: 1 !important; }}
.eyebrow {{ font-size: 11px; letter-spacing: 0.14em; text-transform: uppercase; color: {MUTED} !important; margin: 0; line-height: 34px; white-space: nowrap; text-align: left !important; }}
.hero {{ font-size: clamp(38px, 8vw, 68px); line-height: 1.04; font-weight: 600; letter-spacing: -0.03em; margin: 6px 0 10px; color: {FG}; }}
.hero .accent {{ color: {ACCENT} !important; }}
.hero-sub {{ font-size: 13.5px; color: {MUTED} !important; margin: 0 0 18px; line-height: 1.4; }}
.stApp .stButton > button {{ background: {BTN_BG} !important; border: 1px solid {LINE} !important; border-radius: 9px !important; padding: 0 12px !important; min-height: 34px !important; height: 34px !important; width: auto !important; display: inline-flex !important; align-items: center !important; justify-content: center !important; cursor: pointer !important; position: relative !important; z-index: 25 !important; }}
.stApp .stButton > button p {{ color: {BTN_FG} !important; font-size: 12px !important; font-weight: 500 !important; margin: 0 !important; line-height: 1 !important; pointer-events: none !important; }}
.stApp div[data-baseweb="input"], .stApp input, .stApp div[data-baseweb="select"] > div {{ background: {CARD} !important; color: {FG} !important; border-color: {LINE} !important; }}
.stApp [data-testid="stRadio"] > div {{ background: {BG}; border: 1px solid {LINE}; border-radius: 9px; padding: 3px 8px; display: inline-flex; gap: 8px; }}
.stApp [data-testid="stTabs"] [data-baseweb="tab-list"] {{ gap: 18px; }}
.stApp [data-testid="stTabs"] button {{ padding-left: 0 !important; padding-right: 0 !important; font-size: 13px !important; }}
.stApp [data-testid="stTabs"] button[aria-selected="true"] {{ color: {ACCENT} !important; border-bottom-color: {ACCENT} !important; }}
.reality-box {{ position: relative; overflow: hidden; background: {CARD}; border: 1px solid {LINE}; border-top: 3px solid {ACCENT} !important; border-radius: 12px; padding: 12px 14px; margin: 10px 0; }}
.reality-title {{ font-size: 14px; font-weight: 600; color: {FG}; margin-bottom: 4px; }}
.reality-stat {{ font-size: 14.5px; font-weight: 500; color: {FG}; margin: 0; line-height: 1.45; }}
.grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(265px, 1fr)); gap: 12px; }}
.card, .box {{ background: {CARD}; border: 1px solid {LINE}; border-radius: 12px; padding: 12px; }}
.box {{ margin-bottom: 10px; }}
.top {{ display: flex; align-items: center; gap: 8px; margin-bottom: 6px; }}
.logo {{ width: 24px; height: 24px; border-radius: 50%; object-fit: cover; flex-shrink: 0; }}
.ph {{ display: flex; align-items: center; justify-content: center; background: {LINE}; font-size: 11px; font-weight: 600; }}
.nm {{ font-weight: 600; font-size: 13px; flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }}
.risk-row {{ display: flex; justify-content: space-between; align-items: center; gap: 6px; margin-bottom: 6px; }}
.risk-txt {{ font-size: 11px; font-weight: 600; }}
.danger-pill {{ font-size: 10.5px; font-weight: 600; padding: 1px 6px; border-radius: 5px; background: {BTN_BG}; border: 1px solid {LINE}; }}
.sig-pill {{ font-size: 10px; font-weight: 600; padding: 2px 7px; border-radius: 6px; border: 1px solid {LINE}; display: inline-block; margin-bottom: 6px; }}
.auth-row {{ display: flex; flex-wrap: wrap; gap: 5px; margin: 6px 0 4px; }}
.auth-tag {{ font-size: 10px; font-weight: 500; padding: 2px 6px; border-radius: 5px; border: 1px solid {LINE}; background: {BTN_BG}; }}
.price-row {{ display: flex; justify-content: space-between; align-items: baseline; margin: 4px 0 6px; }}
.price-val {{ font-size: 14px; font-weight: 600; color: {FG}; }}
.chg-val {{ font-size: 12px; font-weight: 600; }}
.row {{ display: flex; justify-content: space-between; font-size: 12px; padding: 1px 0; line-height: 1.5; }}
.lb {{ color: {MUTED} !important; font-size: 11px; }}
.card-foot {{ display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 6px; margin-top: 8px; padding-top: 6px; border-top: 1px solid {LINE}; font-size: 11px; }}
.links-row {{ display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }}
.mkt-wrap {{ background: {CARD}; border: 1px solid {LINE}; border-radius: 12px; overflow: hidden; }}
.mkt-table {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
.mkt-table th {{ text-align: left; font-size: 11px; font-weight: 500; color: {MUTED} !important; padding: 10px 12px; border-bottom: 1px solid {LINE}; }}
.mkt-table th.num, .mkt-table td.num {{ text-align: right; }}
.mkt-table td {{ padding: 0; border-bottom: 1px solid {LINE}; vertical-align: middle; }}
.mkt-table tr:last-child td {{ border-bottom: none; }}
.mkt-table tr:hover td {{ background: {HOVER_BG}; }}
.mkt-link {{ display: block; padding: 10px 12px; color: inherit !important; text-decoration: none !important; }}
.mkt-coin {{ display: flex; align-items: center; gap: 8px; min-width: 0; }}
.mkt-coin .sym {{ color: {MUTED} !important; font-size: 11px; margin-left: 4px; }}
.chg-pill {{ display: inline-block; padding: 2px 7px; border-radius: 6px; font-size: 11px; font-weight: 600; }}
.stApp code {{ background: {CODE_BG}; color: {FG}; border: 1px solid {LINE}; font-size: 11px; word-break: break-all; user-select: all; }}
.stApp a.chart {{ font-size: 11px; color: {ACCENT} !important; text-decoration: none; font-weight: 500; }}
.stApp a.chart:hover {{ text-decoration: underline; }}
.stApp a.ext-link {{ font-size: 11px; color: {MUTED} !important; text-decoration: none; }}
.stApp a.ext-link:hover {{ color: {FG} !important; text-decoration: underline; }}
.stApp .block-container {{ padding-top: 1rem !important; }}
.stApp [data-testid="stHorizontalBlock"] {{
    display: flex !important;
    flex-direction: row !important;
    flex-wrap: nowrap !important;
    justify-content: space-between !important;
    align-items: center !important;
    gap: 6px !important;
    margin-bottom: 6px !important;
    position: relative !important;
    z-index: 20 !important;
    pointer-events: auto !important;
}}
.stApp [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:first-child {{
    flex: 1 1 auto !important;
    min-width: 0 !important;
    display: flex !important;
    justify-content: flex-start !important;
    align-items: center !important;
    pointer-events: auto !important;
}}
.stApp [data-testid="stHorizontalBlock"] > [data-testid="stColumn"]:not(:first-child) {{
    width: auto !important;
    min-width: 0 !important;
    flex: 0 0 auto !important;
    pointer-events: auto !important;
}}
.stApp [data-testid="stPopover"] {{
    position: relative !important;
    z-index: 25 !important;
    pointer-events: auto !important;
}}
.stApp [data-testid="stPopover"] > div,
.stApp [data-testid="stPopover"] > div > button {{
    width: 36px !important;
    min-width: 36px !important;
    max-width: 36px !important;
    height: 34px !important;
    min-height: 34px !important;
    max-height: 34px !important;
    background: {BTN_BG} !important;
    border: 1px solid {LINE} !important;
    border-radius: 9px !important;
    padding: 0 !important;
    display: inline-flex !important;
    align-items: center !important;
    justify-content: center !important;
    white-space: nowrap !important;
    cursor: pointer !important;
    pointer-events: auto !important;
}}
.stApp [data-testid="stPopover"] > div > button > div {{
    display: inline-flex !important;
    align-items: center !important;
    justify-content: center !important;
    width: auto !important;
    gap: 0 !important;
    pointer-events: none !important;
}}
.stApp [data-testid="stPopover"] > div > button p {{
    display: inline-block !important;
    color: {BTN_FG} !important;
    font-size: 16px !important;
    font-weight: 600 !important;
    line-height: 1 !important;
    margin: 0 !important;
    pointer-events: none !important;
}}
.stApp [data-testid="stPopover"] > div > button [data-testid="stIconMaterial"],
.stApp [data-testid="stPopover"] > div > button svg {{ display: none !important; }}
[data-testid="stPopoverBody"] {{
    background: {CARD} !important;
    border: 1px solid {LINE} !important;
    border-radius: 10px !important;
    min-width: 175px !important;
    max-width: 220px !important;
    padding: 6px 8px !important;
    box-shadow: 0 8px 24px rgba(0, 0, 0, 0.35) !important;
}}
[data-testid="stPopoverBody"] [data-testid="stVerticalBlock"] {{ gap: 4px !important; }}
[data-testid="stPopoverBody"] p, [data-testid="stPopoverBody"] label {{ color: {FG} !important; font-size: 10.5px !important; }}
[data-testid="stPopoverBody"] [data-testid="stRadio"] > div {{ background: {BG} !important; border-radius: 7px !important; padding: 2px 5px !important; gap: 5px !important; }}
[data-testid="stPopoverBody"] [data-testid="stRadio"] input[type="radio"]:checked + div,
[data-testid="stPopoverBody"] [data-testid="stRadio"] div[aria-checked="true"] > div:first-child,
[data-testid="stPopoverBody"] [data-testid="stRadio"] [aria-checked="true"] {{
    background-color: {ACCENT} !important;
    border-color: {ACCENT} !important;
}}
[data-testid="stPopoverBody"] [data-testid="stCheckbox"] input[type="checkbox"]:checked + div,
[data-testid="stPopoverBody"] [data-testid="stCheckbox"] div[aria-checked="true"] > div:first-child,
[data-testid="stPopoverBody"] [data-testid="stCheckbox"] [aria-checked="true"] {{
    background-color: {ACCENT} !important;
    border-color: {ACCENT} !important;
}}
[data-testid="stPopoverBody"] div[data-baseweb="select"] > div {{
    min-height: 30px !important;
    height: 30px !important;
    border-radius: 7px !important;
    font-size: 11px !important;
}}
[data-testid="stPopoverBody"] .stButton > button {{
    min-height: 26px !important;
    height: 26px !important;
    padding: 0 9px !important;
    border-radius: 7px !important;
}}
[data-testid="stPopoverBody"] .stButton > button p {{ font-size: 10.5px !important; color: {BTN_FG} !important; }}
.stApp pre, .stApp pre code {{ background: {CODE_BG} !important; color: {FG} !important; }}
.stApp pre code span {{ color: {FG} !important; }}
.stApp [data-testid="stExpander"] details, .stApp [data-testid="stExpander"] summary {{ background: {CARD} !important; border-color: {LINE}; border-radius: 12px; }}
.app-footer {{ text-align: center; color: {MUTED} !important; font-size: 13px; letter-spacing: 0.01em; margin: 36px 0 6px; padding-top: 16px; border-top: 1px solid {LINE}; }}
.app-disc {{ text-align: center; color: {MUTED} !important; font-size: 11px; margin-bottom: 18px; }}
@media (max-width: 640px) {{
.eyebrow {{ font-size: 10px; letter-spacing: 0.1em; }}
.grid {{ grid-template-columns: repeat(2, minmax(0, 1fr)) !important; gap: 8px !important; }}
.card {{ padding: 9px !important; }}
.card .logo {{ width: 20px; height: 20px; }}
.card .nm {{ font-size: 12px; }}
.card .row, .card .row .lb {{ font-size: 11px; }}
.card-foot {{ flex-direction: column; align-items: flex-start; gap: 4px; }}
.hide-sm {{ display: none; }}
.mkt-table th {{ padding: 8px 8px; font-size: 12px; }}
.mkt-link {{ padding: 8px 8px; font-size: 12px; }}
}}
</style>
""",
    unsafe_allow_html=True,
)

T = {
    "English": {
        "digest": "Digest",
        "game": "Game",
        "about": "About",
        "subtitle": "Solana token analytics with danger scores, authority checks, and 24h pool health.",
        "gainers": "Top gainers",
        "losers": "Top losers",
        "hot_risk": "High-risk + high-volume traps (Danger >= 6, Vol >= $100k, >10x)",
        "copy_x": "Copy X thread",
        "trending": "Trending tokens",
        "new": "New tokens",
        "new_note": "New tokens carry high risk and can drop fast. Always do your own checks before trading.",
        "top_mcap": "Top 10 Solana ecosystem coins",
        "mcap_note": "Click any coin to open price & trade details on CoinGecko.",
        "coin": "Coin",
        "mcap": "Market cap",
        "last7": "Last 7d",
        "watchlist": "Watchlist",
        "wl_input": "Paste Solana token mint address",
        "wl_add": "Add",
        "wl_remove": "Remove",
        "wl_clear": "Clear all",
        "wl_empty": "No tokens in watchlist yet.",
        "wl_full": "Watchlist limit is 20 tokens.",
        "wl_added": "Added to watchlist.",
        "wl_exists": "Already in watchlist.",
        "wl_invalid": "Enter a valid Solana address.",
        "wl_share": "Shareable watchlist URL",
        "wl_open": "Open share link",
        "wallet_lbl": "Or load tokens from a Solana wallet address",
        "wallet_btn": "Load wallet",
        "wallet_none": "No priced tokens found in this wallet.",
        "results": "Search results",
        "search_btn": "Search",
        "sort": "Sort by",
        "sorts": ["Default", "Volume", "Liquidity", "24h change", "Newest", "Danger score"],
        "price": "Price",
        "chg24": "24h",
        "liq": "Liquidity",
        "vol": "Volume 24h",
        "ratio": "Vol/Liq 24h",
        "signal": "Signal",
        "age": "Pool age",
        "ca": "Contract",
        "chart": "Chart",
        "low": "Low risk",
        "medium": "Medium risk",
        "high": "High risk",
        "hide": "Hide junk tokens",
        "search": "Search any Solana token, then click Search",
        "refresh": "Refresh",
        "refreshed": "Cache refreshed.",
        "updated": "Updated {t}. Cache TTL: 10 min.",
        "none": "No token found.",
        "head": "Solana daily market pulse:",
        "disclaimer": "Just for market info. Risk tags and danger scores are basic checks, not financial advice.",
        "nokey": "API key is not set.",
        "err": "Could not load data. Try again in a minute.",
        "rate_err": "Rate limit reached. Data will recover automatically in a moment.",
        "help": "Did this token go up or down in the last 24 hours?",
        "right": "Right!",
        "wrong": "Wrong.",
        "score": "Score",
        "reset": "Reset",
        "info": "Danger Score (0-10) scales with pool liquidity, pool age, Vol/Liq ratio, and 24h price swing. Signal classifies momentum vs. liquidity/risk.",
    },
    "Hinglish": {
        "digest": "Digest",
        "game": "Game",
        "about": "About",
        "subtitle": "Solana token analytics: Danger Score, mint/freeze checks, aur 24h pool health.",
        "gainers": "Sabse zyada upar",
        "losers": "Sabse zyada neeche",
        "hot_risk": "High-risk + high-volume traps (Danger >= 6, Vol >= $100k, >10x)",
        "copy_x": "X thread copy karo",
        "trending": "Trending tokens",
        "new": "Naye tokens",
        "new_note": "Naye tokens mein zyada risk hota hai aur price jaldi gir sakta hai. Trade se pehle khud check zaroor karein.",
        "top_mcap": "Top 10 Solana ecosystem coins",
        "mcap_note": "Price aur trade page dekhne ke liye kisi bhi coin par click karo.",
        "coin": "Coin",
        "mcap": "Market cap",
        "last7": "7d chart",
        "watchlist": "Watchlist",
        "wl_input": "Solana token ka mint address paste karo",
        "wl_add": "Add karo",
        "wl_remove": "Hatao",
        "wl_clear": "Sab hatao",
        "wl_empty": "Watchlist abhi khali hai.",
        "wl_full": "Watchlist mein maximum 20 tokens aa sakte hain.",
        "wl_added": "Watchlist mein add ho gaya.",
        "wl_exists": "Ye pehle se watchlist mein hai.",
        "wl_invalid": "Sahi Solana address daalo.",
        "wl_share": "Shareable watchlist URL",
        "wl_open": "Share link kholo",
        "wallet_lbl": "Ya kisi Solana wallet address ke tokens dekho",
        "wallet_btn": "Wallet load karo",
        "wallet_none": "Is wallet mein koi tracked token nahi mila.",
        "results": "Search results",
        "search_btn": "Search",
        "sort": "Sort karo",
        "sorts": ["Default", "Volume", "Liquidity", "24h change", "Sabse naye", "Danger score"],
        "price": "Price",
        "chg24": "24h",
        "liq": "Liquidity",
        "vol": "Volume 24h",
        "ratio": "Vol/Liq 24h",
        "signal": "Signal",
        "age": "Pool age",
        "ca": "Contract",
        "chart": "Chart",
        "low": "Kam risk",
        "medium": "Medium risk",
        "high": "Zyada risk",
        "hide": "Kachra tokens chhupao",
        "search": "Koi bhi Solana token likho, phir Search dabao",
        "refresh": "Refresh",
        "refreshed": "Cache refresh ho gaya.",
        "updated": "{t} pe update hua. Cache TTL: 10 min.",
        "none": "Koi token nahi mila.",
        "head": "Solana aaj ka market pulse:",
        "disclaimer": "Sirf market info ke liye. Risk tags aur danger scores basic checks hain, financial advice nahi.",
        "nokey": "API key set nahi hai.",
        "err": "Data load nahi hua. Ek minute baad try karo.",
        "rate_err": "API limit hit hui hai. Thodi der mein data dobara aa jayega.",
        "help": "Pichhle 24 ghante mein ye token upar gaya ya neeche?",
        "right": "Sahi!",
        "wrong": "Galat.",
        "score": "Score",
        "reset": "Reset",
        "info": "Danger Score (0-10) liquidity, pool age, Vol/Liq ratio aur 24h move ke hisaab se badhta hai. Signal momentum aur risk ka quick tag dikhata hai.",
    },
}
L = T[lang]
L["stock_note"] = (
    "These tokens track stock prices. They are not real shares."
    if lang == "English"
    else "Ye tokens stock price follow karte hain. Ye asli shares nahi hain."
)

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
    clean = [m.strip() for m in mints if is_valid_sol_address(m)][:20]
    val = ",".join(clean)
    if val:
        if st.query_params.get("wl") != val:
            st.query_params["wl"] = val
    elif "wl" in st.query_params:
        try:
            del st.query_params["wl"]
        except Exception:
            pass


def build_share_url(mints):
    clean = [m.strip() for m in mints if is_valid_sol_address(m)][:20]
    if not clean:
        return APP_URL
    return f"{APP_URL}/?wl=" + ",".join(clean)


if "watchlist" not in st.session_state:
    raw_wl = str(st.query_params.get("wl", "") or "")
    parsed_wl = []
    for item in raw_wl.split(","):
        token_addr = item.strip()
        if is_valid_sol_address(token_addr) and token_addr not in parsed_wl:
            parsed_wl.append(token_addr)
    st.session_state["watchlist"] = parsed_wl[:20]


def safe_float(val, default=0.0):
    if val is None or isinstance(val, bool):
        return default
    try:
        num = float(val)
        return default if num != num else num  # NaN guard
    except (ValueError, TypeError):
        return default


def fmt_price(p):
    p = safe_float(p, 0.0)
    if p <= 0:
        return "$0.00"
    if p >= 1000:
        return f"${p:,.2f}"
    if p >= 1:
        return f"${p:.2f}"
    if p >= 0.01:
        return f"${p:.4f}"
    if p >= 0.0001:
        return f"${p:.6f}"
    return f"${p:.8f}"


def fmt_num(n):
    n = safe_float(n, 0.0)
    if n >= 1_000_000_000:
        return f"${n / 1_000_000_000:.2f}B"
    if n >= 1_000_000:
        return f"${n / 1_000_000:.2f}M"
    if n >= 1_000:
        return f"${n / 1_000:.1f}K"
    return f"${n:.0f}"


def fmt_age(created_at):
    if not created_at:
        return "?"
    try:
        if isinstance(created_at, (int, float)):
            dt = datetime.fromtimestamp(float(created_at), tz=timezone.utc)
        else:
            s = str(created_at).strip().replace("Z", "+00:00")
            dt = datetime.fromisoformat(s)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
        secs = max(0, int((datetime.now(timezone.utc) - dt).total_seconds()))
        mins = secs // 60
        if mins < 60:
            return f"{max(1, mins)}m"
        hrs = mins // 60
        if hrs < 48:
            return f"{hrs}h"
        days = hrs // 24
        return f"{days}d"
    except Exception:
        return "?"


def age_hours(created_at):
    if not created_at:
        return 999.0
    try:
        if isinstance(created_at, (int, float)):
            dt = datetime.fromtimestamp(float(created_at), tz=timezone.utc)
        else:
            s = str(created_at).strip().replace("Z", "+00:00")
            dt = datetime.fromisoformat(s)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
        return max(0.0, (datetime.now(timezone.utc) - dt).total_seconds() / 3600.0)
    except Exception:
        return 999.0


def _headers(api_key):
    if not api_key:
        return {}
    return {"x-cg-pro-api-key": api_key, "x-cg-demo-api-key": api_key, "accept": "application/json"}


def cg_get(base_url, path, params=None, api_key=KEY, timeout=12):
    url = f"{base_url.rstrip('/')}/{path.lstrip('/')}"
    resp = requests.get(url, headers=_headers(api_key), params=params or {}, timeout=timeout)
    return resp


@st.cache_data(ttl=600, show_spinner=False)
def cached_get_json(scope, path, params_tuple, api_key):
    params = dict(params_tuple)
    # Choose endpoint order based on key presence
    bases = (
        [(PRO_ONCHAIN_API, DEMO_ONCHAIN_API) if "onchain" in path or scope == "onchain" else (PRO_COINS_API, DEMO_COINS_API)]
        if api_key
        else [(DEMO_ONCHAIN_API,) if "onchain" in path or scope == "onchain" else (DEMO_COINS_API,)]
    )
    last_err = "err"
    for pair in bases:
        for base in pair:
            try:
                r = cg_get(base, path, params=params, api_key=api_key, timeout=12)
                if r.status_code == 200:
                    return {"ok": True, "data": r.json(), "err": None}
                if r.status_code == 429:
                    last_err = "rate_err"
                elif r.status_code in (401, 403):
                    last_err = "err"
                    continue
                else:
                    last_err = "err"
            except requests.Timeout:
                last_err = "err"
            except Exception:
                last_err = "err"
    return {"ok": False, "data": None, "err": last_err}


def fetch_onchain(path, params=None, api_key=KEY):
    p_tuple = tuple(sorted((k, str(v)) for k, v in (params or {}).items() if v is not None))
    return cached_get_json("onchain", path, p_tuple, api_key)


def fetch_coins(path, params=None, api_key=KEY):
    p_tuple = tuple(sorted((k, str(v)) for k, v in (params or {}).items() if v is not None))
    return cached_get_json("coins", path, p_tuple, api_key)


def compute_danger_score(liq, vol24, chg24, created_at, mint_on, freeze_on):
    score = 0.0
    if liq < 5_000:
        score += 3.0
    elif liq < 25_000:
        score += 2.0
    elif liq < 100_000:
        score += 1.0

    hrs = age_hours(created_at)
    if hrs < 2:
        score += 2.0
    elif hrs < 24:
        score += 1.0

    ratio = (vol24 / liq) if liq > 0 else (15.0 if vol24 > 0 else 0.0)
    if ratio > 10:
        score += 2.0
    elif ratio > 4:
        score += 1.0

    if abs(chg24) >= 80:
        score += 1.5
    elif abs(chg24) >= 40:
        score += 0.8

    if mint_on:
        score += 1.0
    if freeze_on:
        score += 0.5

    return round(min(10.0, score), 1)


def compute_signal(danger, vol24, liq, chg24):
    ratio = (vol24 / liq) if liq > 0 else 0.0
    if danger >= 6.5:
        return ("High Risk", NEG_CLR, NEG_PILL_BG)
    if chg24 >= 15 and vol24 >= 50_000 and ratio >= 1.5:
        return ("Confirmed Move", POS_CLR, POS_PILL_BG)
    if vol24 >= 100_000 and ratio >= 3.0 and abs(chg24) < 15:
        return ("Early Buzz", ACCENT, BTN_BG)
    if abs(chg24) >= 12 or vol24 >= 50_000:
        return ("Volume Spike", MED_CLR, BTN_BG)
    return ("Quiet", MUTED, BTN_BG)


def parse_pool_item(item, included_map):
    if not isinstance(item, dict):
        return None
    attrs = item.get("attributes") or {}
    rels = item.get("relationships") or {}

    base_ref = ((rels.get("base_token") or {}).get("data") or {})
    base_id = base_ref.get("id", "")
    inc_token = included_map.get(base_id) or {}
    inc_attrs = inc_token.get("attributes") or {}

    raw_addr = inc_attrs.get("address") or base_id.replace("solana_", "")
    addr = raw_addr.strip() if isinstance(raw_addr, str) else ""

    name = (
        inc_attrs.get("name")
        or attrs.get("name")
        or "Unknown"
    )
    if isinstance(name, str) and "/" in name and not inc_attrs.get("name"):
        name = name.split("/")[0].strip()

    symbol = (inc_attrs.get("symbol") or "").strip()
    logo = inc_attrs.get("image_url") or attrs.get("token_image_url") or ""
    pool_addr = (attrs.get("address") or "").strip()

    price = safe_float(attrs.get("base_token_price_usd") or attrs.get("price_in_usd"), 0.0)
    vol_obj = attrs.get("volume_usd") or {}
    vol24 = safe_float(vol_obj.get("h24") if isinstance(vol_obj, dict) else attrs.get("volume_usd_h24"), 0.0)
    liq = safe_float(attrs.get("reserve_in_usd"), 0.0)

    chg_obj = attrs.get("price_change_percentage") or {}
    chg24 = safe_float(chg_obj.get("h24") if isinstance(chg_obj, dict) else attrs.get("price_change_percentage_h24"), 0.0)

    created_at = attrs.get("pool_created_at")
    mint_on = is_authority_active(inc_attrs.get("mint_authority"))
    freeze_on = is_authority_active(inc_attrs.get("freeze_authority"))

    ratio = (vol24 / liq) if liq > 0 else 0.0
    danger = compute_danger_score(liq, vol24, chg24, created_at, mint_on, freeze_on)
    sig_label, sig_clr, sig_bg = compute_signal(danger, vol24, liq, chg24)

    return {
        "name": str(name).strip() or "Unknown",
        "symbol": str(symbol).strip(),
        "addr": addr,
        "pool": pool_addr,
        "logo": str(logo).strip(),
        "price": price,
        "vol24": vol24,
        "liq": liq,
        "chg24": chg24,
        "ratio": ratio,
        "age_str": fmt_age(created_at),
        "age_hrs": age_hours(created_at),
        "mint_on": mint_on,
        "freeze_on": freeze_on,
        "danger": danger,
        "signal": sig_label,
        "sig_clr": sig_clr,
        "sig_bg": sig_bg,
        "created_at": created_at,
    }


def extract_pools(payload):
    if not isinstance(payload, dict):
        return []
    data_list = payload.get("data") or []
    if not isinstance(data_list, list):
        return []
    included = payload.get("included") or []
    inc_map = {}
    if isinstance(included, list):
        for inc in included:
            if isinstance(inc, dict) and inc.get("id"):
                inc_map[inc["id"]] = inc

    out = []
    seen = set()
    for item in data_list:
        parsed = parse_pool_item(item, inc_map)
        if parsed and parsed.get("addr"):
            key = parsed["addr"]
            if key not in seen:
                seen.add(key)
                out.append(parsed)
    return out


def fetch_tokens_by_mints(mints, api_key=KEY):
    clean = []
    for m in mints:
        s = str(m).strip()
        if is_valid_sol_address(s) and s not in clean:
            clean.append(s)
    if not clean:
        return []

    found = {}
    for i in range(0, len(clean), 10):
        batch = clean[i : i + 10]
        addrs_csv = ",".join(batch)
        res = fetch_onchain(
            f"/networks/solana/tokens/{addrs_csv}/pools",
            params={"include": "base_token", "page": 1},
            api_key=api_key,
        )
        if res["ok"]:
            for p in extract_pools(res["data"]):
                addr = p["addr"]
                if addr in batch and (addr not in found or p["liq"] > found[addr]["liq"]):
                    found[addr] = p

    return [found[m] for m in clean if m in found]


def is_junk(t):
    liq = safe_float(t.get("liq"), 0.0)
    vol = safe_float(t.get("vol24"), 0.0)
    danger = safe_float(t.get("danger"), 0.0)
    return (liq < 2_500 and vol < 5_000) or danger >= 8.5


def filter_tokens(tokens, hide_junk=False):
    if not tokens:
        return []
    if not hide_junk:
        return list(tokens)
    return [t for t in tokens if not is_junk(t)]


def render_token_card(t, show_remove=False, wl_idx=None):
    name_esc = html.escape(t["name"])
    sym_esc = html.escape(t["symbol"])
    addr_esc = html.escape(t["addr"])
    sig_esc = html.escape(t["signal"])

    danger = t["danger"]
    if danger >= 6.5:
        risk_txt = L["high"]
        risk_clr = NEG_CLR
    elif danger >= 3.5:
        risk_txt = L["medium"]
        risk_clr = MED_CLR
    else:
        risk_txt = L["low"]
        risk_clr = POS_CLR

    chg = t["chg24"]
    chg_clr = POS_CLR if chg >= 0 else NEG_CLR
    chg_sign = "+" if chg > 0 else ""

    mint_badge = "Mint: ON" if t["mint_on"] else "Mint: OFF"
    freeze_badge = "Freeze: ON" if t["freeze_on"] else "Freeze: OFF"
    mint_clr = NEG_CLR if t["mint_on"] else POS_CLR
    freeze_clr = MED_CLR if t["freeze_on"] else POS_CLR

    if t["logo"]:
        avatar_html = (
            f'<img class="logo" src="{html.escape(t["logo"])}" alt="{name_esc}" '
            f'onerror="this.style.display=\'none\';this.nextElementSibling.style.display=\'flex\';"/>'
            f'<div class="logo ph" style="display:none;">{html.escape((t["name"][:1] or "?").upper())}</div>'
        )
    else:
        avatar_html = f'<div class="logo ph">{html.escape((t["name"][:1] or "?").upper())}</div>'

    chart_url = f"https://www.geckoterminal.com/solana/pools/{html.escape(t['pool'])}" if t["pool"] else f"https://www.geckoterminal.com/solana/tokens/{addr_esc}"
    cg_url = f"https://www.coingecko.com/en/coins/solana"

    card_html = f"""
    <div class="card">
        <div class="top">
            {avatar_html}
            <div class="nm" title="{name_esc}">{name_esc} <span style="color:{MUTED};font-weight:400;font-size:11px;">{sym_esc}</span></div>
        </div>
        <div class="risk-row">
            <span class="risk-txt" style="color:{risk_clr};">{html.escape(risk_txt)}</span>
            <span class="danger-pill">Danger {danger}/10</span>
        </div>
        <span class="sig-pill" style="color:{t['sig_clr']};background:{t['sig_bg']};">{html.escape(L['signal'])}: {sig_esc}</span>
        <div class="price-row">
            <span class="price-val">{html.escape(fmt_price(t['price']))}</span>
            <span class="chg-val" style="color:{chg_clr};">{chg_sign}{chg:.1f}%</span>
        </div>
        <div class="row"><span class="lb">{html.escape(L['vol'])}</span><span>{html.escape(fmt_num(t['vol24']))}</span></div>
        <div class="row"><span class="lb">{html.escape(L['liq'])}</span><span>{html.escape(fmt_num(t['liq']))}</span></div>
        <div class="row"><span class="lb">{html.escape(L['ratio'])}</span><span>{t['ratio']:.2f}x</span></div>
        <div class="row"><span class="lb">{html.escape(L['age'])}</span><span>{html.escape(t['age_str'])}</span></div>
        <div class="auth-row">
            <span class="auth-tag" style="color:{mint_clr};">{mint_badge}</span>
            <span class="auth-tag" style="color:{freeze_clr};">{freeze_badge}</span>
        </div>
        <div style="margin-top:6px;"><code>{addr_esc}</code></div>
        <div class="card-foot">
            <div class="links-row">
                <a class="chart" href="{chart_url}" target="_blank" rel="noopener noreferrer">{html.escape(L['chart'])}</a>
                <a class="ext-link" href="{cg_url}" target="_blank" rel="noopener noreferrer">CoinGecko</a>
            </div>
        </div>
    </div>
    """
    st.markdown(card_html, unsafe_allow_html=True)

    if show_remove and wl_idx is not None:
        if st.button(L["wl_remove"], key=f"rm_wl_{wl_idx}_{t['addr'][:8]}"):
            st.session_state["watchlist"] = [x for x in st.session_state["watchlist"] if x != t["addr"]]
            sync_watchlist_url(st.session_state["watchlist"])
            st.rerun()


def render_grid(tokens, hide_junk=False):
    items = filter_tokens(tokens, hide_junk=hide_junk)
    if not items:
        st.info(L["none"])
        return
    st.markdown('<div class="grid">', unsafe_allow_html=True)
    for t in items:
        render_token_card(t)
    st.markdown("</div>", unsafe_allow_html=True)


def build_x_thread(gainers, losers, hot_traps):
    lines = [f"1/ {L['head']}"]
    if gainers:
        g_parts = [
            f"{g['name']} (+{g['chg24']:.1f}%, {g['signal']}, Danger {g['danger']})"
            for g in gainers[:4]
        ]
        lines.append(f"2/ {L['gainers']}: " + " | ".join(g_parts))
    if losers:
        l_parts = [
            f"{l['name']} ({l['chg24']:.1f}%, {l['signal']}, Danger {l['danger']})"
            for l in losers[:3]
        ]
        lines.append(f"3/ {L['losers']}: " + " | ".join(l_parts))
    if hot_traps:
        t_parts = [
            f"{tr['name']} (Danger {tr['danger']}, Vol {fmt_num(tr['vol24'])}, {tr['ratio']:.1f}x)"
            for tr in hot_traps[:3]
        ]
        lines.append(f"4/ Watch out: " + " | ".join(t_parts))
    lines.append(f"5/ Live analytics: {APP_URL} ({L['disclaimer']})")
    return "\n\n".join(lines)


# Top header bar
col_left, col_right = st.columns([8, 2])
with col_left:
    st.markdown('<p class="eyebrow">SOLANA DAILY DIGEST</p>', unsafe_allow_html=True)
with col_right:
    with st.popover("⚙"):
        st.caption("Language / Bhasha")
        chosen_lang = st.radio(
            "Language",
            options=["English", "Hinglish"],
            index=0 if lang == "English" else 1,
            key="lang_radio",
            label_visibility="collapsed",
        )
        if chosen_lang != lang:
            st.session_state["lang"] = chosen_lang
            st.rerun()

        st.caption("Theme")
        st.button(
            "Soft" if theme == "Dark" else "Dark",
            key="theme_btn",
            on_click=toggle_theme,
        )

        st.caption("Cache")
        if st.button(L["refresh"], key="refresh_btn"):
            st.cache_data.clear()
            st.session_state["last_fetched_at"] = time.time()
            st.toast(L["refreshed"])
            st.rerun()

# Hero section
st.markdown(
    f'<h1 class="hero">Solana <span class="accent">Digest</span></h1>'
    f'<p class="hero-sub">{html.escape(L["subtitle"])}</p>',
    unsafe_allow_html=True,
)

# Tabs
tab_digest, tab_game, tab_about = st.tabs([L["digest"], L["game"], L["about"]])

with tab_digest:
    if not KEY:
        st.warning(L["nokey"])

    hide_junk = st.checkbox(L["hide"], value=True, key="hide_junk_cb")

    # Fetch trending & new pools concurrently
    trending_tokens = []
    new_tokens = []
    fetch_err = None

    with ThreadPoolExecutor(max_workers=2) as pool:
        fut_tr = pool.submit(fetch_onchain, "/networks/solana/trending_pools", {"include": "base_token", "page": 1}, KEY)
        fut_nw = pool.submit(fetch_onchain, "/networks/solana/new_pools", {"include": "base_token", "page": 1}, KEY)
        for fut in as_completed([fut_tr, fut_nw]):
            res = fut.result()
            if not res["ok"]:
                fetch_err = res["err"] or "err"

    r_tr = fetch_onchain("/networks/solana/trending_pools", {"include": "base_token", "page": 1}, KEY)
    r_nw = fetch_onchain("/networks/solana/new_pools", {"include": "base_token", "page": 1}, KEY)

    if r_tr["ok"]:
        trending_tokens = extract_pools(r_tr["data"])
    if r_nw["ok"]:
        new_tokens = extract_pools(r_nw["data"])

    combined_pools = []
    seen_addrs = set()
    for p in trending_tokens + new_tokens:
        if p["addr"] not in seen_addrs:
            seen_addrs.add(p["addr"])
            combined_pools.append(p)

    if not combined_pools and fetch_err:
        st.error(L["rate_err"] if fetch_err == "rate_err" else L["err"])
    else:
        ist_now = datetime.now(ZoneInfo("Asia/Kolkata")).strftime("%I:%M %p IST")
        st.caption(L["updated"].format(t=ist_now))

        gainers = sorted([t for t in combined_pools if t["chg24"] > 0], key=lambda x: x["chg24"], reverse=True)[:6]
        losers = sorted([t for t in combined_pools if t["chg24"] < 0], key=lambda x: x["chg24"])[:6]
        hot_traps = [
            t
            for t in combined_pools
            if t["danger"] >= 6.0 and t["vol24"] >= 100_000 and t["ratio"] > 10.0
        ]

        # X Thread generator
        with st.expander(L["copy_x"], expanded=False):
            thread_text = build_x_thread(gainers, losers, hot_traps)
            st.code(thread_text, language="text")

        # Gainers & Losers
        st.subheader(L["gainers"])
        render_grid(gainers, hide_junk=False)

        st.subheader(L["losers"])
        render_grid(losers, hide_junk=False)

        # High-risk + high-volume traps
        st.subheader(L["hot_risk"])
        if hot_traps:
            render_grid(hot_traps, hide_junk=False)
        else:
            st.caption(L["none"])

        # Trending tokens
        st.subheader(L["trending"])
        render_grid(trending_tokens[:12], hide_junk=hide_junk)

        # New tokens
        st.subheader(L["new"])
        st.caption(L["new_note"])
        render_grid(new_tokens[:12], hide_junk=hide_junk)

    # Search section
    st.divider()
    st.subheader(L["results"])
    sc1, sc2, sc3 = st.columns([5, 2, 3])
    with sc1:
        q_val = st.text_input(L["results"], placeholder=L["search"], key="search_q", label_visibility="collapsed")
    with sc2:
        do_search = st.button(L["search_btn"], key="search_btn")
    with sc3:
        sort_choice = st.selectbox(L["sort"], options=L["sorts"], index=0, key="sort_sel", label_visibility="collapsed")

    if do_search and q_val.strip():
        st.session_state["last_query"] = q_val.strip()

    active_q = st.session_state.get("last_query", "")
    if active_q:
        s_res = fetch_onchain("/search/pools", {"query": active_q, "network": "solana", "include": "base_token", "page": 1}, KEY)
        if s_res["ok"]:
            s_tokens = filter_tokens(extract_pools(s_res["data"]), hide_junk=hide_junk)
            sort_idx = L["sorts"].index(sort_choice) if sort_choice in L["sorts"] else 0
            if sort_idx == 1:
                s_tokens = sorted(s_tokens, key=lambda x: x["vol24"], reverse=True)
            elif sort_idx == 2:
                s_tokens = sorted(s_tokens, key=lambda x: x["liq"], reverse=True)
            elif sort_idx == 3:
                s_tokens = sorted(s_tokens, key=lambda x: x["chg24"], reverse=True)
            elif sort_idx == 4:
                s_tokens = sorted(s_tokens, key=lambda x: x["age_hrs"])
            elif sort_idx == 5:
                s_tokens = sorted(s_tokens, key=lambda x: x["danger"], reverse=True)
            render_grid(s_tokens[:16], hide_junk=False)
        else:
            st.warning(L["err"])

    # Watchlist section
    st.divider()
    st.subheader(L["watchlist"])
    wc1, wc2, wc3 = st.columns([6, 2, 2])
    with wc1:
        wl_input = st.text_input(L["watchlist"], placeholder=L["wl_input"], key="wl_add_input", label_visibility="collapsed")
    with wc2:
        if st.button(L["wl_add"], key="wl_add_btn"):
            candidate = wl_input.strip()
            current_wl = list(st.session_state["watchlist"])
            if not is_valid_sol_address(candidate):
                st.warning(L["wl_invalid"])
            elif candidate in current_wl:
                st.info(L["wl_exists"])
            elif len(current_wl) >= 20:
                st.warning(L["wl_full"])
            else:
                current_wl.append(candidate)
                st.session_state["watchlist"] = current_wl
                sync_watchlist_url(current_wl)
                st.success(L["wl_added"])
                st.rerun()
    with wc3:
        if st.button(L["wl_clear"], key="wl_clear_btn"):
            st.session_state["watchlist"] = []
            sync_watchlist_url([])
            st.rerun()

    wl_mints = st.session_state["watchlist"]
    if wl_mints:
        share_url = build_share_url(wl_mints)
        st.caption(f"{L['wl_share']}: `{share_url}`")
        wl_tokens = fetch_tokens_by_mints(wl_mints, KEY)
        if wl_tokens:
            st.markdown('<div class="grid">', unsafe_allow_html=True)
            for idx, wt in enumerate(wl_tokens):
                render_token_card(wt, show_remove=True, wl_idx=idx)
            st.markdown("</div>", unsafe_allow_html=True)
        else:
            st.caption(L["none"])
    else:
        st.caption(L["wl_empty"])

    # Top 10 Solana ecosystem coins
    st.divider()
    st.subheader(L["top_mcap"])
    st.caption(L["mcap_note"])
    mcap_res = fetch_coins(
        "/coins/markets",
        {
            "vs_currency": "usd",
            "category": "solana-ecosystem",
            "order": "market_cap_desc",
            "per_page": 10,
            "page": 1,
            "sparkline": "false",
            "price_change_percentage": "7d",
        },
        KEY,
    )
    if mcap_res["ok"] and isinstance(mcap_res["data"], list):
        rows_html = []
        for coin in mcap_res["data"][:10]:
            if not isinstance(coin, dict):
                continue
            c_name = html.escape(str(coin.get("name") or ""))
            c_sym = html.escape(str(coin.get("symbol") or "").upper())
            c_img = html.escape(str(coin.get("image") or ""))
            c_id = html.escape(str(coin.get("id") or "solana"))
            c_price = fmt_price(coin.get("current_price"))
            c_mcap = fmt_num(coin.get("market_cap"))
            c7 = safe_float(coin.get("price_change_percentage_7d_in_currency"), 0.0)
            c7_clr = POS_CLR if c7 >= 0 else NEG_CLR
            c7_bg = POS_PILL_BG if c7 >= 0 else NEG_PILL_BG
            c7_sign = "+" if c7 > 0 else ""
            cg_coin_url = f"https://www.coingecko.com/en/coins/{c_id}"
            icon_tag = f'<img class="logo" src="{c_img}" alt="{c_name}"/>' if c_img else ""
            rows_html.append(
                f"<tr>"
                f"<td><a class='mkt-link' href='{cg_coin_url}' target='_blank' rel='noopener noreferrer'>"
                f"<div class='mkt-coin'>{icon_tag}<span>{c_name}<span class='sym'>{c_sym}</span></span></div></a></td>"
                f"<td class='num'><a class='mkt-link' href='{cg_coin_url}' target='_blank' rel='noopener noreferrer'>{html.escape(c_price)}</a></td>"
                f"<td class='num hide-sm'><a class='mkt-link' href='{cg_coin_url}' target='_blank' rel='noopener noreferrer'>{html.escape(c_mcap)}</a></td>"
                f"<td class='num'><a class='mkt-link' href='{cg_coin_url}' target='_blank' rel='noopener noreferrer'>"
                f"<span class='chg-pill' style='color:{c7_clr};background:{c7_bg};'>{c7_sign}{c7:.1f}%</span></a></td>"
                f"</tr>"
            )
        if rows_html:
            st.markdown(
                f"<div class='mkt-wrap'><table class='mkt-table'><thead><tr>"
                f"<th>{html.escape(L['coin'])}</th>"
                f"<th class='num'>{html.escape(L['price'])}</th>"
                f"<th class='num hide-sm'>{html.escape(L['mcap'])}</th>"
                f"<th class='num'>{html.escape(L['last7'])}</th>"
                f"</tr></thead><tbody>{''.join(rows_html)}</tbody></table></div>",
                unsafe_allow_html=True,
            )
    else:
        st.caption(L["err"])

with tab_game:
    st.subheader(L["game"])
    st.write(L["help"])
    pool_for_game = [t for t in (trending_tokens + new_tokens) if abs(t.get("chg24", 0.0)) >= 1.0]
    if not pool_for_game:
        st.info(L["none"])
    else:
        idx = st.session_state["game_round"] % len(pool_for_game)
        target_tok = pool_for_game[idx]
        st.markdown(
            f"<div class='box'><strong>{html.escape(target_tok['name'])}</strong> "
            f"<span style='color:{MUTED};'>{html.escape(target_tok['symbol'])}</span><br/>"
            f"<span class='lb'>{html.escape(L['price'])}:</span> {html.escape(fmt_price(target_tok['price']))} • "
            f"<span class='lb'>{html.escape(L['vol'])}:</span> {html.escape(fmt_num(target_tok['vol24']))} • "
            f"<span class='lb'>{html.escape(L['signal'])}:</span> {html.escape(target_tok['signal'])}</div>",
            unsafe_allow_html=True,
        )
        gc1, gc2, gc3, gc4 = st.columns([2, 2, 2, 2])
        went_up = target_tok["chg24"] >= 0
        with gc1:
            if st.button("Up (24h)", key="game_up"):
                if went_up:
                    st.session_state["game_score"] += 1
                    st.session_state["game_feedback"] = f"{L['right']} ({target_tok['chg24']:+.1f}%)"
                else:
                    st.session_state["game_feedback"] = f"{L['wrong']} ({target_tok['chg24']:+.1f}%)"
                st.session_state["game_round"] += 1
                st.rerun()
        with gc2:
            if st.button("Down (24h)", key="game_down"):
                if not went_up:
                    st.session_state["game_score"] += 1
                    st.session_state["game_feedback"] = f"{L['right']} ({target_tok['chg24']:+.1f}%)"
                else:
                    st.session_state["game_feedback"] = f"{L['wrong']} ({target_tok['chg24']:+.1f}%)"
                st.session_state["game_round"] += 1
                st.rerun()
        with gc3:
            st.caption(f"{L['score']}: {st.session_state['game_score']}")
        with gc4:
            if st.button(L["reset"], key="game_reset"):
                st.session_state["game_score"] = 0
                st.session_state["game_round"] = 0
                st.session_state["game_feedback"] = None
                st.rerun()

        if st.session_state["game_feedback"]:
            st.info(st.session_state["game_feedback"])

with tab_about:
    st.subheader(L["about"])
    st.markdown(
        f"<div class='reality-box'>"
        f"<div class='reality-title'>Solana Daily Digest</div>"
        f"<p class='reality-stat'>{html.escape(L['info'])}</p>"
        f"</div>",
        unsafe_allow_html=True,
    )
    st.caption(L["disclaimer"])

st.markdown(
    '<div class="app-footer">Solana Daily Digest</div>'
    f'<div class="app-disc">{html.escape(L["disclaimer"])}</div>',
    unsafe_allow_html=True,
)
