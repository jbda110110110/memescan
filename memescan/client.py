"""Minimal DexScreener public-API client (standard library only).

Endpoints used (verified live 2026-12-13, all HTTP 200, no API key):
  GET /token-profiles/latest/v1   recently profiled tokens
  GET /token-boosts/latest/v1     recently boosted tokens
  GET /latest/dex/tokens/{addrs}  pairs for one or more token addresses
                                  (comma-separated, up to 30 per request)
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Iterable

API_BASE = "https://api.dexscreener.com"
USER_AGENT = "memescan/0.1.0 (+https://github.com/jbda110110110/memescan)"
TIMEOUT_SECONDS = 20
TOKENS_PER_REQUEST = 30


class DexScreenerError(RuntimeError):
    """Raised when the DexScreener API cannot be reached or parsed."""


def _get_json(path: str):
    url = API_BASE + path
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        raise DexScreenerError(f"DexScreener returned HTTP {exc.code} for {path}") from exc
    except (urllib.error.URLError, TimeoutError) as exc:
        raise DexScreenerError(f"Could not reach DexScreener ({exc})") from exc
    except (ValueError, UnicodeDecodeError) as exc:
        raise DexScreenerError("DexScreener returned unreadable data") from exc


def latest_token_addresses() -> list:
    """Collect (chain, token_address) pairs from profiles + boosts feeds.

    The two feeds overlap, so results are de-duplicated while keeping
    first-seen order.
    """
    seen = set()
    results = []
    for path in ("/token-profiles/latest/v1", "/token-boosts/latest/v1"):
        payload = _get_json(path)
        if not isinstance(payload, list):
            continue
        for item in payload:
            if not isinstance(item, dict):
                continue
            chain = item.get("chainId")
            address = item.get("tokenAddress")
            if not address or (chain, address) in seen:
                continue
            seen.add((chain, address))
            results.append((chain, address))
    return results


def pairs_for_tokens(addresses: Iterable[str]) -> list:
    """Fetch raw pair objects for the given token addresses, in batches."""
    addresses = [a for a in addresses if a]
    pairs: list = []
    for start in range(0, len(addresses), TOKENS_PER_REQUEST):
        chunk = addresses[start : start + TOKENS_PER_REQUEST]
        payload = _get_json("/latest/dex/tokens/" + ",".join(chunk))
        if isinstance(payload, dict):
            chunk_pairs = payload.get("pairs") or []
            pairs.extend(p for p in chunk_pairs if isinstance(p, dict))
    return pairs
