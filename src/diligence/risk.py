"""Rule-based risk flags. Each flag states the observed value and the
threshold it crossed; unknown inputs produce an explicit 'unknown' flag
instead of a clean bill of health."""
from __future__ import annotations

from dataclasses import dataclass

from .models import TokenSnapshot


@dataclass
class RiskFlag:
    level: str  # "red" | "amber" | "unknown" | "ok"
    title: str
    detail: str


def assess(token: TokenSnapshot) -> list[RiskFlag]:
    flags: list[RiskFlag] = []

    if token.mint_authority_active is None:
        flags.append(RiskFlag("unknown", "Mint authority",
                              "not reported by the data source"))
    elif token.mint_authority_active:
        flags.append(RiskFlag("red", "Mint authority active",
                              "supply can still be inflated by the authority"))
    else:
        flags.append(RiskFlag("ok", "Mint authority renounced", ""))

    if token.freeze_authority_active is None:
        flags.append(RiskFlag("unknown", "Freeze authority",
                              "not reported by the data source"))
    elif token.freeze_authority_active:
        flags.append(RiskFlag("amber", "Freeze authority active",
                              "holder accounts can be frozen"))
    else:
        flags.append(RiskFlag("ok", "Freeze authority renounced", ""))

    share = token.top10_holder_share
    if share is None:
        flags.append(RiskFlag("unknown", "Holder concentration",
                              "top-10 share not reported"))
    elif share > 0.5:
        flags.append(RiskFlag("red", "Holder concentration",
                              f"top 10 wallets hold {share:.0%} (>50%)"))
    elif share > 0.3:
        flags.append(RiskFlag("amber", "Holder concentration",
                              f"top 10 wallets hold {share:.0%} (>30%)"))
    else:
        flags.append(RiskFlag("ok", "Holder concentration",
                              f"top 10 wallets hold {share:.0%}"))

    liq = token.liquidity_usd
    if liq is None:
        flags.append(RiskFlag("unknown", "Liquidity", "not reported"))
    elif liq < 25_000:
        flags.append(RiskFlag("red", "Thin liquidity",
                              f"${liq:,.0f} in pools (<$25k)"))
    elif liq < 100_000:
        flags.append(RiskFlag("amber", "Thin liquidity",
                              f"${liq:,.0f} in pools (<$100k)"))
    else:
        flags.append(RiskFlag("ok", "Liquidity", f"${liq:,.0f} in pools"))

    ratio = token.fdv_to_mcap
    if ratio is None:
        flags.append(RiskFlag("unknown", "FDV / market cap", "not reported"))
    elif ratio > 5:
        flags.append(RiskFlag("amber", "FDV / market cap",
                              f"{ratio:.1f}x — most supply not yet circulating"))
    else:
        flags.append(RiskFlag("ok", "FDV / market cap", f"{ratio:.1f}x"))

    age = token.pool_age_days
    if age is None:
        flags.append(RiskFlag("unknown", "Pool age", "not reported"))
    elif age < 7:
        flags.append(RiskFlag("amber", "Very new pool",
                              f"{age:.0f} days old (<7)"))
    else:
        flags.append(RiskFlag("ok", "Pool age", f"{age:.0f} days"))

    return flags


def risk_score(flags: list[RiskFlag]) -> int:
    """0 (clean) .. 100. Unknowns cost a little: unverified is not safe."""
    weights = {"red": 30, "amber": 12, "unknown": 5, "ok": 0}
    return min(100, sum(weights[f.level] for f in flags))
