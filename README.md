# Contract Proxy Checker

[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE) [![Python 3](https://img.shields.io/badge/python-3-blue)](scripts/check.py) [![API key: not required](https://img.shields.io/badge/API%20key-not%20required-brightgreen)](reference/proxy-rules.md)

Score upgrade-proxy risk **before** depositing into, staking in,
or minting from a smart contract — proxy type, who holds the
admin key (renounced / timelock / multisig / single EOA),
timelock reaction window, implementation source verification,
recent upgrade history, audit status, and privileged
mint/drain/pause powers — with a **TRUST / TRUST WITH LIMIT /
DO NOT DEPOSIT** verdict.

An upgradeable contract is a promise that can be rewritten.
This checker catches the single-EOA admin, the unverified
implementation, and the zero-warning upgrade before funds go in.

## Quick start

```bash
python3 scripts/check.py examples/sample-trust.json
python3 scripts/check.py examples/sample-limit.json
python3 scripts/check.py examples/sample-skip.json
```

Python 3 standard library only. No network, no API key, nothing to install.

## How it scores (0-100)

| Component | Points |
|---|---|
| Admin control (renounced/immutable 30, timelock/multisig scaled, EOA 4) | 30 |
| Source verification (implementation 12 + proxy 8) | 20 |
| Reaction window (72h+ timelock = full, none = 0) | 20 |
| Upgrade stability (age since last upgrade, minus frequency) | 15 |
| Audit status + privileged powers (mint/drain, pause) | 15 |

**Hard blockers** force DO NOT DEPOSIT (score capped at 20):
unknown proxy type, unknown admin, single EOA admin that can
mint/drain, unverified implementation, unannounced upgrade in
the last 24h, or a multisig with threshold below 2.

Verdicts: **TRUST** >= 75, **TRUST WITH LIMIT** >= 45 (suggested
deposit capped at 25% of value at risk), otherwise
**DO NOT DEPOSIT**.

See `reference/proxy-rules.md` for the snapshot format and
`SKILL.md` for the agent workflow. Example snapshots and their
verified outputs live in `examples/`.

## License

MIT — see [LICENSE](LICENSE).
