"""Core data handling for memescan: normalization, filtering, risk flags.

Everything here is a pure function over plain dicts so it can be tested
without any network access. Values the DexScreener API did not return stay
``None`` and are rendered as ``n/a`` by the CLI; nothing is invented.
"""

from __future__ import annotations

import time
from typing import Any, Iterable, Optional

# Risk-flag thresholds. Deliberately simple and documented in the README;
# they are heuristics for manual review, not a safety verdict.
LOW_LIQUIDITY_USD = 10_000.0
VERY_YOUNG_HOURS = 1.0
HIGH_FDV_TO_LIQUIDITY = 50.0
THIN_TXNS_24H = 50


def _as_float(value: Any) -> Optional[float]:
    """Best-effort float conversion; returns None for missing/bad values."""
    if value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _as_int(value: Any) -> Optional[int]:
    if value is None:
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def normalize_pair(raw: dict, now: Optional[float] = None) -> dict:
    """Flatten one DexScreener pair object into the fields memescan uses.

    ``now`` is epoch seconds (injectable for tests). ``pairCreatedAt`` from
    the API is epoch milliseconds.
    """
    if now is None:
        now = time.time()

    base = raw.get("baseToken") or {}
    quote = raw.get("quoteToken") or {}
    liquidity = raw.get("liquidity") or {}
    volume = raw.get("volume") or {}
    txns = raw.get("txns") or {}
    txns_24h = txns.get("h24") or {}

    buys = _as_int(txns_24h.get("buys"))
    sells = _as_int(txns_24h.get("sells"))
    txns_total = None
    if buys is not None and sells is not None:
        txns_total = buys + sells

    created_ms = _as_float(raw.get("pairCreatedAt"))
    age_hours = None
    if created_ms is not None:
        age_hours = max(0.0, (now - created_ms / 1000.0) / 3600.0)

    return {
        "chain": raw.get("chainId"),
        "dex": raw.get("dexId"),
        "pair_address": raw.get("pairAddress"),
        "url": raw.get("url"),
        "base_symbol": base.get("symbol"),
        "base_name": base.get("name"),
        "base_address": base.get("address"),
        "quote_symbol": quote.get("symbol"),
        "price_usd": _as_float(raw.get("priceUsd")),
        "liquidity_usd": _as_float(liquidity.get("usd")),
        "volume_24h_usd": _as_float(volume.get("h24")),
        "fdv_usd": _as_float(raw.get("fdv")),
        "market_cap_usd": _as_float(raw.get("marketCap")),
        "age_hours": age_hours,
        "buys_24h": buys,
        "sells_24h": sells,
        "txns_24h": txns_total,
    }


def risk_flags(pair: dict) -> list:
    """Heuristic warning flags computed only from fields actually present."""
    flags = []

    liquidity = pair.get("liquidity_usd")
    if liquidity is not None and liquidity < LOW_LIQUIDITY_USD:
        flags.append("LOW_LIQUIDITY")

    age = pair.get("age_hours")
    if age is not None and age < VERY_YOUNG_HOURS:
        flags.append("VERY_YOUNG")

    fdv = pair.get("fdv_usd")
    if fdv is not None and liquidity:
        if fdv / liquidity > HIGH_FDV_TO_LIQUIDITY:
            flags.append("HIGH_FDV_TO_LIQUIDITY")

    txns = pair.get("txns_24h")
    if txns is not None and txns < THIN_TXNS_24H:
        flags.append("THIN_TXNS")

    return flags


def passes_filters(
    pair: dict,
    chain: Optional[str] = None,
    min_liquidity: Optional[float] = None,
    min_volume: Optional[float] = None,
    max_age_hours: Optional[float] = None,
) -> bool:
    """Return True when ``pair`` satisfies every filter that was set.

    A pair missing the field a filter needs does not pass that filter:
    unknown liquidity is not treated as enough liquidity.
    """
    if chain is not None:
        if (pair.get("chain") or "").lower() != chain.lower():
            return False
    if min_liquidity is not None:
        liquidity = pair.get("liquidity_usd")
        if liquidity is None or liquidity < min_liquidity:
            return False
    if min_volume is not None:
        volume = pair.get("volume_24h_usd")
        if volume is None or volume < min_volume:
            return False
    if max_age_hours is not None:
        age = pair.get("age_hours")
        if age is None or age > max_age_hours:
            return False
    return True


def best_pair_per_token(pairs: Iterable[dict]) -> list:
    """Keep one pair per base token: the one with the highest liquidity.

    Pairs without a base address are kept as-is. Missing liquidity counts
    as -1 so a pair with known liquidity always wins over one without.
    """
    best: dict = {}
    unkeyed: list = []
    for pair in pairs:
        key = (pair.get("chain"), pair.get("base_address"))
        if not pair.get("base_address"):
            unkeyed.append(pair)
            continue
        liquidity = pair.get("liquidity_usd")
        score = liquidity if liquidity is not None else -1.0
        current = best.get(key)
        if current is None or score > current[0]:
            best[key] = (score, pair)
    return [pair for _, pair in best.values()] + unkeyed


SORT_FIELDS = {
    "volume": "volume_24h_usd",
    "liquidity": "liquidity_usd",
    "age": "age_hours",
}


def sort_pairs(pairs: list, sort_by: str = "volume") -> list:
    """Sort pairs by ``volume`` or ``liquidity`` (descending) or by ``age``
    (youngest first). Pairs missing the sort field sink to the bottom."""
    if sort_by not in SORT_FIELDS:
        raise ValueError(
            f"unknown sort {sort_by!r}; expected one of {sorted(SORT_FIELDS)}"
        )
    field = SORT_FIELDS[sort_by]
    known = [p for p in pairs if p.get(field) is not None]
    unknown = [p for p in pairs if p.get(field) is None]
    known.sort(key=lambda p: p[field], reverse=(sort_by != "age"))
    return known + unknown
