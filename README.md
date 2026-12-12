# Long-Tail Token Due-Diligence Agent

An autonomous research agent for Solana long-tail tokens: give it a token
address and it produces a one-page due-diligence memo — peer-multiple
valuation, rule-based risk flags, and a bottom line — with every number
traceable to its source.

Built new for the CoinGecko "Long Tail" hackathon (AI Agents track),
December 2026. Methodology (peer multiples + risk flags) is informed by
earlier token-radar work; this codebase is new.

## Status

Build stage (2026-12-09): valuation, risk engine, memo renderer,
watchlist agent loop (scan → rank → alert), standalone HTML report,
CLI and tests run end-to-end on **clearly labelled synthetic fixtures**
(9/9 unit tests). The live CoinGecko client now also enriches each memo
from the token-info endpoint (holder distribution, mint/freeze
authority, category) and builds its peer set from pools-by-category +
simple token price, degrading to explicit 'unknown' flags if either
call fails. Endpoint paths/fields follow the official docs checked
2026-12-08, but must still be verified against a real Analyst API key
response before any live numbers are demoed. Synthetic output always carries a
"SYNTHETIC DEMO DATA" banner and is never presented as market data.

## Run it

No third-party dependencies; Python 3.11+.

```bash
# Synthetic demo (development only)
python3 src/diligence/cli.py --fixture fixtures/sample_token.json

# Watchlist scan: rank several tokens, surface alerts, HTML report
python3 src/diligence/cli.py --watchlist fixtures/watchlist.json \
    --out examples/watchlist_scan.md --html examples/watchlist_scan.html
# Live watchlist: a JSON list of Solana address strings instead of
# fixture objects (needs COINGECKO_API_KEY, see below)

# Live mode (needs your own CoinGecko API key)
cp .env.example .env   # fill in COINGECKO_API_KEY, never commit .env
export COINGECKO_API_KEY=...   # or load .env your preferred way
python3 src/diligence/cli.py --address <solana-token-address>

# Tests
python3 -m unittest discover -s tests -v
```

## How CoinGecko API is used

CoinGecko data is the core of the product. In live mode the agent reads
Solana token market data (price, market cap, FDV, pool liquidity, 24h
volume) from the CoinGecko onchain token endpoint
(`/onchain/networks/solana/tokens/{address}?include=top_pools`),
holder distribution and mint/freeze authority from
`/onchain/networks/solana/tokens/{address}/info`, and peer tokens from
`/onchain/categories/{category_id}/pools` (Analyst plan and above)
priced via `/onchain/simple/networks/solana/token_price/{addresses}`,
all through `CoinGeckoClient` in `src/diligence/client.py`. Peers in
the same category feed the peer-multiple valuation in
`src/diligence/valuation.py`. Every memo cites its source endpoint, and
surfaces showing the data carry "Data by CoinGecko API" attribution.
Missing fields are reported as "not available" / "unknown", never
silently zero-filled.

## How Solana is used

The agent works exclusively on Solana tokens and liquidity pools
(network id `solana`): the input is a Solana token address, liquidity
and volume come from its Solana pools, and the risk checks target
Solana-specific authorities (mint authority, freeze authority) and
holder concentration. It is a research/monitoring agent — it does not
trade or move funds.

## Layout

- `src/diligence/models.py` — token snapshot + derived multiples
- `src/diligence/client.py` — `FixtureClient` (synthetic) and
  `CoinGeckoClient` (live) behind one interface
- `src/diligence/valuation.py` — peer-median multiples → implied market cap
- `src/diligence/risk.py` — red/amber/unknown risk flags + score
- `src/diligence/memo.py` — sourced Markdown memo renderer
- `src/diligence/agent.py` — watchlist scan/rank/alert loop
- `src/diligence/report.py` — standalone HTML report (demo surface)
- `fixtures/` — synthetic demo data (labelled, never real)
- `tests/` — unit tests, including missing-data behaviour

## Screenshots

![Watchlist scan (synthetic demo data)](examples/watchlist_scan.png)

![Due-diligence memo (synthetic demo data)](examples/memo_demo.png)

![Agent flow: address in, sourced memo out](examples/agent_flow.png)

Synthetic-demo screenshots above (all data slides labelled
"SYNTHETIC DEMO DATA"); live screenshots follow after live-data
verification with a real Analyst key.
