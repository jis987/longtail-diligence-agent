"""Data clients behind one interface.

- FixtureClient: clearly-labelled SYNTHETIC data for development and
  tests only. It must never be presented as real market data.
- CoinGeckoClient: live client for the CoinGecko API. Endpoint paths and
  field names follow the official docs (checked 2026-12-08):
  token data, token info (holders distribution, mint/freeze authority,
  gt_category_ids), pools-by-category (Analyst plan and above) for the
  peer set, and simple token price for peer market data. Responses must
  still be verified against a real Analyst key before any demo numbers
  are shown (see README, 'Status').
"""
from __future__ import annotations

import json
import os
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Protocol

from .models import TokenSnapshot


class TokenClient(Protocol):
    def fetch_token(self, address: str) -> TokenSnapshot: ...


def snapshot_from_raw(raw: dict) -> TokenSnapshot:
    """Build a synthetic snapshot (with peers) from a fixture dict."""
    raw = dict(raw)
    peers = [TokenSnapshot(**p) for p in raw.pop("peers", [])]
    token = TokenSnapshot(**raw)
    token.peers = peers
    token.synthetic = True
    token.source = "SYNTHETIC fixture (development only, not market data)"
    return token


class FixtureClient:
    """Loads a synthetic snapshot (with peers) from a JSON fixture."""

    def __init__(self, fixture_path: str | Path):
        self._data = json.loads(Path(fixture_path).read_text())

    def fetch_token(self, address: str) -> TokenSnapshot:
        return snapshot_from_raw(self._data)


def load_watchlist(path: str | Path) -> list[TokenSnapshot]:
    """Watchlist file: a JSON list of fixture objects (synthetic demo)
    or of Solana address strings (live mode, needs COINGECKO_API_KEY)."""
    entries = json.loads(Path(path).read_text())
    if entries and all(isinstance(e, str) for e in entries):
        client = CoinGeckoClient()
        return [client.fetch_token(a) for a in entries]
    return [snapshot_from_raw(e) for e in entries]


class CoinGeckoClient:
    # plan="pro" (default): paid/Analyst key on pro-api with the
    # x-cg-pro-api-key header. plan="demo": free Demo key on
    # api.coingecko.com with x-cg-demo-api-key. The token, token-info
    # and simple-price endpoints exist on both; pools-by-category is
    # Analyst-and-above, so Demo mode skips the peer set instead of
    # failing (checked against the Demo endpoint overview 2026-12-13).
    BASES = {"pro": "https://pro-api.coingecko.com/api/v3",
             "demo": "https://api.coingecko.com/api/v3"}
    HEADERS = {"pro": "x-cg-pro-api-key", "demo": "x-cg-demo-api-key"}

    def __init__(self, api_key: str | None = None, peer_limit: int = 8,
                 plan: str | None = None):
        self.api_key = api_key or os.environ.get("COINGECKO_API_KEY", "")
        if not self.api_key:
            raise RuntimeError(
                "COINGECKO_API_KEY is not set; copy .env.example to .env "
                "and fill in your own key (never commit it).")
        self.plan = (plan or os.environ.get("COINGECKO_API_PLAN")
                     or "pro").lower()
        if self.plan not in self.BASES:
            raise RuntimeError(
                f"COINGECKO_API_PLAN must be 'pro' or 'demo', "
                f"got {self.plan!r}.")
        self.peer_limit = peer_limit

    def _get(self, path: str) -> dict:
        req = urllib.request.Request(
            self.BASES[self.plan] + path,
            headers={self.HEADERS[self.plan]: self.api_key,
                     "accept": "application/json"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read())

    def fetch_token(self, address: str) -> TokenSnapshot:
        addr = urllib.parse.quote(address, safe="")
        payload = self._get(
            f"/onchain/networks/solana/tokens/{addr}?include=top_pools")
        attrs = (payload.get("data") or {}).get("attributes") or {}
        token = TokenSnapshot(
            address=address,
            symbol=attrs.get("symbol") or "?",
            name=attrs.get("name") or "?",
            price_usd=_f(attrs.get("price_usd")),
            market_cap_usd=_f(attrs.get("market_cap_usd")),
            fdv_usd=_f(attrs.get("fdv_usd")),
            liquidity_usd=_f(attrs.get("total_reserve_in_usd")),
            volume_24h_usd=_f((attrs.get("volume_usd") or {}).get("h24")),
            pool_age_days=_pool_age_days(payload.get("included")),
            source="CoinGecko API /onchain/networks/solana/tokens/{address}",
            fetched_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
        )
        # Token info (holders / authorities / categories) and the peer
        # set enrich the memo but must not sink it: on any failure the
        # fields stay None and surface as explicit 'unknown' flags.
        try:
            self._enrich_info(token, addr)
        except Exception:
            token.source += "; token-info unavailable"
        if token.category and self.plan == "demo":
            token.source += "; peer set unavailable (Demo plan)"
        elif token.category:
            try:
                token.peers = self._fetch_peers(token)
            except Exception:
                token.source += "; peer set unavailable"
        return token

    def _enrich_info(self, token: TokenSnapshot, addr: str) -> None:
        payload = self._get(f"/onchain/networks/solana/tokens/{addr}/info")
        attrs = (payload.get("data") or {}).get("attributes") or {}
        holders = attrs.get("holders") or {}
        dist = holders.get("distribution_percentage") or {}
        top10 = _f(dist.get("top_10"))
        token.top10_holder_share = top10 / 100 if top10 is not None else None
        token.mint_authority_active = _authority(attrs.get("mint_authority"))
        token.freeze_authority_active = _authority(attrs.get("freeze_authority"))
        cats = attrs.get("gt_category_ids") or []
        token.category = cats[0] if cats else None
        if token.symbol == "?":
            token.symbol = attrs.get("symbol") or "?"
        if token.name == "?":
            token.name = attrs.get("name") or "?"
        token.source += " + /info (holders, authorities)"

    def _fetch_peers(self, token: TokenSnapshot) -> list[TokenSnapshot]:
        cat = urllib.parse.quote(token.category, safe="")
        payload = self._get(
            f"/onchain/categories/{cat}/pools"
            "?include=base_token&sort=h24_volume_usd_desc")
        bases: dict[str, dict] = {}
        for item in payload.get("included") or []:
            if item.get("type") != "token":
                continue
            a = item.get("attributes") or {}
            peer_addr = a.get("address")
            if peer_addr and peer_addr != token.address:
                bases.setdefault(peer_addr, a)
        peer_addrs = list(bases)[: self.peer_limit]
        if not peer_addrs:
            return []
        joined = ",".join(urllib.parse.quote(a, safe="") for a in peer_addrs)
        prices = self._get(
            f"/onchain/simple/networks/solana/token_price/{joined}"
            "?include_market_cap=true&include_24hr_vol=true"
            "&include_total_reserve_in_usd=true")
        pattrs = (prices.get("data") or {}).get("attributes") or {}
        peers = []
        for peer_addr in peer_addrs:
            a = bases[peer_addr]
            peers.append(TokenSnapshot(
                address=peer_addr,
                symbol=a.get("symbol") or "?",
                name=a.get("name") or "?",
                price_usd=_f((pattrs.get("token_prices") or {}).get(peer_addr)),
                market_cap_usd=_f((pattrs.get("market_cap_usd") or {}).get(peer_addr)),
                liquidity_usd=_f((pattrs.get("total_reserve_in_usd") or {}).get(peer_addr)),
                volume_24h_usd=_f((pattrs.get("h24_volume_usd") or {}).get(peer_addr)),
                category=token.category,
                source="CoinGecko API category pools + simple token price",
                fetched_at=token.fetched_at,
            ))
        return peers


def _authority(value) -> bool | None:
    """Docs example: "no" = renounced; anything unrecognised stays None."""
    if isinstance(value, str):
        v = value.strip().lower()
        if v in ("yes", "true"):
            return True
        if v in ("no", "false"):
            return False
    if isinstance(value, bool):
        return value
    return None


def _pool_age_days(included) -> float | None:
    ages = []
    now = datetime.now(timezone.utc)
    for item in included or []:
        created = ((item.get("attributes") or {}).get("pool_created_at"))
        if not created:
            continue
        try:
            dt = datetime.fromisoformat(str(created).replace("Z", "+00:00"))
        except ValueError:
            continue
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        ages.append((now - dt).total_seconds() / 86400)
    return max(ages) if ages else None


def _f(value) -> float | None:
    try:
        return float(value) if value is not None else None
    except (TypeError, ValueError):
        return None
