# SMC v8.5.13 CORE — CISD এখন উঁচু timeframe-এ

**Exness-এ paste করুন:** `SMC_v8.5.13_EXNESS_CORE_compact.py` (**152.0 KB**)। এটা পড়ার জন্য নয়।
**পড়া বা বদলানোর জন্য:** `SMC_v8.5.13_EXNESS_CORE.py` (211.4 KB)। দুটো একই program (AST মিলিয়ে দেখা)।
**Build:** `tools/mk_cisd_htf.py` (v8.5.12 → v8.5.13), তারপর `tools/mk_compact.py SMC_v8.5.13_EXNESS_CORE.py`
**Version:** `CORE-18`, indicator-এর নাম `SMC v8.5.13 CORE EXNESS`। v8.5.12 ফাইল অপরিবর্তিত।

⚠ **Exness-এ এখনো compile বা চালানো হয়নি।** সব পরীক্ষা mock runtime-এ, আসল MT5 data দিয়ে।

---

## 1. কী বদলাল
| Chart | CISD কোন candle থেকে |
|---|---|
| 1m | **15m** |
| 3m | 30m |
| 5m | **1h** |
| 15m | **4h** |
| 30m | 4h |
| 1h ও তার উপরে | আগের মতোই chart TF (D / W candle এত কম যে CISD প্রায় আসেই না) |

- এটা suite-এর `HTF pairing`। `Aggressive` দিলে 5m → 30m, 15m → 1h। `Manual` দিলে আপনার বাছা TF; সেটা chart TF-এর চেয়ে বড় হতে হবে, নাহলে chart TF-এর CISD আসে।
- Chart-এ লেখা আসে TF সহ: `CISD▼ 15m`, `CISD▲ 1h`। Signal-এ: `▼ CISD 1h SELL ⚠ · 3✓ · 3R`। Panel-এর `ICT+` row-তেও।
- Dashed line শুরু হয় HTF candle-এর **open** থেকে, যেখান থেকে delivery শুরু হয়েছিল।
- Chart TF-এর পুরনো CISD লেখা আর dotted line এই মোডে দেখানো হয় না, যাতে দুটো গুলিয়ে না যায়।

## 2. নিয়ম (bearish; bullish হলে উল্টো)
1. HTF trend BULL (panel-এর `HTF bias`)।
2. HTF-এর up candle-গুলোর সারি নতুন high করেছে। সারির **প্রথম candle-এর open** = CISD level।
3. HTF candle সেই level-এর **নিচে close** করেছে।
4. Level থেকে leg-এর high পর্যন্ত অন্তত **1.5 × HTF ATR** (setting: `CISD: impulsive delivery leg`)।
5. এক level-এ একবারই।

**Entry chart TF-এ:** price level-এ ফিরে আসে (`↺`) → 3 bar-এর মধ্যে chart TF-এর confirmation candle → SELL। SL = HTF leg-এর high + 0.1 ATR। SL তাই আগের চেয়ে **বড়**, lot ছোট রাখুন।
**বাতিল:** HTF candle leg-এর high-এর উপরে close করলে, বা 40টা HTF candle পার হলে।

**ধূসর রং আর ⚠ স্বাভাবিক:** CISD সবসময় HTF trend-এর উল্টো দিকে, তাই ~90% signal-এ ⚠ থাকে। `HTF bias gate` = STRICT দিলে CISD signal অনেক কমে যায়।

**সময়:** HTF candle **বন্ধ হওয়ার পর** CISD আসে, chart-এর পরের bar-এ। 5m chart-এ 1h candle শেষ হলে তবেই। তাই repaint হয় না। দিনের বিরতি বা weekend-এর আগের শেষ candle-এর CISD আসে market আবার খুললে।

## 3. কত আসে
| Chart (data) | আগে (chart TF) CISD signal | এখন HTF CISD | এখন signal |
|---|---|---|---|
| 1m (শেষ 20 000 bar, ~3 সপ্তাহ) | 392 / 368 / 382 | 28 / 35 / 32 | 27 / 27 / 30 |
| 5m (~2.5 মাস) | 291 / 267 / 299 | 33 / 29 / 30 | 27 / 25 / 24 |
| 15m (~2.5 মাস) | 109 / 94 / 97 | 7 / 8 / 5 | 6 / 8 / 5 |

(XAUUSD / USTEC / EURUSD; RB আর hCHoCH বন্ধ রেখে মাপা।) 5m-এ সপ্তাহে প্রায় 3টা CISD। বেশি চাইলে `impulsive delivery leg` 1.5 থেকে 0.5 করুন (XAUUSD 5m: 33 → 56)।

## 4. লাভ কি বাড়ে?
শুধু CISD signal, 2R target, spread ছাড়া, গড় R:

| | আগে | এখন |
|---|---|---|
| 5m | 289/855 · +0.01 | 27/72 · +0.13 |
| 1m | 397/1135 · +0.05 | 31/82 · +0.13 |

একটু ভালো দেখাচ্ছে, কিন্তু trade মাত্র 72 আর 82টা। পার্থক্য **ভুলের সীমার ভেতরে**, তাই প্রমাণ নয়। নিশ্চিত লাভ হলো: chart-এ গোলমাল অনেক কম।

## 5. Setting (তালিকার শেষে)
| Setting | Default |
|---|---|
| [ICT+] CISD timeframe | `HTF` (আগের মতো চাইলে `Chart`) |

`HTF` মোডে `CISD only after a qualified liquidity sweep` আর `Label every CISD` কোনো কাজ করে না (ওগুলো chart TF-এর CISD-র জন্য)। Reclaimed Block আর Hidden CHoCH আগের মতোই chart TF-এ।

## 6. যাচাই
| Test | ফল |
|---|---|
| `Chart` মোড বনাম v8.5.12: 3 symbol × 1m / 5m / 15m | আঁকা আর output **হুবহু এক** |
| প্রতিটা HTF CISD আলাদা করে বানানো HTF candle-এর সাথে মেলানো (1m, 5m; 236টা) | level, leg, close, ATR, trend: সব ঠিক |
| Repaint: পুরো data বনাম 3 জায়গায় কাটা (1m, 5m) | CISD আর label **হুবহু এক** |
| প্রতি update-এ সর্বোচ্চ drawing change (সীমা 100): 5m / 1m default | 65 / 65 / 71 · 72 / 81 / 79 |
| একই, 1m, সব label + legend on | 97 / 95 / 97 |
| Compact বনাম full | হুবহু এক |
| Lint | 0 error; 1 warning: ফাইল 152.0 KB, জানা সীমা ~155 KB-এর কাছে |

ঘরে বসে বানানো script দিয়ে মাপা (repo-তে নেই): 236টা CISD আর repaint; data = 1m শেষ 30 000 bar আর 5m পুরোটা।

**আলাদা review (৩টা):** blocker নেই। যা ধরা পড়েছে আর ঠিক করা হয়েছে:
- CISD line 200 bar-এর বেশি পুরনো হলে signal আসার bar-এই মুছে যেত।
- Price leg-এর মাথার ওপারে থাকা অবস্থায় confirmation এলে setup খরচ হয়ে যেত, signal আসত না।
- বহু পুরনো HTF CISD অন্য signal-এর score এক পয়েন্ট বাড়াত।
- 1h+ chart-এ CISD প্রায় উধাও হয়ে যেত।

ঠিক করার পর উপরের সব test আবার চালানো।

## 7. সীমাবদ্ধতা
- `CISD 4h`: 4h candle গোনা হয় New York 17:00 থেকে। Exness-এর 4h candle অন্য সময়ে শুরু হলে level একটু আলাদা হবে। 15m আর 1h-এ এই সমস্যা নেই।
- HTF candle chart-এর bar থেকে বানানো। `Calculate from date` অন্তত ১–২ সপ্তাহ আগের না হলে HTF trend তৈরি হয় না, CISD আসে না।
- ফাইল সীমার কাছাকাছি। পরের feature-এর আগে কিছু বাদ দিতে হবে।
