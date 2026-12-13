"""Subnet health scoring (0-100) from live economics.

Components (weights): emission share percentile (30), pool liquidity
log-percentile (25), validator decentralization (15), miner fill ratio
(15), price momentum sanity (15). Percentiles are computed against the
current network snapshot so scores are relative, not absolute guesses.
"""
from __future__ import annotations

import math


def _percentiles(values: list[float]) -> list[float]:
    """Rank percentile 0..1 for each value (ties share the lower rank)."""
    order = sorted(range(len(values)), key=lambda i: values[i])
    out = [0.0] * len(values)
    n = max(len(values) - 1, 1)
    for rank, idx in enumerate(order):
        out[idx] = rank / n
    return out


def score_all(rows: list[dict]) -> list[dict]:
    """Attach `health` (0-100) + component breakdown to each row."""
    if not rows:
        return rows
    emission_pct = _percentiles([r["emission_share"] for r in rows])
    liquidity_pct = _percentiles([math.log1p(r["tao_in_pool"]) for r in rows])
    for i, r in enumerate(rows):
        emission = 30.0 * emission_pct[i]
        liquidity = 25.0 * liquidity_pct[i]
        # 64 validators is the typical cap; more validators = less single
        # point of failure. Saturates at 32.
        validators = 15.0 * min(r["validator_count"] / 32.0, 1.0)
        fill = (r["validator_count"] + r["miner_count"]) / max(r["max_uids"], 1)
        miners = 15.0 * min(fill, 1.0)
        # Momentum sanity: reward stability, penalize violent 7d moves.
        move = abs(r["price_change_7d"])
        momentum = 15.0 * max(0.0, 1.0 - move / 1.0)  # -100% move => 0
        if not r["emission_enabled"]:
            emission = 0.0
        total = emission + liquidity + validators + miners + momentum
        r["health"] = round(total, 1)
        r["health_parts"] = {
            "emission": round(emission, 1),
            "liquidity": round(liquidity, 1),
            "validators": round(validators, 1),
            "miner_fill": round(miners, 1),
            "momentum": round(momentum, 1),
        }
        r["grade"] = grade(r["health"])
    return rows


def grade(score: float) -> str:
    if score >= 75:
        return "A"
    if score >= 60:
        return "B"
    if score >= 45:
        return "C"
    if score >= 30:
        return "D"
    return "F"
