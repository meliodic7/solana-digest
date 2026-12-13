 # Solana Daily Digest

A beginner friendly Solana token dashboard that shows what is moving **and how risky it looks**.

**Live app:** https://solana-digest.streamlit.app
*(First load may take a few seconds.)*

**Demo video:** https://youtube.com/shorts/bSTISldeN4s

Built for the Long Tail hackathon by CoinGecko API and Superteam.

## The problem

New Solana tokens move fast. Price alone does not tell a beginner whether a pool has thin liquidity, was created hours ago, or still has mint or freeze authority switched on.

## Features

- **Danger Score (0-10):** a simple score from liquidity, pool age, volume/liquidity ratio, price swing and token checks, with plain-language reasons
- **Daily digest:** reality check, top gainers and losers, trending, new and fresh pools, tokenized stocks, top 10 ecosystem coins
- **Analyst view:** filterable screener, CSV export and side-by-side comparison of up to 3 tokens
- **Watchlist:** add mint addresses or load a wallet, then share the list by URL
- **Game:** guess Safe/Risky or Pump/Dump to learn the warning signs
- **X thread:** ready-to-copy daily summary
- **English and Hinglish**, dark and soft themes

## Data sources

| Source | Endpoints |
|---|---|
| CoinGecko API (onchain) | trending pools, new pools, pool search, token pools, token info, pool OHLCV |
| CoinGecko API | `coins/markets`, `global` |
| Solana public RPC | wallet token accounts |

## How CoinGecko API is used

CoinGecko data powers the app: trending and new pools, search, token security and holder info, OHLCV candles, market coins and global stats. The Danger Score is built from this data.

## How Solana is used

The app analyses Solana onchain pools and tokens, checks mint and freeze authority, and reads wallet token accounts through the public Solana RPC.

## Screenshots

![Digest](s1.jpg)
![Analyst](s2.jpg)

## Run locally

```bash
git clone https://github.com/meliodic7/solana-digest.git
cd solana-digest
pip install -r requirements.txt
export COINGECKO_API_KEY="your_pro_api_key"
streamlit run app.py
```

On Windows PowerShell, use `$env:COINGECKO_API_KEY="your_pro_api_key"`. On Streamlit Cloud, add the key in the app's Secrets.

## Limitations

- Mint/Freeze and holder checks run only on some tokens, to stay within API limits. A missing badge does not mean a token is safe.
- The Danger Score is a basic heuristic, not a security audit.

## Disclaimer

For market information only. Not financial advice.