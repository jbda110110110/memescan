# Security Policy

memescan is a read-only CLI: it makes HTTPS GET requests to the
DexScreener public API and prints the results. It never asks for or
handles private keys, seed phrases, API keys, or wallet credentials, and
it cannot place trades. If any version or fork of this tool asks you for
those, it is not this project — do not use it.

## Supported versions

Only the latest release on the `main` branch is supported.

## Reporting a vulnerability

If you find a security issue (for example, a way for a malicious API
response to execute code or write files), please open a GitHub issue
marked `security`, or use GitHub's private vulnerability reporting on
this repository if available. Please do not include real credentials or
private keys in any report.

## Data trust

All token data comes from a third-party API and may be wrong, stale, or
manipulated by token issuers. Treat output as unverified leads for manual
review, never as a safety verdict. This tool is not financial advice.
