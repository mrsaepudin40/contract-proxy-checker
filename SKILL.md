---
name: contract-proxy-checker
description: Score upgrade-proxy risk before depositing into, staking in, or minting from a smart contract — proxy type, who holds the admin key (renounced, timelock, multisig, or a single EOA), timelock reaction window, implementation source verification, recent upgrade history, audit status, and privileged mint/drain/pause powers — with a TRUST, TRUST WITH LIMIT, or DO NOT DEPOSIT verdict. No network, no API key.
summary: Check who can change the contract under your money, and how much warning you get, before you deposit.
version: 1.0.0
tags: [proxy, upgradeable, timelock, multisig, admin-key, smart-contract, defi, nft]
keywords: [upgradeable proxy risk, proxy admin EOA, timelock hours, implementation verified, rug upgrade]
use_cases:
  - Decide whether a vault, staking, or mint contract is safe to put funds into
  - Compare two protocols on admin-key and timelock strength before choosing one
  - Size a deposit down when the upgrade controls are weak but not disqualifying
  - Reject a contract whose single EOA admin can mint or drain
docs_url: https://github.com/mrsaepudin40/contract-proxy-checker
---

# Contract Proxy Checker

Score upgrade-proxy risk **before** depositing, staking, or
minting: is it a proxy at all, who holds the admin key
(renounced / timelock / multisig / single EOA), how many hours
of reaction window a timelock gives you to exit before an
upgrade lands, whether the implementation source is verified,
how recently and how often it was upgraded, audit status, and
privileged mint/drain/pause powers — scored 0 to 100, verdict
**TRUST**, **TRUST WITH LIMIT**, or **DO NOT DEPOSIT**.

Use when funds would sit in a contract someone else can
upgrade. Do NOT use it as a full audit: it scores a snapshot
you supply, it does not read bytecode or prove the admin
address you found is the real one.

## What this skill does NOT do

It never connects a wallet, calls an RPC, or deposits. The
agent reads the explorer first (proxy badge, implementation
address, admin/owner, verified source, upgrade transactions)
and the project's docs (timelock, multisig signers, audit);
the checker only scores that snapshot. An unverified
implementation or an unknown admin means DO NOT DEPOSIT,
whatever the promised yield.

## Requirements

Python 3, terminal, read/write access. No network, no API
key, nothing to install. `scripts/check.py` is standard
library only.

## Workflow

### 1. Inspect the contract and build the snapshot
From the block explorer and project docs, build one JSON
object per `reference/proxy-rules.md`: `contract_name`,
`chain`, `is_proxy`, `proxy_type`, `admin_type`,
`timelock_hours`, `multisig_threshold`, `multisig_signers`,
`implementation_verified`, `proxy_verified`,
`days_since_last_upgrade` (null if never upgraded),
`upgrades_last_90d`, `audit_status`,
`owner_can_mint_or_drain`, `owner_can_pause`,
`upgrade_announced_publicly`, `value_at_risk_usd`, and
`intended_hold_days`.

### 2. Run the checker
`python3 scripts/check.py examples/sample-trust.json`

### 3. Act on the verdict
TRUST: deposit as planned, still monitor upgrade events.
TRUST WITH LIMIT: cap the deposit at the suggested maximum
and set an alert on the admin address. DO NOT DEPOSIT: keep
funds out; any hard blocker means DO NOT DEPOSIT regardless
of score.

## Examples
`examples/sample-trust.json`, `sample-limit.json`, and
`sample-skip.json`, each with its verified
`sample-report-*.json` output.
