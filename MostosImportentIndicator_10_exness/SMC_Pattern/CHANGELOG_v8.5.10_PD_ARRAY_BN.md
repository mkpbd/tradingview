# SMC v8.5.10 CORE — PD array: chart-এ আঁকা, panel matrix, signal filter

**Exness-এ paste করুন:** `SMC_v8.5.10_EXNESS_CORE_compact.py` (**152 KB**)। এটা পড়ার জন্য নয়।
**পড়া বা বদলানোর জন্য:** `SMC_v8.5.10_EXNESS_CORE.py` (208 KB)। দুটো একই program (AST মিলিয়ে দেখা)।
**Build:** `tools/mk_pd_array.py` (v8.5.9 → v8.5.10), তারপর `tools/mk_compact.py SMC_v8.5.10_EXNESS_CORE.py`
**Version:** `CORE-15`, indicator-এর নাম `SMC v8.5.10 CORE EXNESS`। v8.5.9 ফাইল অপরিবর্তিত।

⚠ Compact ফাইল 152 KB। এর আগে ~155 KB পর্যন্ত Exness-এ চলেছে, তাই সীমার কাছাকাছি। "Execution timed out" বা আকারের error এলে জানান, কিছু অংশ ছোট করা হবে।

---

## 1. আগে কী ছিল
PD array মানে ছিল শুধু panel-এর একটা লাইন: `62% of leg · premium (sell side)` আর HTF %। Chart-এ কিছু আঁকা হতো না। কোন buy / sell array কোথায় আছে, সেটা দেখা যেত না। Signal-এ PD বলতে ছিল শুধু পুরনো `Block longs in premium / shorts in discount` (pd_gate) setting, যেটা সব signal-এর gate বন্ধ করে।

## 2. Chart-এ আঁকা (`PD array: draw dealing range`, default `LTF + HTF`)
**LTF leg** (panel-এর PD row যে range ধরে, ঠিক সেটাই):
- লাল হালকা box = **PREMIUM** (EQ-এর উপরে, sell side)। উপরে label `PREMIUM <range high>`।
- সবুজ হালকা box = **DISCOUNT** (EQ-এর নিচে, buy side)। নিচে label `DISCOUNT <range low>`।
- ধূসর dashed line = **EQ 50%**।
- নীল dotted box = **OTE 62–79%**। শুধু trend leg-এ: bullish leg-এ high থেকে 62–79% নিচে (discount-এর ভেতর), bearish leg-এ low থেকে 62–79% উপরে।
- Range-এর শুরু = leg-এর anchor (bullish = major low, bearish = major high, range = শেষ swing)।

**HTF dealing range** (panel-এর HTF % যে range ধরে):
- মোটা নীল line = HTF range high / low, নীল dashed = HTF EQ, label `HTF 60 range · EQ <price>`।
- HTF bias NEUTRAL হলে আঁকা হয় না।

Options: `LTF + HTF` / `LTF leg` / `HTF range` / `Off`।
প্রতিটা range-এর জন্য একটাই object set, range বদলালে তবেই আবার আঁকা হয়। শুধু বন্ধ bar-এ।

## 3. Panel: PD array matrix (`PD array: panel matrix`, default on)
- **PD array** row-এ এখন যোগ হয়েছে `EQ <price>` আর দাম OTE-র ভেতরে থাকলে `in OTE`।
- নতুন row **`PD arrays ▲ / ▼`**:
  - `▲` = দামের **নিচের** সবচেয়ে কাছের 2টা buy array। `▼` = দামের **উপরের** সবচেয়ে কাছের 2টা sell array।
  - Array: জীবিত Unicorn (`UNI`), OB / BRK / RCB / QM / RJB, key level (`KL`), mitigate না হওয়া FVG, liquidity (SSL / BSL / EQL / PDL …), OTE।
  - প্রতিটার পাশে দূরত্ব ATR-এ (`1.8A`), দাম array-এর ভেতরে থাকলে `at`।
  - `✓` = buy array leg-এর discount-এ / sell array premium-এ। ICT মতে এগুলোই আসল PD array।
  - উদাহরণ: `▲ RCB 29508.30 2.1A ✓ | QM 29476.70 3.1A ✓  ‖  ▼ FVG 29629.90 1.8A | FVG 29741.10 5.3A ✓`
- **একটা জিনিস বদলেছে:** আলাদা `Regime` row আর নেই। ওটা `LTF structure` row-এর trend লেখাই দেখাত, সাথে `· range`। এখন `· range` সরাসরি `LTF structure` row-এ দেখায়। কারণ: matrix row যোগ করেও panel-এর row সংখ্যা v8.5.9-এর সমান রাখা, যাতে Exness-এর "100 drawing changes per update" সীমা না ভাঙে (নিচে দেখুন)। কোনো তথ্য হারায়নি।

## 4. Signal filter (`PD array: Unicorn / ICT+ BUY only in discount, SELL only in premium`, default **Off**)
- `LTF leg`: BUY শুধু দাম leg-এর EQ-এ বা নিচে থাকলে, SELL শুধু EQ-এ বা উপরে।
- `HTF range`: একই নিয়ম HTF dealing range দিয়ে।
- `Both`: দুটোই লাগবে।
- Range জানা না থাকলে signal আটকায় না।
- Unicorn আর ICT+ (RB / hCHoCH / CISD) দুটোতেই কাজ করে। আটকে গেলে setup বাতিল হয় না, পরের bar-এ শর্ত মিললে signal আসতে পারে (HTF gate-এর মতোই)।
- Default Off, তাই আগের signal হুবহু একই থাকে।

## 5. Label-এ PD % (`PD array: leg PD % on Unicorn / ICT+ labels`, default on)
Unicorn আর ICT+ label-এর শেষে leg-এর PD %: `D32` = discount 32%, `P68` = premium 68%, `EQ50`।
উদাহরণ: `▼ UNICORN SELL ⚠ · 3R · P92`। Off করলে label আগের মতো।

---

## 6. আসল data-য় test (MT5 MetaQuotes-Demo, 2026-09-15 → 12-01)
প্রতিটা signal সামনে চালিয়ে দেখা হয়েছে। একই bar-এ SL আর target দুটোই ছুঁলে SL ধরা হয়েছে। Spread / commission ধরা হয়নি।
Exp = প্রতি trade-এ গড় R (2R target)। বন্ধনীতে signal সংখ্যা।

**Unicorn (uni_tf = HTF):**

| Chart | Symbol | Off | LTF leg | HTF range | Both |
|---|---|---|---|---|---|
| 1m | XAUUSD | −0.06 (74) | −0.02 (68) | **+0.18** (40) | +0.24 (36) |
| 1m | USTEC | −0.08 (43) | −0.05 (42) | **+0.33** (19) | +0.33 (19) |
| 1m | EURUSD | +0.05 (68) | +0.05 (65) | **+0.17** (36) | +0.15 (34) |
| 5m | XAUUSD | **+1.00** (11) | +1.00 (11) | 0.00 (7) | 0.00 (7) |
| 5m | USTEC | +0.50 (13) | +0.36 (12) | +0.64 (11) | +0.50 (10) |
| 5m | EURUSD | +0.41 (18) | +0.31 (17) | +0.91 (12) | +0.80 (11) |
| 15m | XAUUSD | +0.71 (7) | +0.50 (6) | 0.00 (3) | 0.00 (3) |

**ICT+ (RB / hCHoCH / CISD), 5m, 2R:** Off −0.08 / +0.03 / −0.01 (XAUUSD / USTEC / EURUSD)। কোনো PD filter-এ ধারাবাহিক উন্নতি নেই (−0.12 থেকে +0.13)। 1m আর 15m-এও প্রায় 0।

**যা বোঝা গেল:**
- **1m chart-এ Unicorn: `HTF range` filter তিনটা symbol-এই খারাপ থেকে লাভে নিয়ে গেছে।** 1m-এ ব্যবহার করলে `pd_sig = HTF range` দিন।
- 5m-এ ফল মিশ্র: EURUSD আর USTEC ভালো হয়েছে, XAUUSD খারাপ হয়েছে। 5m-এ filter Off রাখাই ঠিক।
- `LTF leg` filter Unicorn-এ প্রায় কিছুই বদলায় না। Unicorn এমনিতেই MSS-এর পরের discount / premium-এ আসে।
- ICT+ signal অনেক বেশি (5m-এ ~500 টা আড়াই মাসে) আর গড়ে প্রায় 0R। PD filter এটা ঠিক করে না। ICT+ নিজে একা trade signal হিসেবে এখনো নির্ভরযোগ্য নয়।
- Sample ছোট, একই data-তে দেখা (in-sample)। প্রমাণ নয়, ইঙ্গিত।

## 7. যাচাই
- **সব PD feature off = v8.5.9:** আসল 5m XAUUSD / USTEC / EURUSD-এ (8000 bar) প্রতিটা draw / erase একই ক্রমে মিলেছে (32 336 / 32 141 / 31 233), Unicorn আর ICT+ signal একই।
- **Repaint নেই:** default + `pd_sig = Both`, পুরো data বনাম 9000 / 12000 bar-এ কাটা data, কাটার আগের সব Unicorn আর ICT+ signal হুবহু এক (3 symbol)।
- **Drawing সীমা:** `run_budget.py` (live tick সহ) সবচেয়ে খারাপ update 60, পরপর দুই call মিলিয়ে 99, যা v8.5.9-এর সমান, 0 টা সীমা পেরোনো। Realtime bar-এ engine আগেই ব্যস্ত থাকলে PD box পরের bar-এ আঁকা হয়।
- Indie scope checker: full আর compact দুটোতেই 0 issue।
- Exness-এ এখনো compile বা চালানো হয়নি।

## 8. Chart ছবি (indicator-এর আসল object, আসল 5m data)
- `tools/realdata/charts/pd_XAUUSD_5m.png`, `pd_USTEC_5m.png`, `pd_EURUSD_5m.png` (ডানে indicator-এর নিজের panel)।
- আবার বানাতে: `python -X utf8 tools/realdata/draw_pd.py XAUUSD,USTEC,EURUSD 300`
- Filter test আবার চালাতে: `python -X utf8 tools/realdata/pd_test.py filter 60,300,900` (parity: `parity 300`, repaint: `prefix 300`)

## 9. নতুন settings (তালিকার শেষে)
| Setting | Default |
|---|---|
| PD array: draw dealing range | `LTF + HTF` |
| PD array: panel matrix | on |
| PD array: Unicorn / ICT+ BUY only in discount, SELL only in premium | `Off` |
| PD array: leg PD % on Unicorn / ICT+ labels | on |
