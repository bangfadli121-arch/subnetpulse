# SubnetPulse — live Bittensor subnet health & anomaly monitor

**2026 Bittensor Global Hackathon · Track 2: Developer Tools & Infrastructure**

Subnet operators, validators, and miners fly blind between dashboards:
emission share shifts, alpha prices crash, liquidity drains, and
validator sets quietly centralize — usually noticed after the damage.
SubnetPulse watches all 137 live subnets and turns raw economics into
one health score per subnet plus an anomaly feed you can act on.

## What it does

- **Live data, zero setup.** Reads free public APIs (Metagraphed
  economics; Taoswap as cross-check). No API key, no wallet, no TAO,
  read-only. Python stdlib only — nothing to install.
- **Health score 0–100 (grade A–F)** per subnet: emission-share
  percentile (30), pool-liquidity percentile (25), validator
  decentralization (15), miner fill ratio (15), price-momentum sanity
  (15). Percentiles are relative to the current network snapshot.
- **Deregistration-risk score.** Blends the live prune ranking
  (rank #1 = next to go at capacity) with emission EMA, liquidity,
  validator count and holder concentration (nakamoto coefficient,
  top-10 share) — with human-readable reasons.
- **Anomaly detection.** Instant rules (24h/1h price crashes, thin
  liquidity, validator centralization ≤3, disabled emission, low
  participation, emission concentration, deregistration critical/high,
  holder concentration) plus snapshot diffing (emission drops/surges,
  liquidity drains, validator exits) backed by a local SQLite history.
- **Metagraph checks.** Per-subnet neuron analysis: validator
  stake/dividend concentration, low-vtrust validators carrying real
  stake, inactive validators, miner incentive capture, burn-UID share.
- **Watch mode.** Polls live data under cron/systemd, dedupes, and
  pushes only *new* anomalies to a webhook or Telegram bot
  (`SUBNETPULSE_WEBHOOK`, `SUBNETPULSE_TELEGRAM_TOKEN/_CHAT`).
- **Trend view.** Health/emission/price/pool/validator sparklines from
  the SQLite snapshot history.
- **CLI + dashboard + CSV.** Terminal table for operators, a one-file
  HTML dashboard (cards, risk panel, searchable table, 7-day
  sparklines) for sharing, CSV export for analysis.

## Quickstart

```bash
python3 -m subnetpulse scan        # health table + anomalies (live)
python3 -m subnetpulse top 15      # healthiest subnets
python3 -m subnetpulse subnet 51   # one subnet deep-dive
python3 -m subnetpulse anomalies   # alert feed only
python3 -m subnetpulse dashboard   # writes dashboard.html
python3 -m subnetpulse export subnets.csv
python3 -m subnetpulse risk        # deregistration-risk ranking
python3 -m subnetpulse metagraph 51  # neuron-level checks
python3 -m subnetpulse trend 51    # history sparklines
python3 -m subnetpulse watch --interval 300 --min-severity medium
python3 tests/test_subnetpulse.py  # unit tests (offline fixtures)
```

## Example (live, 12 Dec 2026, block 9,703,996)

```
SN name                     health gr   emis%   price τ    24h%       pool τ  val  min
64 Chutes                     94.6 A    5.027   0.05678    -0.6      186,297   22  234
 4 Targon                     91.0 A    4.545   0.05126     0.2      136,184   15  241
 8 Vanta                      90.1 A    3.235   0.03649    -0.6       93,659   15  241
51 lium.io                    89.7 A    9.355   0.10589     0.1      181,843   12  244

Deregistration: 137/160 subnets, next prune SN49
Anomalies (75):
[HIGH] SN120 Affine: validator_centralization — only 1 validators
```

`risk` shows SN49 Nepher Robotics at risk 100 (critical): prune rank
#1, emission EMA 0.0009%, nakamoto coefficient 3, top-10 holders 77%.
`metagraph 51` shows lium.io's top validator holding 67% of validator
stake. 20+ of 137 subnets run on ≤3 validators — exactly the quiet
centralization this tool exists to surface.

## Architecture

```
subnetpulse/
  client.py    live API clients (Metagraphed + Taoswap) + normalization
  health.py    percentile health scoring
  risk.py      deregistration-risk scoring with reasons
  anomaly.py   instant rules + snapshot diffing
  metagraph.py neuron-level concentration / vtrust checks
  watch.py     poll loop, dedupe, webhook/Telegram alerts
  store.py     SQLite snapshot history (~/.subnetpulse/)
  dashboard.py one-file HTML dashboard (cards, sparklines, filter)
  cli.py       scan/top/subnet/anomalies/export/dashboard/risk/
               metagraph/trend/watch
tests/         offline unit tests (12)
```

## Roadmap to submission (deadline 12 Jan 2027)

- [x] Watch mode with interval polling + webhook/Telegram alerts
- [x] Per-subnet history trends from the SQLite snapshots
- [x] Metagraph-level checks (vtrust/concentration) — live
- [x] Deregistration-risk score — live
- [x] Demo video (122s, live data) + public GitHub repo
- [ ] Submit on HackQuest (pack ready in SUBMIT.md)

## Disclosure

Built fresh during the hackathon window (started 12 Dec 2026). No
pre-existing project code. Data sources are public read-only APIs;
SubnetPulse never signs, stakes, or moves funds.
