# Proxy rules — snapshot format and scoring

Build the snapshot from the block explorer (proxy badge,
implementation address, admin/owner, verified source, upgrade
transactions) and the project's own docs (timelock delay,
multisig signer set, audit report). Never trust a marketing
page for `admin_type` — read the admin address on-chain and
check whether it is a timelock contract, a multisig, or a
plain externally owned account (EOA).

## Snapshot fields

| Field | Type | Notes |
|---|---|---|
| `contract_name` | string | Label only |
| `chain` | string | Label only |
| `is_proxy` | bool | Explorer "proxy" badge / EIP-1967 slots |
| `proxy_type` | string | `none`, `transparent`, `uups`, `beacon`, `diamond`, `unknown` |
| `admin_type` | string | `none_renounced`, `immutable`, `timelock`, `multisig`, `eoa`, `unknown` |
| `timelock_hours` | number | Delay before an upgrade executes; 0 if none |
| `multisig_threshold` | int | Signatures required, e.g. 3 |
| `multisig_signers` | int | Total signers, e.g. 5 |
| `implementation_verified` | bool | Implementation source verified on explorer |
| `proxy_verified` | bool | Proxy source verified on explorer |
| `days_since_last_upgrade` | number or null | null = never upgraded |
| `upgrades_last_90d` | int | Count of implementation changes in 90 days |
| `audit_status` | string | `audited`, `partial`, `none`, `unknown` |
| `owner_can_mint_or_drain` | bool | Privileged mint, sweep, or withdraw-others function |
| `owner_can_pause` | bool | Pause can freeze exits |
| `upgrade_announced_publicly` | bool | Last upgrade announced before/while it landed |
| `value_at_risk_usd` | number | Amount you plan to put in |
| `intended_hold_days` | number | How long funds would sit there |

## Scoring (0-100)

- Admin control 30 — renounced/immutable/non-proxy 30;
  timelock 26/18/10 by delay (>=48h / >=24h / less); multisig
  24 (threshold >=3 and >=half of signers) or 16 (threshold
  >=2), +4 with a >=24h timelock; EOA 4; unknown 0.
- Verification 20 — implementation 12, proxy 8.
- Reaction window 20 — 72h+ full, 48h 16, 24h 12, any delay 6,
  none 0. Immutable/renounced/non-proxy counts as full.
- Upgrade stability 15 — by days since last upgrade
  (>=180 full, >=90 11, >=30 7, >=7 3, else 0; never upgraded
  full), minus 3 per upgrade in the last 90 days (max -9).
- Audit and powers 15 — audited 10, partial 5, unknown 2,
  none 0; plus 5 minus 3 for mint/drain and 2 for pause.

## Hard blockers (DO NOT DEPOSIT, score capped at 20)

Unknown proxy type, unknown admin, EOA admin with mint/drain
power, unverified implementation, unannounced upgrade within
24h, multisig threshold below 2.

## Verdicts

TRUST >= 75. TRUST WITH LIMIT >= 45, suggested maximum deposit
25% of `value_at_risk_usd`. Otherwise DO NOT DEPOSIT.

A high score is not an audit. It means the upgrade controls
look sane in the snapshot you supplied — re-check after every
upgrade event, and alert on the admin address while funds sit
in the contract.
