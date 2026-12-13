# Bittensor Global Hackathon — REPORT (12 Des 2026)

## Aturan resmi terverifikasi (hackquest.io, dibaca 12 Des 2026)

- Event 27 Nov 2026 – **12 Jan 2027 22:59 WIB** (23:59 UTC+8), pool $17.000.
- Track 2 Dev Tools & Infrastructure $3.000 (juara 1 $1.500, juara 2
  $1.000, 5 community $100). Track 3 Build with Subnets sama $3.000.
  Track 1 Build a Subnet $11.000 (wajib deploy testnet + NetUID).
- Deliverable: overview + pilihan track, repo GitHub open-source +
  prototipe jalan, video demo/walkthrough, pitch singkat. Testnet
  hanya Track 1. Tidak ada syarat subnet/API tertentu untuk Track 2/3,
  tidak ada syarat X, narasi manusia di video tidak disyaratkan.
- Eligibility worldwide 18+, tim 1–5, satu proyek per peserta. Proyek
  lama boleh asal dideklarasikan; dinilai hanya kerja baru. Payout USDC
  on-chain maks 30 hari setelah pengumuman, KYC hanya pemenang.
- Kriteria juri umum yang dipublikasikan: market relevance 15%,
  incentive mechanism 30%, suitability for Bittensor 10%, technical
  execution 25%, scalability/economic sustainability 10%, GTM 10%.
  Catatan halaman: kriteria per-track ada di halaman Judging (tidak
  terindeks publik saat cek) — pitch kita harus menjawab kerangka umum
  ini juga (mekanisme insentif = bagaimana tool membantu operator
  menjaga insentif tetap sehat; GTM = siapa penggunanya).
- Juri: Bitstarter, General Tensor, Yuma Group, Dendrites (SN114),
  Score (SN44), Openroboto (SN80) — operator subnet beneran, jadi tool
  monitoring yang berguna nyata nyambung ke mereka.
- Intel kompetitor: sudah ada entri Track 2 "Subnet Sentinel"
  (simulasi stress-test miner/validator, demo sintetis, live RPC
  "under validation"). Diferensiasi kita: data live beneran, bukan
  simulasi.

## Track + konsep dipilih

**Track 2 — SubnetPulse: live subnet health & anomaly monitor.**
Persis kategori resmi Track 2 "Monitoring and analytics: real-time
visibility into subnet health, emissions, rankings, and consensus
anomalies". Alasan menang-able dari VM: data gratis tanpa key
(Metagraphed + Taoswap, terverifikasi live dari VM), tanpa TAO/stake/
deploy berbayar, demo-nya data hari ini beneran. Track 3 ditolak:
inference subnet umumnya butuh API key/stake dan bersaing dengan app
AI generik; Track 1 wajib subnet testnet live, terlalu berat.

## Status build (fondasi jadi, terverifikasi jalan)

Repo lokal `~/workspace/bittensor-hackathon/` (belum git/push):
- `subnetpulse/` Python stdlib murni, nol dependency: client live API,
  health score 0–100 percentile-based, anomaly instant + snapshot diff
  (SQLite), CLI (scan/top/subnet/anomalies/export/dashboard), dashboard
  HTML statis.
- Tes unit 5/5 PASS (fixture offline).
- Scan live 12 Des 2026 blok 9.703.715: 137 subnet, 1.401 validator,
  32.321 miner. Teratas Chutes 94,6 / Targon 91,0 / lium.io 89,7.
  **33 anomali nyata**: 20 subnet ≤3 validator (termasuk Affine SN120
  cuma 1), SN95 Actual -17,7%/24 jam, SN78 likuiditas tipis 89,9 TAO.
- Bug satuan ketemu + diperbaiki saat build: API kirim price change
  dalam persen, bukan fraksi (sempat tampil -320%); sekarang waras.
- Dashboard + CSV export terverifikasi jalan.

## Ronde 2 (12 Des 2026 12:09 WIB, perintah fadli "kerjakan") — SELESAI

Fitur baru, semua terverifikasi live + tes 12/12 PASS:
- **Watch mode** (`watch.py`): polling, dedupe alert lama, push hanya
  anomali BARU ke webhook generik / Telegram bot (env
  SUBNETPULSE_WEBHOOK, SUBNETPULSE_TELEGRAM_TOKEN/_CHAT), severity
  floor. Bukti live: 1 iterasi, blok 9.703.996, 75 anomali, 25 baru
  (high).
- **Skor risiko deregristrasi** (`risk.py`): prune_rank + risk_level
  Taoswap (data live resmi: dereg_context next_prune SN49, 137/160)
  diblend emission EMA, likuiditas, validator, nakamoto, top-10.
  Bukti: SN49 Nepher Robotics risk 100 critical (prune #1, EMA
  0,0009%, nakamoto 3, top-10 77%); 5 critical, 10 high.
- **Cek metagraph** (`metagraph.py`): neuron-level dari Metagraphed
  /subnets/{id}/metagraph — konsentrasi stake/dividen validator,
  vtrust rendah berstake, validator inaktif, incentive miner, burn
  UID. Bukti: SN51 top validator 67% stake + 68% dividen; SN49 cuma
  1 miner earning dari 241.
- **Tren history** (`trend` CLI + store.history): sparkline
  health/emisi/harga/pool/validator dari SQLite. Bukti SN51 3 snapshot.
- **Dashboard naik kelas**: kartu ringkasan (termasuk next prune),
  panel risiko top-10, badge grade/risk, health bar, sparkline SVG 7d,
  filter pencarian JS, warna severity. 155 KB satu file.
- Anomali baru: deregistration_critical/high, holder_concentration.
  Total anomali live naik 33 -> 75 karena cakupan lebih luas.
- **Bahan submit siap**: SUBMIT.md (overview EN paste-ready, pitch
  30 detik, skrip video ≤3 mnt, checklist). README diperbarui angka
  live blok 9.703.996.

## Video demo (12 Des 2026 12:19 WIB, perintah fadli) — SELESAI

`demo-video.mp4` di folder ini: **122,2 detik (2:02), 1280x720,
H.264 30fps + audio AAC senyap, 3,9 MB**. Isi mengikuti skrip
SUBMIT.md: title card, `scan` live (137 subnet, 75 anomali, next
prune SN49), `risk`, `metagraph 51` (top validator 67% stake),
`watch --iterations 1`, `dashboard` + dashboard di browser (scroll
panel risiko/anomali, filter "lium" -> lium.io A 89,7), tes 12/12
PASS, closing card. Semua perintah dijalankan beneran saat rekaman
(data live hari itu, blok ~9.704.066); jeda fetch di-time-lapse,
caption Bahasa Inggris, tanpa narasi suara. Frame contoh di 10 titik
waktu sudah dilihat sendiri: terbaca, tidak ada frame kosong.
Belum di-upload ke mana pun; upload (YouTube unlisted bila rules
mengizinkan) saat submit.

## Lanjutan sebelum submit (wowo)

1. Push repo publik GitHub bangfadli121-arch (butuh auth fadli) +
   LICENSE MIT.
2. Refresh angka live hari submit, submit HackQuest sebelum
   12 Jan 2027 22:59 WIB.

## Kebutuhan fadli

1. **Daftar akun HackQuest gratis** (hackquest.io) + join hackathon
   Bittensor — kapan saja sebelum submit, idealnya Desember ini supaya
   tidak mepet. Satu langkah pendek, wowo pandu.
2. **Push repo ke GitHub** bangfadli121-arch saat fondasi matang
   (auth fadli) — target awal Januari.
3. Wallet USDC + KYC hanya kalau menang (payout maks 30 hari setelah
   pengumuman). Tidak ada yang perlu dibayar/dibeli sekarang.
