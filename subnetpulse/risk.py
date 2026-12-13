"""Deregistration-risk scoring.

Bittensor caps the subnet count; when a new subnet registers at
capacity, the weakest non-immune subnet is pruned. Taoswap publishes
the live prune ranking (prune_rank 1 = next to go) and a risk_level.
SubnetPulse turns that into one 0-100 risk score with human reasons,
blending the official prune position with emission, liquidity,
validator count, holder concentration and health — so an operator
sees not just *that* they are at risk, but *why* and what to fix.
"""
from __future__ import annotations

_LEVEL_BASE = {"critical": 78.0, "high": 62.0, "medium": 40.0,
               "low": 15.0, "immune": 0.0, None: 25.0}


def risk_score(row: dict, total_subnets: int = 137) -> dict:
    """Return {risk: 0-100, tier, reasons[]} for one enriched row."""
    reasons: list[str] = []
    if row.get("is_immune"):
        return {"risk": 0.0, "tier": "immune",
                "reasons": ["inside immunity period"]}
    score = _LEVEL_BASE.get(row.get("risk_level"), 25.0)
    rank = row.get("prune_rank")
    if rank:
        # Rank 1 (next prune) adds the most; fades by rank ~30.
        score += max(0.0, 18.0 - (rank - 1) * 1.5)
        if rank <= 10:
            reasons.append(f"prune rank #{rank} of {total_subnets}")
    ema = row.get("emission_ema_percent")
    if ema is not None and ema < 0.01:
        score += 3.0
        reasons.append(f"emission EMA only {ema:.4f}%")
    if row.get("tao_in_pool", 0) < 500:
        score += 3.0
        reasons.append(f"thin pool ({row.get('tao_in_pool', 0):.0f} TAO)")
    if row.get("validator_count", 99) <= 3:
        score += 3.0
        reasons.append(f"only {row.get('validator_count')} validators")
    nakamoto = row.get("nakamoto")
    if nakamoto is not None and nakamoto <= 3:
        score += 3.0
        reasons.append(f"nakamoto coefficient {nakamoto} "
                       "(few holders control supply)")
    top10 = row.get("top10_share")
    if top10 is not None and top10 >= 0.75:
        reasons.append(f"top-10 holders own {top10*100:.0f}%")
    health = row.get("health")
    if health is not None and health < 30:
        score += 3.0
        reasons.append(f"health score {health:.0f}/100")
    score = round(min(score, 100.0), 1)
    tier = ("critical" if score >= 80 else "high" if score >= 60
            else "medium" if score >= 35 else "low")
    return {"risk": score, "tier": tier, "reasons": reasons}


def score_risk(rows: list[dict]) -> list[dict]:
    """Attach dereg_risk / risk_tier / risk_reasons to each row."""
    total = len(rows)
    for r in rows:
        out = risk_score(r, total)
        r["dereg_risk"] = out["risk"]
        r["risk_tier"] = out["tier"]
        r["risk_reasons"] = out["reasons"]
    return rows


def at_risk(rows: list[dict], limit: int = 15) -> list[dict]:
    """Highest deregistration risk first (immune subnets excluded)."""
    ranked = [r for r in rows if r.get("risk_tier") != "immune"]
    return sorted(ranked, key=lambda r: -r.get("dereg_risk", 0))[:limit]
