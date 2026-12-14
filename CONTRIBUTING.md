# Contributing

Thanks for your interest in memescan.

## Ground rules

- **Standard library only.** The zero-dependency install story is a
  feature; please don't add pip dependencies.
- **Read-only.** No trading, no wallet integration, no private keys, ever.
- **No invented data.** If the DexScreener API doesn't return a field,
  show `n/a`. Risk flags must be computed from real returned fields.
- **Not financial advice.** Keep disclaimers intact in docs and output.

## Making a change

1. Fork the repo and create a branch.
2. Make your change. Keep the pure logic in `memescan/core.py` testable
   without network access; network code belongs in `memescan/client.py`.
3. Add or update tests in `tests/` (offline fixtures only — no live API
   calls in tests).
4. Run the suite:

   ```bash
   python -m unittest discover -s tests -v
   ```

5. Open a pull request describing what changed and why. If you change a
   risk-flag threshold or filter behavior, say so explicitly and update
   the README table to match.

## Reporting bugs

Open an issue with the exact command you ran, the output you got, and the
output you expected. If the DexScreener API shape changed, a trimmed sample
of the response helps a lot.
