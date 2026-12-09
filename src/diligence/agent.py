"""Watchlist agent loop: scan many tokens, rank them, and surface alerts.

The one-shot memo answers "what about this token?"; the agent answers
"which of my watchlist deserves attention first, and why?"  Ranking is
transparent and recomputable from the memo inputs:

    implied_ratio = median(peer-multiple implied market caps) / market cap
    opportunity   = 50 + 40 * log2(implied_ratio), capped to [0, 100]
    composite     = opportunity - 0.6 * risk_score

Tokens without enough peer data to imply a market cap are ranked last
and labelled, never silently scored as average.  Alerts are rule-based:
any red flag, or a large implied discount with contained risk.
"""
from __future__ import annotations

import math
import statistics
from dataclasses import dataclass, field

from .memo import render
from .models import TokenSnapshot
from .risk import RiskFlag, assess, risk_score
from .valuation import MultipleResult, evaluate


@dataclass
class ScanResult:
    token: TokenSnapshot
    multiples: list[MultipleResult]
    flags: list[RiskFlag]
    implied_ratio: float | None
    composite: float | None  # None = insufficient data, ranked last
    alerts: list[str] = field(default_factory=list)

    @property
    def risk(self) -> int:
        return risk_score(self.flags)

    def memo(self) -> str:
        return render(self.token, self.multiples, self.flags)


def scan_one(token: TokenSnapshot) -> ScanResult:
    multiples = evaluate(token)
    flags = assess(token)
    implied = [m.implied_market_cap_usd for m in multiples
               if m.implied_market_cap_usd]
    ratio = (statistics.median(implied) / token.market_cap_usd
             if implied and token.market_cap_usd else None)
    composite = None
    if ratio and ratio > 0:
        opportunity = max(0.0, min(100.0, 50 + 40 * math.log2(ratio)))
        composite = round(opportunity - 0.6 * risk_score(flags), 1)
    alerts = [f"red flag: {f.title}" for f in flags if f.level == "red"]
    if ratio and ratio >= 1.5 and risk_score(flags) < 40:
        alerts.append(
            f"implied market cap {ratio:.1f}x actual with risk "
            f"{risk_score(flags)}/100 — worth a closer look")
    if ratio and ratio <= 0.5:
        alerts.append(
            f"trades at {1 / ratio:.1f}x peer-implied market cap")
    if composite is None:
        alerts.append("insufficient peer data to value — ranked last")
    return ScanResult(token, multiples, flags, ratio, composite, alerts)


def scan_watchlist(tokens: list[TokenSnapshot]) -> list[ScanResult]:
    """Rank best-first; insufficient-data tokens last, ties by symbol."""
    results = [scan_one(t) for t in tokens]
    return sorted(
        results,
        key=lambda r: (r.composite is None,
                       -(r.composite or 0.0),
                       r.token.symbol))


def render_scan(results: list[ScanResult]) -> str:
    lines: list[str] = []
    if any(r.token.synthetic for r in results):
        lines += ["> ⚠️ **SYNTHETIC DEMO DATA** — generated fixture values "
                  "for development only. Not real market data.", ""]
    lines += [
        "# Watchlist scan",
        "",
        "| Rank | Token | Implied / actual mcap | Risk | Composite | Alerts |",
        "|---|---|---|---|---|---|",
    ]
    for i, r in enumerate(results, 1):
        ratio = f"{r.implied_ratio:.2f}x" if r.implied_ratio else "n/a"
        comp = f"{r.composite:.1f}" if r.composite is not None else "n/a"
        lines.append(
            f"| {i} | {r.token.name} ({r.token.symbol}) | {ratio} "
            f"| {r.risk}/100 | {comp} | {'; '.join(r.alerts) or '—'} |")
    lines += [
        "",
        "Composite = peer-multiple opportunity (50 at par, ±40 per "
        "doubling/halving of implied vs actual market cap) minus "
        "0.6 × risk score. A screening heuristic, not a prediction.",
        "",
        "Data by CoinGecko API (live mode). Automated research aid, "
        "not financial advice.",
        "",
    ]
    for r in results:
        lines += ["---", "", r.memo()]
    return "\n".join(lines)
