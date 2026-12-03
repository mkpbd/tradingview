# LQ-SD-PA v3.8.8 — Dual Trap module (Exness Terminal / Indie)

**Exness-এ paste করুন:** `liqudity_trap_trading.v3.8.8_compact.py` (**129 KB**, 3165 লাইন) — minified, পড়ার জন্য নয়।
**পড়া / পরিবর্তনের জন্য:** `liqudity_trap_trading.v3.8.8.py` (171 KB, comment সহ)। দুটো একই program (AST মিলিয়ে দেখা)।
**Build (ক্রমানুসারে):** `tools/mk_dual_trap.py` (v3.8.7 → v3.8.8) → `tools/mk_slim.py` (dead code বাদ) → `tools/mk_compact.py` (minify)
**v3.8.7 ফাইল অপরিবর্তিত।**

> নোট: prompt-এ Pine v6 লেখা ছিল, কিন্তু এই ফাইল Exness Terminal-এর **Indie** (Python-ভিত্তিক) port। তাই module Indie-তে লেখা।
> Pine-এর মতো `request.security` এখানে নেই, তার বদলে `calc_on(...)`। আর Indie-তে `alertcondition()` নেই (নিচে Alerts দেখুন)।

---

## 1. কী যোগ হয়েছে

| অংশ | কোথায় |
|---|---|
| ২০টা নতুন input `[Dual Trap] ...` | Unicorn input-এর ঠিক পরে (Settings-এর শেষে) |
| ২য় HTF context `calc_on(HtfSec, time_frame=dt_tf)` | `__init__` (একই HtfSec function reuse, কোনো নতুন HTF code নেই) |
| Dual Trap state (`dcb_*`, `dcs_*`, `dmb_*`, `dms_*`, `dt_*`) | `__init__`, Unicorn state-এর পরে |
| `dt_step()`, `dt_extra_ok()`, `dt_fire()` | নতুন method, `zone_add()`-এর আগে |
| hook (৪ লাইন) | `calc()`-এ Unicorn step-এর ঠিক পরে |
| ৪টা নতুন `@plot.marker` (alert source) | plot list-এর একদম শেষে; return tuple-এর শেষে ৪টা মান |
| Dashboard row `Dual Trap` | `Verdict` row-এর পরে (DT off হলে row দেখায় না) |

পুরনো কোনো signal, trade tracker, governance, score, zone, drawing বা input default বদলানো হয়নি।
Dual Trap শুধু engine-এর মান **পড়ে** (ATR, engulfing/pin, CHoCH, FVG list, zone list), কিছু লেখে না।
Dual Trap signal আলাদা — এগুলো existing trade tracker / daily limit / cooldown-এ ঢোকে না।

## 2. নিয়ম (সব closed bar-এ, কোনো future bar নেই)

### A. Candlestick Dual Trap
**BUY:**
1. Sweep bar: low < আগের candle-এর low − (sensitivity × ATR), close আবার সেই low-এর উপরে, আর low টা শেষ `swing length + 1` bar-এর সবচেয়ে নিচু (মানে আসল liquidity)।
2. `dt_win` bar-এর মধ্যে (sweep bar নিজেও হতে পারে) একটা **bull candle close করে আগের candle-এর high-এর উপরে** (২য় trap)।
3. Confirmation (দুটোই on থাকলে যেকোনো একটা হলেই চলবে):
   - Engulfing: bullish engulfing, অথবা close sweep bar-এর high-এর উপরে
   - Wick rejection: sweep bar-এর নিচের wick ≥ range-এর ৫০%, অথবা এখনকার bar bull pin
   - দুটোই off → শুধু ধাপ ২ লাগবে
4. Close sweep low-এর নিচে গেলে বা window পার হলে setup বাতিল।

**SELL:** একদম উল্টো (আগের high sweep → আগের low-এর নিচে bear close)।

### B. Market-structure Dual Trap (নিজস্ব pivot, `dt_swing`)
**BUY:**
1. Swing high-এর উপরে false breakout (high > SH + sens×ATR, close SH-এর নিচে) → buyer trap। (প্রতি swing-এ একবারই)
2. `dt_ms_win` bar-এর মধ্যে swing low-এর নিচে breakdown (low < SL − sens×ATR) → seller trap। (এর আগে close SH-এর উপরে গেলে breakout আসল ধরে setup বাতিল।)
3. Bearish move fail: close আবার SL-এর উপরে (**reclaim**), আর `dt_choch` on থাকলে ধাপ ২-এর পর CHoCH ▲ (internal বা external, existing structure engine থেকে) লাগবে।
4. তখন BUY।

**SELL:** উল্টো (swing low false breakdown → swing high breakout → CHoCH ▼ / close SH-এর নিচে)।

### Plan (দুই ধরনের জন্যই)
- Entry = signal bar-এর close
- SL = trap extreme (sweep low / breakdown low) ∓ `Stop padding` (existing `sl_pad` × ATR)
- TP1 = 1R, TP2 = `TP2 R multiple` (existing `rr_mult`), TP3 = 3R; structure trap-এ false-break হওয়া swing level ≥ TP2 দূরে হলে সেটাই TP3

### Filter
- **HTF filter** (`dt_htf_on`): `dt_tf`-এর **শেষ বন্ধ HTF candle**-এর structure দিক (না থাকলে EMA দিক)। HTF ▲ হলে SELL বন্ধ, ▼ হলে BUY বন্ধ, Neutral হলে দুটোই চলে। EMA length / HTF pivot = existing `Bias EMA length` / `HTF structure pivot length`।
- **LTF = chart timeframe।** Indie chart-এর চেয়ে ছোট TF আনতে পারে না, তাই entry TF বদলাতে chart TF বদলান।
- FVG confirmation (`dt_fvg`): setup শুরু হওয়ার পর একই দিকের একটা জীবিত FVG থাকতে হবে (existing FVG list, `Draw chart-TF FVGs` off থাকলেও কাজ করে)।
- OB confirmation (`dt_ob`): একই দিকের OB বা S/D zone trap zone/entry ছুঁয়ে থাকতে হবে। **`Supply / demand zones` (আর OB-এর জন্য `Order block companions`) on থাকা লাগবে।**
- Cooldown (`dt_cd`): একই দিকে পরপর signal-এর মাঝে কমপক্ষে এত bar।

## 3. Settings (সব নতুন, পুরনো default অপরিবর্তিত)

| Input | Default | কাজ |
|---|---|---|
| `[Dual Trap] Enable Dual Trap` | on | পুরো module |
| `Candlestick Dual Trap` | on | A |
| `Market-structure Dual Trap` | on | B |
| `HTF for direction (LTF = chart timeframe)` | 1h | HTF context |
| `HTF filter: block counter-HTF signals` | on | |
| `Swing length (pivot bars)` | 5 | MS pivot + candle trap-এর local low/high |
| `Liquidity sweep sensitivity (ATR x)` | 0.20 | level-এর বাইরে কমপক্ষে কতটা খোঁচা |
| `Candle trap: max bars sweep -> confirmation` | 3 | |
| `Structure trap: max bars false break -> confirmation` | 40 | |
| `Engulfing confirmation` | on | |
| `Wick rejection confirmation` | on | |
| `Structure trap needs CHoCH (off = reclaim close)` | on | |
| `Require FVG confirmation` | off | |
| `Require order block / demand-supply zone confirmation` | off | |
| `Same-side cooldown (bars)` | 15 | |
| `Show trap zones` | on | candle = solid box, structure = dashed box |
| `Show BUY/SELL labels + sweep marks` | on | label (E / SL / TP2) + ✕ sweep চিহ্ন |
| `Show Entry / SL / TP of last Dual Trap` | on | ৫টা line, ১৫ bar লম্বা |
| `Max zones / labels kept on chart` | 6 | পুরনোগুলো মুছে যায় |
| `Colours (bull / bear)` | Cyan / Orange | Green/Red, Blue/Magenta |

## 4. Chart-এ কী দেখবেন
- **DT ▲ BUY / DT ▼ SELL** (candle) আর **MS-DT ▲ BUY / MS-DT ▼ SELL** (structure) label, সঙ্গে Entry / SL / TP2 R
- Trap zone box: trap extreme থেকে swept level পর্যন্ত, ২০ bar ডানে
- ✕ = যেখানে liquidity sweep / breakdown হয়েছিল (signal confirm হওয়ার পরই আঁকা হয়, আগে নয়)
- ৪টা ছোট marker (circle = candle, cross = structure) — এগুলোই alert source
- Dashboard row `Dual Trap`: `HTF দিক · dev C▲ MS▼2/3 · C buy/sell MS buy/sell`
  - **dev = developing (এখনও confirm হয়নি)।** C▲ = candle trap armed, MS▲2/3 = structure trap ধাপ ২-এ। এগুলো signal না।
  - শেষের সংখ্যা = এ পর্যন্ত confirm হওয়া signal-এর গণনা

## 5. Alerts
Indie-তে `alertcondition()` / `alert()` নেই। তাই ৪টা আলাদা plot output দেওয়া হয়েছে, যেগুলোতে শুধু confirmed signal bar-এ মান থাকে:

| Plot output | কখন মান পায় |
|---|---|
| `Dual Trap BUY (candle)` | bullish candlestick DT confirm bar (মান = bar low) |
| `Dual Trap SELL (candle)` | bearish candlestick DT (মান = bar high) |
| `Dual Trap BUY (structure)` | bullish MS DT |
| `Dual Trap SELL (structure)` | bearish MS DT |

TakeProfit-এ "Custom indicator alert" দিয়ে এই output-এ "Greater Than 0" alert দেওয়া যায়। **Exness Terminal এই সুবিধা দেয় কিনা যাচাই হয়নি** — Alerts মেনুতে indicator source আসে কিনা দেখে জানান।

## 6. Non-repaint
- পুরো engine `is_closed_bar`-এ চলে → intrabar tick-এ কিছু হিসাব বা আঁকা হয় না।
- Pivot `swing length` bar পরে confirm হয়; কোনো পেছনের bar-এ signal বসানো হয় না, সব signal confirm bar-এই।
- HTF মান = শেষ **বন্ধ** HTF candle (`[1]` + lookahead, existing bias-এর মতোই)।
- Test: একই data-র প্রথম অংশে চালালে সেই অংশের signal পুরো data-র signal-এর সঙ্গে হুবহু মেলে (৫ seed, সব OK)।

## 7. Test (mock Indie runtime, synthetic 5m bars, Exness-এ নয়)
- **DT off → v3.8.7-এর সঙ্গে হুবহু এক** (প্রতিটা draw/erase call + সব plot output, ৫ seed × ৩০০০ bar)।
- নিজে বানানো scenario: candle BUY/SELL, MS BUY/SELL (reclaim) ঠিক প্রত্যাশিত bar-এ fire; confirmation না হলে signal নেই; HTF bearish হলে MS BUY block।
- HTF ▲ হলে কোনো SELL নেই, ▼ হলে কোনো BUY নেই।
- প্রতি update-এ সর্বোচ্চ draw change: v3.8.7 = 67–76, v3.8.8 (DT on) = 72–79, সব option-এ ≤ 89 (Exness limit 100; Table প্রতি cell গোনা ধরে)।
- ৩০০০ bar-এ (random data) candle DT ≈ ৬০/দিক, MS DT ≈ ১–২/দিক (CHoCH on), CHoCH off হলে ≈ ১০/দিক। আসল HTF filter থাকলে candle DT আরও কমবে।

## 8. সীমাবদ্ধতা / যা যাচাই হয়নি
1. **Exness-এ compile / load করা হয়নি।** জানা নিরাপদ মাপ ≈ 155 KB (207 KB fail করেছিল), তাই 129 KB-র `_compact.py` paste করুন। Indie-র সীমা যদি byte নয়, code-এর পরিমাণ (AST) হয়, তাহলে minify কাজে আসবে না — তখন Dual Trap বা অন্য module ছাঁটতে হবে।
2. Exness alert indicator plot-এ বসানো যায় কিনা অজানা।
3. Mock-এ HTF context stub (fixed মান) — আসল HTF হিসাব chart-এ দেখে মিলাতে হবে।
4. Candle DT স্বভাবতই ঘন ঘন আসে; শব্দ বেশি লাগলে sensitivity 0.3–0.5, FVG/OB confirmation on, বা cooldown বাড়ান।
5. CHoCH confirmation existing structure engine-এর (`Internal pivot length`, `Structural break body`) উপর নির্ভর করে, DT swing length-এর উপর নয়।
6. Marker-এর রং decorator-এ fixed (Cyan/Orange); colour option শুধু box/label/line বদলায়।
7. Dashboard-এর `Bottom` position-এর পুরনো bug (P1b-তে ঠিক করা) v3.8.7/v3.8.8-এ এখনও আছে — এই কাজে ছোঁয়া হয়নি।

## 9. Size reduction (2026-12-03)
| ধাপ | কী বাদ গেল | মাপ |
|---|---|---|
| v3.8.8 প্রথম build | — | 173.5 KB |
| `mk_slim.py` | অব্যবহৃত import (TimeFrame, LabelRel), অব্যবহৃত function `ny_offset_h`, ১৭টা state যা লেখা হয় কিন্তু কোথাও পড়া হয় না (cnt_exp, cnt_untracked, sum_r, d_adr, d_ses …), দুটো একই early return একসাথে | 171.2 KB |
| `mk_compact.py` | comment, ফাঁকা লাইন, 4-space indent → 1 space, operator/comma-র পাশের অপ্রয়োজনীয় space | **129.2 KB** |

যাচাই (mock): slim ও compact দুটোই আগের v3.8.8-এর সঙ্গে হুবহু এক (প্রতিটা draw/erase + সব plot output, ৪ seed × ৪ setting combo, Dual Trap on/off)। Dual Trap off করলে compact এখনও v3.8.7-এর সঙ্গে হুবহু মেলে।
Input-এর নাম/title বা default ছোঁয়া হয়নি (Settings panel একই থাকবে)।
