> ⚠️ **SYNTHETIC DEMO DATA** — generated fixture values for development only. Not real market data.

# Watchlist scan

| Rank | Token | Implied / actual mcap | Risk | Composite | Alerts |
|---|---|---|---|---|---|
| 1 | Synthetic Clean Token (CLEAN) | 2.98x | 0/100 | 100.0 | implied market cap 3.0x actual with risk 0/100 — worth a closer look |
| 2 | Synthetic Demo Token (DEMO) | 1.69x | 24/100 | 65.8 | implied market cap 1.7x actual with risk 24/100 — worth a closer look |
| 3 | Synthetic Risky Token (RISK) | 0.20x | 100/100 | -60.0 | red flag: Mint authority active; red flag: Holder concentration; trades at 4.9x peer-implied market cap |

Composite = peer-multiple opportunity (50 at par, ±40 per doubling/halving of implied vs actual market cap) minus 0.6 × risk score. A screening heuristic, not a prediction.

Data by CoinGecko API (live mode). Automated research aid, not financial advice.

---

> ⚠️ **SYNTHETIC DEMO DATA** — generated fixture values for development only. Not real market data.

# Due-diligence memo: Synthetic Clean Token (CLEAN)

- Network: solana
- Address: `SYNTHETIC2222222222222222222222222222222222`
- Source: SYNTHETIC fixture (development only, not market data) · fetched: fixture
- Data by CoinGecko API (live mode)

## Snapshot

- Price: $0
- Market cap: $2,500,000
- Fully diluted valuation: $3,000,000
- Pool liquidity: $600,000
- 24h volume: $500,000

## Peer-multiple valuation

| Multiple | Token | Peer median | Peers | Implied market cap | Reading |
|---|---|---|---|---|---|
| market cap / liquidity | 4.17 | 16.50 | 4 | $9,900,000 | below peers |
| turnover (24h volume / market cap) | 0.20 | 0.10 | 4 | $5,000,000 | below peers |

Implied market cap = peer-median multiple applied to this token's own liquidity / volume. A screening heuristic, not a prediction.

## Risk flags (score 0/100, higher = riskier)

- 🟢 **Mint authority renounced**
- 🟢 **Freeze authority renounced**
- 🟢 **Holder concentration** — top 10 wallets hold 18%
- 🟢 **Liquidity** — $600,000 in pools
- 🟢 **FDV / market cap** — 1.2x
- 🟢 **Pool age** — 180 days

## Bottom line

CLEAN screens as **below peers** versus its peer set; no red flags in the checks that could run. Risk score 0/100.

_Automated research aid, not financial advice. Verify every number against the cited source before acting._

---

> ⚠️ **SYNTHETIC DEMO DATA** — generated fixture values for development only. Not real market data.

# Due-diligence memo: Synthetic Demo Token (DEMO)

- Network: solana
- Address: `SYNTHETIC0000000000000000000000000000000000`
- Source: SYNTHETIC fixture (development only, not market data) · fetched: fixture
- Data by CoinGecko API (live mode)

## Snapshot

- Price: 0.004200
- Market cap: $4,200,000
- Fully diluted valuation: $21,000,000
- Pool liquidity: $350,000
- 24h volume: $840,000

## Peer-multiple valuation

| Multiple | Token | Peer median | Peers | Implied market cap | Reading |
|---|---|---|---|---|---|
| market cap / liquidity | 12.00 | 16.50 | 4 | $5,775,000 | in line |
| turnover (24h volume / market cap) | 0.20 | 0.10 | 4 | $8,400,000 | below peers |

Implied market cap = peer-median multiple applied to this token's own liquidity / volume. A screening heuristic, not a prediction.

## Risk flags (score 24/100, higher = riskier)

- 🟢 **Mint authority renounced**
- 🟠 **Freeze authority active** — holder accounts can be frozen
- 🟠 **Holder concentration** — top 10 wallets hold 38% (>30%)
- 🟢 **Liquidity** — $350,000 in pools
- 🟢 **FDV / market cap** — 5.0x
- 🟢 **Pool age** — 45 days

## Bottom line

DEMO screens as **below peers, in line** versus its peer set; no red flags in the checks that could run. Risk score 24/100.

_Automated research aid, not financial advice. Verify every number against the cited source before acting._

---

> ⚠️ **SYNTHETIC DEMO DATA** — generated fixture values for development only. Not real market data.

# Due-diligence memo: Synthetic Risky Token (RISK)

- Network: solana
- Address: `SYNTHETIC1111111111111111111111111111111111`
- Source: SYNTHETIC fixture (development only, not market data) · fetched: fixture
- Data by CoinGecko API (live mode)

## Snapshot

- Price: $0
- Market cap: $9,000,000
- Fully diluted valuation: $90,000,000
- Pool liquidity: $40,000
- 24h volume: $300,000

## Peer-multiple valuation

| Multiple | Token | Peer median | Peers | Implied market cap | Reading |
|---|---|---|---|---|---|
| market cap / liquidity | 225.00 | 16.50 | 4 | $660,000 | above peers |
| turnover (24h volume / market cap) | 0.03 | 0.10 | 4 | $3,000,000 | above peers |

Implied market cap = peer-median multiple applied to this token's own liquidity / volume. A screening heuristic, not a prediction.

## Risk flags (score 100/100, higher = riskier)

- 🔴 **Mint authority active** — supply can still be inflated by the authority
- 🟠 **Freeze authority active** — holder accounts can be frozen
- 🔴 **Holder concentration** — top 10 wallets hold 72% (>50%)
- 🟠 **Thin liquidity** — $40,000 in pools (<$100k)
- 🟠 **FDV / market cap** — 10.0x — most supply not yet circulating
- 🟠 **Very new pool** — 2 days old (<7)

## Bottom line

RISK screens as **above peers** versus its peer set; red flags: Mint authority active, Holder concentration. Risk score 100/100.

_Automated research aid, not financial advice. Verify every number against the cited source before acting._
