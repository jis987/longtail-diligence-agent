"""CLI:
  python3 src/diligence/cli.py --fixture fixtures/sample_token.json
  python3 src/diligence/cli.py --address <solana-token-address>   (live)
  python3 src/diligence/cli.py --watchlist fixtures/watchlist.json \
      --out scan.md --html scan.html
  A watchlist of address strings runs live (needs COINGECKO_API_KEY);
  a watchlist of fixture objects is the labelled synthetic demo.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from diligence.agent import render_scan, scan_watchlist  # noqa: E402
from diligence.client import (CoinGeckoClient, FixtureClient,  # noqa: E402
                              load_watchlist)
from diligence.memo import render  # noqa: E402
from diligence.report import render_html  # noqa: E402
from diligence.risk import assess  # noqa: E402
from diligence.valuation import evaluate  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--fixture", help="synthetic fixture JSON (dev only)")
    group.add_argument("--address", help="Solana token address (live API)")
    group.add_argument("--watchlist",
                       help="JSON list of fixture objects (demo) or "
                            "Solana addresses (live)")
    parser.add_argument("--out", help="write Markdown to this file")
    parser.add_argument("--html", help="write standalone HTML report here")
    args = parser.parse_args(argv)

    if args.watchlist:
        results = scan_watchlist(load_watchlist(args.watchlist))
        memo = render_scan(results)
        if args.html:
            Path(args.html).write_text(render_html(results))
            print(f"wrote {args.html}")
    else:
        client = (FixtureClient(args.fixture) if args.fixture
                  else CoinGeckoClient())
        token = client.fetch_token(args.address or "fixture")
        memo = render(token, evaluate(token), assess(token))
        if args.html:
            from diligence.agent import scan_one
            Path(args.html).write_text(render_html([scan_one(token)]))
            print(f"wrote {args.html}")
    if args.out:
        Path(args.out).write_text(memo)
        print(f"wrote {args.out}")
    elif not args.html:
        print(memo)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
