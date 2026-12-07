import os
import requests
import streamlit as st

BASE = "https://pro-api.coingecko.com/api/v3/onchain/networks/solana"

try:
    KEY = st.secrets["COINGECKO_API_KEY"]
except Exception:
    KEY = os.environ.get("COINGECKO_API_KEY")

st.set_page_config(page_title="Solana Daily Digest")
st.title("Solana Daily Digest")
st.caption("Data by Coingecko API")

if not KEY:
    st.error("API key set nahi hai.")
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
            "Token": a.get("name"),
            "Price ($)": a.get("base_token_price_usd"),
            "24h %": float(ch) if ch else None,
            "Liquidity ($)": float(a.get("reserve_in_usd") or 0),
            "Volume 24h ($)": float((a.get("volume_usd") or {}).get("h24") or 0),
        })
    return rows

trending = get_pools("trending_pools")
new = get_pools("new_pools")

st.subheader("Aaj ka summary")
movers = sorted([t for t in trending if t["24h %"] is not None],
                key=lambda t: abs(t["24h %"]), reverse=True)[:5]
for t in movers:
    direction = "upar" if t["24h %"] > 0 else "neeche"
    line = f"{t['Token']} 24 ghante mein {abs(t['24h %']):.1f}% {direction}."
    if t["Liquidity ($)"] < 10000:
        line += " ⚠️ Liquidity kam hai, savdhan."
    st.write(line)

st.subheader("Trending tokens")
st.dataframe(trending)
st.subheader("Naye tokens")
st.dataframe(new)
st.caption("Ye financial advice nahi hai.")
