"""Standalone HTML report for a watchlist scan (the demo surface).

One self-contained file, no external assets, so it can be hosted as a
static page or screenshotted for the submission.  Synthetic input keeps
its banner; live surfaces carry CoinGecko attribution.
"""
from __future__ import annotations

import html

from .agent import ScanResult

_LEVEL_COLOR = {"red": "#e5484d", "amber": "#f76b15",
                "unknown": "#8b8d98", "ok": "#30a46c"}


def _esc(value) -> str:
    return html.escape(str(value))


def _usd(value: float | None) -> str:
    return "not available" if value is None else f"${value:,.0f}"


def render_html(results: list[ScanResult]) -> str:
    synthetic = any(r.token.synthetic for r in results)
    banner = ('<div class="banner">⚠️ SYNTHETIC DEMO DATA — generated '
              'fixture values for development only. Not real market '
              'data.</div>') if synthetic else ""
    rows = []
    cards = []
    for i, r in enumerate(results, 1):
        t = r.token
        ratio = f"{r.implied_ratio:.2f}x" if r.implied_ratio else "n/a"
        comp = f"{r.composite:.1f}" if r.composite is not None else "n/a"
        rows.append(
            f"<tr><td>{i}</td><td><strong>{_esc(t.name)}</strong> "
            f"({_esc(t.symbol)})</td><td>{ratio}</td>"
            f"<td>{r.risk}/100</td><td>{comp}</td>"
            f"<td>{_esc('; '.join(r.alerts) or '—')}</td></tr>")
        flags = "".join(
            f'<li><span class="dot" style="background:'
            f'{_LEVEL_COLOR[f.level]}"></span><strong>{_esc(f.title)}'
            f'</strong>{(" — " + _esc(f.detail)) if f.detail else ""}</li>'
            for f in r.flags)
        multiples = "".join(
            f"<tr><td>{_esc(m.name)}</td>"
            f"<td>{'n/a' if m.token_value is None else f'{m.token_value:.2f}'}</td>"
            f"<td>{'n/a' if m.peer_median is None else f'{m.peer_median:.2f}'}</td>"
            f"<td>{m.peer_count}</td><td>{_usd(m.implied_market_cap_usd)}</td>"
            f"<td>{_esc(m.verdict)}</td></tr>"
            for m in r.multiples)
        cards.append(f"""
<section class="card">
  <h2>{_esc(t.name)} ({_esc(t.symbol)})</h2>
  <p class="meta">{_esc(t.network)} · <code>{_esc(t.address)}</code><br>
  Source: {_esc(t.source)} · fetched: {_esc(t.fetched_at)}</p>
  <div class="grid">
    <div><span>Market cap</span><strong>{_usd(t.market_cap_usd)}</strong></div>
    <div><span>FDV</span><strong>{_usd(t.fdv_usd)}</strong></div>
    <div><span>Pool liquidity</span><strong>{_usd(t.liquidity_usd)}</strong></div>
    <div><span>24h volume</span><strong>{_usd(t.volume_24h_usd)}</strong></div>
    <div><span>Risk score</span><strong>{r.risk}/100</strong></div>
    <div><span>Composite</span><strong>{comp}</strong></div>
  </div>
  <h3>Peer-multiple valuation</h3>
  <table><tr><th>Multiple</th><th>Token</th><th>Peer median</th>
  <th>Peers</th><th>Implied market cap</th><th>Reading</th></tr>
  {multiples}</table>
  <h3>Risk flags</h3>
  <ul class="flags">{flags}</ul>
</section>""")
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Long-Tail Token Due-Diligence Agent — watchlist scan</title>
<style>
body{{font-family:system-ui,sans-serif;background:#111113;color:#eeeef0;
margin:0;padding:24px;line-height:1.5}}
main{{max-width:960px;margin:0 auto}}
.banner{{background:#5c3d00;border:1px solid #f5d90a;color:#ffeeb0;
padding:12px 16px;border-radius:8px;margin-bottom:16px;font-weight:600}}
.card{{background:#1c1c1f;border:1px solid #2e2e33;border-radius:12px;
padding:20px;margin:20px 0}}
table{{border-collapse:collapse;width:100%;margin:12px 0;font-size:14px}}
th,td{{border-bottom:1px solid #2e2e33;padding:8px;text-align:left}}
.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));
gap:12px;margin:16px 0}}
.grid div{{background:#232327;border-radius:8px;padding:12px}}
.grid span{{display:block;color:#b0b0b8;font-size:12px}}
.meta{{color:#b0b0b8;font-size:14px;word-break:break-all}}
.flags{{list-style:none;padding:0}}
.dot{{display:inline-block;width:10px;height:10px;border-radius:50%;
margin-right:8px}}
footer{{color:#b0b0b8;font-size:13px;margin-top:24px}}
</style></head><body><main>
<h1>Long-Tail Token Due-Diligence Agent</h1>
{banner}
<p>Autonomous watchlist scan of Solana long-tail tokens: peer-multiple
valuation, rule-based risk flags, and alerts — every number traceable
to its source.</p>
<table><tr><th>Rank</th><th>Token</th><th>Implied / actual mcap</th>
<th>Risk</th><th>Composite</th><th>Alerts</th></tr>
{''.join(rows)}</table>
{''.join(cards)}
<footer>Data by CoinGecko API (live mode). Composite = peer-multiple
opportunity (50 at par, ±40 per doubling/halving of implied vs actual
market cap) minus 0.6 × risk score. A screening heuristic, not a
prediction. Automated research aid, not financial advice.</footer>
</main></body></html>
"""
