
import os
import html
import random
import requests
import streamlit as st

BASE = "https://pro-api.coingecko.com/api/v3/onchain/networks/solana"

try:
    KEY = st.secrets["COINGECKO_API_KEY"]
except Exception:
    KEY = os.environ.get("COINGECKO_API_KEY")

st.set_page_config(page_title="Solana Daily Digest", layout="wide")

c1, c2 = st.columns(2)
lang = c1.radio("Language / Bhasha", ["English", "Hinglish"], horizontal=True)
theme = c2.radio("Theme", ["Dark", "Light"], horizontal=True)

if theme == "Dark":
    BG = "radial-gradient(900px 420px at 0% 0%, #2a2a2a 0%, #0b0b0b 65%) #0b0b0b"
    FG, DIM, CARD, LINE, MUTED = "#f5f5f5", "#9a9a9a", "#141414", "#2a2a2a", "#8a8a8a"
    BTN_BG, BTN_FG = "#f4f4f4", "#111111"
else:
    BG = "#ffffff"
    FG, DIM, CARD, LINE, MUTED = "#111111", "#8a8a8a", "#f5f5f5", "#e2e2e2", "#6b7280"
    BTN_BG, BTN_FG = "#111111", "#ffffff"

st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&display=swap');
.stApp {{ background: {BG}; font-family: 'Inter', sans-serif; }}
[data-testid="stHeader"] {{ background: transparent; }}
.stApp, .stApp p, .stApp span, .stApp label, .stApp h1, .stApp h2, .stApp h3,
.stApp div[data-testid="stCaptionContainer"] {{ color: {FG} !important; }}
.stApp h2, .stApp h3 {{ font-weight: 500; letter-spacing: -0.01em; }}
.eyebrow {{ font-size: 12px; letter-spacing: 0.18em; text-transform: uppercase; color: {MUTED}; margin: 24px 0 8px; }}
.hero {{ font-size: clamp(40px, 9vw, 84px); line-height: 1.02; font-weight: 600; letter-spacing: -0.04em; margin: 0 0 12px; }}
.hero .dim {{ color: {DIM}; font-style: normal; }}
.sub {{ font-size: 16px; color: {DIM}; margin-bottom: 8px; }}
.stApp .stButton button {{ background: {BTN_BG}; border: none; border-radius: 10px; }}
.stApp .stButton button p {{ color: {BTN_FG} !important; font-weight: 500; }}
.stApp button[data-baseweb="tab"] {{ background: transparent; }}
.stApp div[data-baseweb="tab-highlight"] {{ background: {FG}; }}
.grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(260px, 1fr)); gap: 12px; }}
.card {{ background: {CARD}; border: 1px solid {LINE}; border-radius: 16px; padding: 14px; }}
.top {{ display: flex; align-items: center; gap: 10px; margin-bottom: 8px; }}
.logo {{ width: 36px; height: 36px; border-radius: 50%; object-fit: cover; flex-shrink: 0; }}
.ph {{ display: flex; align-items: center; justify-content: center; background: {LINE}; font-weight: 700; }}
.nm {{ font-weight: 600; flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }}
.badge {{ color: #fff; font-size: 11px; padding: 2px 8px; border-radius: 999px; white-space: nowrap; }}
.row {{ display: flex; justify-content: space-between; font-size: 13px; padding: 2px 0; }}
.lb {{ color: {MUTED}; }}
</style>
""", unsafe_allow_html=True)

T = {
    "English": {
        "tab_digest": "Digest",
        "tab_game": "Game",
        "summary": "Today's summary",
        "trending": "Trending tokens",
        "new": "New tokens",
        "up": "up",
        "down": "down",
        "move": "moved {pct:.1f}% {d} in 24 hours.",
        "n_liq": "liquidity is very low, it may be hard to sell",
        "n_pump": "such a fast rise is often a pump",
        "price": "Price",
        "change": "24h change",
        "liq": "Liquidity",
        "vol": "Volume 24h",
        "low": "Low risk",
        "medium": "Medium risk",
        "high": "High risk",
        "hide": "Hide junk tokens (liquidity under $1,000)",
        "risk_note": "Risk label is a simple rule based on liquidity, volume and price move.",
        "disclaimer": "This is not financial advice.",
        "nokey": "API key is not set.",
        "err": "Could not load data. Please try again in a minute.",
        "game_title": "Pump or Dump?",
        "game_help": "Guess: did this token go up or down in the last 24 hours?",
        "g_up": "Pump 📈",
        "g_dn": "Dump 📉",
        "right": "Right! {name} moved {ch:+.1f}%.",
        "wrong": "Wrong. {name} moved {ch:+.1f}%.",
        "score": "Score: {s} / {n}",
        "few": "Not enough tokens right now. Try again later.",
    },
    "Hinglish": {
        "tab_digest": "Digest",
        "tab_game": "Game",
        "summary": "Aaj ka summary",
        "trending": "Trending tokens",
        "new": "Naye tokens",
        "up": "upar",
        "down": "neeche",
        "move": "24 ghante mein {pct:.1f}% {d}.",
        "n_liq": "liquidity bahut kam hai, bechna mushkil ho sakta hai",
        "n_pump": "itni tez badhat aksar pump hoti hai",
        "price": "Price",
        "change": "24h change",
        "liq": "Liquidity",
        "vol": "Volume 24h",
        "low": "Kam risk",
        "medium": "Medium risk",
        "high": "Zyada risk",
        "hide": "Kachra tokens chhupao (liquidity $1,000 se kam)",
        "risk_note": "Risk label ek simple rule hai: liquidity, volume aur price move se.",
        "disclaimer": "Ye financial advice nahi hai.",
        "nokey": "API key set nahi hai.",
        "err": "Data load nahi hua. Ek minute baad dobara try karo.",
        "game_title": "Pump ya Dump?",
        "game_help": "Guess karo: pichhle 24 ghante mein ye token upar gaya ya neeche?",
        "g_up": "Pump 📈",
        "g_dn": "Dump 📉",
        "right": "Sahi! {name} {ch:+.1f}% hua.",
        "wrong": "Galat. {name} {ch:+.1f}% hua.",
        "score": "Score: {s} / {n}",
        "few": "Abhi kaafi tokens nahi hain. Thodi der baad try karo.",
    },
}
L = T[lang]

sub = ("What moved on Solana today. Simple words, clear risk."
       if lang == "English"
       else "Solana pe aaj kya hilla. Simple bhasha, saaf risk.")
st.markdown(
    '<div class="eyebrow">Live on Solana</div>'
    '<div class="hero">Solana<br><em class="dim">Daily digest.</em></div>'
    f'<div class="sub">{sub}</div>',
    unsafe_allow_html=True,
)
st.caption("Data by Coingecko API")

if not KEY:
    st.error(L["nokey"])
    st.stop()


def safe(s):
    return html.escape(str(s)).replace("$", "&#36;")


@st.cache_data(ttl=300)
def get_pools(kind):
    r = requests.get(f"{BASE}/{kind}",
                     headers={"x-cg-pro-api-key": KEY},
                     params={"include": "base_token"}, timeout=20)
    r.raise_for_status()
    js = r.json()
    imgs = {}
    for t in js.get("included", []):
        if t.get("type") == "token":
            url = (t.get("attributes") or {}).get("image_url")
            if isinstance(url, str) and url.startswith("http"):
                imgs[t.get("id")] = url
    rows = []
    for p in js.get("data", []):
        a = p["attributes"]
        ch = (a.get("price_change_percentage") or {}).get("h24")
        rel = (p.get("relationships") or {}).get("base_token") or {}
        tok = (rel.get("data") or {}).get("id")
        rows.append({
            "name": a.get("name"),
            "price": float(a.get("base_token_price_usd") or 0),
            "ch": float(ch) if ch else None,
            "liq": float(a.get("reserve_in_usd") or 0),
            "vol": float((a.get("volume_usd") or {}).get("h24") or 0),
            "img": imgs.get(tok),
        })
    return rows


RISK_COLORS = {"low": "#16a34a", "medium": "#d97706", "high": "#dc2626"}


def risk(r):
    score = 0
    if r["liq"] < 5000:
        score += 2
    elif r["liq"] < 25000:
        score += 1
    if r["ch"] is not None:
        if abs(r["ch"]) > 500:
            score += 2
        elif abs(r["ch"]) > 100:
            score += 1
    if r["vol"] < 1000:
        score += 1
    if score >= 3:
        return "high"
    if score >= 1:
        return "medium"
    return "low"


def note(r):
    out = []
    if r["liq"] < 10000:
        out.append(L["n_liq"])
    if r["ch"] is not None and r["ch"] > 500:
        out.append(L["n_pump"])
    return " ⚠️ " + ", ".join(out) + "." if out else ""


def fmt_price(p):
    if p >= 1:
        return f"{p:,.2f}"
    if p >= 0.01:
        return f"{p:.4f}"
    return f"{p:.10f}"


def logo(r):
    if r["img"]:
        return f'<img class="logo" src="{html.escape(r["img"])}" loading="lazy">'
    first = safe(str(r["name"] or "?")[:1])
    return f'<div class="logo ph">{first}</div>'


def line(label, value, color=None):
    style = f' style="color:{color}"' if color else ""
    return f'<div class="row"><small class="lb">{label}</small><b{style}>{value}</b></div>'


def card(r):
    lv = risk(r)
    if r["ch"] is None:
        chtxt, chcol = "-", MUTED
    else:
        chtxt = f"{r['ch']:+.1f}%"
        chcol = "#16a34a" if r["ch"] >= 0 else "#dc2626"
    return (
        '<div class="card"><div class="top">'
        + logo(r)
        + f'<div class="nm">{safe(r["name"])}</div>'
        + f'<b class="badge" style="background:{RISK_COLORS[lv]}">{L[lv]}</b></div>'
        + line(L["price"], "&#36;" + fmt_price(r["price"]))
        + line(L["change"], chtxt, chcol)
        + line(L["liq"], "&#36;" + f"{r['liq']:,.0f}")
        + line(L["vol"], "&#36;" + f"{r['vol']:,.0f}")
        + "</div>"
    )


def game_card(r):
    return (
        '<div class="card"><div class="top">'
        + logo(r)
        + f'<div class="nm">{safe(r["name"])}</div></div>'
        + line(L["price"], "&#36;" + fmt_price(r["price"]))
        + line(L["liq"], "&#36;" + f"{r['liq']:,.0f}")
        + line(L["vol"], "&#36;" + f"{r['vol']:,.0f}")
        + "</div>"
    )


def cards(rows):
    html_str = '<div class="grid">' + "".join(card(r) for r in rows) + "</div>"
    st.markdown(html_str, unsafe_allow_html=True)


def answer(guess_up, name, ch):
    ss = st.session_state
    ok = (ch > 0) == guess_up
    ss["rounds"] += 1
    ss["score"] += 1 if ok else 0
    ss["last"] = (ok, name, ch)
    ss["idx"] += 1


def game(pool):
    ss = st.session_state
    ss.setdefault("score", 0)
    ss.setdefault("rounds", 0)
    ss.setdefault("last", None)
    ss.setdefault("idx", random.randint(0, 50))
    st.subheader(L["game_title"])
    st.caption(L["game_help"])
    if len(pool) < 3:
        st.info(L["few"])
        return
    if ss["last"]:
        ok, nm, chg = ss["last"]
        msg = (L["right"] if ok else L["wrong"]).format(name=nm, ch=chg)
        mark = "✅" if ok else "❌"
        st.markdown(f"<p>{mark} {safe(msg)}</p>", unsafe_allow_html=True)
    sc = L["score"].format(s=ss["score"], n=ss["rounds"])
    st.markdown(f"<p><b>{safe(sc)}</b></p>", unsafe_allow_html=True)
    r = pool[ss["idx"] % len(pool)]
    st.markdown('<div class="grid">' + game_card(r) + "</div>", unsafe_allow_html=True)
    b1, b2 = st.columns(2)
    b1.button(L["g_up"], key="g_up", on_click=answer,
              args=(True, r["name"], r["ch"]), use_container_width=True)
    b2.button(L["g_dn"], key="g_dn", on_click=answer,
              args=(False, r["name"], r["ch"]), use_container_width=True)


try:
    trending = get_pools("trending_pools")
    new = get_pools("new_pools")
except Exception:
    st.error(L["err"])
    st.stop()

tab1, tab2 = st.tabs([L["tab_digest"], L["tab_game"]])

with tab1:
    hide = st.checkbox(L["hide"], value=True)
    tr = [r for r in trending if r["liq"] >= 1000] if hide else trending
    nw = [r for r in new if r["liq"] >= 1000] if hide else new

    st.subheader(L["summary"])
    movers = sorted([t for t in tr if t["ch"] is not None],
                    key=lambda t: abs(t["ch"]), reverse=True)[:5]
    for t in movers:
        d = L["up"] if t["ch"] > 0 else L["down"]
        txt = L["move"].format(pct=abs(t["ch"]), d=d)
        st.markdown(f"<p><b>{safe(t['name'])}</b> {safe(txt)}{safe(note(t))}</p>",
                    unsafe_allow_html=True)

    st.subheader(L["trending"])
    cards(tr)
    st.subheader(L["new"])
    cards(nw)
    st.caption(L["risk_note"])
    st.caption(L["disclaimer"])

with tab2:
    pool = [r for r in trending + new
            if r["ch"] is not None and r["ch"] != 0 and r["liq"] >= 1000]
    game(pool)
