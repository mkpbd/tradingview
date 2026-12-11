# SMC v8.5.8 MT5 — ICT+ setup higher timeframe-এ (HTF setup + LTF entry)

তারিখ: 2026-12-04 · ফাইল: `smc/SMC_v8.5.8_MT5.mq5` (v8.5.7 অপরিবর্তিত) · compile: 0 error / 0 warning

## 1. কী বদলাল

- **নতুন input group "22 · ICT+ Setup timeframe"** (শেষে যোগ করা, আগের সব input/default একই):
  - `Setup TF` = **HTF (default)** / Chart / Manual
    - HTF = group 7-এর HTF pairing: M1 → **M15**, M5 → H1 (Conservative) / M30 (Aggressive), M15 → H4 …
    - Chart = হুবহু v8.5.7 আচরণ (setup chart TF-এ)।
    - Manual = `Manual setup TF` (chart TF-এর চেয়ে বড় হতে হবে, নাহলে chart TF)।
- HTF মোডে **Reclaimed Block / Hidden CHoCH / CISD খোঁজা হয় শুধু close হয়ে যাওয়া 15m candle থেকে**:
  - 15m-এর নিজস্ব structure (swing = `HTF pivot length`, BOS / CHoCH, pullback, CISD reference, FVG, 15m ATR)।
  - RB: 15m CHoCH → leg-এর LL/HH candle, 50% fib (`Reclaimed: enforce 50% fib`), zone height ≤ `Zone max height` × 15m ATR।
  - hCHoCH: 15m pullback → পরের leg-এর প্রথম 15m FVG → তার প্রথম candle = detection zone → regular CHoCH-এর আগে 15m close দিয়ে ভাঙা।
  - CISD: 15m trend-এর ভেতরে, delivery leg ≥ `CISD impulsive` × 15m ATR।
- **Entry chart TF-এ (1m)**: retest শুধু 15m zone/level-এ (HTF মোডে "যেকোনো 1m FVG/demand ছুঁলেই retest" বাদ), তারপর 1m confirmation candle → BUY/SELL, SL = 15m setup extreme ∓ 0.1 ATR, TP 1R / 2R / 3R (বা >2R liquidity)।
- Invalidation (`Close beyond`) HTF মোডে **15m close** দিয়ে; `Wick beyond` = chart wick।
- Setup life = `Setup life` (40) × (15m / 1m) = 600 chart bar (সর্বোচ্চ 5000)। Hidden CHoCH zone ভাঙার অপেক্ষা = 120টা 15m candle।
- Label / box / panel / alert-এ TF tag: `RB▲ M15`, `CISD▼ M15`, `RB M15 BUY …`, panel row `ICT+ M15`, alert-এ `| setup M15`।
- Object prefix `SMC858_`, short name `SMC Suite v8.5.8` → v8.5.4 / v8.5.7-এর সাথে একই chart-এ থাকতে পারে।

## 2. Non-repaint

- একটা 15m candle process হয় একবারই, সেই candle **বন্ধ হওয়ার পরের** প্রথম chart bar-এ (feed index hk-1): ভবিষ্যতের data নেই।
- Feed প্রতি bar-এ reload হয় বলে অবস্থান রাখা হয় candle-এর open time দিয়ে, index দিয়ে না।
- **Strategy Tester ফল (2026-12-04, XAUUSD M1, 2026-11-17 → 12-02, open prices)**:

| Build | ICT+ signal bar | event bar | তুলনা | mismatch |
|---|---|---|---|---|
| v8.5.8 (HTF M15 setup, M1 entry) | 40 | 47 | 10,674,192 মান | **0 — PASS** |
| v8.5.7 (M1 setup) | 509 | 657 | 10,674,192 মান | **0 — PASS** |

- Visual tester (2026-12-01, 5000 bar): BUY 8 · SELL 8 · event 23 · object 408 (screenshot ফাইল তৈরি হয়নি)।

## 3. Test ফাইল

- `tests/SMC_v8.5.8_RepaintTest.mq5` (Experts/SMC) — live বনাম full history, 16 buffer।
- `tests/SMC_v8.5.8_Snap.mq5` (Scripts/SMC) — chart-এ indicator বসিয়ে screenshot `MQL5/Files/SMC858_snap.png` + `.txt`।
- `tests/SMC_v8.5.8_VisSnap.mq5` (Experts/SMC) — visual tester-এর জন্য।
- **বাগ ঠিক (v8.5.7 test EA-তেও)**: `input group` iCustom-এ একটা parameter হিসেবে গোনা হয়, তাই iCustom-এ প্রথমে `""` দিতে হয় (আগে `cannot load custom indicator [4002]` দিত)।

## 4. সীমাবদ্ধতা

- Confirmation default = 1টা direction candle (1m-এ দুর্বল)। কম signal চাইলে: `Reclaimed Block / CISD: confirmation` = Strong, বা `Signal mode` = Confluence।
- 15m structure সরল সংস্করণ: weak-break pending / RANGE timeout নেই (chart L1 engine-এর মতো নয়)।
- `Bars to calculate` ছোট হলে live-এ অনেক পুরনো leg (feed শুরুর আগের) একটু ছোট পরিসরে খোঁজা হতে পারে, শুধু খুব পুরনো setup-এ।
- 15m data sync না হলে indicator পরের tick-এ আবার চেষ্টা করে (HTF feed-এর মতো)।
