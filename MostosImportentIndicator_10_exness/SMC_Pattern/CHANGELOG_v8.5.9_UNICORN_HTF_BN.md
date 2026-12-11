# SMC v8.5.9 CORE — ICT Unicorn: উঁচু timeframe-এ setup, chart-এ entry

**Exness-এ paste করুন:** `SMC_v8.5.9_EXNESS_CORE_compact.py` (**140 KB**)। এটা পড়ার জন্য নয়।
**পড়া বা বদলানোর জন্য:** `SMC_v8.5.9_EXNESS_CORE.py` (192 KB)। দুটো একই program: AST মিলিয়ে দেখা, mock-এ আঁকা হুবহু এক।
**Build:** `tools/mk_unicorn_htf.py` (v8.5.7 → v8.5.9), তারপর `tools/mk_compact.py SMC_v8.5.9_EXNESS_CORE.py`
**Version:** `CORE-14`, indicator-এর নাম `SMC v8.5.9 CORE EXNESS`। v8.5.8 নামটা MT5-এর ICT+ HTF build-এর, তাই সেটা বাদ। v8.5.7 ফাইল অপরিবর্তিত। ICT+ (RB / hCHoCH / CISD) আগের মতোই আছে।

---

## 1. সমস্যা: আসল chart-এ পুরনো Unicorn প্রায় আসেই না
নিজের MT5 (MetaQuotes-Demo) history থেকে আসল data বের করে v8.5.7 চালানো হয়েছে। Data: 2026-09-15 থেকে 12-01, 5m:

| Symbol | v8.5.7 Unicorn zone |
|---|---|
| XAUUSD | **0** |
| USTEC | 1 |
| EURUSD | 1 |

কারণ: পুরনো নিয়মে sweep-কে OB তৈরি হওয়ার **পরে** আর OB ভাঙার আগে হতে হয়, এবং breaker = engine-এর "OB → BRK" রূপান্তর। আসল ICT ক্রম হলো sweep → MSS → breaker, তাই এই শর্ত প্রায় কখনো একসাথে পূরণ হয় না।

## 2. নতুন: Setup timeframe
নতুন setting **`ICT Unicorn: setup timeframe`**:
- **HTF** (default): suite-এর HTF pairing। 1m → 15m, 3m → 30m, 5m → 1h, 15m → 4h, 30m → 4h। `HTF pairing = Manual` হলে আপনার বেছে নেওয়া HTF।
- **Chart**: chart-এর নিজের timeframe-এ একই নতুন নিয়ম।
- **Classic**: হুবহু v8.5.7-এর নিয়ম। আসল data-য় আঁকা মিলিয়ে দেখা হয়েছে, XAUUSD আর EURUSD-এ এক।

**Timeframe ঠিক রাখা হয় এভাবে:**
- Setup খোঁজা হয় শুধু **বন্ধ হওয়া** setup-TF candle-এ। HTF candle chart bar থেকেই তৈরি হয়, engine-এর নিজের HTF builder দিয়ে।
- Box-এর বাম কিনারা HTF candle-এর সময়ে বসে। Label-এ TF লেখা থাকে: `UNICORN▲ 60m`, `UNICORN▼ 4h`। Panel row-তেও।
- **Entry chart TF-এ।** আগের setting `ICT Unicorn entry`: `Close confirm` = zone ছুঁয়ে দিক-মতো candle, close CE-র ওপারে। অথবা `Limit @ CE (50%)`।
- Zone বাতিল হয় তিনভাবে: **setup-TF candle zone-এর ওপারে close** করলে (chart candle-এর close-এ নয়), chart close sweep extreme-এর ওপারে গেলে, বা `life` পার হলে (setup-TF bar-এ গোনা)।
- Entry window = life × (setup TF ÷ chart TF)। যেমন 5m chart, HTF 1h, life 30 → 360টা 5m bar।

## 3. নতুন detection নিয়ম (HTF / Chart মোডে)
Bullish (bearish হলে উল্টো):
1. Setup TF-এ swing high আর swing low (pivot = `uni_piv` candle, default 2)।
2. Swing high-এর পরে নিচে নামার leg **তার আগের swing low-কে sweep করে** (sell-side liquidity)। Sweep বিন্দু = `✕ SSL`।
3. Setup-TF candle সেই swing high-এর **উপরে close** করে = MSS। `MSS displacement` on থাকলে (default) candle-এর body অন্তত তার range-এর 50% হতে হবে। Sweep থেকে MSS সর্বোচ্চ `uni_win` setup bar (default 30)।
4. **Breaker** = swing high-এ বা তার ঠিক আগের শেষ up-close candle। ICT-র breaker সংজ্ঞা: যে bullish OB ব্যর্থ হয়েছিল।
5. Rally-র **bullish FVG**। প্রথম candle sweep-এ বা তার পরে। MSS candle-এর FVG পরের candle-এ বোঝা যায়, তাই 2টা setup bar অপেক্ষা করা হয়।
6. **Unicorn = breaker ∩ FVG।** Overlap অন্তত `min overlap × setup-TF ATR` হতে হবে (default 0.25)।
7. আঁকা হয় (v8.5.5-এর পুরো model): সোনালি overlap box, `✕ SSL` / `✕ BSL`, breaker box (dashed), FVG box (dotted), leg line, CE 50% line।
8. Signal: চার্ট TF-এ retest + confirmation। SL = sweep extreme ± 0.1 ATR। TP 1R / 2R / 3R, অথবা দূরে থাকলে উল্টো দিকের liquidity। HTF gate আগের মতোই।

## 4. নতুন setting (তালিকার শেষে)
| Setting | Default |
|---|---|
| ICT Unicorn: setup timeframe | HTF |
| ICT Unicorn: swing pivot | 2 |
| ICT Unicorn: zone life (setup-TF bars) | 30 |
| ICT Unicorn: min overlap × setup-TF ATR | **0.25** |
| ICT Unicorn: MSS displacement | on |

আগের Unicorn setting (`ICT Unicorn zones`, `liquidity sweep at most N bars`, `BUY/SELL signal`, `entry`, `full model draw`) নতুন মোডেও কাজ করে। কোনো পুরনো default বদলানো হয়নি।

## 5. আসল data-য় ফল
Data: MT5 MetaQuotes-Demo, 2026-09-15 → 12-01 (প্রায় 2.5 মাস), server time থেকে UTC করা। BTC বাদ, কারণ এই server-এর `BTCU`-তে মাত্র 1410টা bar।

Forward test: প্রতিটা signal-এর পর দেখা হয়েছে SL আগে লাগে নাকি target। একই bar-এ দুটো লাগলে **SL** ধরা হয়েছে। Exp = প্রতি trade-এ গড় R।

**নতুন default (HTF, overlap 0.25):**

| Chart | Symbol | Zone | Signal | 2R জেতা / মোট | Exp 2R | Exp 3R |
|---|---|---|---|---|---|---|
| 5m (1h setup) | XAUUSD | 16 | 11 | 6 / 9 | **+1.00** | +0.78 |
| 5m (1h setup) | USTEC | 22 | 13 | 6 / 12 | **+0.50** | +1.00 |
| 5m (1h setup) | EURUSD | 23 | 18 | 8 / 17 | **+0.41** | +0.60 |
| 15m (4h setup) | XAUUSD | 9 | 7 | 4 / 7 | +0.71 | +1.00 |
| 15m (4h setup) | USTEC | 6 | 4 | 1 / 2 | +0.50 | +1.00 |
| 15m (4h setup) | EURUSD | 5 | 2 | 0 / 2 | −1.00 | −1.00 |
| 1m (15m setup) | XAUUSD | 95 | 74 | 21 / 67 | −0.06 | −0.20 |
| 1m (15m setup) | USTEC | 75 | 43 | 12 / 39 | −0.08 | −0.05 |
| 1m (15m setup) | EURUSD | 103 | 68 | 22 / 63 | +0.05 | −0.39 |

**তুলনা (একই data):**
- **Chart মোড** (chart TF-এ setup): 5m-এ প্রতি symbol-এ প্রায় 400 zone। Exp 2R প্রায় 0 (−0.09 থেকে −0.01)। মানে coin-flip, ব্যবহারযোগ্য নয়। তাই default HTF।
- Overlap 0.10 বনাম 0.25: 5m-এ মোট exp 2R +0.35 → **+0.58**। 1m-এ −0.08 → −0.02। তিনটে symbol-এই একই দিকে উন্নতি, তাই default 0.25।
- `Limit @ CE`, displacement off, pivot 3: ফল মিশ্র (কোনো symbol-এ ভালো, কোনোটায় খারাপ), তাই default বদলানো হয়নি।

**ব্যবহারের পরামর্শ:**
- **5m chart (setup 1h)** সবচেয়ে ভালো ফল দিয়েছে। 15m chart (setup 4h) কাজ করে, কিন্তু signal খুব কম।
- **1m chart (setup 15m) এই data-য় লাভজনক নয়।** 1m-এ ব্যবহার করতে চাইলে `HTF pairing = Manual` দিয়ে 60 (1h) দিন।

**সতর্কতা:** নমুনা ছোট (5m-এ প্রতি symbol-এ 9–17টা trade)। Default 0.25 এই একই data দেখে বাছা (in-sample)। এটা লাভের নিশ্চয়তা নয়। Spread / commission ধরা হয়নি।

## 6. যাচাই
| Test | ফল |
|---|---|
| `Classic` বনাম v8.5.7, আসল 5m data (XAUUSD 24k, EURUSD 23k drawing) | **হুবহু এক** |
| Non-repaint: পুরো data বনাম 9000 / 12000 bar পর্যন্ত কেটে চালানো (XAUUSD, EURUSD, HTF) | cut-এর আগের সব zone আর signal **হুবহু এক** |
| Exness 100-change সীমা, live tick সহ (`tools/run_budget.py`) | প্রতি update-এ সর্বোচ্চ 60। আসল 1m data-য় সর্বোচ্চ 81 (code-এর নিজের cap 85) |
| Indie block-scope checker (full + compact) | 0 issue |
| Compact বনাম full (USTEC 5m, 32k drawing) | হুবহু এক |

## 7. সীমাবদ্ধতা
1. **Exness-এ এখনো compile বা চালানো হয়নি।** সব test mock runtime-এ, আসল data দিয়ে।
2. Unicorn trade panel একসাথে **একটাই** trade দেখায়। নতুন signal এলে আগেরটা সরে যায়। Forward test আলাদাভাবে প্রতিটা signal মেপেছে।
3. HTF candle chart bar থেকে বানানো। Chart-এ history কম থাকলে প্রথম কয়েকটা HTF swing দেরিতে আসে। `Calculate from date` অন্তত কয়েক দিন আগের দিন।
4. প্রথম HTF candle-এর শুরুর সময় আংশিক হতে পারে (indicator মাঝপথে শুরু হলে)। এতে শুধু প্রথম box-এর বাম কিনারা সামান্য সরে।

## 8. ফাইল
- নতুন: `SMC_v8.5.9_EXNESS_CORE.py`, `SMC_v8.5.9_EXNESS_CORE_compact.py`, `tools/mk_unicorn_htf.py`, এই CHANGELOG
- `tools/realdata/`: `BarExport.mq5` (MT5 tester দিয়ে M1 data export), `rd.py` (আসল data-য় চালানো + forward test), `grid.py`, `chk.py`, `data/*.csv` (11 MB)
- `_9_ex_tirminal/SMC_Pattern/EXNESS_Indie/`-এ দুটো v8.5.9 ফাইল কপি করা হয়েছে
- আবার test করতে: `python -X utf8 tools/realdata/rd.py HTF,Chart 60,300,900`
- Chart ছবি (indicator-এর আসল Unicorn drawing object, আসল 5m data): `python -X utf8 tools/realdata/draw_uni.py XAUUSD,USTEC,EURUSD 300 2` → `tools/realdata/charts/unicorn_*.png`
