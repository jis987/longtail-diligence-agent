import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from diligence.client import FixtureClient
from diligence.memo import render
from diligence.models import TokenSnapshot
from diligence.risk import assess, risk_score
from diligence.valuation import evaluate

ROOT = Path(__file__).resolve().parents[1]


class FixtureFlowTest(unittest.TestCase):
    def setUp(self):
        self.token = FixtureClient(ROOT / "fixtures/sample_token.json").fetch_token("x")

    def test_fixture_is_labelled_synthetic(self):
        self.assertTrue(self.token.synthetic)
        memo = render(self.token, evaluate(self.token), assess(self.token))
        self.assertIn("SYNTHETIC DEMO DATA", memo)
        self.assertIn("not financial advice", memo)

    def test_peer_medians(self):
        results = {m.name: m for m in evaluate(self.token)}
        mcap_liq = results["market cap / liquidity"]
        # peers: 15, 10, 18, 20 -> median 16.5; token 12 is 0.73x -> in line
        self.assertAlmostEqual(mcap_liq.peer_median, 16.5)
        self.assertAlmostEqual(mcap_liq.token_value, 12.0)
        self.assertEqual(mcap_liq.verdict, "in line")
        self.assertAlmostEqual(mcap_liq.implied_market_cap_usd, 16.5 * 350_000)

    def test_risk_flags(self):
        flags = {f.title: f.level for f in assess(self.token)}
        self.assertEqual(flags["Freeze authority active"], "amber")
        self.assertEqual(flags["Holder concentration"], "amber")
        self.assertGreater(risk_score(assess(self.token)), 0)


class MissingDataTest(unittest.TestCase):
    def test_unknowns_are_explicit_not_clean(self):
        token = TokenSnapshot(address="a", symbol="?", name="?")
        flags = assess(token)
        self.assertTrue(all(f.level == "unknown" for f in flags))
        for m in evaluate(token):
            self.assertEqual(m.verdict, "insufficient data")


if __name__ == "__main__":
    unittest.main()


class LiveClientParsingTest(unittest.TestCase):
    """CoinGeckoClient against canned official-docs-shaped payloads."""

    def _client(self, routes):
        from diligence.client import CoinGeckoClient
        client = CoinGeckoClient(api_key="test-key-not-real")
        client._get = lambda path: routes[path.split("?")[0]]
        return client

    def test_info_and_peers_enrich_token(self):
        routes = {
            "/onchain/networks/solana/tokens/AAA": {
                "data": {"attributes": {
                    "symbol": "AAA", "name": "Alpha", "price_usd": "0.5",
                    "market_cap_usd": "1000000", "fdv_usd": "1200000",
                    "total_reserve_in_usd": "80000",
                    "volume_usd": {"h24": "50000"}}},
                "included": [{"type": "pool", "attributes": {
                    "pool_created_at": "2026-01-01T00:00:00Z"}}]},
            "/onchain/networks/solana/tokens/AAA/info": {
                "data": {"attributes": {
                    "gt_category_ids": ["pump-fun"],
                    "holders": {"count": 123,
                                "distribution_percentage": {"top_10": "32.5"}},
                    "mint_authority": "no", "freeze_authority": "yes"}}},
            "/onchain/categories/pump-fun/pools": {
                "data": [], "included": [
                    {"type": "token", "attributes": {
                        "address": "AAA", "symbol": "AAA", "name": "Alpha"}},
                    {"type": "token", "attributes": {
                        "address": "BBB", "symbol": "BBB", "name": "Beta"}}]},
            "/onchain/simple/networks/solana/token_price/BBB": {
                "data": {"attributes": {
                    "token_prices": {"BBB": "1.5"},
                    "market_cap_usd": {"BBB": "2000000"},
                    "h24_volume_usd": {"BBB": "100000"},
                    "total_reserve_in_usd": {"BBB": "100000"}}}},
        }
        token = self._client(routes).fetch_token("AAA")
        self.assertAlmostEqual(token.top10_holder_share, 0.325)
        self.assertIs(token.mint_authority_active, False)
        self.assertIs(token.freeze_authority_active, True)
        self.assertEqual(token.category, "pump-fun")
        self.assertGreater(token.pool_age_days, 300)
        self.assertEqual([p.symbol for p in token.peers], ["BBB"])
        self.assertAlmostEqual(token.peers[0].market_cap_usd, 2_000_000)

    def test_info_failure_degrades_to_unknowns(self):
        from diligence.client import CoinGeckoClient
        client = CoinGeckoClient(api_key="test-key-not-real")

        def fake_get(path):
            if path.endswith("/info"):
                raise RuntimeError("boom")
            return {"data": {"attributes": {"symbol": "AAA", "name": "Alpha"}}}

        client._get = fake_get
        token = client.fetch_token("AAA")
        self.assertIsNone(token.top10_holder_share)
        self.assertEqual(token.peers, [])
        self.assertIn("token-info unavailable", token.source)

    def test_demo_plan_skips_analyst_only_peers(self):
        from diligence.client import CoinGeckoClient
        client = CoinGeckoClient(api_key="test-key-not-real", plan="demo")
        self.assertEqual(client.BASES[client.plan],
                         "https://api.coingecko.com/api/v3")
        self.assertEqual(client.HEADERS[client.plan], "x-cg-demo-api-key")
        calls = []

        def fake_get(path):
            calls.append(path)
            if path.endswith("/info"):
                return {"data": {"attributes": {
                    "gt_category_ids": ["pump-fun"]}}}
            return {"data": {"attributes": {"symbol": "AAA", "name": "Alpha"}}}

        client._get = fake_get
        token = client.fetch_token("AAA")
        self.assertEqual(token.peers, [])
        self.assertIn("peer set unavailable (Demo plan)", token.source)
        self.assertFalse(any("/categories/" in c for c in calls))


class TestWatchlistAgent(unittest.TestCase):
    def setUp(self):
        sys.path.insert(0, str(ROOT / "src"))
        from diligence.client import load_watchlist
        self.tokens = load_watchlist(ROOT / "fixtures" / "watchlist.json")

    def test_scan_ranks_clean_above_risky(self):
        from diligence.agent import scan_watchlist
        results = scan_watchlist(self.tokens)
        symbols = [r.token.symbol for r in results]
        self.assertLess(symbols.index("CLEAN"), symbols.index("RISK"))
        risky = next(r for r in results if r.token.symbol == "RISK")
        self.assertTrue(any("red flag" in a for a in risky.alerts))
        self.assertGreater(risky.risk, 50)

    def test_insufficient_data_ranked_last(self):
        from diligence.agent import scan_watchlist
        from diligence.models import TokenSnapshot
        bare = TokenSnapshot(address="X", symbol="BARE", name="Bare")
        results = scan_watchlist([bare] + self.tokens)
        self.assertEqual(results[-1].token.symbol, "BARE")
        self.assertIsNone(results[-1].composite)

    def test_html_report_keeps_synthetic_banner(self):
        from diligence.agent import scan_watchlist
        from diligence.report import render_html
        page = render_html(scan_watchlist(self.tokens))
        self.assertIn("SYNTHETIC DEMO DATA", page)
        self.assertIn("Data by CoinGecko API", page)
        self.assertIn("CLEAN", page)
