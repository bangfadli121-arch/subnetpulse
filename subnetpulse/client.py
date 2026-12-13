"""Live data client: free public Bittensor APIs, no key required.

Primary source: Metagraphed economics API (api.metagraph.sh) — per-subnet
emission share, alpha price + changes, pool liquidity, validator/miner
counts. Cross-check source: Taoswap API (api.taoswap.org).
"""
from __future__ import annotations

import json
import urllib.request

METAGRAPH_ECONOMICS = "https://api.metagraph.sh/api/v1/economics?limit=1000"
TAOSWAP_SUBNETS = "https://api.taoswap.org/v2/subnets/?page_size=200"
USER_AGENT = "SubnetPulse/0.1 (+https://github.com) hackathon-prototype"


def _get_json(url: str, timeout: float = 30.0) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_subnets() -> tuple[list[dict], dict]:
    """Return (normalized subnet rows, network summary) from live data."""
    payload = _get_json(METAGRAPH_ECONOMICS)
    data = payload.get("data") or {}
    rows = [normalize(s) for s in data.get("subnets", [])]
    summary = {
        "captured_at": data.get("captured_at"),
        "block": (data.get("chain_state") or {}).get("block"),
        **(data.get("summary") or {}),
    }
    return rows, summary


def normalize(s: dict) -> dict:
    """Keep the fields health/anomaly logic needs; coerce numerics."""
    def num(key, default=0.0):
        v = s.get(key)
        try:
            return float(v) if v is not None else default
        except (TypeError, ValueError):
            return default

    return {
        "netuid": int(s.get("netuid", -1)),
        "name": s.get("name") or f"sn-{s.get('netuid')}",
        "emission_share": num("emission_share"),
        "alpha_price_tao": num("alpha_price_tao"),
        # API serves price changes in percent units (-0.55 == -0.55%);
        # store fractions internally.
        "price_change_1h": num("alpha_price_change_1h") / 100.0,
        "price_change_1d": num("alpha_price_change_1d") / 100.0,
        "price_change_7d": num("alpha_price_change_7d") / 100.0,
        "tao_in_pool": num("tao_in_pool_tao"),
        "alpha_market_cap_tao": num("alpha_market_cap_tao"),
        "validator_count": int(num("validator_count")),
        "miner_count": int(num("miner_count")),
        "max_uids": int(num("max_uids", 256)) or 256,
        "open_slots": int(num("open_slots")),
        "registration_cost_tao": num("registration_cost_tao"),
        "registration_allowed": bool(s.get("registration_allowed")),
        "emission_enabled": bool(s.get("emission_enabled")),
        "miner_readiness": num("miner_readiness"),
        "subnet_volume_tao": num("subnet_volume_tao"),
        "total_stake_alpha": num("total_stake_alpha"),
    }


def fetch_taoswap() -> tuple[dict[int, dict], dict]:
    """Per-subnet deregistration + concentration data from Taoswap.

    Returns ({netuid: extra}, dereg_context). Free public API, no key.
    Extra fields: prune_rank, risk_level, is_immune, emission_ema_percent,
    hhi, nakamoto, top10_share, holders, sparkline_7d, active_miners.
    """
    payload = _get_json(TAOSWAP_SUBNETS)
    extras: dict[int, dict] = {}
    for s in payload.get("results", []):
        dereg = s.get("dereg") or {}
        extras[int(s["id"])] = {
            "prune_rank": dereg.get("prune_rank"),
            "risk_level": dereg.get("risk_level"),
            "is_immune": bool(dereg.get("is_immune")),
            "immunity_end_block": dereg.get("immunity_end_block"),
            "emission_ema_percent": s.get("emission_ema_percent"),
            "hhi": s.get("hhi_normalized"),
            "nakamoto": s.get("nakamoto_coefficient"),
            "top10_share": s.get("top10_share"),
            "holders": s.get("holders_count"),
            "active_miners": s.get("active_miners"),
            "sparkline_7d": s.get("sparkline_7d") or [],
            "moving_price": s.get("moving_price"),
        }
    return extras, payload.get("dereg_context") or {}


METAGRAPH_NEURONS = "https://api.metagraph.sh/api/v1/subnets/{netuid}/metagraph"


def fetch_metagraph(netuid: int) -> dict:
    """Full neuron metagraph for one subnet (vtrust, consensus, stake...)."""
    payload = _get_json(METAGRAPH_NEURONS.format(netuid=netuid))
    return payload.get("data") or {}


def enrich(rows: list[dict], extras: dict[int, dict]) -> list[dict]:
    """Merge Taoswap extras into normalized rows in place."""
    for r in rows:
        extra = extras.get(r["netuid"])
        if extra:
            r.update(extra)
    return rows
