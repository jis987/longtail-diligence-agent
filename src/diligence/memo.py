"""Render a one-page due-diligence memo. Every number carries its source;
synthetic input produces a banner that cannot be missed."""
from __future__ import annotations

from .models import TokenSnapshot
from .risk import RiskFlag, risk_score
from .valuation import MultipleResult

ICON = {"red": "🔴", "amber": "🟠", "unknown": "⚪", "ok": "🟢"}


def _usd(value: float | None) -> str:
    return "not available" if value is None else f"${value:,.0f}"


def _num(value: float | None, digits: int = 2) -> str:
    return "not available" if value is None else f"{value:.{digits}f}"


def render(token: TokenSnapshot, multiples: list[MultipleResult],
           flags: list[RiskFlag]) -> str:
    lines: list[str] = []
    if token.synthetic:
        lines += ["> ⚠️ **SYNTHETIC DEMO DATA** — generated fixture values "
                  "for development only. Not real market data.", ""]
    lines += [
        f"# Due-diligence memo: {token.name} ({token.symbol})",
        "",
        f"- Network: {token.network}",
        f"- Address: `{token.address}`",
        f"- Source: {token.source} · fetched: {token.fetched_at}",
        "- Data by CoinGecko API (live mode)",
        "",
        "## Snapshot",
        "",
        f"- Price: {_usd(token.price_usd) if token.price_usd and token.price_usd >= 0.01 else _num(token.price_usd, 6)}",
        f"- Market cap: {_usd(token.market_cap_usd)}",
        f"- Fully diluted valuation: {_usd(token.fdv_usd)}",
        f"- Pool liquidity: {_usd(token.liquidity_usd)}",
        f"- 24h volume: {_usd(token.volume_24h_usd)}",
        "",
        "## Peer-multiple valuation",
        "",
        "| Multiple | Token | Peer median | Peers | Implied market cap | Reading |",
        "|---|---|---|---|---|---|",
    ]
    for m in multiples:
        lines.append(
            f"| {m.name} | {_num(m.token_value)} | {_num(m.peer_median)} "
            f"| {m.peer_count} | {_usd(m.implied_market_cap_usd)} "
            f"| {m.verdict} |")
    lines += [
        "",
        "Implied market cap = peer-median multiple applied to this token's "
        "own liquidity / volume. A screening heuristic, not a prediction.",
        "",
        f"## Risk flags (score {risk_score(flags)}/100, higher = riskier)",
        "",
    ]
    for f in flags:
        detail = f" — {f.detail}" if f.detail else ""
        lines.append(f"- {ICON[f.level]} **{f.title}**{detail}")
    lines += [
        "",
        "## Bottom line",
        "",
        _bottom_line(token, multiples, flags),
        "",
        "_Automated research aid, not financial advice. Verify every "
        "number against the cited source before acting._",
        "",
    ]
    return "\n".join(lines)


def _bottom_line(token: TokenSnapshot, multiples: list[MultipleResult],
                 flags: list[RiskFlag]) -> str:
    reds = [f.title for f in flags if f.level == "red"]
    readings = [m.verdict for m in multiples
                if m.verdict != "insufficient data"]
    valuation = (", ".join(sorted(set(readings)))
                 if readings else "insufficient peer data")
    risk = (f"red flags: {', '.join(reds)}" if reds
            else "no red flags in the checks that could run")
    return (f"{token.symbol} screens as **{valuation}** versus its peer set; "
            f"{risk}. Risk score {risk_score(flags)}/100.")
