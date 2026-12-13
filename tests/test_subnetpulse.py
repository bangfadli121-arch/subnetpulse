"""Unit tests with synthetic fixtures (no network)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from subnetpulse import (anomaly, client, dashboard, health,  # noqa: E402
                         metagraph, risk, store, watch)


def row(netuid, **kw):
    base = {
        "netuid": netuid, "name": f"sn-{netuid}", "emission_share": 0.01,
        "alpha_price_tao": 0.05, "price_change_1h": 0.0,
        "price_change_1d": 0.0, "price_change_7d": 0.0,
        "tao_in_pool": 5000.0, "alpha_market_cap_tao": 1000.0,
        "validator_count": 16, "miner_count": 200, "max_uids": 256,
        "open_slots": 40, "registration_cost_tao": 0.5,
        "registration_allowed": True, "emission_enabled": True,
        "miner_readiness": 0.9, "subnet_volume_tao": 100.0,
        "total_stake_alpha": 1000.0,
    }
    base.update(kw)
    return base


def test_normalize_coerces():
    r = client.normalize({"netuid": 51, "name": "lium.io",
                          "emission_share": "0.09", "tao_in_pool_tao": None})
    assert r["netuid"] == 51 and r["emission_share"] == 0.09
    assert r["tao_in_pool"] == 0.0


def test_health_ranks_strong_subnet_first():
    rows = [
        row(1, emission_share=0.09, tao_in_pool=180000, validator_count=32),
        row(2, emission_share=0.0001, tao_in_pool=50, validator_count=2,
            miner_count=10, price_change_7d=-0.8),
    ]
    health.score_all(rows)
    assert rows[0]["health"] > rows[1]["health"]
    assert 0 <= rows[1]["health"] <= 100
    assert rows[0]["grade"] in "AB"


def test_instant_alerts_catch_crash_and_centralization():
    rows = [row(7, price_change_1d=-0.4, validator_count=2,
                tao_in_pool=10.0)]
    kinds = {a["kind"] for a in anomaly.instant_alerts(rows)}
    assert "price_crash_1d" in kinds
    assert "validator_centralization" in kinds
    assert "thin_liquidity" in kinds


def test_diff_alerts_catch_emission_drop_and_drain():
    prev = [row(9, emission_share=0.02, tao_in_pool=10000.0,
                validator_count=20)]
    curr = [row(9, emission_share=0.01, tao_in_pool=7000.0,
                validator_count=16)]
    kinds = {a["kind"] for a in anomaly.diff_alerts(prev, curr)}
    assert "emission_drop" in kinds
    assert "liquidity_drain" in kinds
    assert "validator_exit" in kinds


def test_grade_boundaries():
    assert health.grade(90) == "A" and health.grade(10) == "F"


def test_risk_critical_prune_rank_one():
    r = row(49, risk_level="critical", prune_rank=1, is_immune=False,
            emission_ema_percent=0.0009, tao_in_pool=200.0,
            validator_count=2, nakamoto=3, top10_share=0.77, health=20.0)
    out = risk.risk_score(r, 137)
    assert out["tier"] == "critical" and out["risk"] >= 90
    assert any("prune rank #1" in x for x in out["reasons"])


def test_risk_immune_is_zero():
    out = risk.risk_score(row(99, is_immune=True, risk_level="immune"))
    assert out["risk"] == 0.0 and out["tier"] == "immune"


def test_dereg_alerts_from_enriched_rows():
    rows = [row(49, risk_level="critical", prune_rank=1, nakamoto=2)]
    kinds = {a["kind"] for a in anomaly.instant_alerts(rows)}
    assert "deregistration_critical" in kinds
    assert "holder_concentration" in kinds


def test_metagraph_concentration_and_low_vtrust():
    neurons = [
        {"uid": 0, "validator_permit": True, "active": True,
         "validator_trust": 0.99, "stake_tao": 900.0, "dividends": 0.9,
         "incentive": 0.0, "is_burn_uid": False},
        {"uid": 1, "validator_permit": True, "active": True,
         "validator_trust": 0.2, "stake_tao": 100.0, "dividends": 0.1,
         "incentive": 0.0, "is_burn_uid": False},
    ] + [{"uid": 10 + i, "validator_permit": False, "active": True,
          "validator_trust": 0.0, "stake_tao": 0.0, "dividends": 0.0,
          "incentive": 0.2 if i < 5 else 0.0, "is_burn_uid": False}
         for i in range(20)]
    out = metagraph.analyze({"netuid": 7, "block_number": 1,
                             "neurons": neurons})
    kinds = {a["kind"] for a in out["alerts"]}
    assert "validator_stake_concentration" in kinds
    assert "low_vtrust_validator" in kinds
    assert out["validators"] == 2 and out["earning_miners"] == 5


def test_watch_fresh_alerts_dedupe_and_floor():
    alerts = [
        {"netuid": 1, "name": "a", "severity": "high", "kind": "k1",
         "detail": "d"},
        {"netuid": 2, "name": "b", "severity": "info", "kind": "k2",
         "detail": "d"},
    ]
    seen = set()
    fresh = watch.fresh_alerts(alerts, seen, "medium")
    assert [a["kind"] for a in fresh] == ["k1"]
    assert watch.fresh_alerts(alerts, seen, "medium") == []


def test_store_history_roundtrip(tmp_path=None):
    import tempfile
    db = Path(tempfile.mkdtemp()) / "snap.db"
    store.save_snapshot([row(51, health=80.0)], db)
    store.save_snapshot([row(51, health=85.0)], db)
    hist = store.history(51, db_path=db)
    assert len(hist) == 2 and hist[-1][1]["health"] == 85.0


def test_dashboard_renders_risk_and_sparkline():
    rows = [row(51, name="lium.io", health=89.7, grade="A",
                risk_tier="low", dereg_risk=10.0, risk_reasons=[],
                sparkline_7d=[0.1, 0.11, 0.105])]
    summary = {"block": 9703986, "subnet_count": 137,
               "total_validators": 1401, "total_miners": 32321,
               "captured_at": "2026-12-12",
               "dereg_context": {"next_prune_netuid": 49}}
    page = dashboard.render(rows, summary, [])
    assert "SN49" in page and "<svg" in page and "lium.io" in page


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_"):
            fn()
            print(f"PASS {name}")
    print("All tests passed.")
