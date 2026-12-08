 import os
import html
import time
import random
import requests
import streamlit as st
from datetime import datetime, timezone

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
    FG, DIM, CARD, LINE, MUTED = "#111111", "#6b7280", "#f5f5f5", "#e2e2e2", "#6b7280"
    BTN_BG, BTN_FG = "#111111", "#ffffff"

st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&display=swap');
.stApp {{ background: {BG}; font-family: 'Inter', sans-serif; }}
[data-testid="stHeader"] {{ background: transparent; }}
[data-testid="stToolbar"] {{ display: none; }}
.stApp, .stApp p, .stApp span, .stApp label, .stApp h1, .stApp h2, .stApp h3,
.stApp div[data-testid="stCaptionContainer"] {{ color: {FG} !important; }}
.stApp h2, .stApp h3 {{ font-weight: 500; letter-spacing: -0.01em; }}
.eyebrow {{ font-size: 12px; letter-spacing: 0.18em; text-transform: uppercase; color: {MUTED}; margin: 24px 0 8px; }}
.hero {{ font-size: clamp(40px, 9vw, 84px); line-height: 1.02; font-weight: 600; letter-spacing: -0.04em; margin: 0 0 12px; }}
.hero .dim {{ color: {DIM}; font-style: normal; }}
.sub {{ font-size: 16px; color: {DIM}; margin-bottom: 8px; }}
.stApp .stButton button {{ background: {BTN_BG}; border: none; border-radius: 10px; }}
.stApp .stButton button p {{ color: {BTN_FG} !important; font-weight: 500; }}
.stApp div[data-baseweb="input"], .stApp div[data-baseweb="input"] input {{ background: {CARD} !important; color: {FG} !important; }}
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
.why {{ font-size: 12px; line-height: 1.45; color: {MUTED}; margin: 0 0 8px; }}
.box {{ background: {CARD}; border: 1px solid {LINE}; border-radius: 16px; padding: 14px; margin-bottom: 10px; }}
.box .bd {{ font-size: 14px; line-height: 1.6; color: {DIM}; margin-top: 4px; }}
.box code {{ background: {LINE}; color: {FG}; padding: 1px 6px; border-radius: 6px; font-size: 12px; word-break: break-all; }}
</style>
""", unsafe_allow_html=True)

T = {
    "English": {
        "tab_digest": "Digest",
        "tab_game": "Game",
        "tab_about": "About",
        "summary": "Today's summary",
        "copy_x": "Copy for X",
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
        "r_liq": "Liquidity is only {v}",
        "r_vol": "24h volume is only {v}",
        "r_move": "Price moved {v} in 24h",
        "r_ok": "Healthy liquidity and volume.",
        "hide": "Hide junk tokens (very low liquidity or volume)",
        "search": "Search a token, for example SOL",
        "refresh": "Refresh",
        "updated": "Updated {t}. Data refreshes every 5 minutes.",
        "none": "No token found.",
        "tw_head": "Solana movers today:",
        "disclaimer": "This is not financial advice. Crypto is risky and prices can fall fast. The risk label is a simple rule, not a prediction. Always do your own research.",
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
        "about_title": "What is this?",
        "about": [
            ("Liquidity", "Money sitting in the trading pool. Low liquidity means a token is hard to sell, and the price can jump on small trades."),
            ("Volume 24h", "How much was traded in the last 24 hours. Very low volume means few people trade it."),
            ("Pump", "A very fast rise. It can fall just as fast."),
            ("Risk label", "A simple rule using liquidity, volume and price move. It is a signal to be careful, not a prediction."),
        ],
        "src_title": "Where the data comes from",
        "src_logo": "token logos",
        "made": "Built for the Long Tail hackathon by Coingecko API and Superteam.",
    },
    "Hinglish": {
        "tab_digest": "Digest",
        "tab_game": "Game",
        "tab_about": "About",
        "summary": "Aaj ka summary",
        "copy_x": "X ke liye copy karo",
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
        "r_liq": "Liquidity sirf {v} hai",
        "r_vol": "24h volume sirf {v} hai",
        "r_move": "Price 24h mein {v} hila",
        "r_ok": "Liquidity aur volume theek hai.",
        "hide": "Kachra tokens chhupao (liquidity ya volume bahut kam)",
        "search": "Token dhundho, jaise SOL",
        "refresh": "Refresh",
        "updated": "{t} pe update hua. Data har 5 minute mein refresh hota hai.",
        "none": "Koi token nahi mila.",
        "tw_head": "Solana ke aaj ke movers:",
        "disclaimer": "Ye financial advice nahi hai. Crypto mein risk hota hai aur price tezi se gir sakta hai. Risk label ek simple rule hai, prediction nahi. Khud research zaroor karo.",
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
        "about_title": "Ye kya hai?",
        "about": [
            ("Liquidity", "Trading pool mein jo paisa pada hai. Liquidity kam ho to token bechna mushkil hota hai, aur chhote trade se bhi price kood sakta hai."),
            ("Volume 24h", "Pichhle 24 ghante mein kitna trade hua. Volume bahut kam ho to bahut kam log is token ko kharidte-bechte hain."),
            ("Pump", "Bahut tez badhat. Utni hi tezi se gir bhi sakta hai."),
            ("Risk label", "Liquidity, volume aur price move se bana ek simple rule. Ye savdhan rehne ka ishara hai, prediction nahi."),
        ],
        "src_title": "Data kahan se aata hai",
        "src_logo": "token ke logo",
        "made": "Long Tail hackathon (Coingecko API aur Superteam) ke liye banaya gaya.",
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
    return rows, time.time()


RISK_COLORS = {"low": "#16a34a", "medium": "#d97706", "high": "#dc2626"}


def assess(r):
    score = 0
    why = []
    if r["liq"] < 5000:
        score += 2
        why.append(("liq", r["liq"]))
    elif r["liq"] < 25000:
        score += 1
        why.append(("liq", r["liq"]))
    if r["ch"] is not None:
        if abs(r["ch"]) > 500:
            score += 2
            why.append(("move", r["ch"]))
        elif abs(r["ch"]) > 100:
            score += 1
            why.append(("move", r["ch"]))
    if r["vol"] < 1000:
        score += 1
        why.append(("vol", r["vol"]))
    if score >= 3:
        level = "high"
    elif score >= 1:
        level = "medium"
    else:
        level = "low"
    return level, why


def why_text(why):
    if not why:
        return L["r_ok"]
    parts = []
    for key, val in why:
        if key == "move":
            v = f"{val:+.0f}%"
        else:
            v = "$" + f"{val:,.0f}"
        parts.append(L["r_" + key].format(v=v))
    return ". ".join(parts) + "."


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
    lv, why = assess(r)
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
        + f'<div class="why">{safe(why_text(why))}</div>'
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
    if not rows:
        st.caption(L["none"])
        return
    html_str = '<div class="grid">' + "".join(card(r) for r in rows) + "</div>"
    st.markdown(html_str, unsafe_allow_html=True)


def box(title, body):
    return (f'<div class="box"><b>{safe(title)}</b>'
            f'<div class="bd">{body}</div></div>')


def tweet_text(rows):
    top = sorted([t for t in rows if t["ch"] is not None],
                 key=lambda t: abs(t["ch"]), reverse=True)[:3]
    lines = [L["tw_head"]]
    for t in top:
        lv, _ = assess(t)
        lines.append(f"{t['name']} {t['ch']:+.0f}% ({L[lv]})")
    lines.append("Data by Coingecko API")
    return "\n".join(lines)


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
        was_ok, nm, chg = ss["last"]
        msg = (L["right"] if was_ok else L["wrong"]).format(name=nm, ch=chg)
        mark = "✅" if was_ok else "❌"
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
    trending, t1 = get_pools("trending_pools")
    new, t2 = get_pools("new_pools")
except Exception:
    st.error(L["err"])
    st.stop()

stamp = datetime.fromtimestamp(min(t1, t2), timezone.utc).strftime("%H:%M UTC")


def not_junk(r):
    return r["liq"] >= 1000 and r["vol"] >= 100


tab1, tab2, tab3 = st.tabs([L["tab_digest"], L["tab_game"], L["tab_about"]])

with tab1:
    s1, s2 = st.columns([3, 1])
    q = s1.text_input(L["search"], placeholder=L["search"],
                      label_visibility="collapsed")
    s2.button(L["refresh"], key="refresh", on_click=get_pools.clear,
              use_container_width=True)
    st.caption(L["updated"].format(t=stamp))
    hide = st.checkbox(L["hide"], value=True)

    tr0 = [r for r in trending if not_junk(r)] if hide else trending
    nw0 = [r for r in new if not_junk(r)] if hide else new
    needle = (q or "").strip().lower()
    tr = [r for r in tr0 if needle in str(r["name"] or "").lower()]
    nw = [r for r in nw0 if needle in str(r["name"] or "").lower()]

    st.subheader(L["summary"])
    movers = sorted([t for t in tr0 if t["ch"] is not None],
                    key=lambda t: abs(t["ch"]), reverse=True)[:5]
    for t in movers:
        d = L["up"] if t["ch"] > 0 else L["down"]
        txt = L["move"].format(pct=abs(t["ch"]), d=d)
        st.markdown(f"<p><b>{safe(t['name'])}</b> {safe(txt)}{safe(note(t))}</p>",
                    unsafe_allow_html=True)

    st.subheader(L["copy_x"])
    st.code(tweet_text(tr0), language=None)

    st.subheader(L["trending"])
    cards(tr)
    st.subheader(L["new"])
    cards(nw)
    st.caption(L["disclaimer"])

with tab2:
    pool = [r for r in trending + new
            if r["ch"] is not None and r["ch"] != 0 and not_junk(r)]
    game(pool)

with tab3:
    st.subheader(L["about_title"])
    for title, body in L["about"]:
        st.markdown(box(title, safe(body)), unsafe_allow_html=True)
    st.subheader(L["src_title"])
    src = (
        f'<code>/onchain/networks/solana/trending_pools</code> &rarr; {safe(L["trending"])}<br>'
        f'<code>/onchain/networks/solana/new_pools</code> &rarr; {safe(L["new"])}<br>'
        f'<code>include=base_token</code> &rarr; {safe(L["src_logo"])}'
    )
    st.markdown(box("Coingecko API", src), unsafe_allow_html=True)
    st.caption(L["made"])
    st.caption(L["disclaimer"])
