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
[data-testid="stHeader"] {{ background: transparent; }}
[data-testid="stToolbar"] {{ display: none; }}
.stApp, .stApp p, .stApp span, .stApp label, .stApp h1, .stApp h2, .stApp h3,
.stApp div[data-testid="stCaptionContainer"] {{ color: {FG} !important; }}
.top-bar {{ display: flex; justify-content: space-between; align-items: center; gap: 10px; margin-bottom: 10px; }}
.eyebrow {{ font-size: 11px; letter-spacing: 0.14em; text-transform: uppercase; color: {MUTED}; margin: 0; white-space: nowrap; }}
.hero {{ font-size: clamp(38px, 8vw, 68px); line-height: 1.04; font-weight: 600; letter-spacing: -0.03em; margin: 6px 0 10px; color: {FG}; }}
.hero .accent {{ color: {ACCENT} !important; }}
.hero-sub {{ font-size: 13.5px; color: {MUTED} !important; margin: 0 0 18px; line-height: 1.4; }}
.stApp .stButton button {{ background: {BTN_BG} !important; border: 1px solid {LINE} !important; border-radius: 9px !important; padding: 4px 12px !important; min-height: 34px !important; width: auto !important; }}
.stApp .stButton button p {{ color: {BTN_FG} !important; font-size: 12px !important; font-weight: 500 !important; margin: 0 !important; }}
.stApp div[data-baseweb="input"], .stApp input, .stApp div[data-baseweb="select"] > div {{ background: {CARD} !important; color: {FG} !important; border-color: {LINE} !important; }}
.stApp [data-testid="stRadio"] > div {{ background: {CARD}; border: 1px solid {LINE}; border-radius: 9px; padding: 4px 10px; display: inline-flex; gap: 10px; }}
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
.stApp code {{ background: {LINE}; color: {FG}; font-size: 11px; word-break: break-all; user-select: all; }}
.stApp a.chart {{ font-size: 11px; color: {ACCENT} !important; text-decoration: none; font-weight: 500; }}
.stApp a.chart:hover {{ text-decoration: underline; }}
.stApp a.ext-link {{ font-size: 11px; color: {MUTED} !important; text-decoration: none; }}
.stApp a.ext-link:hover {{ color: {FG} !important; text-decoration: underline; }}
.stApp .block-container {{ padding-top: 1.3rem; }}
.stApp [data-testid="stPopover"] > div,
.stApp [data-testid="stPopover"] button {{
    width: auto !important;
    min-width: 36px !important;
    max-width: 52px !important;
    background: transparent !important;
    border: none !important;
    border-radius: 8px !important;
    padding: 4px 6px !important;
    min-height: 34px !important;
    display: inline-flex !important;
    align-items: center !important;
    justify-content: center !important;
}}
.stApp [data-testid="stPopover"] button p {{
    color: {BTN_FG} !important;
    font-size: 18px !important;
    font-weight: 500 !important;
    line-height: 1 !important;
    margin: 0 !important;
}}
.stApp [data-testid="stPopover"] button svg {{ display: none !important; }}
[data-testid="stPopoverBody"] {{ background: {CARD} !important; border: 1px solid {LINE}; min-width: 220px !important; }}
[data-testid="stPopoverBody"] p, [data-testid="stPopoverBody"] label {{ color: {FG} !important; }}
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
        "mcap_note": "Major crypto assets by market capitalization for quick market context.",
        "mcap": "Market cap",
        "watchlist": "Watchlist", "wl_input": "Paste Solana token mint address",
        "wl_add": "Add", "wl_remove": "Remove", "wl_empty": "No tokens in watchlist yet.",
        "wl_added": "Added to watchlist.", "wl_exists": "Already in watchlist.", "wl_invalid": "Enter a valid mint address.",
        "wl_share": "Shareable watchlist URL",
        "results": "Search results", "sort": "Sort by",
        "sorts": ["Default", "Volume", "Liquidity", "24h change", "Newest"],
        "price": "Price", "liq": "Liquidity", "vol": "Volume 24h",
        "age": "Pool age", "ca": "Contract", "chart": "Chart",
        "low": "Low risk", "medium": "Medium risk", "high": "High risk",
        "hide": "Hide junk tokens", "search": "Search any Solana token, then press Enter",
        "refresh": "Refresh", "updated": "Updated {t}. Data refreshes every 5 minutes.",
        "none": "No token found.", "head": "Solana movers today:",
        "disclaimer": "For market info only. Risk labels are basic pool checks, not trading calls.",
        "nokey": "API key is not set.", "err": "Could not load data. Try again in a minute.",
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
        "mcap_note": "Bade crypto coins ka market cap aur 24h haal ek nazar mein.",
        "mcap": "Market cap",
        "watchlist": "Watchlist", "wl_input": "Solana token ka mint address paste karo",
        "wl_add": "Add karo", "wl_remove": "Hatao", "wl_empty": "Watchlist abhi khali hai.",
        "wl_added": "Watchlist mein add ho gaya.", "wl_exists": "Ye pehle se watchlist mein hai.", "wl_invalid": "Sahi mint address daalo.",
        "wl_share": "Shareable watchlist params",
        "results": "Search results", "sort": "Sort karo",
        "sorts": ["Default", "Volume", "Liquidity", "24h change", "Sabse naye"],
        "price": "Price", "liq": "Liquidity", "vol": "Volume 24h",
        "age": "Pool age", "ca": "Contract", "chart": "Chart",
        "low": "Kam risk", "medium": "Medium risk", "high": "Zyada risk",
        "hide": "Kachra tokens chhupao", "search": "Koi bhi Solana token likho, phir Enter",
        "refresh": "Refresh", "updated": "{t} pe update hua. Data har 5 minute mein refresh hota hai.",
        "none": "Koi token nahi mila.", "head": "Solana ke aaj ke movers:",
        "disclaimer": "Sirf market info ke liye hai. Risk tags basic pool checks hain, buy/sell call nahi.",
        "nokey": "API key set nahi hai.", "err": "Data load nahi hua. Ek minute baad try karo.",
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
# TSLAx, NVDAx, SPYx mint addresses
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

st.markdown('<div class="top-bar"><div class="eyebrow">DATA BY COINGECKO API</div></div>', unsafe_allow_html=True)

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
    st.button(L["refresh"], on_click=lambda: (get_pools.clear(), from_peak.clear(), get_top_mcap.clear()))

st.button("Theme", key="theme_btn", on_click=toggle_theme)

st.markdown("""
<script>
(function() {
  const doc = window.parent.document;
  const bar = doc.querySelector('.top-bar');
  const themeBtn = doc.querySelector('.st-key-theme_btn');
  const pop = doc.querySelector('[data-testid="stPopover"]');
  if (bar && themeBtn && pop) {
    let rightGroup = bar.querySelector('.right-actions');
    if (!rightGroup) {
      rightGroup = doc.createElement('div');
      rightGroup.className = 'right-actions';
      rightGroup.style.display = 'flex';
      rightGroup.style.alignItems = 'center';
      rightGroup.style.gap = '6px';
      rightGroup.style.flexShrink = '0';
      bar.appendChild(rightGroup);
    }
    rightGroup.appendChild(themeBtn);
    rightGroup.appendChild(pop);
  }
})();
</script>
""", unsafe_allow_html=True)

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


@st.cache_data(ttl=300)
def get_pools(path, query=None):
    params = {"include": "base_token"}
    if query:
        params.update({"query": query, "network": "solana"})
    r = requests.get(
        f"{API}/{path}",
        headers={"x-cg-pro-api-key": KEY},
        params=params,
        timeout=20,
    )
    r.raise_for_status()
    js = r.json()
    imgs = {}
    for t in js.get("included", []):
        url = (t.get("attributes") or {}).get("image_url")
        if isinstance(url, str) and url.startswith("http"):
            imgs[t.get("id")] = url
    rows = []
    for p in js.get("data", []):
        a = p["attributes"]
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
    r = requests.get(
        f"{COINS_API}/coins/markets",
        headers={"x-cg-pro-api-key": KEY},
        params={
            "vs_currency": "usd",
            "order": "market_cap_desc",
            "per_page": 10,
            "page": 1,
            "sparkline": "false",
        },
        timeout=20,
    )
    r.raise_for_status()
    out = []
    for c in r.json():
        out.append({
            "rank": c.get("market_cap_rank"),
            "name": c.get("name"),
            "symbol": str(c.get("symbol") or "").upper(),
            "price": float(c.get("current_price") or 0),
            "ch": c.get("price_change_percentage_24h"),
            "mcap": float(c.get("market_cap") or 0),
            "vol": float(c.get("total_volume") or 0),
            "img": c.get("image"),
        })
    return out


@st.cache_data(ttl=900)
def from_peak(pool):
    if not pool:
        return None
    r = requests.get(
        f"{API}/networks/solana/pools/{pool}/ohlcv/hour",
        headers={"x-cg-pro-api-key": KEY},
        params={"limit": 72},
        timeout=20,
    )
    r.raise_for_status()
    candles = r.json()["data"]["attributes"]["ohlcv_list"]
    candles = sorted(c for c in candles if c[0] >= time.time() - 72 * 3600)
    closes = [float(c[4]) for c in candles]
    if len(closes) < 2 or max(closes) <= 0:
        return None
    return (closes[-1] / max(closes) - 1) * 100


def reality_check(rows):
    en = lang == "English"
    sample = rows[:10]
    falls = []
    with ThreadPoolExecutor(max_workers=5) as ex:
        futures = {ex.submit(from_peak, r["pool"]): r["name"] for r in sample}
        for fut in as_completed(futures):
            name = futures[fut]
            try:
                drop = fut.result()
            except Exception:
                continue
            if drop is not None:
                falls.append((drop, name))
    if not falls:
        st.caption(L["none"])
        return
    falls.sort(key=lambda f: f[0])
    bad = sum(1 for d, _ in falls if d <= -50)
    title_lbl = "Reality check" if en else "Asli haal"
    head = (
        f"{bad} of {len(falls)} trending pools are 50% or more below their 3-day high."
        if en
        else f"{len(falls)} mein se {bad} trending pools apne 3 din ke high se 50% ya zyada neeche hain."
    )
    st.markdown(
        f'<div class="reality-box">'
        f'<div class="reality-title">{title_lbl}</div>'
        f'<p class="reality-stat">{head}</p>'
        f'</div>',
        unsafe_allow_html=True,
    )
    with st.expander("See which pools" if en else "Kaunse pools dekho"):
        for d, name in falls[:5]:
            st.markdown(f"<p><b>{safe(name)}</b> {d:.0f}%</p>", unsafe_allow_html=True)
    st.caption(
        "Based on hourly closing prices, up to the last 72 hours. Newer pools have less history."
        if en
        else "Hourly closing price se, pichhle 72 ghante tak. Naye pools ki history kam hoti hai."
    )


def age(born):
    try:
        start = datetime.fromisoformat(born.replace("Z", "+00:00"))
    except ValueError:
        return "-"
    mins = max(0, int((datetime.now(timezone.utc) - start).total_seconds() // 60))
    if mins < 60:
        return f"{mins} min"
    if mins < 1440:
        return f"{mins // 60} h"
    return f"{mins // 1440} d"


def assess(r):
    score = 0
    ch = r["ch"] or 0
    if r["liq"] < 25000:
        score += 2 if r["liq"] < 5000 else 1
    if abs(ch) > 100 or ch <= -50:
        score += 2 if (ch > 500 or ch < -80) else 1
    if r["vol"] < 1000:
        score += 1
    return "high" if score >= 2 else "medium" if score == 1 else "low"


def fmt_price(p):
    if p >= 1:
        return f"{p:,.2f}"
    if p >= 0.01:
        return f"{p:.4f}"
    return f"{p:.10f}"


def fmt_compact(n):
    if n >= 1e12:
        return f"${n / 1e12:.2f}T"
    if n >= 1e9:
        return f"${n / 1e9:.2f}B"
    if n >= 1e6:
        return f"${n / 1e6:.1f}M"
    return f"${n:,.0f}"


def line(label, value, color=None):
    style = f' style="color:{color}"' if color else ""
    return f'<div class="row"><span class="lb">{label}</span><b{style}>{value}</b></div>'


def card(r, game=False):
    if r["img"]:
        logo = (
            f'<img class="logo" src="{html.escape(r["img"])}" '
            f'onerror="this.style.display=\'none\'">'
        )
    else:
        logo = f'<div class="logo ph">{safe(str(r["name"] or "?")[:1])}</div>'

    out = f'<div class="card"><div class="top">{logo}<div class="nm">{safe(r["name"])}</div></div>'
    if not game:
        lv = assess(r)
        risk_color = {"low": ACCENT if theme == "Mint" else "#22c55e", "medium": "#eab308", "high": "#ef4444"}[lv]
        out += f'<div class="risk-txt" style="color:{risk_color}">{L[lv]}</div>'

    ch = r["ch"]
    if game or ch is None:
        out += line(L["price"], "&#36;" + fmt_price(r["price"]))
    else:
        chg_color = ACCENT if (ch >= 0 and theme == "Mint") else ("#22c55e" if ch >= 0 else "#ef4444")
        out += (
            f'<div class="price-row">'
            f'<span class="price-val">&#36;{fmt_price(r["price"])}</span>'
            f'<span class="chg-val" style="color:{chg_color}">{ch:+.1f}%</span>'
            f'</div>'
        )

    out += line(L["liq"], "&#36;" + f"{r['liq']:,.0f}")
    out += line(L["vol"], "&#36;" + f"{r['vol']:,.0f}")
    if not game:
        out += line(L["age"], age(r["born"]))
        mint = html.escape(r["token"])
        chart_url = "https://www.geckoterminal.com/solana/pools/" + html.escape(r["pool"])
        rug_url = f"https://rugcheck.xyz/tokens/{mint}"
        solscan_url = f"https://solscan.io/token/{mint}"
        out += (
            f'<div class="card-foot">'
            f'<details><summary>{L["ca"]}</summary><code>{safe(r["token"])}</code></details>'
            f'<div class="links-row">'
            f'<a class="chart" href="{chart_url}" target="_blank">{L["chart"]}</a>'
            f'<a class="ext-link" href="{rug_url}" target="_blank">RugCheck</a>'
            f'<a class="ext-link" href="{solscan_url}" target="_blank">Solscan</a>'
            f'</div>'
            f'</div>'
        )
    return out + "</div>"


def mcap_card(c):
    if c["img"]:
        logo = (
            f'<img class="logo" src="{html.escape(c["img"])}" '
            f'onerror="this.style.display=\'none\'">'
        )
    else:
        logo = f'<div class="logo ph">{safe(str(c["symbol"] or "?")[:1])}</div>'

    ch = c["ch"]
    chg_html = ""
    if ch is not None:
        chg_color = ACCENT if (ch >= 0 and theme == "Mint") else ("#22c55e" if ch >= 0 else "#ef4444")
        chg_html = f'<span class="chg-val" style="color:{chg_color}">{ch:+.1f}%</span>'

    title = f"#{c['rank']} {c['symbol']}" if c.get("rank") else c["symbol"]
    return (
        f'<div class="card">'
        f'<div class="top">{logo}<div class="nm">{safe(title)} · {safe(c["name"])}</div></div>'
        f'<div class="price-row">'
        f'<span class="price-val">&#36;{fmt_price(c["price"])}</span>'
        f'{chg_html}'
        f'</div>'
        f'{line(L["mcap"], fmt_compact(c["mcap"]).replace("$", "&#36;"))}'
        f'{line(L["vol"], fmt_compact(c["vol"]).replace("$", "&#36;"))}'
        f'</div>'
    )


def show(rows, order=0):
    if not rows:
        st.caption(L["none"])
        return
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


def fetch_token_best_pool(mint):
    rows, _ = get_pools(f"networks/solana/tokens/{mint}/pools")
    mine = [r for r in rows if r["token"] == mint]
    if mine:
        return max(mine, key=lambda r: r["liq"])
    return rows[0] if rows else None


def answer(guess_up, name, ch):
    ss = st.session_state
    ok = (ch > 0) == guess_up
    ss["rounds"] += 1
    ss["score"] += int(ok)
    ss["last"] = (ok, name, ch)
    ss["idx"] += 1


try:
    trending, t1 = get_pools("networks/solana/trending_pools")
    new, t2 = get_pools("networks/solana/new_pools")
except Exception:
    st.error(L["err"])
    st.stop()


def not_junk(r):
    return r["liq"] >= 5000 and r["vol"] >= 1000


tab1, tab4, tab2, tab3 = st.tabs([L["digest"], L["watchlist"], L["game"], L["about"]])

with tab1:
    q = st.text_input(
        L["search"],
        placeholder=L["search"],
        label_visibility="collapsed",
    ).strip()
    when = datetime.fromtimestamp(min(t1, t2), ZoneInfo(zones[zone]))
    st.caption(L["updated"].format(t=f"{when:%H:%M} {zone}"))

    if q:
        st.subheader(L["results"])
        try:
            found, _ = get_pools("search/pools", q)
            best = {}
            for r in sorted(found, key=lambda r: r["liq"], reverse=True):
                if not hide or not_junk(r):
                    best.setdefault(r["token"], r)
            show(list(best.values()), order)
        except Exception:
            st.error(L["err"])

    tr = [r for r in trending if not hide or not_junk(r)]
    nw = [r for r in new if not hide or not_junk(r)]

    reality_check(tr)

    moved = sorted([r for r in tr if r["ch"] is not None], key=lambda r: r["ch"])
    gain = [r for r in reversed(moved) if r["ch"] > 0][:5]
    lose = [r for r in moved if r["ch"] < 0][:5]
    for title, rows in ((L["gainers"], gain), (L["losers"], lose)):
        with st.expander(title):
            for r in rows:
                st.markdown(
                    f"<p><b>{safe(r['name'])}</b> {r['ch']:+.1f}% ({L[assess(r)]})</p>",
                    unsafe_allow_html=True,
                )

    top_movers = sorted(moved, key=lambda r: abs(r["ch"]), reverse=True)[:3]
    post = [L["head"]] + [f"{r['name']} {r['ch']:+.0f}% ({L[assess(r)]})" for r in top_movers]
    with st.expander(L["copy_x"]):
        st.code("\n".join(post + ["Data by CoinGecko API"]), language=None)

    st.subheader(L["trending"])
    show(tr, order)
    st.subheader(L["new"])
    show(nw, order)
    st.subheader("Tokenized stocks (xStocks)")
    st.caption(L["stock_note"])
    stocks = []
    for mint in STOCKS:
        try:
            p_row = fetch_token_best_pool(mint)
            if p_row:
                stocks.append(p_row)
        except Exception:
            continue
    show(stocks)

    st.subheader(L["top_mcap"])
    st.caption(L["mcap_note"])
    try:
        mcap_coins = get_top_mcap()
        if mcap_coins:
            st.markdown('<div class="grid">' + "".join(mcap_card(c) for c in mcap_coins) + "</div>", unsafe_allow_html=True)
        else:
            st.caption(L["none"])
    except Exception:
        st.caption(L["err"])

with tab4:
    st.subheader(L["watchlist"])
    ic1, ic2 = st.columns([4, 1])
    mint_input = ic1.text_input(
        L["wl_input"],
        placeholder=L["wl_input"],
        label_visibility="collapsed",
    ).strip()
    if ic2.button(L["wl_add"]):
        if not mint_input or len(mint_input) < 20:
            st.warning(L["wl_invalid"])
        elif mint_input in st.session_state["watchlist"]:
            st.info(L["wl_exists"])
        else:
            st.session_state["watchlist"].append(mint_input)
            sync_watchlist_url(st.session_state["watchlist"])
            st.success(L["wl_added"])

    wl_mints = list(st.session_state["watchlist"])
    if not wl_mints:
        st.caption(L["wl_empty"])
    else:
        st.caption(L["wl_share"])
        st.code("?wl=" + ",".join(wl_mints), language=None)
        wl_rows = []
        for m in wl_mints:
            try:
                p_row = fetch_token_best_pool(m)
                if p_row:
                    wl_rows.append(p_row)
            except Exception:
                continue
        show(wl_rows)
        st.markdown("---")
        for m in wl_mints:
            rc1, rc2 = st.columns([5, 1])
            rc1.code(m)
            if rc2.button(L["wl_remove"], key=f"rm_{m}"):
                st.session_state["watchlist"].remove(m)
                sync_watchlist_url(st.session_state["watchlist"])
                st.rerun()

with tab2:
    ss = st.session_state
    ss.setdefault("score", 0)
    ss.setdefault("rounds", 0)
    ss.setdefault("last", None)
    pool = [r for r in trending + new if r["ch"] and not_junk(r)]
    ss.setdefault("idx", random.randrange(len(pool)) if pool else 0)
    st.subheader("Pump / Dump")
    st.caption(L["help"])
    if ss["last"]:
        ok, name, ch = ss["last"]
        word = "Right!" if ok else "Wrong."
        if lang == "Hinglish":
            word = "Sahi!" if ok else "Galat."
        st.markdown(f"<p>{word} {safe(name)} {ch:+.1f}%</p>", unsafe_allow_html=True)
    st.write(f"{L['score']}: {ss['score']} / {ss['rounds']}")
    if len(pool) < 3:
        st.info(L["none"])
    else:
        r = pool[ss["idx"] % len(pool)]
        st.markdown(card(r, game=True), unsafe_allow_html=True)
        b1, b2 = st.columns(2)
        b1.button("Pump", on_click=answer, args=(True, r["name"], r["ch"]))
        b2.button("Dump", on_click=answer, args=(False, r["name"], r["ch"]))

with tab3:
    st.markdown(f'<div class="box">{safe(L["info"])}</div>', unsafe_allow_html=True)
    st.caption("CoinGecko API: trending_pools, new_pools, search/pools, token pools, pool ohlcv, coins/markets")
    st.caption("Built for the Long Tail hackathon by CoinGecko API and Superteam.")

st.markdown('<div class="app-footer">Solana · CoinGecko API · Community</div>', unsafe_allow_html=True)
st.markdown(f'<div class="app-disc">{safe(L["disclaimer"])}</div>', unsafe_allow_html=True)
