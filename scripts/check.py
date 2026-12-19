#!/usr/bin/env python3
"""Score upgrade-proxy risk before depositing into / minting from a contract.

Stdlib only, no network, no API key. Reads one JSON snapshot, prints a
JSON report: safety score 0-100, hard blockers, reaction window, and a
TRUST / TRUST WITH LIMIT / DO NOT DEPOSIT verdict.
"""
import json
import sys


def clamp(v, lo=0.0, hi=100.0):
    return max(lo, min(hi, v))


def check(s):
    blockers, warnings = [], []
    is_proxy = bool(s.get("is_proxy", False))
    proxy_type = str(s.get("proxy_type", "unknown")).lower()
    admin = str(s.get("admin_type", "unknown")).lower()
    timelock_h = float(s.get("timelock_hours", 0) or 0)
    threshold = int(s.get("multisig_threshold", 0) or 0)
    signers = int(s.get("multisig_signers", 0) or 0)
    impl_verified = bool(s.get("implementation_verified", False))
    proxy_verified = bool(s.get("proxy_verified", False))
    days_since_upgrade = s.get("days_since_last_upgrade")
    upgrades_90d = int(s.get("upgrades_last_90d", 0) or 0)
    audit = str(s.get("audit_status", "unknown")).lower()
    can_drain = bool(s.get("owner_can_mint_or_drain", False))
    can_pause = bool(s.get("owner_can_pause", False))
    announced = bool(s.get("upgrade_announced_publicly", False))
    value = float(s.get("value_at_risk_usd", 0) or 0)
    hold_days = float(s.get("intended_hold_days", 0) or 0)

    # --- hard blockers ---
    if is_proxy and proxy_type == "unknown":
        blockers.append("proxy type unknown: upgrade path cannot be assessed")
    if is_proxy and admin == "unknown":
        blockers.append("proxy admin unknown: nobody accountable for upgrades")
    if admin == "eoa" and can_drain:
        blockers.append("single EOA admin can mint/drain: one key compromise empties the contract")
    if is_proxy and not impl_verified:
        blockers.append("implementation source unverified: live logic cannot be read")
    if days_since_upgrade is not None and float(days_since_upgrade) < 1 and not announced:
        blockers.append("upgraded <24h ago with no public announcement")
    if admin == "multisig" and (signers < 2 or threshold < 2):
        blockers.append("multisig threshold below 2: effectively a single key")

    # --- scoring ---
    # Admin control (30): who can change the rules under your money.
    if not is_proxy:
        admin_pts = 30.0
    elif admin in ("none_renounced", "immutable"):
        admin_pts = 30.0
    elif admin == "timelock":
        admin_pts = 26.0 if timelock_h >= 48 else 18.0 if timelock_h >= 24 else 10.0
    elif admin == "multisig":
        ratio = threshold / signers if signers else 0
        admin_pts = 24.0 if (threshold >= 3 and ratio >= 0.5) else 16.0 if threshold >= 2 else 4.0
        if timelock_h >= 24:
            admin_pts = min(30.0, admin_pts + 4.0)
    elif admin == "eoa":
        admin_pts = 4.0
    else:
        admin_pts = 0.0

    # Verification (20)
    verify_pts = (12.0 if impl_verified else 0.0) + (8.0 if proxy_verified or not is_proxy else 0.0)

    # Reaction window (20): hours you get to exit before an upgrade lands.
    reaction_h = timelock_h if admin in ("timelock", "multisig") else 0.0
    if not is_proxy or admin in ("none_renounced", "immutable"):
        reaction_pts, reaction_h = 20.0, None
    elif reaction_h >= 72:
        reaction_pts = 20.0
    elif reaction_h >= 48:
        reaction_pts = 16.0
    elif reaction_h >= 24:
        reaction_pts = 12.0
    elif reaction_h > 0:
        reaction_pts = 6.0
    else:
        reaction_pts = 0.0

    # Upgrade stability (15)
    if days_since_upgrade is None:
        stability_pts = 15.0
    else:
        d = float(days_since_upgrade)
        stability_pts = 15.0 if d >= 180 else 11.0 if d >= 90 else 7.0 if d >= 30 else 3.0 if d >= 7 else 0.0
    stability_pts = max(0.0, stability_pts - min(9.0, upgrades_90d * 3.0))

    # Audit + privileged powers (15)
    audit_pts = {"audited": 10.0, "partial": 5.0, "none": 0.0}.get(audit, 2.0)
    power_pts = 5.0 - (3.0 if can_drain else 0.0) - (2.0 if can_pause else 0.0)
    audit_power_pts = audit_pts + max(0.0, power_pts)

    score = clamp(admin_pts + verify_pts + reaction_pts + stability_pts + audit_power_pts)
    if blockers:
        score = min(score, 20.0)

    if can_pause:
        warnings.append("owner can pause: exits may be frozen during an incident")
    if can_drain and admin != "eoa":
        warnings.append("privileged mint/drain function exists: trust rests on admin key security")
    if hold_days and reaction_h is not None and reaction_h < 24:
        warnings.append("reaction window under 24h: a surprise upgrade can land before you can exit")
    if value >= 1000 and score < 75:
        warnings.append("value at risk >= $1,000 with score under 75: size down or wait for stronger controls")

    verdict = "TRUST" if score >= 75 else "TRUST WITH LIMIT" if score >= 45 else "DO NOT DEPOSIT"
    if blockers:
        verdict = "DO NOT DEPOSIT"
    suggested_max = round(value * (1.0 if verdict == "TRUST" else 0.25 if verdict == "TRUST WITH LIMIT" else 0.0), 2)

    return {
        "contract_name": s.get("contract_name", ""),
        "chain": s.get("chain", ""),
        "is_proxy": is_proxy,
        "proxy_type": proxy_type,
        "admin_type": admin,
        "score": round(score, 1),
        "verdict": verdict,
        "hard_blockers": blockers,
        "warnings": warnings,
        "reaction_window_hours": reaction_h,
        "value_at_risk_usd": value,
        "suggested_max_deposit_usd": suggested_max,
        "components": {
            "admin_control": round(admin_pts, 1),
            "verification": round(verify_pts, 1),
            "reaction_window": round(reaction_pts, 1),
            "upgrade_stability": round(stability_pts, 1),
            "audit_and_powers": round(audit_power_pts, 1),
        },
    }


def main(argv):
    if len(argv) != 2:
        print("usage: check.py <snapshot.json>", file=sys.stderr)
        return 2
    with open(argv[1], encoding="utf-8") as fh:
        snapshot = json.load(fh)
    print(json.dumps(check(snapshot), indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
