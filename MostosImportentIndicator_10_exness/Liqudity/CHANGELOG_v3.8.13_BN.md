# LQ-SD-PA v3.8.13 — HTF ICT Unicorn + HTF CRT (Exness Indie)

> **এই version paste করবেন না:** Exness-এ "Something went wrong" এসেছে (2027-01-02)। এর বদলে v3.8.14 + LQ ICT v1.0, দেখুন `CHANGELOG_v3.8.14_BN.md`।

**Paste করার ফাইল:** `liqudity_trap_trading.v3.8.13_compact.py` (154.2 KB)
**Full source:** `liqudity_trap_trading.v3.8.13.py` · build: `tools/mk_v3813.py` → `tools/mk_compact.py`
v3.8.12 ফাইল অপরিবর্তিত। **BUY / SELL signal, score, zone, Dual Trap, HP S&D, VWAP বদলায়নি।** Unicorn আর CRT শুধু chart-এ দেখানোর জন্য; নিজেরা BUY / SELL দেয় না।

## 1. কোন chart-এ কোন timeframe
| Chart | Unicorn + CRT |
|---|---|
| 1m | **15m** |
| 3m | 30m |
| 5m | **1h** |
| 10m | 2h |
| 15m, 30m | 4h |
| 1h ও উপরে | D |

Label-এ timeframe লেখা থাকে: `UNICORN ▲ 15m`, `CRT ▼ 1h`। বদলাতে চাইলে setting `HTF for the FVG POI, ICT Unicorn and CRT` (Auto / 15 / 30 / 60 / 240 / D)। **সাবধান:** এই setting HTF FVG POI-ও বদলায়, তাই Auto ছাড়া অন্য কিছু দিলে main signal বদলাতে পারে।

## 2. ICT Unicorn — আগে কী ছিল, এখন কী
আগে: chart-এর নিজের timeframe-এ breaker ∩ FVG; sweep → MSS-এর ক্রম দেখা হতো না।
এখন, শুধু **বন্ধ হওয়া HTF candle** দিয়ে (bullish; bearish উল্টো):
1. Swing high, তারপর নামার leg আগের swing low **sweep** করে (`✕ SSL`)।
2. HTF candle সেই swing high-এর উপরে close করে = **MSS** (body ≥ candle-এর 50%)।
3. **Breaker** = swing high-এর শেষ up candle (ড্যাশ box)।
4. উঠার leg-এর **FVG** (ডট box); MSS-এর পরে ২টি HTF candle পর্যন্ত অপেক্ষা করা হয়, একাধিক হলে যেটার overlap সবচেয়ে বেশি।
5. **Unicorn zone = breaker ∩ FVG** (বেগুনি box), উচ্চতা ≥ 0.25 × HTF ATR। আগেই HTF close-এ ভেঙে গেলে দেখানো হয় না।

`·tapped` = দাম zone ছুঁয়েছে। `✖` = বাতিল: HTF candle zone ভেদ করে close, বা chart candle sweep-এর ওপারে close, বা ৩০টি HTF candle পার।

## 3. HTF CRT (নতুন)
1. **Candle 1** = range (≥ 1.2 × HTF ATR)।
2. **Candle 2** range-এর এক পাশ sweep করে, কিন্তু **ভিতরে close** করে। দুই পাশই ভাঙলে বাদ।
3. **Target** = range-এর উল্টো পাশ (ড্যাশ লাইন), ৩টি HTF candle পর্যন্ত।

নীল box = candle 1-এর range (candle 1 + 2-এর সময় জুড়ে)। Label বসে sweep-এর পাশে: `CRT ▲ 15m` → `✓target` / `✖` (chart candle sweep-এর ওপারে close) / `·expired`।

## 4. Setting
| Setting | Default |
|---|---|
| ICT Unicorn: show the HTF model | on |
| ICT Unicorn: max HTF candles sweep -> MSS | 30 (আগে অন্য মানে ছিল, 10) |
| ICT Unicorn: max zones kept on chart | 3 |
| ICT Unicorn: min zone height (HTF ATR x) | 0.25 |
| ICT Unicorn: also draw breaker, FVG and sweep | on (off = শুধু zone) |
| [CRT] Show HTF CRT | on |
| [CRT] Min range of candle 1 (HTF ATR x) | 1.2 |
| [CRT] Target valid for N HTF candles | 3 |
| [CRT] Max models kept on chart | 3 |

## 5. আসল data-য় মাপ (MT5 M1, 2026-09-14 → 11-30)
| | XAUUSD | USTEC | EURUSD |
|---|---|---|---|
| 5m chart: Unicorn 1h / CRT 1h (প্রায় 2.5 মাস) | 16 / 102 | 22 / 105 | 23 / 139 |
| 1m chart: Unicorn 15m / CRT 15m (15000 bar) | 17 / 94 | 14 / 67 | 18 / 99 |

**CRT একা লাভজনক নয়।** CRT mark chart-এ আসার candle-এর close-এ entry, SL = sweep, TP = target, সর্বোচ্চ ৩ HTF candle ধরে: 5m chart-এ ~100–130 trade প্রতি symbol, জেতা 39–44%, গড় −0.23 / +0.12 / −0.19 R (spread ছাড়া)। এটা bias / context হিসেবে দেখুন, একা entry হিসেবে নয়।
Unicorn-এর একই নিয়ম SMC v8.5.9-এ মাপা হয়েছিল: 5m chart-এ ভালো (নমুনা ছোট, 9–17 trade), **1m chart-এ প্রায় শূন্য**।

## 6. যাচাই (mock)
- Unicorn + CRT off: v3.8.12-এর সঙ্গে output ও chart হুবহু এক। On থাকলেও ২৮টি plot output হুবহু এক (৩ symbol × 1m / 3m / 5m / 15m)।
- Repaint নেই: data মাঝপথে কেটে চালালে আগের সব Unicorn / CRT হুবহু এক (0 অমিল)।
- এক update-এ সর্বোচ্চ draw change 91 (সীমা 100)।
- HTF candle বন্ধ হওয়ার পর model দেখা যায় পরের chart candle বন্ধ হলে (1m-এ ১ মিনিট, 5m-এ ৫ মিনিট পরে)।
- Compact ফাইলে এবার keyword-এর পাশের বাড়তি space বাদ দেওয়া হয়েছে (জায়গা বাঁচাতে); Python হিসেবে ঠিক, Exness-এ এই লেখার ধরন প্রথমবার।
- **Exness-এ এখনো compile / run করা হয়নি।** ফাইল 154 KB, জানা নিরাপদ সীমা ~155 KB; `Execution timed out` এলে জানান।

## 7. Chart-এ যা দেখবেন
1. Title-এ `v3.8.13`।
2. 1m chart-এ label-এ `15m`, 5m chart-এ `1h`।
3. Box বেশি মনে হলে `also draw breaker, FVG and sweep` off করুন।
