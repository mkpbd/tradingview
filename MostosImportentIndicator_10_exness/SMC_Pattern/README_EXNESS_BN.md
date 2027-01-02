# SMC / ICT Suite v8.5.4 — Exness Terminal (Indie) · ২-ফাইল সংস্করণ

Source: `SMC_v8.5.4.txt` (Pine v6, 4250 লাইন)। পুরো কোড এক ফাইলে (4164 লাইন / 207KB) Exness-এ **"Execution timed out"** দেয় — কারণ কোডের আকার (খালি calc দিয়েও timeout হয়েছিল)। Liquidity P1 (155KB) Exness-এ চলে, তাই indicator দুই ভাগে:

| ফাইল | কী আঁকে | আকার |
|---|---|---|
| `SMC_v8.5.4_EXNESS_CORE.py` | Structure (BOS/CHoCH/CISD, major H/L), FVG, liquidity line (BSL/SSL/POOL/PDH/PDL/PWH/PWL/SESH/SESL), zone (OB/BRK/RCB/QM/RJB/KL…), **ICT Unicorn**, HTF tint + candle line, M64 trendline, মূল panel (ডান-উপরে) | 150KB |
| `SMC_v8.5.5_EXNESS_CORE.py` (**নতুন**, CORE-11) | v8.5.4 CORE-এর সব + **ICT Unicorn পুরো model chart-এ আঁকা** (নিচে দেখুন)। CORE-10-এর বদলে এটা লাগান — দুটো একসাথে নয় | 153KB |
| `SMC_v8.5.7_EXNESS_CORE_compact.py` (**নতুন**, CORE-13) — paste করুন; পড়ার জন্য `SMC_v8.5.7_EXNESS_CORE.py` | v8.5.5-এর সব + **ICT+**: Reclaimed Block / Hidden CHoCH / CISD → retest → confirm → BUY/SELL, confluence filter, ৩ signal mode, ১০ alert output। বিস্তারিত `CHANGELOG_v8.5.7_ICTPLUS_BN.md` | 132KB |
| `SMC_v8.5.13_EXNESS_CORE_compact.py` (**নতুন**, CORE-18) — paste করুন; পড়ার জন্য `SMC_v8.5.13_EXNESS_CORE.py` | v8.5.12-এর সব + CISD উঁচু timeframe-এ (1m → 15m, 5m → 1h, 15m → 4h), entry chart TF-এ। বিস্তারিত `CHANGELOG_v8.5.13_CISD_HTF_BN.md` | 152KB |
| `SMC_v8.5.12_EXNESS_CORE_compact.py` (CORE-17) — paste করুন; পড়ার জন্য `SMC_v8.5.12_EXNESS_CORE.py` | v8.5.11-এর সব + নতুন Rejection Block নিয়ম (raid → wick → CHoCH / BOS) + IDM line আর `IDM✕`। বিস্তারিত `CHANGELOG_v8.5.12_RJB_IDM_BN.md` | 150KB |
| `SMC_v8.5.11_EXNESS_CORE_compact.py` (CORE-16) — paste করুন; পড়ার জন্য `SMC_v8.5.11_EXNESS_CORE.py` | v8.5.10-এর সব, ভুল ঠিক করা: HTF PD filter আর `hpd`-এর উপর নির্ভর করে না, PD box হারায় না, panel-এর অকেজো ৩ row বাদ আর `Regime` ফেরত, ফাইল ছোট। বিস্তারিত `CHANGELOG_v8.5.11_FIX_BN.md` | 143KB |
| `SMC_v8.5.10_EXNESS_CORE_compact.py` (CORE-15) — paste করুন; পড়ার জন্য `SMC_v8.5.10_EXNESS_CORE.py` | v8.5.9-এর সব + **PD array**: chart-এ premium / EQ / discount / OTE (LTF leg) + HTF range, panel-এ buy / sell array matrix, Unicorn / ICT+ PD filter (default Off), label-এ PD %। বিস্তারিত `CHANGELOG_v8.5.10_PD_ARRAY_BN.md` | 152KB |
| `SMC_v8.5.9_EXNESS_CORE_compact.py` (**নতুন**, CORE-14) — paste করুন; পড়ার জন্য `SMC_v8.5.9_EXNESS_CORE.py` | v8.5.7-এর সব + **ICT Unicorn উঁচু TF-এ** (default HTF: 5m→1h, 15m→4h, 1m→15m), entry chart TF-এ; আসল XAUUSD/USTEC/EURUSD data-য় test। বিস্তারিত `CHANGELOG_v8.5.9_UNICORN_HTF_BN.md` | 140KB |
| `SMC_v8.5.4_EXNESS_SIGNALS.py` | Setup signal M01…M74 (`▲ M08 A9 · 2.4R`), ⏳ RETRACE / M74 limit, ✖ SL, entry/SL/TP1-3 line, signal panel (বাম-উপরে) | 3179 লাইন · 152KB |

SIGNALS-এর ভেতরে পুরো engine (L0–L7) চলে, কারণ score/gate/TP-র জন্য zone, liquidity, HTF সব লাগে। শুধু আঁকাটা বাদ।

## কিভাবে লাগাবেন
1. Exness Terminal → chart → **Indicators → Code editor (Indie)** → নতুন indicator → `CORE.py`-র সব লেখা paste → Save / Add to chart।
2. আবার নতুন indicator → `SIGNALS.py` paste → Add to chart।
3. **দুটোতে "Calculate from date" আর engine setting একই রাখুন** (swing length, FVG mode, HTF pairing, gate ইত্যাদি) — নাহলে দুই engine আলাদা structure দেখবে।
4. Line 2-এর `BUILD` stamp দেখে বুঝবেন editor-এ কোন version: `EXNESS-CORE-10` (v8.5.4) / `v8.5.5-EXNESS-CORE-11` (নতুন), `EXNESS-SIGNALS-7`।

## Panel (dashboard) দেখা না গেলে
- Exness table-কে সবসময় তার **উপরের-বাম কোণা** দিয়ে বসায় (va.BOTTOM / ha.RIGHT মানে না) — তাই আগের version-এ নিচের panel chart-এর বাইরে চলে যেত, শুধু প্রথম row দেখা যেত। এখন সব position উপরের-বাম কোণা দিয়ে হিসাব হয়।
- Default: CORE = **Bottom right**, SIGNALS = **Top left**।
- **Panel position** = Bottom right / Top right / Bottom left / Top left / **Custom X / Y**।
- Custom-এ **Panel X** (0 = বাম, 1 = ডান) আর **Panel Y** (0 = উপর, 1 = নিচ) দিয়ে panel-এর উপরের-বাম কোণা যেখানে খুশি বসান (যেমন X 0.40, Y 0.10)।
- Panel ডানে কেটে গেলে **Panel width estimate** বাড়ান। "Bottom …" নিলে নিচের row কাটা গেলে **Panel height estimate** বাড়ান (CORE 18 row ≈ 0.54, SIGNALS ≈ 0.32)।

## ICT Unicorn Model (CORE-9 zone · CORE-10 signal)
- **Bullish (BUY):** bearish OB → তারপর গুরুত্বপূর্ণ low / liquidity sweep → candle **close** OB-র উপরে → OB হয় bullish Breaker (BRK▲) → সেই উপরের move-এ তৈরি bullish FVG → **Unicorn = Breaker ∩ FVG** (শুধু মিলে যাওয়া অংশ)।
- **Bearish (SELL):** উল্টো — bullish OB, high sweep, close OB-র নিচে, BRK▼, bearish FVG, overlap।
- নতুন হিসাব কিছু নেই — আগের OB→BRK, sweep (POOL / PDH-PDL / PWH-PWL / SESH-SESL / IDM qualified), FVG engine-ই ব্যবহার। Sweep OB তৈরি হওয়ার **পরে** আর break-এর সর্বোচ্চ **N bar আগে** হতে হবে (setting **ICT Unicorn: liquidity sweep at most N bars…**, default 30)। FVG-র মাঝের candle = sweep bar থেকে break-এর পরের bar পর্যন্ত।
- Chart: সোনালি box `UNICORN▲ / UNICORN▼` (শুধু overlap অংশ, ডানে টানা) → price ঢুকলে `tapped` → close উল্টো দিকে বের হলে ধূসর `✖` (box সেখানে কাটা)। সর্বোচ্চ 12টা।
- Panel-এ নতুন row **Unicorn**: সর্বশেষ জীবিত zone (দিক · দাম · fresh/tapped · কত bar আগে)।
- বন্ধ করতে: **ICT Unicorn zones** = off — তখন CORE হুবহু CORE-8-এর মতো আঁকে (mock-এ মিলিয়ে দেখা)।
- **পুরো model আঁকা (v8.5.5 / CORE-11):** প্রতিটা Unicorn-এ সোনালি overlap box-এর সাথে আরও ৫টা জিনিস —
  1. `✕ SSL` (BUY) / `✕ BSL` (SELL) — যে low/high sweep হয়েছে সেই bar-এ, leg-এর সর্বনিম্ন low / সর্বোচ্চ high-এ (এটাই SL-এর ভিত্তি)।
  2. **Breaker box** (dashed, হালকা সোনালি) — আসল OB, তার bar থেকে যে candle close করে ভেঙেছে সেই bar পর্যন্ত।
  3. **FVG box** (dotted, সবুজ BUY / লাল SELL) — displacement-এর FVG, ৩ candle জুড়ে থেকে zone তৈরির bar পর্যন্ত।
  4. **Leg line** (dotted) — sweep বিন্দু থেকে breaker-এর ভাঙা কিনারা পর্যন্ত (displacement move)।
  5. **CE 50% line** (dotted) — overlap-এর মাঝখান, ডানে টানা; zone মরে গেলে (`✖`) সেখানে কাটা।
  - Zone মুছলে (৫০ bar পর / ১২টার বেশি হলে) সব অংশ একসাথে মোছে।
  - বন্ধ করতে: **ICT Unicorn: full model draw** = off → হুবহু CORE-10-এর মতো আঁকে (mock-এ ২০ seed-এ মিলিয়ে দেখা)।
  - Draw budget: mock-এ এক update-এ সর্বোচ্চ 56 change (সীমা 100)।
- **Signal (CORE-10, CORE-এ — SIGNALS ফাইল 153KB, সীমার কাছে):** জীবিত Unicorn zone-এ price ফিরে এলে
  - Entry (**ICT Unicorn entry**): `Close confirm` (default) = zone ছুঁয়ে দিক-মতো candle, close CE (50%)-এর ওপারে → entry = close। `Limit @ CE (50%)` = CE ছুঁলেই entry = CE।
  - SL = sweep থেকে breaker close পর্যন্ত leg-এর low (BUY) / high (SELL) ± 0.1 ATR।
  - TP1 = 1R, TP2 = 2R, TP3 = 3R — উল্টো দিকের liquidity 2R-এর বেশি দূরে থাকলে TP3 = সেই liquidity।
  - HTF gate (আগের `HTF bias gate` + PD gate): STRICT = বন্ধ, WARN = ধূসর label + ⚠।
  - এক zone-এ একবার, এক bar-এ একটা। Label `▲ UNICORN BUY · 3R` / `▼ UNICORN SELL`, entry (নীল) / SL (লাল) / TP (সবুজ) line 30 bar লম্বা, শেষ 5টা trade থাকে।
  - Panel row **Unicorn trade**: entry · SL · TP1/2/3 · অবস্থা (open / TP1 ✔ running / TP3 ✔ / ✖ SL / TP1 ✔ then SL)। একই bar-এ SL আর TP দুটো ছুঁলে SL ধরা হয় (সাবধানী)।
  - শুধু signal বন্ধ: **ICT Unicorn: BUY / SELL signal** = off।

## "exceeded the limit 100 of drawing changes per bar update" (CORE-6 / SIGNALS-5-এ ঠিক করা)
- Indie-র নিয়ম (docs): realtime-এ প্রতি tick-এ chart bar-এর শুরুর অবস্থায় **rollback** হয় — tick-এ আঁকা জিনিস পরের tick-এ মুছে যায়; শুধু **closed bar**-এ আঁকা জিনিস থাকে। আগের version-গুলো সব object শেষ bar-এ / tick-এ একসাথে আঁকত → 100-এর বেশি।
- এখন: zone / level / FVG / label / line যখন তৈরি বা বদলায় তখনই সেই closed bar-এ আঁকা হয় (history সহ, প্রতি bar-এ সাধারণত < 10 change)। Panel প্রতি tick-এ আবার আঁকা হয়।
- Indie-তে extend.right নেই → জীবিত zone / level / FVG / HTF line তৈরি হওয়ার সময় **ext_bars** (default 1000) bar ডান পর্যন্ত টানা থাকে; break / sweep / mitigate হলে সেখানে কেটে যায়।
- Mock পরীক্ষা (table cell সহ গুনে): এক call-এ সর্বোচ্চ CORE 37, SIGNALS 13।
- History-তে আঁকা হয় বলে "Execution timed out" এলে **Calculate from date** কাছে আনুন।
- SIGNALS-এর "returned value #0 … plot decorator" error-ও ঠিক করা (`@plot.background` আবার যোগ)।

## "Execution timed out" হলে
- আগে **CORE** একা দিন। চললে তারপর SIGNALS।
- "Calculate from date" কাছে আনুন (যেমন `2026-11-15`)। চললে পিছিয়ে দিন।
- CORE-এ **DIAGNOSTIC** setting আছে ("0 Nothing" = engine বন্ধ): "0"-তেও timeout হলে সমস্যা কোডের আকার, হিসাব না — তখন জানাবেন, আরও ছোট করব।
- Compile error এলে **ফাইলের নাম + line নম্বর + পুরো error text** পাঠান।

## যাচাই (এখানে যা করা হয়েছে)
- দুটো ফাইল Python syntax + pyflakes clean।
- Mock Indie runtime-এ পুরো P2 (এক ফাইলের full version) আর SIGNALS একই data-তে চালিয়ে তুলনা: 3 data set × 6 setting combo (IMMEDIATE/CONFIRMED/MSS, RETRACE, M10 CISD, Fixed-R, STRICT gate, All off, Crypto + Aggressive HTF + ZONE EDGE) = 18 run — **প্রতিটা signal-এর name / score / entry / SL / TP1-3 আর প্রতিটা signal label হুবহু এক (mismatch 0)**।
- CORE mock-এ error ছাড়া চলে (16-row panel)।
- **Exness-এ এখনো চালিয়ে দেখা হয়নি।** CORE-এর আকার (138KB) Liquidity P1 (155KB, চলে)-এর চেয়ে ছোট; SIGNALS 152KB — কাছাকাছি।

## SIGNALS থেকে যা বাদ (output-এ প্রভাব নেই)
- Setup note text (Pine-এ label tooltip ছিল; Indie-তে tooltip নেই, তাই কোথাও দেখাত না)।
- Zone/FVG/liquidity/structure drawing, legend, DIAGNOSTIC — এগুলো CORE-এ।
- Structure/sweep/CISD label — CORE-এ।

## পার্থক্য (Indie-র সীমাবদ্ধতা — আগের মতোই)
Alert নেই, label tooltip নেই, extend-right নেই (জীবিত object শেষ bar থেকে কয়েক bar ডানে টানা), HTF/D/W candle chart bar থেকে বানানো (Forex দিন = 17:00 New York; crypto হলে **Symbol type = Crypto / stocks** দুটো ফাইলেই)। Signal শুধু closed bar-এ।
