"""SubnetPulse CLI.

Usage:
  python3 -m subnetpulse scan            # health table + alerts (live)
  python3 -m subnetpulse top 15          # healthiest subnets
  python3 -m subnetpulse subnet 51       # one subnet deep-dive
  python3 -m subnetpulse anomalies       # alerts only
  python3 -m subnetpulse export out.csv  # CSV export
  python3 -m subnetpulse dashboard       # write dashboard.html
  python3 -m subnetpulse risk            # deregistration-risk ranking
  python3 -m subnetpulse metagraph 51    # neuron-level checks, one subnet
  python3 -m subnetpulse trend 51        # health/emission trend (history)
  python3 -m subnetpulse watch           # poll + alert on NEW anomalies
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

from . import anomaly, client, health, risk, store


def _load():
    rows, summary = client.fetch_subnets()
    try:
        extras, dereg_ctx = client.fetch_taoswap()
        client.enrich(rows, extras)
        summary["dereg_context"] = dereg_ctx
    except Exception:
        pass  # economics alone still works
    health.score_all(rows)
    risk.score_risk(rows)
    return rows, summary


def _table(rows: list[dict]) -> str:
    lines = [
        f"{'SN':>4} {'name':<24} {'health':>6} {'gr':<2} "
        f"{'emis%':>7} {'price τ':>9} {'24h%':>7} {'pool τ':>12} "
        f"{'val':>4} {'min':>4}"
    ]
    for r in rows:
        lines.append(
            f"{r['netuid']:>4} {r['name'][:24]:<24} {r['health']:>6.1f} "
            f"{r['grade']:<2} {r['emission_share']*100:>7.3f} "
            f"{r['alpha_price_tao']:>9.5f} {r['price_change_1d']*100:>7.1f} "
            f"{r['tao_in_pool']:>12,.0f} {r['validator_count']:>4} "
            f"{r['miner_count']:>4}"
        )
    return "\n".join(lines)


def _alerts_text(alerts: list[dict]) -> str:
    if not alerts:
        return "No anomalies detected."
    return "\n".join(
        f"[{a['severity'].upper():<6}] SN{a['netuid']} {a['name']}: "
        f"{a['kind']} — {a['detail']}"
        for a in alerts
    )


def cmd_scan() -> int:
    rows, summary = _load()
    prev = store.previous_snapshot()
    alerts = anomaly.instant_alerts(rows)
    if prev:
        alerts += anomaly.diff_alerts(prev, rows)
    store.save_snapshot(rows)
    print(f"Bittensor live — block {summary.get('block')}, "
          f"{summary.get('subnet_count')} subnets, "
          f"{summary.get('total_validators')} validators, "
          f"{summary.get('total_miners')} miners "
          f"(captured {summary.get('captured_at')})")
    print()
    print(_table(sorted(rows, key=lambda r: -r["health"])[:20]))
    print()
    dereg = summary.get("dereg_context") or {}
    if dereg.get("next_prune_netuid"):
        print(f"Deregistration: {dereg.get('active_count')}/"
              f"{dereg.get('subnet_limit')} subnets, next prune "
              f"SN{dereg['next_prune_netuid']}")
        print()
    print(f"Anomalies ({len(alerts)}):")
    print(_alerts_text(alerts[:25]))
    return 0


def cmd_top(n: int) -> int:
    rows, _ = _load()
    print(_table(sorted(rows, key=lambda r: -r["health"])[:n]))
    return 0


def cmd_subnet(netuid: int) -> int:
    rows, _ = _load()
    match = [r for r in rows if r["netuid"] == netuid]
    if not match:
        print(f"Subnet {netuid} not found in live snapshot.")
        return 1
    r = match[0]
    print(json.dumps(r, indent=2))
    alerts = [a for a in anomaly.instant_alerts(rows) if a["netuid"] == netuid]
    print(_alerts_text(alerts))
    return 0


def cmd_anomalies() -> int:
    rows, _ = _load()
    print(_alerts_text(anomaly.instant_alerts(rows)))
    return 0


def cmd_export(path: str) -> int:
    rows, _ = _load()
    fields = ["netuid", "name", "health", "grade", "emission_share",
              "alpha_price_tao", "price_change_1d", "price_change_7d",
              "tao_in_pool", "validator_count", "miner_count",
              "registration_cost_tao", "dereg_risk", "risk_tier",
              "prune_rank", "nakamoto"]
    with open(path, "w", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(sorted(rows, key=lambda r: -r["health"]))
    print(f"Wrote {len(rows)} subnets to {path}")
    return 0


def cmd_dashboard(path: str = "dashboard.html") -> int:
    from .dashboard import render
    rows, summary = _load()
    alerts = anomaly.instant_alerts(rows)
    Path(path).write_text(render(rows, summary, alerts), encoding="utf-8")
    print(f"Wrote {path} ({len(rows)} subnets, {len(alerts)} anomalies)")
    return 0


def cmd_risk() -> int:
    rows, summary = _load()
    dereg = summary.get("dereg_context") or {}
    print(f"Deregistration risk — {dereg.get('active_count')}/"
          f"{dereg.get('subnet_limit')} subnets, next prune "
          f"SN{dereg.get('next_prune_netuid')}")
    for r in risk.at_risk(rows, 20):
        print(f"SN{r['netuid']:>3} {r['name'][:26]:<26} "
              f"risk {r['dereg_risk']:>5.1f} {r['risk_tier']:<8} "
              f"health {r['health']:>5.1f}  "
              f"{'; '.join(r['risk_reasons'])}")
    return 0


def cmd_metagraph(netuid: int) -> int:
    from . import metagraph
    out = metagraph.analyze(client.fetch_metagraph(netuid))
    print(f"SN{netuid} metagraph — block {out['block']}, "
          f"{out['neurons']} neurons, {out['validators']} validators "
          f"({out['active_validators']} active), {out['miners']} miners "
          f"({out['earning_miners']} earning)")
    print(f"median vtrust {out['median_vtrust']} · top-1 validator "
          f"{out['top1_stake_share']*100:.0f}% of stake · top-3 "
          f"{out['top3_stake_share']*100:.0f}% · top-1 dividends "
          f"{out['top1_dividend_share']*100:.0f}% · top-5 miner "
          f"incentive {out['top5_incentive_share']*100:.0f}%")
    for a in out["alerts"]:
        print(f"[{a['severity'].upper():<6}] {a['kind']} — {a['detail']}")
    if not out["alerts"]:
        print("No metagraph anomalies.")
    return 0


def _spark(values: list[float]) -> str:
    blocks = "▁▂▃▄▅▆▇█"
    if len(values) < 2:
        return ""
    lo, hi = min(values), max(values)
    span = (hi - lo) or 1.0
    return "".join(blocks[min(7, int((v - lo) / span * 8))]
                   for v in values)


def cmd_trend(netuid: int) -> int:
    hist = store.history(netuid)
    if len(hist) < 2:
        print(f"Only {len(hist)} snapshot(s) stored for SN{netuid}. "
              "Run `scan` or `watch` a few times to build history.")
        return 0
    import datetime
    for field, fmt in [("health", "{:.1f}"), ("emission_share", "{:.4%}"),
                       ("alpha_price_tao", "{:.5f}"),
                       ("tao_in_pool", "{:,.0f}"),
                       ("validator_count", "{}")]:
        values = [r.get(field) or 0 for _, r in hist]
        print(f"{field:<16} {_spark(values)}  "
              f"{fmt.format(values[0])} -> {fmt.format(values[-1])}")
    t0 = datetime.datetime.fromtimestamp(hist[0][0])
    t1 = datetime.datetime.fromtimestamp(hist[-1][0])
    print(f"{len(hist)} snapshots, {t0:%Y-%m-%d %H:%M} .. "
          f"{t1:%Y-%m-%d %H:%M}")
    return 0


def cmd_watch(args: list[str]) -> int:
    from . import watch as watch_mod
    interval = 300.0
    iterations = None
    min_severity = "medium"
    webhook = None
    it = iter(args)
    for arg in it:
        if arg == "--interval":
            interval = float(next(it))
        elif arg == "--iterations":
            iterations = int(next(it))
        elif arg == "--min-severity":
            min_severity = next(it)
        elif arg == "--webhook":
            webhook = next(it)
    return watch_mod.watch(interval, iterations, min_severity, webhook)


def main(argv: list[str] | None = None) -> int:
    argv = argv if argv is not None else sys.argv[1:]
    if not argv:
        print(__doc__)
        return 2
    cmd, args = argv[0], argv[1:]
    if cmd == "scan":
        return cmd_scan()
    if cmd == "top":
        return cmd_top(int(args[0]) if args else 15)
    if cmd == "subnet" and args:
        return cmd_subnet(int(args[0]))
    if cmd == "anomalies":
        return cmd_anomalies()
    if cmd == "export" and args:
        return cmd_export(args[0])
    if cmd == "risk":
        return cmd_risk()
    if cmd == "metagraph" and args:
        return cmd_metagraph(int(args[0]))
    if cmd == "trend" and args:
        return cmd_trend(int(args[0]))
    if cmd == "watch":
        return cmd_watch(args)
    if cmd == "dashboard":
        return cmd_dashboard(args[0] if args else "dashboard.html")
    print(__doc__)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
