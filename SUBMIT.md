# SubnetPulse — HackQuest submission pack (draft, 12 Dec 2026)

Track 2: Developer Tools & Infrastructure · deadline 12 Jan 2027 22:59 WIB.
Everything below is paste-ready; refresh the live numbers on submit day.

## Overview (paste into HackQuest)

**SubnetPulse — live subnet health, deregistration risk, and anomaly
alerts for Bittensor operators.**

Subnet owners, validators, and miners fly blind between dashboards.
Emission share shifts, alpha prices crash, liquidity drains, validator
sets quietly centralize, and a subnet can slide into the deregistration
prune queue — usually noticed after the damage. SubnetPulse watches all
137 live subnets and turns raw economics into decisions:

- **Health score 0–100 (grade A–F)** per subnet, percentile-based against
  the current network: emission share, pool liquidity, validator
  decentralization, miner fill, momentum sanity.
- **Deregistration-risk score** blending the live prune ranking
  (rank #1 = next to go at capacity) with emission EMA, liquidity,
  validator count, and holder concentration (nakamoto coefficient,
  top-10 share) — with human-readable reasons, so an operator knows
  *why* they are at risk and what to fix.
- **Anomaly feed**: price crashes, thin liquidity, validator
  centralization (today: 20+ subnets on ≤3 validators, several on 1),
  disabled emission, holder concentration, plus snapshot diffing
  (emission drops, liquidity drains, validator exits) over a local
  SQLite history.
- **Metagraph checks** per subnet: validator stake/dividend
  concentration, low-vtrust validators carrying real stake, inactive
  validators, miner incentive capture, burn-UID dominance.
- **Watch mode** for cron/systemd: polls live data, dedupes, and pushes
  only *new* anomalies to a webhook or Telegram bot.
- **Zero setup**: free public APIs (Metagraphed + Taoswap), no API key,
  no wallet, no TAO, read-only, Python standard library only. CLI,
  one-file HTML dashboard with sparklines, CSV export.

Why it matters for the incentive mechanism: Bittensor's emissions only
reward useful work if operators can see consensus and economics
breaking in real time. SubnetPulse is the early-warning layer — it
surfaces centralization and prune risk while there is still time to
act, for every subnet, for free.

Built fresh during the hackathon window (started 12 Dec 2026). Live
example, 12 Dec 2026, block 9,703,996: healthiest Chutes 94.6 A,
Targon 91.0 A, Vanta 90.1 A; next prune SN49 Nepher Robotics
(risk 100, critical); 75 anomalies network-wide.

## Short pitch (30 seconds)

"Bittensor has 137 subnets and no early-warning system. SubnetPulse
scores every subnet's health, ranks deregistration risk with reasons,
checks validator concentration at the metagraph level, and alerts you
only when something new breaks — live data, zero setup, no wallet.
Operators see centralization and prune risk while they can still fix
it. That's the monitoring layer Track 2 asks for, running today."

## Demo video script (≤3 min, screen recording + text captions/TTS)

1. (0:00) Title card: "SubnetPulse — live Bittensor subnet health".
   Caption: 137 subnets, live data, zero setup.
2. (0:10) Terminal: `python3 -m subnetpulse scan`. Point at top health
   table (Chutes 94.6), "next prune SN49", anomaly count.
3. (0:40) `python3 -m subnetpulse risk`. Caption: deregistration risk
   with reasons — prune rank, emission EMA, nakamoto, top-10 share.
4. (1:10) `python3 -m subnetpulse metagraph 51`. Caption: top validator
   67% of stake — concentration you cannot see from price charts.
5. (1:40) `python3 -m subnetpulse watch --iterations 1`. Caption: watch
   mode pushes only NEW anomalies to webhook/Telegram.
6. (2:05) Open dashboard.html: cards, risk panel, searchable table,
   sparklines. Filter "lium".
7. (2:35) `python3 tests/test_subnetpulse.py` — 12/12 PASS. Closing
   card: repo URL, "free, read-only, no TAO".

## Submit checklist

- [ ] Fadli: HackQuest account (free) + join Bittensor hackathon.
- [x] Push repo public to GitHub — done 13 Dec 2026:
      https://github.com/bangfadli121-arch/subnetpulse (public, MIT,
      README verified rendering, sentinel-secrets scan clean, tests
      12/12 PASS).
- [ ] Refresh live numbers in overview + README on submit day
      (`scan`, `risk`); re-run tests (12/12).
- [x] Record demo video per script above — done 12 Dec 2026:
      `demo-video.mp4`, 122s, 1280x720, live data, EN captions.
- [ ] Upload video (YouTube unlisted ok if rules allow — verify on
      HackQuest page at submit time).
- [ ] HackQuest form: Track 2, overview above, repo URL, video URL,
      short pitch above. Declare: built fresh in-window, AI-assisted
      build, data = free public read-only APIs.
- [ ] Submit before 12 Jan 2027 22:59 WIB; screenshot confirmation.
- [ ] Only if we win: USDC wallet + KYC (payout ≤30 days).
