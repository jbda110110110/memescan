# Changelog

All notable changes to memescan are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

### Added

- CSV output for `scan` and `token` with `--format csv` (#2).

- `memescan scan --sort {volume,liquidity,age}` — sort by 24h volume
  (default, unchanged), liquidity descending, or age youngest-first.
  Pairs missing the sort field sort last. Closes #1.

## [0.1.0] - 2026-12-13

### Added

- `memescan scan` — list candidate pairs from DexScreener's latest
  token-profile and token-boost feeds, keeping the highest-liquidity
  pair per token, sorted by 24h volume.
- Filters: `--chain`, `--min-liquidity`, `--min-volume`,
  `--max-age-hours`, `--limit`, and `--json` output.
- `memescan token <address>` — look up all pairs for one token address.
- Heuristic risk flags computed from real API fields only:
  `LOW_LIQUIDITY`, `VERY_YOUNG`, `HIGH_FDV_TO_LIQUIDITY`, `THIN_TXNS`.
  Missing data renders as `n/a` and never triggers a flag or passes a
  filter.
- Offline unit tests for normalization, filtering, flagging, and pair
  selection.
- Zero dependencies: Python 3.9+ standard library only.
