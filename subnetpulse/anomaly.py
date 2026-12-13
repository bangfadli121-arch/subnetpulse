"""Anomaly detection over live subnet economics.

Two layers:
1. Instant rules on a single snapshot (price crashes, emission
   concentration, thin liquidity, validator centralization, dead
   emission, miner exodus signals).
2. Snapshot diffing: compare against the previous stored snapshot and
   flag sudden emission/liquidity/validator moves.
"""
from __future__ import annotations


def instant_alerts(rows: list[dict]) -> list[dict]:
    alerts = []
    for r in rows:
        def add(severity, kind, detail):
            alerts.append({
                "netuid": r["netuid"], "name": r["name"],
                "severity": severity, "kind": kind, "detail": detail,
            })
        if r["price_change_1d"] <= -0.25:
            add("high", "price_crash_1d",
                f"alpha price {r['price_change_1d']*100:.1f}% in 24h")
        elif r["price_change_1d"] <= -0.12:
            add("medium", "price_drop_1d",
                f"alpha price {r['price_change_1d']*100:.1f}% in 24h")
        if r["price_change_1h"] <= -0.10:
            add("high", "price_crash_1h",
                f"alpha price {r['price_change_1h']*100:.1f}% in 1h")
        if r["emission_share"] >= 0.05:
            add("info", "emission_concentration",
                f"takes {r['emission_share']*100:.2f}% of network emission")
        if r["tao_in_pool"] < 100 and r["netuid"] != 0:
            add("medium", "thin_liquidity",
                f"only {r['tao_in_pool']:.1f} TAO in pool")
        if r["validator_count"] <= 3 and r["netuid"] != 0:
            add("high", "validator_centralization",
                f"only {r['validator_count']} validators")
        if not r["emission_enabled"] and r["netuid"] != 0:
            add("medium", "emission_disabled", "emission is disabled")
        # Deregistration + holder concentration (Taoswap-enriched rows)
        if r.get("risk_level") == "critical":
            add("high", "deregistration_critical",
                f"prune rank #{r.get('prune_rank')} — next in line "
                "if a new subnet registers at capacity")
        elif r.get("risk_level") == "high":
            add("medium", "deregistration_high",
                f"prune rank #{r.get('prune_rank')}")
        nakamoto = r.get("nakamoto")
        if nakamoto is not None and nakamoto <= 2 and r["netuid"] != 0:
            add("medium", "holder_concentration",
                f"nakamoto coefficient {nakamoto}")
        fill = (r["validator_count"] + r["miner_count"]) / max(r["max_uids"], 1)
        if fill < 0.25 and r["netuid"] != 0:
            add("medium", "low_participation",
                f"only {fill*100:.0f}% of UID slots filled")
    order = {"high": 0, "medium": 1, "info": 2}
    return sorted(alerts, key=lambda a: order[a["severity"]])


def diff_alerts(prev: list[dict], curr: list[dict]) -> list[dict]:
    """Flag sudden moves between two snapshots (same normalized shape)."""
    before = {r["netuid"]: r for r in prev}
    alerts = []
    for r in curr:
        p = before.get(r["netuid"])
        if not p:
            continue
        def add(severity, kind, detail):
            alerts.append({
                "netuid": r["netuid"], "name": r["name"],
                "severity": severity, "kind": kind, "detail": detail,
            })
        if p["emission_share"] > 0:
            rel = (r["emission_share"] - p["emission_share"]) / p["emission_share"]
            if rel <= -0.30:
                add("high", "emission_drop",
                    f"emission share {rel*100:.1f}% since last snapshot")
            elif rel >= 0.50:
                add("info", "emission_surge",
                    f"emission share +{rel*100:.1f}% since last snapshot")
        if p["tao_in_pool"] > 0:
            rel = (r["tao_in_pool"] - p["tao_in_pool"]) / p["tao_in_pool"]
            if rel <= -0.20:
                add("high", "liquidity_drain",
                    f"pool TAO {rel*100:.1f}% since last snapshot")
        if p["validator_count"] - r["validator_count"] >= 3:
            add("medium", "validator_exit",
                f"validators {p['validator_count']} -> {r['validator_count']}")
    order = {"high": 0, "medium": 1, "info": 2}
    return sorted(alerts, key=lambda a: order[a["severity"]])
