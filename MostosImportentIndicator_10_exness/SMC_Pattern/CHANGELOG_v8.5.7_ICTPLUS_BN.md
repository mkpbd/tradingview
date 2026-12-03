# SMC v8.5.7 CORE — ICT+ (Reclaimed Block · Hidden CHoCH · CISD)

**Exness-এ paste করুন:** `SMC_v8.5.7_EXNESS_CORE_compact.py` (**132 KB**)। এটা minified, পড়ার জন্য নয়।
**পড়তে বা পরিবর্তন করতে:** `SMC_v8.5.7_EXNESS_CORE.py` (180 KB)। দুটো একই program: AST মিলিয়ে দেখা হয়েছে, mock-এ output হুবহু এক।
**Build:** `tools/mk_ict_plus.py` (v8.5.5 → v8.5.7) → `tools/mk_compact.py SMC_v8.5.7_EXNESS_CORE.py`
**Version:** v8.5.6 নামটা আগে HP S&D build-এ ব্যবহার হয়েছিল (পরে মুছে ফেলা হয়েছে)। দুটো যাতে গুলিয়ে না যায় তাই এটা v8.5.7 / `CORE-13`। Indicator-এর নাম এখন `SMC v8.5.7 CORE EXNESS`।
**v8.5.5 ফাইল বদলানো হয়নি।** v8.5.7-এ ICT+ বন্ধ করলে (৩টা master switch off) chart-এ ঠিক v8.5.5-এর মতোই আঁকে (৬টা data set-এ mock-এ মিলিয়ে দেখা)।

> নোট: prompt-এ Pine-এর ভাষা ব্যবহার হয়েছে (alertcondition, request.security)। কিন্তু এই ফাইল Exness Terminal-এর **Indie** port, তাই সব কিছু Indie-তে করা হয়েছে। Alert আর MTF অংশে পার্থক্যগুলো দেখুন।

---

## 1. আগের indicator-এর গঠন (বিশ্লেষণ)
CORE প্রতিটা **বন্ধ (closed) bar-এ** layer ধরে ধরে হিসাব চালায়:

| Layer | কী করে | ICT+ এখান থেকে কী নেয় |
|---|---|---|
| L0 candle | pin, engulf, IFC, manipulation candle | confirmation candle (engulf / pin) |
| L2 FVG | ৩-candle gap, mitigation, `ft_new_bull_fvg` | Hidden CHoCH zone, FVG filter, displacement + FVG |
| L1 structure | swing, HH/HL/LH/LL, BOS, CHoCH (major + internal), weak BOS, **CISD** (leg-এর প্রথম candle-এর open, close দিয়ে নিশ্চিত), pullback `PB✓` | trend, CHoCH, CISD reference, pullback flag |
| L3 liquidity | BSL/SSL/**EQH/EQL POOL**/PDH/PDL/PWH/PWL/SESH/SESL, sweep / run | sweep bar (filter C), TP3-এর জন্য opposing liquidity |
| L4 zones | OB, BRK (breaker), **RCB (Reclaimed Block)**, QM, RJB, S/R, KL; touch flag `ft_at_demand/supply/support/resist` | RB zone, retest-এর reaction zone |
| L5 HTF | chart bar থেকে নিজের HTF candle বানায় (Conservative / Aggressive / Manual), HTF trend, HTF FVG, HTF sweep / manip / wick rejection | filter A |
| Gate | `HTF bias gate` (OFF / WARN / STRICT) + PD gate (discount / premium) | BUY/SELL-এ একই gate বসে |
| Unicorn | breaker ∩ FVG + নিজের signal | `uni_lines` (entry/SL/TP line) আবার ব্যবহার |

**Setup signal (M01…M74) থাকে SIGNALS ফাইলে**, যেটা 153 KB, মানে সীমার কাছে। তাই Unicorn-এর মতো ICT+-ও CORE-এ রাখা হয়েছে।

### কী আবার ব্যবহার হলো, কী নতুন
- **Reclaimed Block:** engine-এর `RCB` zone আগে থেকেই আছে। bull CHoCH হলে LL বানানো candle-টাকে zone ধরা হয়, তারপর 50% fib check (candle-এর high ≤ (LL + বর্তমান high)/2 = discount)। bear-এর ক্ষেত্রে উল্টো। **নতুন অংশ:** retest → confirmation → signal, invalidation, alert।
- **CISD:** engine আগে থেকেই leg-এর প্রথম bullish/bearish candle-এর open ধরে রাখে (`cisd_up_ref` / `cisd_dn_ref`)। **নতুন অংশ:** শর্ত যে আগে trend থাকতে হবে, impulsive leg-এর শর্ত, প্রতি leg-এ একবার, level line, retest → signal।
- **Hidden CHoCH:** পুরোপুরি নতুন। তবে engine-এর pullback flag আর FVG engine দিয়ে বানানো, নিজে আলাদা structure হিসাব করে না।

## 2. পরিবর্তিত / নতুন ফাইল
- নতুন: `SMC_v8.5.7_EXNESS_CORE.py`, `SMC_v8.5.7_EXNESS_CORE_compact.py`, `tools/mk_ict_plus.py`, এই CHANGELOG
- পরিবর্তিত: `tools/mock/indie/__init__.py` (mock-এ `plot.marker` যোগ করা, শুধু test-এর জন্য), `README_EXNESS_BN.md` (ফাইল তালিকা)
- `_9_ex_tirminal/SMC_Pattern/EXNESS_Indie/`-এ দুটো v8.5.7 ফাইল কপি করা হয়েছে

## 3. নতুন function (class `Main`)
| function | কাজ |
|---|---|
| `f_ix` | ICT+-এর মূল অংশ। প্রতি bar-এ: displacement মনে রাখা → RB / HC / CISD ধরা → HC break → retest → confirmation |
| `ix_fire` | filter, score, gate দেখে BUY / SELL, SL/TP, label, line, alert marker |
| `ix_flt` | ৫টা confluence শর্ত (HTF rejection, displacement, displacement+FVG, FVG, sweep) |
| `ix_new` / `ix_del` / `ix_end` | setup তৈরি / মোছা / শেষ (fired হলে কাটা, dead হলে ধূসর) |
| `ix_mark` | ছোট event label (`hCHoCH▲`, `CISD▼`, `↺`, `✖`), সর্বোচ্চ 30টা |
| `ix_track` | শেষ ICT+ trade-এর অবস্থা (SL / TP1–3) |
| `ix_note`, `ix_txt` | panel row **ICT+** |
| dataclass `IxS` | একটা setup (kind, side, zone, level, state, invalidation) |

## 4. Detection algorithm
প্রতিটা setup এই ধাপগুলো পার হয়: **ধরা পড়া → (শুধু HC: break) → retest (state ১→২) → confirmation candle → signal (state ৩)**। Invalidation হলে বা `Setup life` পার হলে setup dead (state ৪)। প্রতিটা structure থেকে **একবারই** signal হয়।

### 4.1 Reclaimed Block
1. Bearish structure-এ bull **CHoCH** হয় (LH / major high-এর উপরে close)। এটা engine-এর নিজের CHoCH logic।
2. Engine LL বানানো candle থেকে RCB zone বানায়, শুধু তখনই যখন candle-টা swing-এর 50%-এর নিচে (discount)। bear-এর ক্ষেত্রে HH candle আর 50%-এর উপরে (premium)।
3. ICT+ এই নতুন RCB zone ধরে (একই zone দুবার নয়: `zone bar × side` key) → alert **Bullish / Bearish Reclaimed Block**।
4. Retest = পরের কোনো bar-এ price zone-এ ঢোকে (bull: low ≤ top)।
5. Retest-এর পর ৩ bar-এর মধ্যে confirmation candle হলে → **BUY** (bear-এ SELL)।
6. Invalidation = zone-এর ওপারে close (বা `Wick` বেছে নিলে wick)। তখন `✖`।

Zone-এর ছবি, label, ডানে টানা, দুবার না আঁকা: সব engine-এর RCB-ই করে (setting `Reclaimed`, `ext_bars`)। Candle-এর রং দেখে zone ঠিক করা হয় না, CHoCH + fib দিয়ে হয়।

### 4.2 Hidden CHoCH (CHoCH-এর আগেই আগাম সতর্কতা)
উদাহরণ: bullish trend → hidden **bearish** CHoCH
1. Engine-এর trend `BULLISH`।
2. Impulsive up move নতুন high বানায় → তারপর **pullback**: engine-এর `PB✓` flag, মানে নতুন-high candle-এর low ভেঙেছে।
3. Pullback-এর পরের up move-এ **প্রথম bullish FVG** তৈরি হয়।
4. সেই FVG-র **প্রথম candle** (candle-1, যার high দিয়ে FVG-র নিচের দাগ হয়) = detection zone। লাল dashed box, ডানে টানা। নতুন pullback + FVG এলে পুরনো, এখনো না-ভাঙা zone-এর জায়গা নেয়।
5. Candle-1-এর **low-এর নিচে close**, যখন trend তখনো BULLISH আর close এখনো major low-এর **উপরে** (মানে সাধারণ CHoCH এখনো হয়নি) → **hCHoCH▼** (লাল label + break level line)। Alert **Hidden Bearish CHoCH**।
6. সেই bar-এ সাধারণ CHoCH হলে, trend বদলে গেলে, বা `Setup life × 3` bar-এ break না হলে → zone dead (ধূসর)।
7. Retest = price ফিরে আসে zone-এ (high ≥ zone bottom), অথবা bearish FVG / supply OB / resistance-এ।
8. Bearish confirmation → **SELL**। SL = zone candle থেকে break পর্যন্ত leg-এর high + 0.1 ATR।

সাধারণ CHoCH থেকে আলাদা দেখায়: ছোট হাতের `hCHoCH`, ছোট font, dashed zone। এটা শুধু আগাম সতর্কতা, trend নিশ্চিত বদলেছে এমন নয়।

### 4.3 CISD
উদাহরণ: bearish CISD
1. Bar-এর শুরুতে trend `BULLISH`।
2. শেষ bullish delivery leg = নতুন high বানানো bullish candle-এর সারি। Engine প্রথম bullish candle-এর **open** রাখে।
3. **নতুন:** leg অন্তত `CISD: impulsive delivery leg` × ATR লম্বা হতে হবে (default 1.5)। নাহলে trend-এর প্রতিটা ছোট pullback-ই CISD হয়ে যায় (mock-এ প্রথম build-এ তাই হচ্ছিল)।
4. সেই open-এর নিচে **candle close** → **CISD▼** label + লাল dotted reference level (চাইলে `require CLOSE` off করে wick দিয়েও)। একই leg থেকে দ্বিতীয়বার নয় (leg-এর reference bar দিয়ে চেনা হয়)।
5. Retest = price ফিরে আসে CISD level-এ, অথবা bearish FVG / supply OB / breaker / resistance zone-এ।
6. Bearish confirmation → **SELL**। SL = leg-এর high + 0.1 ATR। Invalidation = leg-এর high-এর ওপারে close।

Engine-এর নিজের `CISD▼★` structure label আগের মতোই থাকে। ICT+-এর CISD আলাদা setup, তার নিজের শর্ত আছে।

## 5. BUY / SELL confirmation logic
- **Confirmation candle** (`[ICT+] Confirmation after retest`):
  - `Direction candle` (default): BUY-এর জন্য close > open।
  - `Strong candle`: bullish engulf, বা pin, বা আগের bar-এর high-এর উপরে close।
- Retest হওয়ার পর **৩ bar** সময় থাকে। তার মধ্যে না এলে setup আবার retest-এর অপেক্ষায় ফিরে যায়।
- **Gate:** আগের `HTF bias gate` আর PD gate। `STRICT` হলে signal বন্ধ। `WARN` হলে ধূসর label আর ⚠। Gate বা filter আটকালে setup নষ্ট হয় না, পরের confirmation-এ আবার চেষ্টা করে।
- **Filter** (on থাকলে **বাধ্যতামূলক**, default সব off):
  - A HTF rejection = শেষ HTF candle-এ wick rejection, HTF sweep, HTF manipulation candle, বা price HTF FVG-র ভেতরে
  - B displacement = শেষ `Filter look-back` bar-এ (default 15) শক্ত BOS, বা চওড়া body-র candle যেটা FVG রেখে গেছে
  - FVG = এখন FVG-তে আছে, বা শেষ ৩ bar-এ একই দিকের নতুন FVG
  - C sweep = শেষ `Filter look-back` bar-এ SSL/BSL/EQL/EQH POOL/PDL… sweep
- **Score (✓)** = একই দিকের কয়টা concept সক্রিয় (RB / HC / CISD) + কয়টা শর্ত পূরণ (A, B, displacement+FVG একসাথে হলে বাড়তি +1, FVG, C)। Filter বন্ধ থাকলেও শর্তটা score-এ গোনা হয়।
- **Signal mode:**
  - `Individual`: প্রতিটা concept-এর নিজের label, যেমন `▲ RB BUY · 2✓ · 3R`। একই bar-এ দুটো concept হলে `hCHoCH+CISD`।
  - `Confluence`: শুধু score ≥ `Minimum confluence` (default 3) হলে `★ ICT BUY · RB+CISD · 4✓ · 3R`। কম হলে signal হয় না, setup অপেক্ষা করে।
  - `Combined` (default): concept label দেখায়, confluence পূরণ হলে সামনে ★ বসে (`★ CISD SELL · 5✓ · 3R`)। দুটো আলাদা label নয়, তাতে chart ভিড় হয় না।
- **Trade:** entry = confirmation candle-এর close। TP1 1R, TP2 2R, TP3 3R। উল্টো দিকের liquidity 2R-এর বেশি দূরে থাকলে TP3 = সেই liquidity। Entry/SL/TP line 30 bar লম্বা (Unicorn-এর line function)। Panel row **ICT+** দেখায় শেষ trade (open / TP1 ✔ running / TP3 ✔ / ✖ SL)। Trade না থাকলে শেষ event দেখায়।
- একই bar-এ একই দিকে একটার বেশি signal হয় না।

## 6. নতুন setting (সব `[ICT+]` দিয়ে শুরু, তালিকার শেষে)
Indie-র param-এ group নেই, তাই title-এর শুরুতে `[ICT+]` লেখা।

| Setting | Default | prompt-এর কোন অংশ |
|---|---|---|
| Reclaimed Block: BUY / SELL | on | RB Enable |
| Hidden CHoCH | on | HC Enable |
| Hidden CHoCH: show detection zone | on | HC Show zone |
| CISD in an established trend | on | CISD Enable |
| CISD: show reference level | on | CISD Show level |
| CISD: require candle CLOSE | on | Require close |
| CISD: impulsive leg ≥ N × ATR | 1.5 | (নতুন, noise কমাতে) |
| Invalidation: Close / Wick | Close | RB Invalidation method (তিনটে concept-এই খাটে) |
| Confirmation after retest | Direction candle | HC confirmation mode (সবার জন্য) |
| Setup life (bars) | 40 | — |
| Event labels | on | RB/HC/CISD Show labels |
| Retest marks ↺ | on | Show retest |
| Filter: HTF rejection / displacement / FVG / sweep | সব off | Confluence settings |
| Filter look-back | 15 | — |
| Minimum confluence for ★ | 3 | Minimum confluence |
| Signal mode | Combined | Individual / Confluence / Combined |
| BUY / SELL labels | on | Labels |
| Entry / SL / TP lines | on | — |
| Alert outputs | on | Alert enable |

RB zone দেখানো / লুকানো = আগের `Reclaimed` setting। Zone কতদূর ডানে টানা = আগের `ext_bars`। Zone-এর রং = indicator-এর সবুজ / লাল palette। **রঙের আলাদা setting দেওয়া যায়নি**, কারণ এই port-এ রঙের param নেই।

**বদলানো default (লিখে রাখা হলো):** `Panel height estimate` 0.54 → **0.57**, কারণ panel-এ নতুন row **ICT+** যোগ হয়েছে। Panel "Bottom" জায়গায় থাকলে এটা না বাড়ালে নিচের row কেটে যেত। বাকি কোনো পুরনো default বা পুরনো signal logic বদলানো হয়নি।

## 7. Alert
Indie-তে `alertcondition()` নেই। তাই **১০টা লুকানো `plot.marker` output** (style NONE, chart-এ কিছু দেখায় না)। Event হলে মান = সেই bar-এর close, না হলে NaN:

`ICT+ Bullish Reclaimed Block` · `Bearish Reclaimed Block` · `Hidden Bullish CHoCH` · `Hidden Bearish CHoCH` · `Bullish CISD` · `Bearish CISD` · `Confirmed BUY` · `Confirmed SELL` · `Combined Bullish Confluence` · `Combined Bearish Confluence`

- শুধু বন্ধ bar-এ আর প্রতি event-এ একবার। Live tick-এ সব NaN, তাই এক candle-এ একই alert দুবার হয় না।
- Exness-এ এই output দিয়ে alert বানানো যায় কিনা **নিশ্চিত নয়**। TakeProfit/Indie-তে plot value দিয়ে alert হয়, Exness-এ দেখে নিতে হবে।
- "Repeated alert" option দেওয়া হয়নি। সবসময় একবার।

## 8. Multi-timeframe
- HTF = আগের CORE-এর HTF pairing: `Conservative` (5m→1h, 15m→4h), `Aggressive` (5m→30m), `Manual`। HTF candle chart bar থেকেই বানানো হয় আর **শুধু বন্ধ HTF candle** ব্যবহার হয় (`h_o1..h_c1`)। তাই lookahead নেই।
- Confirmation timeframe = chart-এর timeframe। প্রস্তাবিত workflow: 4H trend → 1H HTF rejection → 15M structure/sweep → 5M-এ ICT+ (chart 5m + HTF Conservative = 1h)।
- আলাদা "confirmation timeframe" (যেমন 1M refinement) দেওয়া হয়নি। Indie-তে দ্বিতীয় timeframe-এর data এই file-এ আনা হয়নি, Exness-এ খরচ / timeout-এর ঝুঁকি আছে।

## 9. Non-repaint যাচাই (mock runtime)
- Engine শুধু **closed bar**-এ চলে। Live tick-এ হিসাব হয় না, শুধু panel আঁকা হয়।
- **Prefix test:** একই data পুরোটা (2500 bar) চালিয়ে, আর প্রথম 1700 / 2100 bar পর্যন্ত চালিয়ে মেলানো হয়েছে। Cut-এর আগের সব alert event আর সব ICT+ label **হুবহু এক** (৩ seed × ২ cut)। মানে কোনো signal ভবিষ্যতের candle দেখে না, পরে সরেও না।
- HTF শুধু বন্ধ HTF candle থেকে আসে।
- নতুন zone আর নিশ্চিত signal আলাদা দেখায়: HC zone dashed box, retest `↺`, নিশ্চিত signal-এ `▲ … BUY`।

## 10. Regression test (mock)
| Test | ফল |
|---|---|
| ICT+ off (৩ switch off, dash_h 0.54) বনাম v8.5.5, ৬ data set (random + impulse) | সব drawing **হুবহু এক**, alert output সব NaN |
| ICT+ on, ১২ impulse data set × 2500 bar | RB, HC, CISD, BUY, SELL, confluence: সব event ঘটে; প্রতি 2500 bar-এ গড়ে ~70 signal (synthetic data-য় প্রায় প্রতি 30 bar-এ impulse জোর করে বসানো, আসল chart-এ কম হওয়ার কথা) |
| Mode check: Confluence (≥4) সব label ★ আর score ≥ 4 · Individual-এ ★ নেই · সব filter on (৪ data-য় 4 signal) · wick/strong · RB only · HC only | 0 error |
| প্রতিটা fired setup-এর আগে retest হয়েছে, একবারই fire | 0 error |
| Exness 100-change সীমা, live tick সহ (`tools/run_budget.py`) | প্রতি update-এ সর্বোচ্চ 60 (v8.5.5-এ 56), সীমার উপরে 0 run |
| Indie block-scope checker | 0 issue |
| Compact ফাইল বনাম full | AST এক, mock-এ draw আর output এক |

BOS, CHoCH, OB, FVG, liquidity/EQH/EQL, PD, Unicorn, panel, পুরনো label: ICT+ off করলে সব v8.5.5-এর মতোই (উপরের parity test)। ICT+ on থাকলেও engine-এর কোনো state বদলায় না। ICT+ শুধু পড়ে, নিজের list-এ লেখে।

prompt-এর ১৪টা test scenario আলাদা আলাদা হাতে বানানো data দিয়ে চালানো **হয়নি**। Random + impulse data-য় সব event type ঘটেছে, প্রতিটা ধরণ গুনে দেখা হয়েছে। "একই setup বিভিন্ন timeframe-এ" mock-এ test করা যায় না।

## 11. সীমাবদ্ধতা / বাকি কাজ
1. **Exness-এ এখনো compile বা চালানো হয়নি।** সব test mock runtime-এ।
2. Alert output Exness-এ alert দিতে পারে কিনা অজানা (অংশ ৭)।
3. HTF **OB / supply-demand zone** থেকে rejection নেই (CORE-এর HTF-এ OB হিসাব হয় না)। Filter A = HTF FVG + HTF wick rejection + HTF sweep + manip।
4. Hidden CHoCH-এর কোনো একক "সরকারি" সংজ্ঞা নেই। এখানে নেওয়া হয়েছে: pullback-এর পরের প্রথম FVG-র candle-1, তার ওপারে close, সাধারণ CHoCH-এর আগে। অন্য শিক্ষকের নিয়ম আলাদা হতে পারে।
5. Reclaimed Block-এর 50% fib check engine-এ সবসময় on (`rcb_fib`)। আলাদা setting নেই।
6. Signal সংখ্যা বেশি মনে হলে: `Signal mode = Confluence`, `Minimum confluence` 4, বা কোনো filter on।
7. রঙের setting নেই (অংশ ৬)।
8. Paste ফাইল 132 KB। Liquidity P1 (155 KB) Exness-এ চলে, তাই ঠিক থাকার কথা। তবু "Execution timed out" হলে `Calculate from date` আরো পরের তারিখে দিন।
