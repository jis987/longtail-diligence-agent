"""Peer-multiple valuation.

Transparent, deliberately simple: for each multiple where both the token
and at least three peers have data, the peer median implies a market cap
for the token. The memo shows every input so a reader can recompute it.
This is a screening heuristic, not a price prediction.
"""
from __future__ import annotations

import statistics
from dataclasses import dataclass

from .models import TokenSnapshot

MIN_PEERS = 3


@dataclass
class MultipleResult:
    name: str
    token_value: float | None
    peer_median: float | None
    peer_count: int
    implied_market_cap_usd: float | None
    verdict: str  # "below peers" | "in line" | "above peers" | "insufficient data"


def _median(values: list[float]) -> float | None:
    return statistics.median(values) if len(values) >= MIN_PEERS else None


def _verdict(token: float | None, median: float | None) -> str:
    if token is None or median is None or median == 0:
        return "insufficient data"
    ratio = token / median
    if ratio < 0.7:
        return "below peers"
    if ratio > 1.4:
        return "above peers"
    return "in line"


def evaluate(token: TokenSnapshot) -> list[MultipleResult]:
    peers = token.peers
    results: list[MultipleResult] = []

    # Market cap per unit of pool liquidity: how much valuation each
    # dollar of exit liquidity is supporting, vs peers.
    peer_vals = [p.mcap_per_liquidity for p in peers if p.mcap_per_liquidity]
    med = _median(peer_vals)
    implied = med * token.liquidity_usd if med and token.liquidity_usd else None
    results.append(MultipleResult(
        name="market cap / liquidity",
        token_value=token.mcap_per_liquidity,
        peer_median=med,
        peer_count=len(peer_vals),
        implied_market_cap_usd=implied,
        verdict=_verdict(token.mcap_per_liquidity, med),
    ))

    # Turnover (volume / market cap): trading intensity vs peers.
    peer_vals = [p.turnover for p in peers if p.turnover]
    med = _median(peer_vals)
    implied = (token.volume_24h_usd / med
               if med and token.volume_24h_usd else None)
    # For turnover, a HIGHER value than peers means the market cap is
    # small relative to trading activity, so invert the verdict wording.
    v = _verdict(token.turnover, med)
    v = {"below peers": "above peers", "above peers": "below peers"}.get(v, v)
    results.append(MultipleResult(
        name="turnover (24h volume / market cap)",
        token_value=token.turnover,
        peer_median=med,
        peer_count=len(peer_vals),
        implied_market_cap_usd=implied,
        verdict=v,
    ))
    return results
