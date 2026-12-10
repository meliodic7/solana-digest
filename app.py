import streamlit as st
import requests
import pandas as pd
from datetime import datetime, timezone
import time

# ====================== CONFIG ======================
COINGECKO_API_KEY = st.secrets.get("COINGECKO_API_KEY", "")  # Streamlit secrets mein daal dena
BASE_URL = "https://pro-api.coingecko.com/api/v3"
HEADERS = {"x-cg-pro-api-key": COINGECKO_API_KEY} if COINGECKO_API_KEY else {}

st.set_page_config(
    page_title="Solana Daily Digest",
    page_icon="🦎",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ====================== HELPER FUNCTIONS ======================

def get_trending_pools(limit=20):
    """Fetch trending Solana pools from CoinGecko"""
    url = f"{BASE_URL}/onchain/networks/solana/trending_pools"
    params = {"include": "base_token,quote_token,dex", "page": 1}
    
    try:
        response = requests.get(url, headers=HEADERS, params=params, timeout=15)
        response.raise_for_status()
        data = response.json().get("data", [])
        
        pools = []
        for item in data[:limit]:
            attr = item.get("attributes", {})
            relationships = item.get("relationships", {})
            
            base_token = relationships.get("base_token", {}).get("data", {})
            quote_token = relationships.get("quote_token", {}).get("data", {})
            
            pools.append({
                "id": item.get("id"),
                "name": attr.get("name", "Unknown"),
                "address": attr.get("address"),
                "base_token_address": base_token.get("id", "").replace("solana_", ""),
                "price_usd": float(attr.get("base_token_price_usd") or 0),
                "price_change_24h": float(attr.get("price_change_percentage", {}).get("h24") or 0),
                "volume_24h": float(attr.get("volume_usd", {}).get("h24") or 0),
                "liquidity": float(attr.get("reserve_in_usd") or 0),
                "pool_created_at": attr.get("pool_created_at"),
                "fdv": float(attr.get("fdv_usd") or 0),
            })
        return pools
    except Exception as e:
        st.error(f"Error fetching trending pools: {e}")
        return []


def calculate_pool_age_hours(created_at: str) -> float:
    """Calculate pool age in hours"""
    if not created_at:
        return 999
    try:
        created = datetime.fromisoformat(created_at.replace("Z", "+00:00"))
        now = datetime.now(timezone.utc)
        return (now - created).total_seconds() / 3600
    except:
        return 999


def calculate_risk_score(pool: dict) -> tuple:
    """
    Returns: (risk_label, score_0_to_100, reasons_list)
    Higher score = higher risk
    """
    score = 0
    reasons = []

    liquidity = pool.get("liquidity", 0) or 0
    age_hours = pool.get("age_hours", 999)
    change = abs(pool.get("price_change_24h", 0) or 0)
    volume = pool.get("volume_24h", 0) or 0

    # Liquidity risk
    if liquidity < 10000:
        score += 35
        reasons.append("Very low liquidity (<$10k)")
    elif liquidity < 50000:
        score += 20
        reasons.append("Low liquidity (<$50k)")
    elif liquidity < 150000:
        score += 8

    # Age risk
    if age_hours < 6:
        score += 30
        reasons.append("Brand new pool (<6h)")
    elif age_hours < 24:
        score += 18
        reasons.append("Very new pool (<24h)")
    elif age_hours < 72:
        score += 8

    # Extreme price move
    if change > 300:
        score += 15
        reasons.append("Extreme 24h move (>300%)")
    elif change > 100:
        score += 8

    # Thin pool detection
    if liquidity > 0:
        vol_liq_ratio = volume / liquidity
        if vol_liq_ratio > 20:
            score += 12
            reasons.append("High volume/liquidity ratio (thin pool risk)")

    score = min(score, 100)

    if score >= 55:
        label = "🔴 High Risk"
    elif score >= 30:
        label = "🟡 Medium Risk"
    else:
        label = "🟢 Low Risk"

    return label, score, reasons


def generate_insights(pools: list) -> dict:
    """Generate Reality Check insights"""
    if not pools:
        return {"summary": "No data available"}

    high_risk = sum(1 for p in pools if "High Risk" in p.get("risk_label", ""))
    hard_dumps = sum(1 for p in pools if (p.get("price_change_24h") or 0) < -40)
    hard_pumps = sum(1 for p in pools if (p.get("price_change_24h") or 0) > 100)
    thin_pools = sum(1 for p in pools if (p.get("liquidity") or 0) < 30000)

    total = len(pools)
    high_risk_pct = round((high_risk / total) * 100)

    parts = []
    if high_risk_pct >= 40:
        parts.append(f"{high_risk_pct}% of trending pools are High Risk")
    if hard_dumps >= 3:
        parts.append(f"{hard_dumps} pools dumped >40%")
    if hard_pumps >= 3:
        parts.append(f"{hard_pumps} pools pumped >100%")
    if thin_pools >= 4:
        parts.append(f"{thin_pools} pools have thin liquidity")

    summary = " • ".join(parts) if parts else "Market looking relatively stable today"

    return {
        "high_risk_pct": high_risk_pct,
        "hard_dumps": hard_dumps,
        "hard_pumps": hard_pumps,
        "thin_liquidity": thin_pools,
        "summary": summary
    }


def generate_x_copy(top_gainers, top_losers, insights):
    """Generate clean Copy for X text"""
    lines = ["Solana Daily Digest 🦎"]
    lines.append("")

    if insights.get("summary"):
        lines.append(f"Reality Check: {insights['summary']}")
        lines.append("")

    lines.append("🔥 Top Movers:")
    for p in top_gainers[:3]:
        change = p.get("price_change_24h", 0)
        risk = p.get("risk_label", "").replace("🔴 ", "").replace("🟡 ", "").replace("🟢 ", "")
        lines.append(f"• {p.get('name')} {change:+.1f}% ({risk})")

    lines.append("")
    lines.append("📉 Biggest Losers:")
    for p in top_losers[:3]:
        change = p.get("price_change_24h", 0)
        risk = p.get("risk_label", "").replace("🔴 ", "").replace("🟡 ", "").replace("🟢 ", "")
        lines.append(f"• {p.get('name')} {change:+.1f}% ({risk})")

    lines.append("")
    lines.append("Data: CoinGecko API | Not financial advice")
    lines.append("#Solana #Crypto")

    return "\n".join(lines)


def get_token_info(mint_address: str):
    """Fetch on-chain token info (Solana specific)"""
    if not mint_address:
        return {}
    
    url = f"{BASE_URL}/onchain/networks/solana/tokens/{mint_address}/info"
    try:
        response = requests.get(url, headers=HEADERS, timeout=10)
        if response.status_code == 200:
            data = response.json().get("data", {}).get("attributes", {})
            return {
                "mint_authority": data.get("mint_authority"),
                "freeze_authority": data.get("freeze_authority"),
                "holder_count": data.get("holders", {}).get("count") if data.get("holders") else None,
            }
    except:
        pass
    return {}


# ====================== MAIN APP ======================

st.title("🦎 Solana Daily Digest")
st.caption("Real-time trending pools + risk analysis powered by CoinGecko API")

# Sidebar
with st.sidebar:
    st.header("Settings")
    limit = st.slider("Number of pools", 10, 30, 15)
    st.markdown("---")
    st.markdown("**Data Source:** CoinGecko On-chain API")
    st.markdown("**Network:** Solana")
    st.markdown("---")
    st.info("Not financial advice. DYOR.")

# Fetch data
with st.spinner("Fetching latest Solana pools..."):
    pools = get_trending_pools(limit=limit)

if not pools:
    st.warning("No data found. Please try again later.")
    st.stop()

# Process data
for pool in pools:
    pool["age_hours"] = calculate_pool_age_hours(pool.get("pool_created_at"))
    risk_label, risk_score, reasons = calculate_risk_score(pool)
    pool["risk_label"] = risk_label
    pool["risk_score"] = risk_score
    pool["risk_reasons"] = reasons

# Sort
top_gainers = sorted(pools, key=lambda x: x.get("price_change_24h", 0), reverse=True)[:5]
top_losers = sorted(pools, key=lambda x: x.get("price_change_24h", 0))[:5]

insights = generate_insights(pools)

# ====================== REALITY CHECK ======================
st.subheader("📊 Reality Check")
col1, col2, col3, col4 = st.columns(4)
col1.metric("High Risk Pools", f"{insights['high_risk_pct']}%")
col2.metric("Hard Dumps (>40%)", insights["hard_dumps"])
col3.metric("Hard Pumps (>100%)", insights["hard_pumps"])
col4.metric("Thin Liquidity", insights["thin_liquidity"])

st.info(f"**Summary:** {insights['summary']}")

# ====================== TOP MOVERS ======================
st.subheader("🔥 Top Gainers")
for p in top_gainers:
    with st.expander(f"{p['name']}  |  {p['price_change_24h']:+.1f}%  |  {p['risk_label']}"):
        c1, c2, c3 = st.columns(3)
        c1.write(f"**Price:** ${p['price_usd']:.6f}")
        c2.write(f"**Liquidity:** ${p['liquidity']:,.0f}")
        c3.write(f"**Volume 24h:** ${p['volume_24h']:,.0f}")
        st.write(f"**Pool Age:** {p['age_hours']:.1f} hours")
        if p["risk_reasons"]:
            st.write("**Risk Reasons:**")
            for r in p["risk_reasons"]:
                st.write(f"- {r}")

st.subheader("📉 Top Losers")
for p in top_losers:
    with st.expander(f"{p['name']}  |  {p['price_change_24h']:+.1f}%  |  {p['risk_label']}"):
        c1, c2, c3 = st.columns(3)
        c1.write(f"**Price:** ${p['price_usd']:.6f}")
        c2.write(f"**Liquidity:** ${p['liquidity']:,.0f}")
        c3.write(f"**Volume 24h:** ${p['volume_24h']:,.0f}")
        st.write(f"**Pool Age:** {p['age_hours']:.1f} hours")
        if p["risk_reasons"]:
            st.write("**Risk Reasons:**")
            for r in p["risk_reasons"]:
                st.write(f"- {r}")

# ====================== FULL TABLE ======================
st.subheader("📋 All Trending Pools")

df = pd.DataFrame(pools)
df_display = df[[
    "name", "price_change_24h", "liquidity", "volume_24h", 
    "age_hours", "risk_label", "risk_score"
]].copy()

df_display.columns = ["Name", "24h %", "Liquidity ($)", "Volume 24h ($)", "Age (hrs)", "Risk", "Risk Score"]
df_display = df_display.sort_values("Risk Score", ascending=False)

st.dataframe(
    df_display.style.format({
        "24h %": "{:+.1f}%",
        "Liquidity ($)": "{:,.0f}",
        "Volume 24h ($)": "{:,.0f}",
        "Age (hrs)": "{:.1f}",
        "Risk Score": "{:.0f}"
    }),
    use_container_width=True,
    hide_index=True
)

# ====================== COPY FOR X ======================
st.subheader("𝕏 Copy for X")
x_text = generate_x_copy(top_gainers, top_losers, insights)
st.code(x_text, language=None)

if st.button("📋 Copy to Clipboard", use_container_width=True):
    st.toast("Copied! (Manually select and copy from above)", icon="✅")

# ====================== FOOTER ======================
st.markdown("---")
st.caption("Built with ❤️ using CoinGecko API | Data updates in real-time | Not financial advice")
