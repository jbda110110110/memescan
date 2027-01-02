# memescan

A small, read-only command-line scanner for newly profiled and boosted
meme tokens across chains, built on the
[DexScreener](https://dexscreener.com) public API.

Pure Python 3 standard library — zero dependencies, no API key, no wallet,
no trading. It lists candidate pairs, applies the filters you ask for, and
marks simple heuristic risk flags so you can decide what deserves a closer
manual look.

## Install

Requires Python 3.9+.

```bash
git clone https://github.com/jbda110110110/memescan.git
cd memescan
pip install .
```

Or run it without installing, from the repo root:

```bash
python -m memescan --help
```

## Usage

### Scan for candidates

`scan` pulls the latest token-profile and token-boost feeds from
DexScreener, fetches the trading pairs for those tokens, keeps the
highest-liquidity pair per token, then filters and sorts by 24h volume.

```bash
# Everything recent, top 20 by 24h volume
memescan scan

# Solana only, at least $5k liquidity and $1k of 24h volume
memescan scan --chain solana --min-liquidity 5000 --min-volume 1000

# Only pairs created in the last 48 hours, on Base
memescan scan --chain base --max-age-hours 48 --limit 10

# Sort by liquidity instead of 24h volume (or --sort age, youngest first)
memescan scan --sort liquidity

# Machine-readable output for scripts
memescan scan --chain solana --json
memescan scan --chain solana --format csv > pairs.csv
```

Example output:

```
TOKEN          CHAIN     DEX               PRICE    LIQUIDITY     VOL 24H         FDV     AGE  TXNS 24H  FLAGS
----------------------------------------------------------------------------------------------------------------
EXAMPLE        solana    pumpswap       $0.00041234     $18.2K     $96.4K      $412.0K    3.2h      1840  -
TINY           solana    raydium        $0.00000120      $640.00      $1.9K      $980.0K     22m        31  LOW_LIQUIDITY,VERY_YOUNG,HIGH_FDV_TO_LIQUIDITY,THIN_TXNS
```

### Look up one token

```bash
memescan token DezXAZ8z7PnrnRJjz3wXBoRgixCa6xjnB7YaB1pPB263
memescan token 0x... --json
memescan token 0x... --format csv > pairs.csv
```

Lists that token's pairs across DEXes, sorted by 24h volume.

## Filters

| Flag               | Meaning                                             |
| ------------------ | --------------------------------------------------- |
| `--chain`          | Only this chain (`solana`, `base`, `bsc`, `ethereum`, ...) |
| `--min-liquidity`  | Minimum pair liquidity in USD                       |
| `--min-volume`     | Minimum 24h trading volume in USD                   |
| `--max-age-hours`  | Only pairs created within this many hours           |
| `--sort`           | `volume` (default), `liquidity`, or `age` (youngest first); missing values sort last |
| `--limit`          | Maximum rows to print                               |
| `--format`         | `table` (default), `json`, or `csv` for scan and token |
| `--json`           | Alias for `--format json` |

A pair that is missing the field a filter needs does **not** pass that
filter: unknown liquidity is not treated as enough liquidity. Missing
values appear as `n/a` in the table, null in JSON and empty cells in CSV.

CSV includes a header even when there are no matches. Column order follows
JSON, with flags encoded as a JSON array in one cell. Text starting with
`=`, `+`, `-` or `@` after leading whitespace receives an apostrophe prefix
to reduce unintended formula evaluation. Numeric values are unchanged.
Use JSON for original strings. CSV adds no byte order mark. For UTF-8 output, set
`PYTHONIOENCODING=utf-8` before running the command. Import the file as UTF-8
and set text columns to Text in your spreadsheet. Disable formula evaluation
when importing external data. Quoting alone does not prevent evaluation.

## Risk flags

Flags are computed only from fields the API actually returned:

| Flag                     | Trigger                                  |
| ------------------------ | ---------------------------------------- |
| `LOW_LIQUIDITY`          | Liquidity under $10,000                  |
| `VERY_YOUNG`             | Pair created less than 1 hour ago        |
| `HIGH_FDV_TO_LIQUIDITY`  | FDV more than 50x the pair liquidity     |
| `THIN_TXNS`              | Fewer than 50 buys+sells in 24h          |

No flag does **not** mean a token is safe. These are coarse heuristics to
triage manual review — contract checks, holder distribution, and liquidity
locks are out of scope and still on you.

## How it works

Two DexScreener public endpoints provide the candidate tokens
(`/token-profiles/latest/v1`, `/token-boosts/latest/v1`); pair data comes
from `/latest/dex/tokens/{addresses}` in batches of 30. Note the feeds are
whatever DexScreener surfaces most recently, so coverage of a given chain
varies — at quiet times a chain filter may legitimately return few or no
rows. Please respect DexScreener's rate limits; this tool makes a handful
of requests per run and is not built for polling loops.

## Development

```bash
python -m unittest discover -s tests -v
```

Tests run offline against fixture data shaped like the real API responses.

## Disclaimer

memescan is a read-only information tool. Nothing it prints is financial
advice, a recommendation, or a safety assessment. Meme tokens are
extremely volatile and frequently fraudulent; you can lose everything you
put in. Always do your own research.

## License

MIT — see [LICENSE](LICENSE).
