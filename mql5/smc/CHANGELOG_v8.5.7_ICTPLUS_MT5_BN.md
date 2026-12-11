# SMC v8.5.7 MT5 — ICT+ (Reclaimed Block · Hidden CHoCH · CISD) — Changelog

**নতুন ফাইল:** `smc/SMC_v8.5.7_MT5.mq5` (v8.5.4 MT5-এর কপি + ICT+ module)
**পুরনো ফাইল:** `smc/SMC_v8.5.4_MT5.mq5` — একটুও বদলানো হয়নি।
**Compile:** MetaEditor → **0 errors, 0 warnings** (2026-12-03)।
**Install:** `.mq5` + `.ex5` কপি করা আছে terminal-এর `MQL5/Indicators/SMC/`-এ।
**Chart-এ এখনো চালানো হয়নি** (তোমার terminal খোলা ছিল, তাই tester চালাইনি) — নিচে §7-এ test পদ্ধতি।

Indie (Exness) v8.5.7 CORE-13-এর ICT+ design-টাই MQL5-এ port করা হয়েছে, যাতে দুই platform-এ একই নিয়ম থাকে। শুধু MT5-এ বাড়তি: HTF Order Block filter, min-risk guard, 2টা data-window buffer।

---

## 1. বিদ্যমান indicator architecture (সংক্ষেপে)

প্রতিটা **closed bar**-এ `ProcessBar(i)` একবার চলে, এই ক্রমে:

| Layer | Function | কাজ |
|---|---|---|
| L0 | `CandleCalc` | pin / engulf / IFC / manip candle |
| L1 | `Structure` | swing, BOS / CHoCH / weak / internal BOS, pullback (`pbValidUp/Dn`), CISD reference (`cisdUpRef/DnRef`) |
| L2 | `FvgEngine`, `MoveStrength` | FVG তৈরি/mitigation, displacement strength |
| L3 | `LiqEngine` | BSL/SSL/EQH/EQL/PDH/PDL/PWH/PWL/SESH/SESL, sweep (`sweptLowBar/HighBar`) |
| L4 | `ZonesEngine` | OB / BRK / **RCB** / RJB / QM / KL zone, touch flags (`atDemand/atSupply/...`) |
| L5 | `HtfEngine` | HTF bias, HTF FVG, HTF sweep / rejection / manip |
| gate | `Gate` + PD | HTF / trend gate (2 pass · 1 warn · 0 block) |
| L6 | `Bid(...)` | 30টা M-setup (M01..M74) |
| L7 | `MakeSig` | entry / SL / TP / score / grade, label, alert |

**ICT+ কোথায় বসেছে:** L5 + gate + FVG-touch flag final হওয়ার পরে (M46 arm-এর ঠিক পরে) `IxRun(...)` call। এটা শুধু **পড়ে**, engine-এর কোনো state লেখে না। M-setup বা L7 signal-এ কিছু বদলায়নি।

## 2. পরিবর্তিত ফাইল

- `smc/SMC_v8.5.7_MT5.mq5` — নতুন (517 লাইন যোগ, 18 লাইন বদল: header/version, `PFX` `SMC854_`→`SMC857_`, canvas নাম, buffer 14→16, panel array 16→17, short name)।
- `smc/tests/SMC_v8.5.7_RepaintTest.mq5` — নতুন test EA (Strategy Tester-এর জন্য)।
- `smc/tests/SMC_v8.5.7_Snap.mq5` — chart check script (Scripts/SMC): indicator না থাকলে chart-এ attach করে, ICT+ signal/event গণনা + screenshot `MQL5/Files/SMC857_snap.png` / `.txt`।
- Object prefix আলাদা (`SMC857_`), তাই v8.5.4 আর v8.5.7 একই chart-এ পাশাপাশি চলতে পারে।

## 3. নতুন function

| Function | কাজ |
|---|---|
| `IxRun` | প্রতি bar-এ ICT+ pipeline (detection → retest → confirm) |
| `IxNew / IxEnd / IxDel` | setup তৈরি / শেষ (fired বা dead) / মুছে ফেলা + drawing |
| `IxFire` | BUY/SELL: filter, confluence score, SL/TP, label, line, alert |
| `IxFlt` | confluence filter (HTF / displacement / disp+FVG / FVG / sweep) |
| `IxHtfOb` | HTF Order Block (filter A-এর জন্য) |
| `IxTrack` | শেষ ICT+ signal-এর TP/SL ফলাফল (panel) |
| `IxMark / IxNote / IxTxt / IxReset / IxCol / IxKind` | text mark, event + alert, panel text, reset, রং |

Reuse করা হয়েছে: `ZAdd`-এর RCB zone, `g_sx.cisdUpRef/DnRef`, `st.pbValidUp/Dn`, `ft.newBullFvg/atBullFvg/atDemand/...`, `ft.htfRej*/htfSweep*/inHtfFvg*/htfManip*`, `ft.gateUp/Dn`, `NearestLiq`, `Lbl`, `TradeLines`, `Notify`, `BoxNew/LineNew/TextNew`, `LowestL/HighestH`। নতুন structure calculation নেই।

## 4. Detection algorithm

### 4.1 Reclaimed Block (RB)
1. Engine-এর bearish trend-এ **bullish CHoCH** (LH / major high close-এ ভাঙা) → engine LL-candle থেকে `RCB` zone বানায় (leg origin = সবচেয়ে নিচের low)।
2. 50% fib check engine-এর `i_rcbFib` input দিয়ে (bull: candle high ≤ leg 50% = discount; bear: premium)।
3. ICT+ সেই zone নেয় (একবারই — `idx*2+side` key দিয়ে duplicate বন্ধ) → সবুজ/লাল box + `RB▲/RB▼` লেখা।
4. Price zone-এ ফেরত এলে (bull: low ≤ zone top) **retest ↺** → ৩ bar-এর মধ্যে confirmation candle → BUY।
5. Invalidation: close (বা wick, input) zone bottom-এর নিচে → `✖ RB`, box ধূসর।
Bearish = উল্টো (bullish trend → HL ভাঙা → HH candle → premium → SELL)। Candle-এর রং দিয়ে zone ঠিক হয় না — engine-এর structure দিয়ে হয়।

### 4.2 Hidden CHoCH (hCHoCH) — early warning
1. Bullish trend-এ valid pullback (`pbValidUp`) চিহ্নিত।
2. তার পরে (≥2 bar) নতুন bullish leg-এর **প্রথম bullish FVG** → তার **প্রথম candle** (FVG-এর candle-1) = detection zone (dashed box)।
3. কোনো close সেই candle-এর low-এর নিচে, কিন্তু major low-এর উপরে (মানে regular CHoCH-এর **আগে**) → **hCHoCH▼** (text mark, filled label নয় — regular CHoCH থেকে আলাদা দেখায়) + break level line।
4. তারপর retest (zone / bearish FVG / supply / resistance) → bearish confirmation → SELL।
5. Regular CHoCH হয়ে গেলে, trend বদলালে, বা `3 × setup life` পেরোলে ভাঙা-হয়নি এমন zone মুছে যায়।
Bearish trend → Hidden Bullish CHoCH = উল্টো।

### 4.3 CISD
1. Established bullish trend (bar-এর আগের trend = BULLISH)।
2. শেষ bullish delivery leg-এর প্রথম bullish candle-এর **open** = engine-এর `cisdUpRef`।
3. কোনো candle **CLOSE** সেই open-এর নিচে (input বন্ধ করলে wick) → **CISD▼** mark + লাল dashed level।
4. Leg কমপক্ষে `1.5 × ATR` impulsive হতে হবে (না হলে প্রতিটা pullback-এ CISD হতো)।
5. একই leg থেকে একবারই (`ixClU` = reference bar মনে রাখে)।
6. Retest (level / FVG / OB / breaker / supply / resistance) → bearish confirmation → SELL।
Engine-এর নিজের CISD label (sweep শর্তসহ) যেমন ছিল তেমনই আছে; ICT+ CISD আলাদা path, sweep এখানে optional filter C।

## 5. BUY / SELL confirmation logic

- **Confirmation candle:** Direction candle (bull close > open) বা Strong candle (engulf / pin / close > আগের bar high)। HC-র জন্য আলাদা input, RB/CISD-এর জন্য একটা।
- **Gate:** বিদ্যমান HTF/PD gate মানা হয় — STRICT-এ block, WARN-এ ধূসর label + `⚠`।
- **Filter (সব default OFF, প্রতিটা আলাদা on/off):** চালু করলে সেটা **বাধ্যতামূলক**।
  - A · HTF rejection: HTF Order Block (নতুন), HTF FVG, HTF wick rejection, HTF sweep, HTF manip candle।
  - B · Displacement: look-back-এ strong BOS বা wide-body candle যা FVG রেখে গেছে। Displacement + FVG একসাথে = score-এ **বাড়তি +1** (priority)।
  - FVG confirmation: এখন FVG-এ বা শেষ ৩ bar-এ নতুন FVG।
  - C · Liquidity sweep: look-back-এ qualified sweep (EQH/EQL/BSL/SSL/PDH/PDL/…)।
- **Confluence score** = সক্রিয় concept সংখ্যা (RB/HC/CISD একই দিকে) + পূরণ হওয়া শর্ত।
- **Mode:** Individual = concept label (`▲ RB BUY · 2✓ · 3.0R`) · Confluence = শুধু score ≥ min হলে `★ ICT BUY …` · Combined (default) = concept label, min পূরণ হলে `★`।
- **Trade:** entry = confirmation close; SL = setup extreme ∓ 0.1 ATR (min risk = engine-এর `i_minRiskT / i_minRiskA`); TP1 1R, TP2 2R, TP3 3R (বা 2R-এর বেশি দূরে liquidity থাকলে সেটা)। Entry/SL/TP line বিদ্যমান `TradeLines` দিয়ে।
- **এক structure = এক signal:** fire হলে setup state 3 (fired), আর কখনো fire করে না। একই bar-এ কয়েকটা concept হলে একটাই label (`RB+CISD`)।
- শুধু level cross করলে signal হয় না — retest + confirmation লাগবেই।

## 6. নতুন settings + alert

**Group 17 · ICT+ Reclaimed Block:** enable · bull রং · bear রং · labels · zones · zone extension (N bar) · invalidation (Close/Wick)
**Group 18 · ICT+ Hidden CHoCH:** enable · detection zone · retest marks · labels + break level · confirmation mode
**Group 19 · ICT+ CISD:** enable · level · labels · require CLOSE · retest marks · impulse × ATR
**Group 20 · ICT+ Confluence:** HTF rejection · displacement · FVG · liquidity sweep · filter look-back · minimum confluence
**Group 21 · ICT+ Signals:** mode · RB/CISD confirmation · setup life · BUY/SELL labels · lines · alerts · zone transparency

সব input **শেষে যোগ** করা — আগের কোনো input-এর নাম/default বদলায়নি।

**Alert (popup / push = group 0-এর setting, শুধু live closed bar-এ, প্রতি event একবার):**
Bullish / Bearish Reclaimed Block · Hidden Bullish / Bearish CHoCH · Bullish / Bearish CISD · Confirmed BUY / SELL · Combined Bullish / Bearish Confluence।

**Data window (EA / iCustom-এর জন্য):** buffer 14 = ICT+ signal (+1 BUY, −1 SELL, ±2 confluence) · buffer 15 = event bitmask (1 RB▲, 2 RB▼, 4 hCHoCH▲, 8 hCHoCH▼, 16 CISD▲, 32 CISD▼)।

**Panel:** শেষে নতুন row `ICT+` — শেষ signal (entry/SL/TP/ফলাফল) বা শেষ event ("waiting retest")।

## 7. Non-repainting — যাচাই

**Code-এ যা নিশ্চিত (static review):**
- ICT+ `ProcessBar`-এর ভেতরে চলে = শুধু closed bar; forming bar কখনো পড়া হয় না।
- সব lookup (`LowestL/HighestH`, `H(k)/L(k)`) বর্তমান closed bar বা তার আগের bar।
- HTF data = আগের **completed** HTF candle (`hk-1`, `hk-2`) — lookahead নেই।
- Label / mark তৈরি হওয়ার পর সরানো হয় না; শুধু zone box-এর ডান প্রান্ত কাটা/বাড়ানো হয় (developing zone = dashed, confirmed signal = filled label)।

**যা এখনো চালিয়ে দেখা হয়নি:** chart / tester run। এর জন্য test EA বানানো ও compile করা আছে:
1. Strategy Tester → Expert: `SMC\SMC_v8.5.7_RepaintTest` → symbol/TF যেকোনো (যেমন XAUUSDm M5, ২-৩ মাস) → Start।
2. EA প্রতি নতুন bar-এ indicator পড়ে (live path), শেষে নতুন instance দিয়ে পুরো history একবারে হিসাব করে, তারপর **16টা buffer bar-by-bar মেলায়**।
3. Journal-এ `PASS: live (bar-by-bar) and full-history results are identical…` আসলে non-repaint প্রমাণিত; mismatch হলে প্রথম অমিল bar দেখাবে — আমাকে পাঠিও।

চার্ট check: যেকোনো chart-এ Navigator → Scripts → SMC → `SMC_v8.5.7_Snap` টেনে দিন → `MQL5/Files/SMC857_snap.png` + `SMC857_snap.txt` তৈরি হবে।

## 8. Regression

- v8.5.4-এর তুলনায় সরানো লাইন শুধু: header/version/description, `PFX`, canvas নাম, buffer সংখ্যা, panel array size, short name। BOS / CHoCH / OB / FVG / liquidity / EQH/EQL / PD / M01..M74 / L7 / alert / settings-এর কোনো লাইন বদলায়নি (diff দিয়ে যাচাই)।
- ICT+ তিনটাই বন্ধ করলে: `IxRun` সাথে সাথে return করে, panel 16 row, কোনো ICT+ object নেই → আচরণ v8.5.4-এর সমান (prefix ছাড়া)।
- ICT+ engine-এর কোনো global লেখে না (শুধু `ix*` variable)।
- চালিয়ে দেখা regression (chart-এ পাশাপাশি v8.5.4 vs v8.5.7) এখনো বাকি।

## 9. সীমাবদ্ধতা / খোলা বিষয়

1. **Chart বা tester-এ চালানো হয়নি** — শুধু compile + static review।
2. Hidden CHoCH-এর কোনো "official" নিয়ম নেই — এখানে নিয়ম: pullback → প্রথম FVG-এর candle-1 → regular CHoCH-এর আগে close দিয়ে ভাঙা। এটা আমার ব্যাখ্যা।
3. Filter A-এর HTF OB সরল: শেষ বিপরীত HTF candle + তার পরের displaced HTF candle যা তার high/low close-এ পেরিয়েছে। HTF Supply/Demand আলাদা zone engine নেই।
4. Multi-TF: HTF = বিদ্যমান group 7 (Auto বা Manual)। "Confirmation TF" = chart TF (যেমন 5M chart-এ চালাও, HTF = 1H/4H দাও)। আলাদা তৃতীয় TF engine নেই।
5. BUY/SELL filled label বিদ্যমান label FIFO (`Max labels` = 200) share করে — অনেক ICT+ signal হলে পুরনো engine label আগে মুছতে পারে।
6. ICT+ signal আলাদা path — বিদ্যমান signal-এর `Min bars between signals` / identity suppress ICT+-এ প্রযোজ্য নয়, আর ICT+ বিদ্যমান M-signal-কে block করে না।
7. Sideways market-এ বেশি signal হতে পারে — দরকার হলে `Strong candle`, filter, বা `Confluence` mode দাও।
8. Indie mock-এ ~70 signal / 2500 bar দেখা গিয়েছিল (synthetic data) — real chart-এ সংখ্যা দেখে tune করতে হবে।
