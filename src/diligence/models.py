"""Data model for one token snapshot. Every numeric field is optional:
a missing value stays None and is reported as 'not available' rather than
being silently treated as zero."""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class TokenSnapshot:
    address: str
    symbol: str
    name: str
    network: str = "solana"
    price_usd: float | None = None
    market_cap_usd: float | None = None
    fdv_usd: float | None = None
    liquidity_usd: float | None = None
    volume_24h_usd: float | None = None
    top10_holder_share: float | None = None  # 0..1
    mint_authority_active: bool | None = None
    freeze_authority_active: bool | None = None
    pool_age_days: float | None = None
    category: str | None = None
    # Provenance: where each snapshot came from, so the memo can cite it.
    source: str = "unknown"
    fetched_at: str = "unknown"
    synthetic: bool = False
    peers: list["TokenSnapshot"] = field(default_factory=list)

    @property
    def turnover(self) -> float | None:
        """24h volume / market cap."""
        if self.volume_24h_usd is None or not self.market_cap_usd:
            return None
        return self.volume_24h_usd / self.market_cap_usd

    @property
    def mcap_per_liquidity(self) -> float | None:
        if self.market_cap_usd is None or not self.liquidity_usd:
            return None
        return self.market_cap_usd / self.liquidity_usd

    @property
    def fdv_to_mcap(self) -> float | None:
        if self.fdv_usd is None or not self.market_cap_usd:
            return None
        return self.fdv_usd / self.market_cap_usd
