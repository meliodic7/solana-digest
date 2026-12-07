import os
import html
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
    BG, FG, CARD, LINE = "#0e1117", "#fafafa", "#1a1f2b", "#2b3140"
else:
    BG, FG, CARD, LINE = "#ffffff", "#111827", "#f3f4f6", "#d1d5db"

st.markdown(f"""
<style>
.stApp, [data-testid="stHeader"] {{ background: {BG}; }}
.stApp, .stApp p, .stApp span, .stApp label, .stApp h1, .stApp h2, .stApp h3,
.stApp div[data-testid="stCaptionContainer"] {{ color: {FG} !important; }}
.tbl-wrap {{ overflow-x: auto; }}
table.tbl {{ border-collapse: collapse; width: 100%; font-size: 14px; }}
table.tbl th, table.tbl td {{ padding: 6px 10px; border-bottom: 1px solid {LINE};
  text-align: left; white-space: nowrap; color: {FG}; }}
table.tbl th {{ background: {CARD}; }}
</style>
""", unsafe_allow_html=True)

T = {
    "English": {
        "title": "Solana Daily Digest",
        "summary": "Today's summary",
        "trending": "Trending tokens",
        "new": "New tokens",
        "up": "up",
        "down": "down",
        "move": "{name} moved {pct:.1f}% {d} in 24 hours.",
        "low_liq": "liquidity is very low, it may be hard to sell",
        "pump": "such a fast rise is often a pump",
        "disclaimer": "This is not financial advice.",
        "nokey": "API key is not set.",
        "err": "Could not load data. Please try again in a minute.",
        "cols": ["Token", "Price ($)", "24h %", "Liquidity ($)", "Volume 24h ($)"],
    },
    "Hinglish": {
        "title": "Solana Daily Digest",
        "summary": "Aaj ka summary",
        "trending": "Trending tokens",
        "new": "Naye tokens",
        "up": "upar",
        "down": "neeche",
        "move": "{name} 24 ghante mein {pct:.1f}% {d}.",
        "low_liq": "liquidity bahut kam hai, bechna mushkil ho sakta hai",
        "pump": "itni tez badhat aksar pump hoti hai",
        "disclaimer": "Ye financial advice nahi hai.",
        "nokey": "API key set nahi hai.",
        "err": "Data load nahi hua. Ek minute baad dobara try karo.",
        "cols": ["Token", "Price ($)", "24h %", "Liquidity ($)", "Volume 24h ($)"],
    },
}
L = T[lang]

st.title(L["title"])
st.caption("Data by Coingecko API")

if not KEY:
    st.error(L["nokey"])
    st.stop()


@st.cache_data(ttl=300)
def get_pools(kind):
    r = requests.get(f"{BASE}/{kind}",
                     headers={"x-cg-pro-api-key": KEY}, timeout=20)
    r.raise_for_status()
    rows = []
    for p in r.json().get("data", []):
        a = p["attributes"]
        ch = (a.get("price_change_percentage") or {}).get("h24")
        rows.append({
            "name": a.get("name"),
            "price": float(a.get("base_token_price_usd") or 0),
            "ch": float(ch) if ch else None,
            "liq": float(a.get("reserve_in_usd") or 0),
            "vol": float((a.get("volume_usd") or {}).get("h24") or 0),
        })
    return rows


def table(rows):
    head = "".join(f"<th>{html.escape(c)}</th>" for c in L["cols"])
    body = ""
    for r in rows:
        ch = "-" if r["ch"] is None else f"{r['ch']:.1f}"
        body += (
            "<tr>"
            f"<td>{html.escape(str(r['name']))}</td>"
            f"<td>{r['price']:.10f}</td>"
            f"<td>{ch}</td>"
            f"<td>{r['liq']:,.0f}</td>"
            f"<td>{r['vol']:,.0f}</td>"
            "</tr>"
        )
    st.markdown(
        f'<div class="tbl-wrap"><table class="tbl"><tr>{head}</tr>{body}</table></div>',
        unsafe_allow_html=True,
    )


def note(r):
    out = []
    if r["liq"] < 10000:
        out.append(L["low_liq"])
    if r["ch"] is not None and r["ch"] > 500:
        out.append(L["pump"])
    return " ⚠️ " + ", ".join(out) + "." if out else ""


try:
    trending = get_pools("trending_pools")
    new = get_pools("new_pools")
except Exception:
    st.error(L["err"])
    st.stop()

st.subheader(L["summary"])
movers = sorted([t for t in trending if t["ch"] is not None],
                key=lambda t: abs(t["ch"]), reverse=True)[:5]
for t in movers:
    d = L["up"] if t["ch"] > 0 else L["down"]
    st.write("**" + str(t["name"]) + "** "
             + L["move"].format(name="", pct=abs(t["ch"]), d=d).strip()
             + note(t))

st.subheader(L["trending"])
table(trending)
st.subheader(L["new"])
table(new)
st.caption(L["disclaimer"])
