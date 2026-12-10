from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
import html
import os
import random
import time
from zoneinfo import ZoneInfo

import requests
import streamlit as st

API = "https://pro-api.coingecko.com/api/v3/onchain"
COINS_API = "https://pro-api.coingecko.com/api/v3"

try:
    KEY = st.secrets["COINGECKO_API_KEY"]
except Exception:
    KEY = os.environ.get("COINGECKO_API_KEY")

st.set_page_config(page_title="Solana Daily Digest", layout="wide")

st.session_state.setdefault("lang", "English")
st.session_state.setdefault("theme", "Mint")

lang = st.session_state["lang"]
theme = st.session_state["theme"]


def toggle_theme():
    st.session_state["theme"] = "Black" if st.session_state["theme"] == "Mint" else "Mint"


BG = "#08090a" if theme == "Mint" else "#050506"
FG = "#f3f4f6"
CARD = "#111316"
LINE = "#22252a"
MUTED = "#7c828a"
ACCENT = "#34d399" if theme == "Mint" else "#f3f4f6"
BTN_BG = "#14171b"
BTN_FG = "#f3f4f6"

st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&display=swap');
.stApp {{ background: {BG}; font-family: 'Inter', sans-serif; }}
[data-testid="stHeader"] {{ background: transparent; pointer-events: none; }}
[data-testid="stToolbar"] {{ display: none; }}
.stApp, .stApp p, .stApp span, .stApp label, .stApp h1, .stApp h2, .stApp h3,
.stApp div[data-testid="stCaptionContainer"] {{ color: {FG} !important; }}
.eyebrow {{ font-size: 11px; letter-spacing: 0.14em; text-transform: uppercase; color: {MUTED}; margin: 0; line-height: 34px; white-space: nowrap; text-align: left !important; }}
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
.reality-stat {{ font-size: 15px; font-weight: 500; color: {FG}; margin: 0; }}
.grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(260px, 1fr)); gap: 12px; }}
.card, .box {{ background: {CARD}; border: 1px solid {LINE}; border-radius: 12px; padding: 12px; }}
.box {{ margin-bottom: 10px; }}
.top {{ display: flex; align-items: center; gap: 8px; margin-bottom: 6px; }}
.logo {{ width: 24px; height: 24px; border-radius: 50%; object-fit: cover; flex-shrink: 0; }}
.ph {{ display: flex; align-items: center; justify-content: center; background: {LINE}; font-size: 11px; font-weight: 600; }}
.nm {{ font-weight: 600; font-size: 13px; flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }}
.risk-txt {{ font-size: 11px; font-weight: 500; margin-bottom: 6px; }}
.price-row {{ display: flex; justify-content: space-between; align-items: baseline; margin: 4px 0 6px; }}
.price-val {{ font-size: 14px; font-weight: 600; color: {FG}; }}
.chg-val {{ font-size: 12px; font-weight: 600; }}
.row {{ display: flex; justify-content: space-between; font-size: 12px; padding: 1px 0; line-height: 1.5; }}
.lb {{ color: {MUTED}; font-size: 11px; }}
.card-foot {{ display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 6px; margin-top: 8px; padding-top: 6px; border-top: 1px solid {LINE}; font-size: 11px; }}
.links-row {{ display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }}
.mkt-wrap {{ background: {CARD}; border: 1px solid {LINE}; border-radius: 12px; overflow: hidden; }}
.mkt-table {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
.mkt-table th {{ text-align: left; font-size: 11px; font-weight: 500; color: {MUTED}; padding: 10px 12px; border-bottom: 1px solid {LINE}; }}
.mkt-table th.num, .mkt-table td.num {{ text-align: right; }}
.mkt-table td {{ padding: 0; border-bottom: 1px solid {LINE}; vertical-align: middle; }}
.mkt-table tr:last-child td {{ border-bottom: none; }}
.mkt-table tr:hover td {{ background: rgba(255, 255, 255, 0.02); }}
.mkt-link {{ display: block; padding: 10px 12px; color: inherit !important; text-decoration: none !important; }}
.mkt-coin {{ display: flex; align-items: center; gap: 8px; min-width: 0; }}
.mkt-coin .sym {{ color: {MUTED}; font-size: 11px; margin-left: 4px; }}
.chg-pill {{ display: inline-block; padding: 2px 7px; border-radius: 6px; font-size: 11px; font-weight: 600; }}
.stApp code {{ background: {LINE}; color: {FG}; font-size: 11px; word-break: break-all; user-select: all; }}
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
    background: {BG} !important;
    border: 1px solid {LINE} !important;
    border-radius: 10px !important;
    min-width: 185px !important;
    max-width: 230px !important;
    padding: 8px 10px !important;
}}
[data-testid="stPopoverBody"] p, [data-testid="stPopoverBody"] label {{ color: {FG} !important; font-size: 11px !important; }}
[data-testid="stPopoverBody"] [data-testid="stRadio"] > div {{ background: {BG} !important; padding: 2px 6px !important; gap: 6px !important; }}
[data-testid="stPopoverBody"] [data-testid="stRadio"] input[type="radio"]:checked + div,
[data-testid="stPopoverBody"] [data-testid="stRadio"] div[aria-checked="true"] > div:first-child {{
    background-color: {FG} !important;
    border-color: {FG} !important;
}}
[data-testid="stPopoverBody"] [data-testid="stCheckbox"] input[type="checkbox"]:checked + div,
[data-testid="stPopoverBody"] [data-testid="stCheckbox"] div[aria-checked="true"] > div:first-child {{
    background-color: {FG} !important;
    border-color: {FG} !important;
}}
[data-testid="stPopoverBody"] .stButton > button {{ min-height: 28px !important; height: 28px !important; padding: 0 10px !important; }}
[data-testid="stPopoverBody"] .stButton > button p {{ font-size: 11px !important; }}
.stApp pre, .stApp pre code {{ background: {CARD} !important; color: {FG} !important; }}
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
""", unsafe_allow_html=True)

T = {
    "English": {
        "digest": "Digest", "game": "Game", "about": "About",
        "subtitle": "Simple Solana token tracker with 24h moves, liquidity, and risk tags.",
        "gainers": "Top gainers", "losers": "Top losers",
        "copy_x": "Copy for X", "trending": "Trending tokens", "new": "New tokens",
        "top_mcap": "Top 10 by market cap",
        "mcap_note": "Click any coin to open price & trade details on CoinGecko.",
        "coin": "Coin", "mcap": "Market cap", "last7": "Last 7d",
        "watchlist": "Watchlist", "wl_input": "Paste Solana token mint address",
        "wl_add": "Add", "wl_remove": "Remove", "wl_empty": "No tokens in watchlist yet.",
        "wl_added": "Added to watchlist.", "wl_exists": "Already in watchlist.", "wl_invalid": "Enter a valid mint address.",
        "wl_share": "Shareable watchlist URL",
        "results": "Search results", "sort": "Sort by",
        "sorts": ["Default", "Volume", "Liquidity", "24h change", "Newest"],
        "price": "Price", "chg24": "24h", "liq": "Liquidity", "vol": "Volume 24h",
        "age": "Pool age", "ca": "Contract", "chart": "Chart",
        "low": "Low risk", "medium": "Medium risk", "high": "High risk",
        "hide": "Hide junk tokens", "search": "Search any Solana token, then press Enter",
        "refresh": "Refresh", "refreshed": "Cache refreshed.",
        "updated": "Updated {t}. Data refreshes every 5 minutes.",
        "none": "No token found.", "head": "Solana movers today:",
        "disclaimer": "For market info only. Risk labels are basic pool checks, not trading calls.",
        "nokey": "API key is not set.", "err": "Could not load data. Try again in a minute.",
        "rate_err": "Rate limit reached. Data will recover automatically in a moment.",
        "help": "Did this token go up or down in the last 24 hours?",
        "right": "Right!", "wrong": "Wrong.", "score": "Score",
        "info": "Liquidity is the money sitting in the pool. Volume is how much traded in 24 hours. Thin pools carry higher risk.",
    },
    "Hinglish": {
        "digest": "Digest", "game": "Game", "about": "About",
        "subtitle": "Roz ke Solana token updates, 24h change aur pool health ek nazar mein.",
        "gainers": "Sabse zyada upar", "losers": "Sabse zyada neeche",
        "copy_x": "X ke liye copy karo", "trending": "Trending tokens", "new": "Naye tokens",
        "top_mcap": "Top 10 market cap coins",
        "mcap_note": "Price aur trade page dekhne ke liye kisi bhi coin par click karo.",
        "coin": "Coin", "mcap": "Market cap", "last7": "7d chart",
        "watchlist": "Watchlist", "wl_input": "Solana token ka mint address paste karo",
        "wl_add": "Add karo", "wl_remove": "Hatao", "wl_empty": "Watchlist abhi khali hai.",
        "wl_added": "Watchlist mein add ho gaya.", "wl_exists": "Ye pehle se watchlist mein hai.", "wl_invalid": "Sahi mint address daalo.",
        "wl_share": "Shareable watchlist params",
        "results": "Search results", "sort": "Sort karo",
        "sorts": ["Default", "Volume", "Liquidity", "24h change", "Sabse naye"],
        "price": "Price", "chg24": "24h", "liq": "Liquidity", "vol": "Volume 24h",
        "age": "Pool age", "ca": "Contract", "chart": "Chart",
        "low": "Kam risk", "medium": "Medium risk", "high": "Zyada risk",
        "hide": "Kachra tokens chhupao", "search": "Koi bhi Solana token likho, phir Enter",
        "refresh": "Refresh", "refreshed": "Cache refresh ho gaya.",
        "updated": "{t} pe update hua. Data har 5 minute mein refresh hota hai.",
        "none": "Koi token nahi mila.", "head": "Solana ke aaj ke movers:",
        "disclaimer": "Sirf market info ke liye hai. Risk tags basic pool checks hain, buy/sell call nahi.",
        "nokey": "API key set nahi hai.", "err": "Data load nahi hua. Ek minute baad try karo.",
        "rate_err": "API limit hit hui hai. Thodi der mein data dobara aa jayega.",
        "help": "Pichhle 24 ghante mein ye token upar gaya ya neeche?",
        "right": "Sahi!", "wrong": "Galat.", "score": "Score",
        "info": "Liquidity pool mein rakha paisa hai. Volume 24 ghante ka trade hai. Kam liquidity matlab zyada risk.",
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


def sync_watchlist_url(mints):
    if mints:
        st.query_params["wl"] = ",".join(mints[:20])
    elif "wl" in st.query_params:
        del st.query_params["wl"]


if "watchlist" not in st.session_state:
    raw_wl = st.query_params.get("wl", "")
    st.session_state["watchlist"] = [
        m.strip() for m in str(raw_wl).split(",") if len(m.strip()) >= 20
    ][:20]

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
        order = st.selectbox(L["sort"], range(5), format_func=lambda i: L["sorts"][i])
        hide = st.checkbox(L["hide"], value=True)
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
            from_peak.clear()
            get_top_mcap.clear()
            st.toast(L["refreshed"])

        st.button(L["refresh"], on_click=do_refresh)

st.markdown(
    '<div class="hero">Solana<br><span class="accent">Daily digest</span></div>'
    f'<p class="hero-sub">{html.escape(L["subtitle"])}</p>',
    unsafe_allow_html=True,
)

if not KEY:
    st.error(L["nokey"])
    st.stop()


def safe(s):
    return html.escape(str(s)).replace("$", "&#36;")


@st.cache_resource
def get_http():
    s = requests.Session()
    s.headers.update({"x-cg-pro-api-key": KEY})
    return s


def api_get_json(url, params=None):
    sess = get_http()
    for attempt in range(3):
        try:
            r = sess.get(url, params=params, timeout=15)
            if r.status_code in (429, 502, 503, 504) and attempt < 2:
                time.sleep(0.8 * (attempt + 1))
                continue
            r.raise_for_status()
            return r.json()
        except requests.RequestException:
            if attempt < 2:
                time.sleep(0.8 * (attempt + 1))
                continue
            raise


def api_err_msg(exc):
    if isinstance(exc, requests.HTTPError) and exc.response is not None and exc.response.status_code == 429:
        return L["rate_err"]
    return L["err"]


@st.cache_data(ttl=300)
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
    return rows, time.time()


@st.cache_data(ttl=300)
def get_top_mcap():
    data = api_get_json(
        f"{COINS_API}/coins/markets",
        params={
      
