# SMC / ICT Suite v8.5.4 — Exness Terminal (Indie) · ২-ফাইল সংস্করণ

Source: `SMC_v8.5.4.txt` (Pine v6, 4250 লাইন)। পুরো কোড এক ফাইলে (4164 লাইন / 207KB) Exness-এ **"Execution timed out"** দেয় — কারণ কোডের আকার (খালি calc দিয়েও timeout হয়েছিল)। Liquidity P1 (155KB) Exness-এ চলে, তাই indicator দুই ভাগে:

| ফাইল | কী আঁকে | আকার |
|---|---|---|
| `SMC_v8.5.4_EXNESS_CORE.py` | Structure (BOS/CHoCH/CISD, major H/L), FVG, liquidity line (BSL/SSL/POOL/PDH/PDL/PWH/PWL/SESH/SESL), zone (OB/BRK/RCB/QM/RJB/KL…), HTF tint + candle line, M64 trendline, মূল panel (ডান-উপরে) | 2969 লাইন · 138KB |
| `SMC_v8.5.4_EXNESS_SIGNALS.py` | Setup signal M01…M74 (`▲ M08 A9 · 2.4R`), ⏳ RETRACE / M74 limit, ✖ SL, entry/SL/TP1-3 line, signal panel (বাম-উপরে) | 3179 লাইন · 152KB |

SIGNALS-এর ভেতরে পুরো engine (L0–L7) চলে, কারণ score/gate/TP-র জন্য zone, liquidity, HTF সব লাগে। শুধু আঁকাটা বাদ।

## কিভাবে লাগাবেন
1. Exness Terminal → chart → **Indicators → Code editor (Indie)** → নতুন indicator → `CORE.py`-র সব লেখা paste → Save / Add to chart।
2. আবার নতুন indicator → `SIGNALS.py` paste → Add to chart।
3. **দুটোতে "Calculate from date" আর engine setting একই রাখুন** (swing length, FVG mode, HTF pairing, gate ইত্যাদি) — নাহলে দুই engine আলাদা structure দেখবে।
4. Line 2-এর `BUILD` stamp দেখে বুঝবেন editor-এ কোন version: `EXNESS-CORE-7`, `EXNESS-SIGNALS-6`।

## Panel (dashboard) দেখা না গেলে
- Exness table-কে সবসময় তার **উপরের-বাম কোণা** দিয়ে বসায় (va.BOTTOM / ha.RIGHT মানে না) — তাই আগের version-এ নিচের panel chart-এর বাইরে চলে যেত, শুধু প্রথম row দেখা যেত। এখন সব position উপরের-বাম কোণা দিয়ে হিসাব হয়।
- Default: CORE = **Bottom right**, SIGNALS = **Top left**।
- **Panel position** = Bottom right / Top right / Bottom left / Top left / **Custom X / Y**।
- Custom-এ **Panel X** (0 = বাম, 1 = ডান) আর **Panel Y** (0 = উপর, 1 = নিচ) দিয়ে panel-এর উপরের-বাম কোণা যেখানে খুশি বসান (যেমন X 0.40, Y 0.10)।
- Panel ডানে কেটে গেলে **Panel width estimate** বাড়ান। "Bottom …" নিলে নিচের row কাটা গেলে **Panel height estimate** বাড়ান (CORE 16 row ≈ 0.50, SIGNALS ≈ 0.32)।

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
