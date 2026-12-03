# Liquidity v3.8.9 — High Probability Supply & Demand

**Exness-এ paste করুন:** `liqudity_trap_trading.v3.8.9_compact.py` (**143 KB**) — minified, পড়ার জন্য নয়।
**পড়া / পরিবর্তনের জন্য:** `liqudity_trap_trading.v3.8.9.py` (188 KB)। দুটো একই program (AST মিলিয়ে দেখা, mock output হুবহু এক)।
**Build:** `tools/mk_hpsd.py` (v3.8.8 → v3.8.9) → `tools/mk_compact.py` (default এখন v3.8.9; অন্য ফাইল দিতে `python tools/mk_compact.py X.py`)
**v3.8.8 ফাইল অপরিবর্তিত।** Dual Trap সহ আগের সব feature আগের মতোই।

> নোট: prompt-এ Pine v6 লেখা, কিন্তু এই ফাইল Exness Terminal-এর **Indie** port, তাই module Indie-তে। Indie-তে `alertcondition()` নেই (Alerts অংশ দেখুন)।

---

## 1. নতুন code কী পড়ে (existing engine থেকে, কিছু বদলায় না)
Liquidity-র zone engine আগেই এই strategy-র মূল শর্ত মেনে zone বানায়:
- **SD zone** = শক্ত displacement candle যেটা **FVG** রেখে গেছে (`bull_fvg and disp_up`)
- **OB zone** = সেই displacement-এর ঠিক আগের বিপরীত রঙের **base candle** (`Order blocks` on থাকলে)
- displacement একই bar-এ swing high/low ভাঙলে engine নিজেই "HP" ধরে → এখানে সেটা **BOS**

HP module নতুন zone আবিষ্কার করে না। যে bar-এ engine নতুন OB বানায় সেটা নেয় (OB না থাকলে SD zone), তারপর quality score → 50% rule → confirmation → signal।
Engine-এর এই মানগুলো পড়া হয়: zone top/bottom, `tests` (touch সংখ্যা), zone flip / মুছে যাওয়া, BSL/SSL sweep bar, pin / engulfing, BOS / CHoCH (internal সহ), নতুন FVG, HTF bias gate, `SL pad`, `RR`, nearest resistance / support।

**শর্ত:** `Supply / demand zones` on থাকতে হবে (OB চাইলে `Order blocks`-ও)। zone display off থাকলে HP-ও কিছু পায় না।

## 2. Quality score (০–৬)
| +1 | শর্ত |
|---|---|
| Displacement | displacement candle-এর body ≥ `Displacement sensitivity` × ATR (default 1.5) |
| FVG | সবসময় (engine-এর zone FVG ছাড়া তৈরি হয় না) |
| BOS | displacement একই সময়ে swing high/low ভেঙেছে |
| Fresh | zone এখনো একবারও touch হয়নি |
| Liquidity context | zone তৈরির আগে কাছাকাছি sweep, বা zone-এর সামনের liquidity পরে sweep হয়েছে |
| STRONG | near-miss sweep: দাম আগে zone-এর ০.৫ ATR-এর মধ্যে এসে না ছুঁয়ে ≥ ১ ATR ফিরে গিয়েছিল, পরে সেই low/high sweep করেছে (prompt-এর "Strong setup") |

Zone **দেখানো হয়** যখন score ≥ `Min quality score` (default 4) আর `BOS filter` on থাকলে BOS আছে। নিচে থাকলে আঁকা হয় না, signal দেয় না।

## 3. 50% rule আর signal
1. **Demand:** low ≤ zone-এর মাঝ (top+bottom)/2 → "50% ✓ · wait confirm"। তার আগের কোনো bullish candle গোনা হয় না। (`50% mitigation rule` off → প্রথম touch-ই যথেষ্ট।)
2. ৫০% ছোঁয়ার পর **১০ bar-এর মধ্যে** confirmation, দাম zone-এর কাছে থাকতে হবে (low ≤ top + 0.5 ATR)।
3. Confirmation (নির্বাচিতগুলোর **যেকোনো একটা**, `All selected` হলে **সবগুলো**):
   pin bar · engulfing · rejection candle (wick ≥ range-এর ৫০% + candle-এর রঙ ঠিক দিকে) · BOS / CHoCH (internal / external) · নতুন FVG।
   `Reversal confirmation required` off → ৫০% ছোঁয়ার bar-এই signal।
4. `Liquidity sweep filter` on → zone-এর সামনের swing liquidity (`Swing length`, default 3) / engine-এর SSL-BSL sweep / near-miss sweep **entry-র আগে** হতে হবে।
5. HTF bias gate existing নিয়মে (Dual Trap-এর মতোই `bias_ok`)।
6. বাতিল: close zone-এর ওপারে, engine zone flip/মুছে দিলে, `Freshness` (default 150 bar) পার, touch > `Max zone touches` (default 2), বা ১০ bar-এ confirmation না আসা।

**Supply** একদম উল্টো।

**Plan:** Entry = signal close · SL = zone-এর দূর প্রান্ত (বা signal bar-এর extreme) ∓ `SL pad` × ATR · TP1 1R · TP2 = existing `RR` · TP3 3R (বা RR+1), অথবা তার বেশি দূরে থাকলে নিকটতম resistance / support।

## 4. Chart-এ
- **HP zone box** (নিজের, ভরাট রঙ ২০%, গাঢ় border): zone confirmed হলে ডান দিকে লম্বা করে আঁকা; zone শেষ হলে সেখানে কেটে হালকা হয়ে যায়। Setting `[HP S&D] Show HP zone box`।
- **Engine-এর সব supply / demand zone এখন স্পষ্ট** (fill ১২–১৮%, border ৬০–৮৫%)। আগে Pine-এর মতো fill ছিল মাত্র ৪–৭% → Exness chart-এ প্রায় দেখা যেত না। পুরনো হালকা look চাইলে `Supply / demand zones: clear fill` = off।
- **HP▲ DEMAND / HP▼ SUPPLY Q5 · status** caption + dashed 50% midpoint line
- Status: `wait 50%` → `50% ✓ · wait confirm` → `BUY ✓` / `SELL ✓`, অথবা `✖ invalid` / `no confirm` / `stale` / `spent` (line সেখানে কেটে যায়)
- Signal label: `▲ HP BUY STRONG Q5` + `E … SL …` + `TP2 xR` (sweep থাকলে `+SWEEP`, near-miss হলে `STRONG`)
- ✕ = sweep হওয়ার জায়গা
- Entry / SL / TP: ৫টা ছোট line (একই ৫টা line বারবার ব্যবহার — শুধু শেষ signal-এর)
- Panel row **HP S&D**: `D Q5 50% ✓ · wait confirm · S Q4 wait 50% · last BUY @ 2651.20 Q5`
- একসাথে সর্বোচ্চ ৮টা HP zone মনে রাখা হয় (পুরোনোটা বাদ যায়)

## 5. Settings (সব শেষে, Dual Trap-এর পরে, `[HP S&D]` দিয়ে শুরু)
| Setting | Default |
|---|---|
| enable | on |
| Supply zones / Demand zones | on / on |
| FVG / imbalance filter | on (engine-এর zone সবসময় FVG-সহ, তাই শুধু তথ্য) |
| BOS confirmation filter | on |
| 50% mitigation rule | on |
| Liquidity sweep filter | off |
| Reversal confirmation required | on |
| Swing length (liquidity in front of zone) | 3 |
| Displacement sensitivity (ATR x) | 1.5 |
| Freshness (bars) | 150 |
| Max zone touches | 2 |
| Min quality score (of 6) | 4 |
| Confirmation: any / all | Any selected |
| Confirm: pin / engulfing / rejection / BOS-CHoCH / new FVG | on / on / on / off / off |
| Show zone 50% midpoint + status | on |
| Show entry / SL / TP | on |
| Show HP zone box (filled area) | on |
| Supply / demand zones: clear fill (setting তালিকার একদম শেষে, `[HP S&D]` ছাড়া) | on |

Indie-র setting-এ group নেই, তাই নামের আগে `[HP S&D]`। পুরনো কোনো setting-এর নাম বা default বদলানো হয়নি; existing "Zone 50%" signal-ও আগের মতো।

## 6. Alerts
Indie-তে `alertcondition()` নেই। ৮টা **অদৃশ্য** plot output (style NONE), Dual Trap-এর ৪টার পরে — শুধু ঘটনার bar-এ মান থাকে:

| Output | মান |
|---|---|
| HP S&D: new supply zone / new demand zone | zone-এর 50% দাম |
| HP S&D: supply 50% mitigated / demand 50% mitigated | zone-এর 50% দাম |
| HP S&D: bearish sweep + supply confirmation / bullish sweep + demand confirmation | entry |
| HP S&D: confirmed SELL / confirmed BUY | entry |

TakeProfit-এ custom-indicator alert এই output-এ দেওয়া যায়; **Exness Terminal দেয় কিনা যাচাই হয়নি।**

## 7. Non-repaint
- Engine শুধু closed bar-এ চলে; tick-এ হিসাব হয় না।
- Swing pivot confirm হয় `Swing length` bar পরে; কোনো signal পেছনের bar-এ বসে না।
- Mock test: data-র প্রথম অংশে চালালে সেই অংশের প্রতিটা HP ঘটনা পুরো run-এর সঙ্গে হুবহু মেলে।

## 8. Test (mock Indie runtime, Exness-এ নয়)
- **HP off → v3.8.8-এর সঙ্গে হুবহু এক** (প্রতিটা draw/erase + ১৬টা output, ৪ data set × ২৫০০ bar)।
- **HP on → পুরনো সব drawing একই ক্রমে আছে, পুরনো ১৬ output অপরিবর্তিত** (panel table বাদে, যেখানে নতুন row), ৮ data set × ৩০০০ bar।
- নিয়ম যাচাই: প্রতিটা BUY/SELL-এর আগে ১০ bar-এর মধ্যে 50% ঘটনা; sweep alert শুধু signal bar-এ; `Liquidity sweep filter` on হলে প্রতিটা signal-এ sweep; pin-only হলে signal candle সত্যিই pin। ভুল ০।
- Option-এর প্রভাব: confirmation off / `Min quality` 3 → বেশি signal; `All selected` → প্রায় ০।
- ৮ set-এ: ৩৬৭ HP zone, ২৫৪ বার 50% mitigation, ৯৪ signal (৩৯ SELL, ৫৫ BUY)।
- প্রতি update-এ সর্বোচ্চ draw change ৯০ (limit ১০০; v3.8.8 নিজে ৭০–৮১ পর্যন্ত)।
- compact = full (draw + output হুবহু)।

## 9. সীমাবদ্ধতা
1. **Exness-এ compile / load করা হয়নি।** 141 KB compact ফাইল দিন; timeout হলে `Calculate from date` কাছে আনুন।
2. Draw budget টানটান (৯০/১০০)। "too many drawings" জাতীয় error এলে `Show zone 50% midpoint + status` off করুন, জানালে কমিয়ে দেব।
3. HP zone = শুধু engine-এর OB / SD (RB, IFVG, flip zone গোনা হয় না)।
4. HP signal existing trade tracker / verdict-এ যায় না; আলাদা label আর panel row।
5. style NONE marker Exness সাপোর্ট করে কিনা দেখতে হবে (compile error এলে জানান, CIRCLE করে দেব)।

## 10. ঠিক করা (2026-12-03)
1. Compile error `Unknown symbol nsw` — Indie-তে `if/else`-এর ভেতরে প্রথম বানানো variable block শেষে মরে যায়; `hit` / `nsw` আগে থেকে declare করা হয়েছে। Checker: `tools/indie_scope_chk.py`।
2. Chart-এ supply / demand zone দেখা যাচ্ছিল না — fill খুব হালকা ছিল (৪–৭%) আর HP zone-এর নিজের box ছিল না। এখন HP box + স্পষ্ট zone fill (উপরে §4)।
