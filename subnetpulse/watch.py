"""Watch mode: poll live data, alert only on NEW anomalies.

Designed for operators running SubnetPulse under cron/systemd:
each poll diffs against the previous SQLite snapshot, dedupes alerts
already seen (same subnet + kind), and pushes only fresh ones to a
generic webhook and/or a Telegram bot. Severity floor configurable.
"""
from __future__ import annotations

import json
import os
import time
import urllib.request

from . import anomaly, client, health, risk, store

_SEVERITY_RANK = {"info": 0, "medium": 1, "high": 2}


def collect_alerts() -> tuple[list[dict], dict, list[dict]]:
    """One live poll: rows + summary + all current alerts."""
    rows, summary = client.fetch_subnets()
    try:
        extras, dereg_ctx = client.fetch_taoswap()
        client.enrich(rows, extras)
        summary["dereg_context"] = dereg_ctx
    except Exception:
        pass  # economics alone still works
    health.score_all(rows)
    risk.score_risk(rows)
    alerts = anomaly.instant_alerts(rows)
    prev = store.previous_snapshot()
    if prev:
        alerts += anomaly.diff_alerts(prev, rows)
    store.save_snapshot(rows)
    return rows, summary, alerts


def fresh_alerts(alerts: list[dict], seen: set[tuple],
                 min_severity: str = "medium") -> list[dict]:
    """Alerts not seen before and at/above the severity floor."""
    floor = _SEVERITY_RANK[min_severity]
    fresh = []
    for a in alerts:
        key = (a["netuid"], a["kind"])
        if key in seen:
            continue
        seen.add(key)
        if _SEVERITY_RANK[a["severity"]] >= floor:
            fresh.append(a)
    return fresh


def format_alerts(alerts: list[dict]) -> str:
    lines = ["SubnetPulse alert — new anomalies:"]
    for a in alerts:
        lines.append(f"[{a['severity'].upper()}] SN{a['netuid']} "
                     f"{a['name']}: {a['kind']} — {a['detail']}")
    return "\n".join(lines)


def notify(alerts: list[dict], webhook_url: str | None = None,
           telegram_token: str | None = None,
           telegram_chat: str | None = None) -> list[str]:
    """Push alerts to configured channels; return channels used."""
    if not alerts:
        return []
    text = format_alerts(alerts)
    used = []
    if webhook_url:
        body = json.dumps({"text": text, "alerts": alerts}).encode()
        req = urllib.request.Request(
            webhook_url, data=body,
            headers={"Content-Type": "application/json",
                     "User-Agent": client.USER_AGENT})
        with urllib.request.urlopen(req, timeout=15) as resp:
            resp.read()
        used.append("webhook")
    if telegram_token and telegram_chat:
        body = json.dumps({"chat_id": telegram_chat,
                           "text": text}).encode()
        req = urllib.request.Request(
            f"https://api.telegram.org/bot{telegram_token}/sendMessage",
            data=body, headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            resp.read()
        used.append("telegram")
    return used


def watch(interval: float = 300.0, iterations: int | None = None,
          min_severity: str = "medium",
          webhook_url: str | None = None) -> int:
    """Poll loop. iterations=None runs forever (Ctrl-C to stop)."""
    webhook_url = webhook_url or os.environ.get("SUBNETPULSE_WEBHOOK")
    tg_token = os.environ.get("SUBNETPULSE_TELEGRAM_TOKEN")
    tg_chat = os.environ.get("SUBNETPULSE_TELEGRAM_CHAT")
    seen: set[tuple] = set()
    count = 0
    while iterations is None or count < iterations:
        count += 1
        try:
            _, summary, alerts = collect_alerts()
            fresh = fresh_alerts(alerts, seen, min_severity)
            stamp = time.strftime("%H:%M:%S")
            print(f"[{stamp}] block {summary.get('block')} · "
                  f"{len(alerts)} anomalies · {len(fresh)} new")
            if fresh:
                print(format_alerts(fresh))
                used = notify(fresh, webhook_url, tg_token, tg_chat)
                if used:
                    print(f"notified via {', '.join(used)}")
        except Exception as exc:  # keep watching through API hiccups
            print(f"poll failed: {exc}")
        if iterations is None or count < iterations:
            time.sleep(interval)
    return 0
