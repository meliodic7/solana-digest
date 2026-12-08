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

try:
    KEY = st.secrets["COINGECKO_API_KEY"]
except Exception:
    KEY = os.environ.get("COINGECKO_API_KEY")

st.set_page_config(page_title="Solana Daily Digest", layout="wide")

ctrl_col, _ = st.columns([2.0, 8.0])
lang = ctrl_col.popover("Language").radio("Language / Bhasha", ["English", "Hinglish"], horizontal=True)

header_box = st.container()

BG = "#0b0c0e"
FG, DIM, CARD, LINE, MUTED = "#eceef0", "#9ea4ac", "#15171a", "#26292e", "#7c828a"
BTN_BG, BTN_FG = "#f4f4f4", "#111111"

st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&display=swap');
.stApp {{ background: {BG}; font-family: 'Inter', sans-serif; }}
[data-testid="stHeader"] {{ background: transparent; }}
[data-testid="stToolbar"] {{ display: none; }}
.stApp, .stApp p, .stApp span, .stApp label, .stApp h1, .stApp h2, .stApp h3,
.stApp div[data-testid="stCaptionContainer"] {{ color: {FG} !important; }}
.eyebrow {{ font-size: 12px; letter-spacing: 0.18em; text-transform: uppercase; color: {MUTED}; margin: 20px 0 8px; }}
.hero {{ font-size: clamp(40px, 9vw, 84px); line-height: 1.02; font-weight: 600; letter-spacing: -0.04em; margin: 0 0 12px; }}
.dim, .sub {{ color: {DIM}; font-style: normal; }}
.stApp .stButton button {{ background: {BTN_BG}; border: none; border-radius: 10px; }}
.stApp .stButton button p {{ color: {BTN_FG} !important; }}
.stApp div[data-baseweb="input"], .stApp input, .stApp div[data-baseweb="select"] > div {{ background: {CARD} !important; color: {FG} !important; }}
.grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(260px, 1fr)); gap: 12px; }}
.card, .box {{ background: {CARD}; border: 1px solid {LINE}; border-radius: 16px; padding: 14px; }}
.box {{ margin-bottom: 10px; }}
.top {{ display: flex; align-items: center; gap: 10px; margin-bottom: 8px; }}
.logo {{ width: 36px; height: 36px; border-radius: 50%; object-fit: cover; flex-shrink: 0; }}
.ph {{ display: flex; align-items: center; justify-content: center; background: {LINE}; }}
.nm {{ font-weight: 600; flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }}
.tags {{ display: flex; align-items: center; gap: 5px; flex-wrap: wrap; }}
.badge {{ color: #fff !important; font-size: 11px; padding: 2px 8px; border-radius: 999px; white-space: nowrap; }}
.stamp {{ color: {FG} !important; border: 1px solid {FG}; background: transparent; font-size: 10px; font-weight: 600; letter-spacing: 0.08em; text-transform: uppercase; padding: 2px 7px; border-radius: 4px; white-space: nowrap; }}
.row {{ display: flex; justify-content: space-between; font-size: 13px; padding: 2px 0; }}
.lb, .why {{ color: {MUTED}; font-size: 12px; }}
.why {{ margin-bottom: 8px; }}
.stApp code {{ background: {LINE}; color: {FG}; font-size: 11px; word-break: break-all; user-select: all; }}
.stApp a.chart {{ display: block; margin-top: 8px; font-size: 13px; color: {FG}; text-decoration: underline; }}
.stApp span.dim {{ color: {DIM} !important; }}
.stApp .block-container {{ padding-top: 1.5rem; }}
.card {{ padding: 10px 12px; border-radius: 12px; }}
.card .top {{ margin-bottom: 4px; }}
.card .logo {{ width: 26px; height: 26px; }}
.card .nm {{ font-size: 14px; }}
.card .row {{ font-size: 12px; padding: 0; line-height: 1.5; }}
.card .why {{ font-size: 11px; margin-bottom: 4px; }}
.card summary {{ font-size: 12px; margin-top: 4px; cursor: pointer; }}
.card a.chart {{ margin-top: 4px; font-size: 12px; }}
.stApp [data-testid="stPopover"] {{ margin-bottom: 6px; }}
.stApp [data-testid="stPopover"] button {{ background: {CARD}; border: 1px solid {LINE}; border-radius: 12px; padding: 6px 14px; }}
[data-testid="stPopoverBody"] {{ background: {CARD} !important; border: 1px solid {LINE}; }}
[data-testid="stPopoverBody"] p, [data-testid="stPopoverBody"] label {{ color: {FG} !important; }}
.stApp pre, .stApp pre code {{ background: {CARD} !important; color: {FG} !important; }}
.stApp pre code span {{ color: {FG} !important; }}
.stApp [data-testid="stExpander"] details, .stApp [data-testid="stExpander"] summary {{ background: {CARD} !important; border-color: {LINE}; border-radius: 12px; }}
.app-footer {{ text-align: center; color: {MUTED} !important; font-size: 13px; letter-spacing: 0.01em; margin: 36px 0 18px; padding-top: 16px; border-top: 1px solid {LINE}; }}
@media (max-width: 640px) {{
.grid {{ grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 8px; }}
.card {{ padding: 8px; }}
.card .top {{ flex-wrap: wrap; gap: 6px; }}
.card .logo {{ width: 20px; height: 20px; }}
.card .nm {{ font-size: 12px; }}
.card .badge, .card .stamp {{ font-size: 9px; padding: 1px 6px; }}
.card .why {{ display: none; }}
.card .row, .card .row .lb, .card summary, .card a.chart {{ font-size: 11px; }}
}}
</style>
""", unsafe_allow_html=True)

T = {
    "English": {
        "digest": "Digest", "game": "Game", "about": "About",
        "gainers": "Top gainers", "losers": "Top losers",
        "copy_x": "Copy for X", "trending": "Trending tokens", "new": "New tokens",
        "watchlist": "Watchlist", "wl_input": "Paste Solana token mint address",
        "wl_add": "Add", "wl_remove": "Remove", "wl_empty": "No tokens in watchlist yet.",
        "wl_added": "Added to watchlist.", "wl_exists": "Already in watchlist.", "wl_invalid": "Enter a valid mint address.",
        "wl_share": "Shareable watchlist URL",
        "health": "Health", "verified": "Verified",
        "results": "Search results", "sort": "Sort by",
        "sorts": ["Default", "Volume", "Liquidity", "24h change", "Newest"],
        "price": "Price", "change": "24h change", "liq": "Liquidity", "vol": "Volume 24h",
        "age": "Pool age", "ca": "Contract address", "chart": "View chart",
        "low": "Low risk", "medium": "Medium risk", "high": "High risk",
        "r_liq": "Liquidity is only {v}", "r_vol": "24h volume is only {v}",
        "r_move": "Price moved {v} in 24h", "r_ok": "Healthy liquidity and volume.",
        "hide": "Hide junk tokens", "search": "Search any Solana token, then press Enter",
        "refresh": "Refresh", "updated": "Updated {t}. Data refreshes every 5 minutes.",
        "none": "No token found.", "head": "Solana movers today:",
        "disclaimer": "This is not financial advice. The risk label is a simple rule, not a prediction. Do your own research.",
        "nokey": "API key is not set.", "err": "Could not load data. Try again in a minute.",
        "help": "Did this token go up or down in the last 24 hours?",
        "right": "Right!", "wrong": "Wrong.", "score": "Score",
        "info": "Liquidity is the money in the trading pool. Volume is how much was traded in 24 hours. Low values mean higher risk.",
    },
    "Hinglish": {
        "digest": "Digest", "game": "Game", "about": "About",
        "gainers": "Sabse zyada upar", "losers": "Sabse zyada neeche",
        "copy_x": "X ke liye copy karo", "trending": "Trending tokens", "new": "Naye tokens",
        "watchlist": "Watchlist", "wl_input": "Solana token ka mint address paste karo",
        "wl_add": "Add karo", "wl_remove": "Hatao", "wl_empty": "Watchlist abhi khali hai.",
        "wl_added": "Watchlist mein add ho gaya.", "wl_exists": "Ye pehle se watchlist mein hai.", "wl_invalid": "Sahi mint address daalo.",
        "wl_share": "Shareable watchlist params",
        "health": "Health", "verified": "Verified",
        "results": "Search results", "sort": "Sort karo",
        "sorts": ["Default", "Volume", "Liquidity", "24h change", "Sabse naye"],
        "price": "Price", "change": "24h change", "liq": "Liquidity", "vol": "Volume 24h",
        "age": "Pool kitna purana", "ca": "Contract address", "chart": "Chart dekho",
        "low": "Kam risk", "medium": "Medium risk", "high": "Zyada risk",
        "r_liq": "Liquidity sirf {v} hai", "r_vol": "24h volume sirf {v} hai",
        "r_move": "Price 24h mein {v} hila", "r_ok": "Liquidity aur volume theek hai.",
        "hide": "Kachra tokens chhupao", "search": "Koi bhi Solana token likho, phir Enter",
        "refresh": "Refresh", "updated": "{t} pe update hua. Data har 5 minute mein refresh hota hai.",
        "none": "Koi token nahi mila.", "head": "Solana ke aaj ke movers:",
        "disclaimer": "Ye financial advice nahi hai. Risk label simple rule hai, prediction nahi. Khud research karo.",
        "nokey": "API key set nahi hai.", "err": "Data load nahi hua. Ek minute baad try karo.",
        "help": "Pichhle 24 ghante mein ye token upar gaya ya neeche?",
        "right": "Sahi!", "wrong": "Galat.", "score": "Score",
        "info": "Liquidity trading pool ka paisa hai. Volume 24 ghante ka trade hai. Dono kam ho to risk zyada.",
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

header_box.markdown(
    '<div class="eyebrow">Data by CoinGecko API</div>'
    '<div class="hero">Solana<br><span class="dim">Daily digest.</span></div>',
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


def refresh_all():
    get_pools.clear()
    from_peak.clear()


def reality_check(rows):
    en = lang == "English"
    st.subheader("Reality check" if en else "Asli haal")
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
    head = (
        f"{bad} of {len(falls)} trending pools are 50% or more below their 3-day high."
        if en
        else f"{len(falls)} mein se {bad} trending pools apne 3 din ke high se 50% ya zyada neeche hain."
    )
    st.markdown(f"<h3>{head}</h3>", unsafe_allow_html=True)
    with st.expander("See which pools" if en else "Kaunse pools dekho"):
        for d, name in falls[:5]:
            st.markdown(f"<p><b>{safe(name)}</b> {d:.0f}%</p>", unsafe_allow_html=True)
    st.caption(
        "Based on hourly closing prices, up to the last 72 hours. Newer pools have less history."
        if en
        else "Hourly closing price se, pichhle 72 ghante tak. Naye pools ki history kam hoti hai."
    )
    st.code(head + "\nData by CoinGecko API", language=None)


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


def health_score(r):
    pts = 0
    if r["liq"] >= 100000:
        pts += 40
    elif r["liq"] >= 25000:
        pts += 25
    elif r["liq"] >= 5000:
        pts += 10

    if r["vol"] >= 50000:
        pts += 35
    elif r["vol"] >= 5000:
        pts += 20
    elif r["vol"] >= 1000:
        pts += 10

    ch = abs(r["ch"] or 0)
    if ch <= 35:
        pts += 25
    elif ch <= 100:
        pts += 12
    else:
        pts += 4

    return min(100, pts)


def is_verified(r):
    if r.get("token") in STOCKS:
        return True
    return health_score(r) >= 75 and r["liq"] >= 50000 and r["vol"] >= 25000


def assess(r):
    score, why = 0, []
    ch = r["ch"] or 0
    if r["liq"] < 25000:
        score += 2 if r["liq"] < 5000 else 1
        why.append(("liq", "$" + f"{r['liq']:,.0f}"))
    if abs(ch) > 100 or ch <= -50:
        score += 2 if (ch > 500 or ch < -80) else 1
        why.append(("move", f"{ch:+.0f}%"))
    if r["vol"] < 1000:
        score += 1
        why.append(("vol", "$" + f"{r['vol']:,.0f}"))
    level = "high" if score >= 2 else "medium" if score == 1 else "low"
    return level, why


def fmt_price(p):
    if p >= 1:
        return f"{p:,.2f}"
    if p >= 0.01:
        return f"{p:.4f}"
    return f"{p:.10f}"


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
    out = f'<div class="card"><div class="top">{logo}<div class="nm">{safe(r["name"])}</div>'
    if not game:
        lv, why = assess(r)
        color = {"low": "#16a34a", "medium": "#d97706", "high": "#dc2626"}[lv]
        text = ". ".join(L["r_" + k].format(v=v) for k, v in why) + "." if why else L["r_ok"]
        stamp_html = f'<span class="stamp">{L["verified"]}</span>' if is_verified(r) else ""
        out += (
            f'<div class="tags">{stamp_html}'
            f'<b class="badge" style="background:{color}">{L[lv]}</b></div></div>'
        )
        out += f'<div class="why">{safe(text)}</div>'
    else:
        out += "</div>"
    out += line(L["price"], "&#36;" + fmt_price(r["price"]))
    if not game:
        ch = r["ch"]
        if ch is None:
            out += line(L["change"], "-")
        else:
            out += line(L["change"], f"{ch:+.1f}%", "#16a34a" if ch >= 0 else "#dc2626")
    out += line(L["liq"], "&#36;" + f"{r['liq']:,.0f}")
    out += line(L["vol"], "&#36;" + f"{r['vol']:,.0f}")
    if not game:
        out += line(L["health"], f"{health_score(r)}/100")
        out += line(L["age"], age(r["born"]))
        out += f'<details><summary>{L["ca"]}</summary><code>{safe(r["token"])}</code></details>'
        url = "https://www.geckoterminal.com/solana/pools/" + html.escape(r["pool"])
        out += f'<a class="chart" href="{url}" target="_blank">{L["chart"]}</a>'
    return out + "</div>"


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
    return r["liq"] >= 1000 and r["vol"] >= 100


tab1, tab4, tab2, tab3 = st.tabs([L["digest"], L["watchlist"], L["game"], L["about"]])

with tab1:
    q = st.text_input(
        L["search"],
        placeholder=L["search"],
        label_visibility="collapsed",
    ).strip()
    with st.popover("Options"):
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
        st.button(L["refresh"], on_click=refresh_all)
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
    # New pools have little history, so use a lighter filter
    nw = [r for r in new if not hide or r["liq"] >= 500]

    reality_check(tr)

    moved = sorted([r for r in tr if r["ch"] is not None], key=lambda r: r["ch"])
    gain = [r for r in reversed(moved) if r["ch"] > 0][:5]
    lose = [r for r in moved if r["ch"] < 0][:5]
    for title, rows in ((L["gainers"], gain), (L["losers"], lose)):
        with st.expander(title):
            for r in rows:
                st.markdown(
                    f"<p><b>{safe(r['name'])}</b> {r['ch']:+.1f}% "
                    f"({L[assess(r)[0]]})</p>",
                    unsafe_allow_html=True,
                )

    top_movers = sorted(moved, key=lambda r: abs(r["ch"]), reverse=True)[:3]
    post = [L["head"]] + [f"{r['name']} {r['ch']:+.0f}% ({L[assess(r)[0]]})" for r in top_movers]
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
    st.caption(L["disclaimer"])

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
    st.caption("Coingecko API: trending_pools, new_pools, search/pools, token pools, pool ohlcv")
    st.caption("Built for the Long Tail hackathon by Coingecko API and Superteam.")
    st.caption(L["disclaimer"])

st.markdown('<div class="app-footer">Solana · CoinGecko API · Community</div>', unsafe_allow_html=True)
