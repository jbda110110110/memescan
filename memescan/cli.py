"""Command-line interface for memescan.

    memescan scan [--chain solana] [--min-liquidity 5000]
                  [--min-volume 1000] [--max-age-hours 48]
                  [--sort volume|liquidity|age] [--limit 20] [--format table|json|csv | --json]
    memescan token <address> [--limit 10] [--format table|json|csv | --json]

Read-only: no trading, no wallet, no API keys.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from typing import Optional

from . import __version__
from .client import DexScreenerError, latest_token_addresses, pairs_for_tokens
from .core import (
    best_pair_per_token,
    normalize_pair,
    passes_filters,
    risk_flags,
    sort_pairs,
)


def _money(value: Optional[float]) -> str:
    if value is None:
        return "n/a"
    if abs(value) >= 1_000_000:
        return f"${value / 1_000_000:,.2f}M"
    if abs(value) >= 1_000:
        return f"${value / 1_000:,.1f}K"
    return f"${value:,.2f}"


def _price(value: Optional[float]) -> str:
    if value is None:
        return "n/a"
    if value >= 1:
        return f"${value:,.4f}"
    return f"${value:.8f}".rstrip("0").rstrip(".") or "$0"


def _age(hours: Optional[float]) -> str:
    if hours is None:
        return "n/a"
    if hours < 1:
        return f"{hours * 60:.0f}m"
    if hours < 48:
        return f"{hours:.1f}h"
    return f"{hours / 24:.1f}d"


def _cell(value) -> str:
    return "n/a" if value is None else str(value)


def render_table(pairs: list) -> str:
    header = (
        f"{'TOKEN':<14} {'CHAIN':<9} {'DEX':<12} {'PRICE':>12} "
        f"{'LIQUIDITY':>11} {'VOL 24H':>11} {'FDV':>11} {'AGE':>7} "
        f"{'TXNS 24H':>9}  FLAGS"
    )
    lines = [header, "-" * len(header)]
    for pair in pairs:
        symbol = (pair.get("base_symbol") or "?")[:14]
        flags = ",".join(pair.get("flags") or []) or "-"
        lines.append(
            f"{symbol:<14} {_cell(pair.get('chain'))[:9]:<9} "
            f"{_cell(pair.get('dex'))[:12]:<12} {_price(pair.get('price_usd')):>12} "
            f"{_money(pair.get('liquidity_usd')):>11} "
            f"{_money(pair.get('volume_24h_usd')):>11} "
            f"{_money(pair.get('fdv_usd')):>11} "
            f"{_age(pair.get('age_hours')):>7} "
            f"{_cell(pair.get('txns_24h')):>9}  {flags}"
        )
    return "\n".join(lines)


def _with_flags(pairs: list) -> list:
    for pair in pairs:
        pair["flags"] = risk_flags(pair)
    return pairs


def _csv_cell(value):
    if isinstance(value, list):
        return json.dumps(value, ensure_ascii=False)
    if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@")):
        return "'" + value
    return value


def csv_row(pair):
    return {key: _csv_cell(value) for key, value in pair.items()}


def _output_options(parser):
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--format", choices=("table", "json", "csv"), default="table")
    group.add_argument("--json", dest="format", action="store_const", const="json",
                       help="Alias for --format json")


def _emit(pairs: list, output: str) -> None:
    if output == "csv":
        fields = list(normalize_pair({})) + ["flags"]
        writer = csv.DictWriter(sys.stdout, fieldnames=fields, lineterminator="\n", quoting=csv.QUOTE_ALL)
        writer.writeheader()
        writer.writerows(csv_row(pair) for pair in pairs)
        return
    if output == "json":
        print(json.dumps(pairs, indent=2))
        return
    if not pairs:
        print("No pairs matched. Try loosening the filters.")
        return
    print(render_table(pairs))
    print()
    print(f"{len(pairs)} pair(s). Flags are heuristics for manual review, "
          "not a safety verdict. Not financial advice.")


def cmd_scan(args: argparse.Namespace) -> int:
    candidates = latest_token_addresses()
    if args.chain:
        candidates = [c for c in candidates if (c[0] or "").lower() == args.chain.lower()]
    addresses = [address for _, address in candidates]
    raw_pairs = pairs_for_tokens(addresses)
    pairs = [normalize_pair(raw) for raw in raw_pairs]
    pairs = best_pair_per_token(pairs)
    pairs = [
        pair
        for pair in pairs
        if passes_filters(
            pair,
            chain=args.chain,
            min_liquidity=args.min_liquidity,
            min_volume=args.min_volume,
            max_age_hours=args.max_age_hours,
        )
    ]
    pairs = sort_pairs(pairs, sort_by=args.sort)[: args.limit]
    _emit(_with_flags(pairs), args.format)
    return 0


def cmd_token(args: argparse.Namespace) -> int:
    raw_pairs = pairs_for_tokens([args.address])
    pairs = [normalize_pair(raw) for raw in raw_pairs]
    pairs = sort_pairs(pairs)[: args.limit]
    _emit(_with_flags(pairs), args.format)
    return 0


def _positive_int(value: str) -> int:
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("must be at least 1")
    return number


def _non_negative_float(value: str) -> float:
    number = float(value)
    if number < 0:
        raise argparse.ArgumentTypeError("must not be negative")
    return number


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="memescan",
        description="Scan newly profiled/boosted meme tokens across chains "
        "using the DexScreener public API. Read-only; not financial advice.",
    )
    parser.add_argument("--version", action="version", version=f"memescan {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    scan = sub.add_parser(
        "scan", help="List candidate pairs from the latest profiles/boosts feeds"
    )
    scan.add_argument("--chain", help="Only this chain, e.g. solana, base, bsc, ethereum")
    scan.add_argument("--min-liquidity", type=_non_negative_float, metavar="USD",
                      help="Minimum pair liquidity in USD")
    scan.add_argument("--min-volume", type=_non_negative_float, metavar="USD",
                      help="Minimum 24h volume in USD")
    scan.add_argument("--max-age-hours", type=_non_negative_float, metavar="HOURS",
                      help="Only pairs created within this many hours")
    scan.add_argument("--sort", choices=("volume", "liquidity", "age"),
                      default="volume",
                      help="Sort by 24h volume (default), liquidity, or age "
                           "(youngest first); unknown values sort last")
    scan.add_argument("--limit", type=_positive_int, default=20, help="Max rows (default 20)")
    _output_options(scan)
    scan.set_defaults(func=cmd_scan)

    token = sub.add_parser("token", help="Look up pairs for one token address")
    token.add_argument("address", help="Token contract/mint address")
    token.add_argument("--limit", type=_positive_int, default=10, help="Max rows (default 10)")
    _output_options(token)
    token.set_defaults(func=cmd_token)
    return parser


def main(argv: Optional[list] = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except DexScreenerError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
