"""Static HTML dashboard renderer (no external assets).

One self-contained file: summary cards, anomaly feed with severity
colors, deregistration-risk panel, and a searchable health table
with grade badges, health bars and 7-day price sparklines (inline
SVG). Works offline, shareable as a single file.
"""
from __future__ import annotations

import html

_GRADE_COLOR = {"A": "#2ecc71", "B": "#a3d653", "C": "#f1c40f",
                "D": "#e67e22", "F": "#e74c3c"}
_SEV_COLOR = {"high": "#e74c3c", "medium": "#e67e22", "info": "#5dade2"}
_RISK_COLOR = {"critical": "#e74c3c", "high": "#e67e22",
               "medium": "#f1c40f", "low": "#2ecc71", "immune": "#5dade2"}


def _sparkline(values: list[float], width: int = 90,
               height: int = 24) -> str:
    pts = [v for v in values if isinstance(v, (int, float))]
    if len(pts) < 2:
        return ""
    lo, hi = min(pts), max(pts)
    span = (hi - lo) or 1.0
    coords = " ".join(
        f"{i * width / (len(pts) - 1):.1f},"
        f"{height - 2 - (v - lo) / span * (height - 4):.1f}"
        for i, v in enumerate(pts))
    color = "#2ecc71" if pts[-1] >= pts[0] else "#e74c3c"
    return (f'<svg width="{width}" height="{height}" '
            f'style="vertical-align:middle"><polyline fill="none" '
            f'stroke="{color}" stroke-width="1.5" points="{coords}"/>'
            "</svg>")


def _badge(text: str, color: str) -> str:
    return (f'<span style="background:{color};color:#0b0e14;'
            f'border-radius:4px;padding:0 .4rem;font-weight:700">'
            f"{html.escape(text)}</span>")


def render(rows: list[dict], summary: dict, alerts: list[dict]) -> str:
    ranked = sorted(rows, key=lambda r: -r.get("health", 0))
    dereg = summary.get("dereg_context") or {}
    at_risk = sorted(
        [r for r in rows if r.get("risk_tier") not in (None, "immune")],
        key=lambda r: -r.get("dereg_risk", 0))[:10]

    trs = []
    for r in ranked:
        grade = r.get("grade", "?")
        tier = r.get("risk_tier") or "low"
        change = r["price_change_1d"] * 100
        trs.append(
            "<tr>"
            f"<td>{r['netuid']}</td><td>{html.escape(r['name'])}</td>"
            f"<td>{_badge(grade, _GRADE_COLOR.get(grade, '#888'))} "
            f"<b>{r.get('health', 0):.1f}</b>"
            f'<div style="background:#222;height:5px;width:90px;'
            f'margin-top:2px"><div style="background:'
            f"{_GRADE_COLOR.get(grade, '#888')};height:5px;"
            f'width:{min(r.get("health", 0), 100):.0f}%"></div></div></td>'
            f"<td>{r['emission_share']*100:.3f}%</td>"
            f"<td>{r['alpha_price_tao']:.5f}</td>"
            f'<td style="color:{"#2ecc71" if change >= 0 else "#e74c3c"}">'
            f"{change:+.1f}%</td>"
            f"<td>{_sparkline(r.get('sparkline_7d') or [])}</td>"
            f"<td>{r['tao_in_pool']:,.0f}</td>"
            f"<td>{r['validator_count']}</td><td>{r['miner_count']}</td>"
            f"<td>{_badge(tier, _RISK_COLOR.get(tier, '#888'))}</td>"
            "</tr>"
        )
    alert_items = "".join(
        f'<li><span style="color:{_SEV_COLOR.get(a["severity"], "#888")};'
        f'font-weight:700">[{html.escape(a["severity"].upper())}]</span> '
        f"SN{a['netuid']} {html.escape(a['name'])}: "
        f"{html.escape(a['kind'])} — {html.escape(a['detail'])}</li>"
        for a in alerts[:40]
    ) or "<li>No anomalies detected.</li>"
    risk_items = "".join(
        f"<li>SN{r['netuid']} {html.escape(r['name'])} — "
        f"risk <b>{r.get('dereg_risk', 0):.0f}</b> "
        f"{_badge(r.get('risk_tier', ''), _RISK_COLOR.get(r.get('risk_tier'), '#888'))}"
        f" <span class='meta'>{html.escape('; '.join(r.get('risk_reasons') or []))}</span></li>"
        for r in at_risk
    ) or "<li>No deregistration data.</li>"
    next_prune = dereg.get("next_prune_netuid")
    cards = "".join(
        f'<div class="card"><div class="num">{v}</div>'
        f'<div class="meta">{k}</div></div>'
        for k, v in [
            ("block", f"{summary.get('block'):,}"
             if isinstance(summary.get("block"), int)
             else summary.get("block")),
            ("subnets", summary.get("subnet_count")),
            ("validators", summary.get("total_validators")),
            ("miners", summary.get("total_miners")),
            ("anomalies", len(alerts)),
            ("next prune", f"SN{next_prune}" if next_prune else "—"),
        ])
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<title>SubnetPulse — Bittensor subnet health</title>
<style>
body{{font-family:system-ui,sans-serif;background:#0b0e14;color:#e6e6e6;
margin:2rem}}table{{border-collapse:collapse;width:100%}}
td,th{{padding:.35rem .6rem;border-bottom:1px solid #222;text-align:right}}
td:nth-child(2){{text-align:left}}h1{{font-size:1.4rem}}
.meta{{color:#9aa4b2}}.cards{{display:flex;gap:1rem;flex-wrap:wrap}}
.card{{background:#12161f;border:1px solid #222;border-radius:8px;
padding:.8rem 1.2rem}}.num{{font-size:1.5rem;font-weight:700}}
input{{background:#12161f;color:#e6e6e6;border:1px solid #333;
border-radius:6px;padding:.4rem .7rem;width:260px}}
li{{margin:.25rem 0}}
</style></head><body>
<h1>SubnetPulse — live Bittensor subnet health</h1>
<p class="meta">Captured {html.escape(str(summary.get('captured_at')))} ·
free public APIs (Metagraphed + Taoswap) · no wallet, no TAO, read-only</p>
<div class="cards">{cards}</div>
<h2>Deregistration risk — top 10</h2><ul>{risk_items}</ul>
<h2>Anomalies ({len(alerts)})</h2><ul>{alert_items}</ul>
<h2>Health ranking</h2>
<p><input id="q" type="search" placeholder="Filter by name or SN…"
oninput="filterRows()"></p>
<table id="t"><tr><th>SN</th><th>Name</th><th>Health</th><th>Emission</th>
<th>Price τ</th><th>24h</th><th>7d</th><th>Pool τ</th><th>Val</th>
<th>Min</th><th>Dereg risk</th></tr>
{''.join(trs)}</table>
<p class="meta">Health = emission percentile + liquidity + validator
decentralization + miner fill + momentum sanity. Dereg risk blends the
live prune ranking with emission EMA, liquidity, validators and holder
concentration.</p>
<script>
function filterRows(){{
  var q=document.getElementById('q').value.toLowerCase();
  var rows=document.querySelectorAll('#t tr');
  rows.forEach(function(r,i){{
    if(i===0)return;
    r.style.display=r.textContent.toLowerCase().includes(q)?'':'none';
  }});
}}
</script>
</body></html>"""
