"""Metagraph-level checks for one subnet.

Economics tells you a subnet is sick; the metagraph tells you where.
This module reads every neuron (validator_trust, consensus, stake,
dividends, incentive) from the free Metagraphed API and flags:
stake concentration, low-vtrust validators carrying real stake,
inactive validators, dividend concentration, and miner incentive
captured by a handful of UIDs (or the burn UID).
"""
from __future__ import annotations

import statistics


def _share(values: list[float], top: int) -> float:
    total = sum(values)
    if total <= 0:
        return 0.0
    return sum(sorted(values, reverse=True)[:top]) / total


def analyze(data: dict) -> dict:
    """Summarize one subnet metagraph payload into checks + alerts."""
    neurons = data.get("neurons") or []
    validators = [n for n in neurons if n.get("validator_permit")]
    miners = [n for n in neurons if not n.get("validator_permit")]
    alerts: list[dict] = []

    def add(severity, kind, detail):
        alerts.append({"severity": severity, "kind": kind,
                       "detail": detail})

    stakes = [n.get("stake_tao") or 0.0 for n in validators]
    top1 = _share(stakes, 1)
    top3 = _share(stakes, 3)
    if validators and top1 >= 0.5:
        add("high", "validator_stake_concentration",
            f"top validator holds {top1*100:.0f}% of validator stake")
    elif validators and top3 >= 0.8:
        add("medium", "validator_stake_concentration",
            f"top 3 validators hold {top3*100:.0f}% of validator stake")

    total_stake = sum(stakes) or 1.0
    for n in validators:
        vtrust = n.get("validator_trust") or 0.0
        share = (n.get("stake_tao") or 0.0) / total_stake
        if vtrust < 0.5 and share >= 0.01:
            add("high", "low_vtrust_validator",
                f"UID {n.get('uid')} vtrust {vtrust:.2f} with "
                f"{share*100:.1f}% of validator stake")
        if not n.get("active") and share >= 0.05:
            add("medium", "inactive_validator",
                f"UID {n.get('uid')} inactive with "
                f"{share*100:.1f}% of validator stake")

    dividends = [n.get("dividends") or 0.0 for n in validators]
    div_top1 = _share(dividends, 1)
    if validators and div_top1 >= 0.5:
        add("medium", "dividend_concentration",
            f"top validator takes {div_top1*100:.0f}% of dividends")

    incentives = [n.get("incentive") or 0.0 for n in miners]
    inc_top5 = _share(incentives, 5)
    earning = sum(1 for v in incentives if v > 0)
    if miners and inc_top5 >= 0.8 and earning > 5:
        add("medium", "miner_incentive_concentration",
            f"top 5 miners capture {inc_top5*100:.0f}% of incentive "
            f"({earning} miners earning)")
    burn = [n for n in neurons if n.get("is_burn_uid")]
    burn_inc = sum(n.get("incentive") or 0.0 for n in burn)
    if burn_inc >= 0.5:
        add("info", "burn_uid_dominant",
            f"burn UID takes {burn_inc*100:.0f}% of miner incentive")

    vtrusts = [n.get("validator_trust") or 0.0 for n in validators]
    order = {"high": 0, "medium": 1, "info": 2}
    alerts.sort(key=lambda a: order[a["severity"]])
    return {
        "netuid": data.get("netuid"),
        "block": data.get("block_number"),
        "neurons": len(neurons),
        "validators": len(validators),
        "active_validators": sum(1 for n in validators if n.get("active")),
        "miners": len(miners),
        "earning_miners": earning,
        "median_vtrust": round(statistics.median(vtrusts), 4)
        if vtrusts else None,
        "top1_stake_share": round(top1, 4),
        "top3_stake_share": round(top3, 4),
        "top1_dividend_share": round(div_top1, 4),
        "top5_incentive_share": round(inc_top5, 4),
        "alerts": alerts,
    }
