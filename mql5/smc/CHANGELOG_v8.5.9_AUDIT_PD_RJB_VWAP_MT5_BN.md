# SMC v8.5.9 MT5 — full audit fix + PD array + Rejection Block + VWAP

তারিখ: 2027-01-01 · ফাইল: `smc/SMC_v8.5.9_MT5.mq5` (v8.5.8 অপরিবর্তিত) · compile: 0 error / 0 warning

## 0. আগে এটা পড়ুন

- এই version-এ **M BUY / SELL v8.5.8-এর মতো হুবহু এক নয়**। প্রায় ৬০টা bug ঠিক হয়েছে আর Rejection Block-এর rule নতুন, তাই signal অনেকটাই বদলেছে: ৯টা chart-এ v8.5.8-এর প্রায় ৫৬% M signal একই bar-এ আছে; এখনকার signal-এর প্রায় ৩৮% ওই bar-এ আগে ছিল না। একই bar-এ থাকা signal-এরও কিছুর SL / TP / score বদলেছে।
- ICT+ signal-এর সংখ্যা ও bar default mode-এ এক আছে; প্রায় ৩%-এর SL / TP, প্রায় ১%-এর ⚠ আর প্রায় ২%-এর ★ বদলেছে। Confluence mode-এ সংখ্যা সামান্য আলাদা।
- Chart থেকে v8.5.8 সরিয়ে v8.5.9 লাগান; দুটো একসাথে থাকলে drawing ও alert দুবার আসে।
- Bug fix মানে **ভুল সংশোধন, লাভ বাড়া নয়**। ৯টা chart-এর ১১ মাসের data-তে গড় ফল আগের মতোই: প্রায় শূন্য (spread বাদ দেওয়ার আগে)।
- PD array, নতুন Rejection Block আর VWAP: **কোনোটার প্রমাণিত edge নেই**। এগুলো chart পড়ার সাহায্য, signal নয়।
- আসল chart-এ দেখা হয়নি। Strategy Tester-এ repaint test PASS করেছে (XAUUSD M5, নিচে section 7)।

## 1. VWAP (নতুন, group 26)

| Input | Default | কাজ |
|---|---|---|
| `i_vw` | Server day | Off / Server day / New York 09:30 / Week |
| `i_vwCol`, `i_vwW`, `i_vwSty` | হলুদ, 2, solid | line-এর color, width (1–5), style |
| `i_vwBand` | off | 1 SD band |
| `i_vwBCol`, `i_vwBW`, `i_vwBSty` | হলুদ, 1, dot | band-এর color, width, style |
| `i_vwLbl`, `i_vwFs` | on, 8 | line-এর পাশে লেখা ও তার size |

- MT5-এ dash / dot style শুধু width 1-এ কাজ করে। Width 2+ দিলে line solid হয়।
- প্রতিটা period-এর প্রথম 30 মিনিট (অন্তত প্রথম bar) line ফাঁকা থাকে। H1-এর উপরের chart-এ line নেই। New York 09:30 line শুধু M1–M30-এ (M4, M12, M20 বাদে), আর 17:00 NY-তে শেষ হয়।
- Volume = broker-এর **tick volume**, exchange volume নয়।
- **VWAP কোনো signal, score বা alert-এ ব্যবহার হয় না।** কারণ পরীক্ষার ফল (XAUUSD, USTEC, EURUSD · M1 + M5 · 2026 · spread ধরে):
  - ১১৬টা VWAP পরীক্ষা Jan–Jul data-তে; বাছাই করা ৫টা rule (একটা তুলনার জন্য, VWAP নয়) Aug–Dec data-তে: একটাও পাস করেনি।
  - Default M signal-এ VWAP filter: Jan–Jul +0.09R, Aug–Dec −0.09R — অর্থাৎ উল্টে যায়।
  - VWAP-এ bounce = এলোমেলো জায়গায় রাখা line-এ bounce-এর সমান।
  - ৯১–৯৪% সময় VWAP আর দিনের range-এর মাঝখান price-এর একই পাশে থাকে।
  - একটা idea খোলা আছে: ICT+ signal দিনের VWAP-এর নিজের পাশে থাকলে প্রায় +0.19R ভালো ছিল, কিন্তু প্রমাণিত নয়। নতুন data-তে আবার দেখতে হবে।

## 2. Rejection Block (নতুন rule, group 23)

- আগের rule: লম্বা wick হলেই box, confirm শুধু BOS দিয়ে। বেশিরভাগ box কোনো swing extreme-এ ছিল না।
- নতুন rule (`i_rjbRule` = ICT, default):
  1. Wick 5 bar-এর extreme-এ, height ≥ 0.30 ATR, leg-এর ঠিক অর্ধেকে (bull = discount, bear = premium)।
  2. **Raid**: wick-এর 4 bar-এর মধ্যে পুরনো একটা 5/5 swing low / high-এর বাইরে price গেছে। Close সাথে সাথে ফিরতে হবে এমন নয়, তাই এটা chart-এর SWEEP label-এর সমান নয়।
  3. 30 bar-এর মধ্যে CHoCH বা BOS হলে তবেই confirm, তখনই box আঁকা হয়। Caption: `RJB▲ raid · CHoCH`।
- আনুমানিক সংখ্যা: M1-এ দিনে 13–15, M5-এ 3, M15-এ 1।
- `i_rjbWick`, `i_rjbBars`, `i_rjbPend` এখন শুধু পুরনো rule-এ কাজ করে। পুরনো rule: `i_rjbRule` = Old।
- `i_rjbAl` = প্রথম retest-এ alert (default off; BUY / SELL নয়)।
- Zone list ভরে গেলে আগে অপেক্ষমাণ (unconfirmed) RJB বাদ যায়। Buffer 2 (zones) অপেক্ষমাণ block-ও গোনে।

## 3. PD array (নতুন, group 24)

- Leg-এর premium / discount রং শুধু **price-এর ডান পাশে**; EQ line আর OTE box leg-এর শুরু থেকে। HTF range = তিনটা নীল line।
- Panel: `Sell arrays ▲` / `Buy arrays ▼` = price-এর উপরে / নিচে সবচেয়ে কাছের array। `✓` = leg-এর ঠিক অর্ধেকে, `✓✓` = HTF range-এও।
- ICT+ label-এ `D32` / `P68` = leg-এর কত % জায়গায়।
- `i_pdSig` = ICT+ signal-এ PD filter (default off: পরীক্ষায় লাভ দেখায়নি)। `i_pdAl` = HTF array-এ price পৌঁছালে alert (default off)।
- বন্ধ করতে: `i_pdDraw` = Off (রং ও line), `i_pdInfo` = false (panel-এর দুই row ও label-এর D / P লেখা)।

## 4. Server clock (group 25)

- **Bug**: পুরো history-তে একটাই GMT offset চলত। ঘড়ি বদলের ওপাশে killzone, Asia range, NY open ১ ঘণ্টা ভুল ছিল।
- **Fix**: `i_srvDst` = Auto। GMT+2/+3 server US না EU তারিখে ঘড়ি বদলায়, তা H1 history থেকে বের করে। MetaQuotes-Demo = **EU**। 24/7 symbol (BTCUSD ইত্যাদি)-এ সপ্তাহান্তের ফাঁক নেই, তাই সেখানে broker-এর নাম দেখে: MetaQuotes = EU, বাকি সব = US। ভুল হলে `i_srvDst` হাতে দিন। অন্য offset হলে (যেমন Exness GMT+0) সারা বছর এক।
- Offset হাতে লিখলে **শীতের** offset লিখুন; Auto তখন "সারা বছর এক" ধরে।
- Terminal চালুর সময় connection আসার আগে offset 0 পড়ে আটকে যেত — এখন connection-এর পর আবার পড়ে।
- Strategy Tester-এ GMT offset জানা যায় না (সবসময় 0 আসে); এখন Sunday session না থাকলে GMT+2/+3 ধরা হয় আর log-এ লেখা হয়। v8.5.8 ও আগের version-এর tester run-এ session time ভুল ছিল।

## 5. Bug fix তালিকা

**Signal বদলাতে পারে**

| জায়গা | কী ভুল ছিল |
|---|---|
| Liquidity | PDH / PDL / PWH / PWL / Asia level আর পুরনো swing একসাথে sweep হলে ছোটটার নাম ও score বসত |
| Liquidity | List ভরলে জীবিত level মুছে যেত, শেষ হওয়া level থেকে যেত |
| Liquidity | EQH / EQL pool-এর দাম গড় করায় আসল extreme না ছুঁলেও "swept" হতো |
| Liquidity | Asia high / low তৈরির প্রথম bar-এ sweep ধরা পড়ত না |
| Liquidity | একই দামের PDH আর swing দুটো target হিসেবে গোনা হতো |
| FVG | List ভরলে খোলা FVG মুছে যেত, ভরা FVG থেকে যেত |
| CISD | প্রায় চার ভাগের এক ভাগ CISD ভুল ছিল (BOS / CHoCH bar নিজেই reference বসাত) |
| Structure | CHoCH-এর পর না-ভাঙা swing "broken" ধরা হতো, পরের BOS আসত না |
| Structure | ব্যর্থ weak break-এর পর একই swing-এর strong break ধরা পড়ত না |
| Structure | Leg-এর low / high break candle-এর নিজের wick ধরত না |
| Zone | Breaker / propulsion তৈরির bar-এই মুছে যেত |
| Zone | Reclaimed Block তৈরির bar-কেই retest ধরা হতো |
| Zone | ঠিক OB "T3 invalid" হতো; Key Level score ভুল pivot-এ যেত; ভাঙা breaker-এ `⇈PROP` থাকত |
| HTF bias | Protected low / high leg-এর আসল extreme ছিল না |
| POI | ভাঙা zone-এ বা মেয়াদ শেষ POI-তে trade হতো; `⚠SWEEP REQ` zone sweep ছাড়াই trade হতো |
| M40 / M08 | আটকানো continuation setup একই bar-এর ঠিক reversal setup ঢেকে দিত |
| M51, M10, M58, M62, M72 | উল্টো দিকের strong move, বা বাতিল pattern ধরে signal দিত |
| M74 limit | TP1 আগেই ছোঁয়া হয়ে গেলেও limit fill হয়ে "নতুন" signal আসত — এখন বাতিল হয় |
| Limit | আলাদা setup একই ধরা হতো; নতুন signal-এর bar-এ fill বাদ পড়ত |
| ICT+ | SL আগেই trade হওয়া range-এর ভেতরে পড়তে পারত (এই fix শুধু SL / TP বদলায়; ⚠ ও ★ অন্য fix থেকে বদলাতে পারে) |

**শুধু বিশেষ setting / broker-এ**

- Entry price = Zone edge / Candle 50%, M10 = Retest: limit order fill হওয়ার আগেই signal হিসেবে দেখাত, ফল অনেক ভালো মনে হতো। এখন আসল limit। M10 = Both এখন market + limit দুটোই দেয়।
- Fixed-R mode-এ limit entry-র TP ঠিক R-এ থাকত না।
- H2 / H4 chart-এ London killzone আর NY midnight open আসত না।
- GMT+0 server-এ সোমবারের PDH / PDL ছোট রবিবারের candle থেকে আসত।
- Manual HTF chart-এর চেয়ে ছোট দিলে bias এলোমেলো হতো (এখন Auto HTF নেয় ও জানায়)।
- Session `02:00-05:00` লিখলে প্রায় সারাদিন killzone হতো। COTTON, NETH25 জাতীয় নামে killzone filter বন্ধ হয়ে যেত।
- শূন্য / negative input-এ crash বা আটকে যাওয়া: এখন message দিয়ে থামে।

**Display / alert / buffer**

- **Buffer 0 / 1**: বাতিল হওয়া signal-এর score থেকে যেত। এখন 0 = signal নেই, > 0 = signal, **< 0 = limit একই bar-এ fill ও SL**। EA-তে শুধু বন্ধ হওয়া bar (shift 1) পড়ুন, আর শর্ত দিন `v > 0 && v != EMPTY_VALUE` (চলমান ও হিসাব না হওয়া bar-এ EMPTY_VALUE থাকে, সেটাও > 0)।
- Buffer 7: leg জানা না থাকলে এখন EMPTY (আগে 0.5)। Buffer 16 (নতুন): 1 / 2 = bull / bear RJB confirm, 4 / 8 = bull / bear প্রথম retest; একই bar-এ একাধিক হলে যোগফল (যেমন 9 = 1 + 8), event না থাকলে EMPTY_VALUE। তাই `v != EMPTY_VALUE && ((int)v & 1) != 0` এভাবে দেখুন। Buffer 17–19 (নতুন): VWAP, +1 SD, −1 SD।
- Panel-এর `ICT+` row কেটে যেত আর চলমান trade ঢেকে যেত; এখন দুই row: `ICT+` (চলমান / শেষ signal) ও `ICT+ setup`।
- PDH / PWH data দেরিতে এলে সারাক্ষণ বাদ থাকত — এখন আবার চেষ্টা করে।
- Timeframe বদলালে পুরনো copy নতুনটার drawing মুছতে পারত; chart-এর রং বদলালে লেখার রং বদলাত না; পুরনো trendline আর `PB✓` ভুলভাবে থাকত; `d_ob` off থাকলে breaker আঁকা হতো না; খালি "liquidity sweep" alert।
- Sweep হওয়া পুরনো level-এর line পরের bar-এই মুছে যেত; Asia high / low sweep-এ SWEEP label আসত না; একই bar-এ demand zone ছোঁয়া হলে Buffer 12-এ supply zone-এর মান হিসাব হতো না; displacement candle-এর এক bar পরে strong BOS এলে ICT+ `DISP+FVG` point হারিয়ে যেত।
- যেসব input কোনো কাজ করে না (`Doji max`, `Large range`, `Long-wick`, `Core only`) সেগুলোর পাশে তা লেখা হলো।

## 6. আগে বনাম এখন (2026-01-02 → 12-11, default, spread ছাড়া)

"আগে" = একই নতুন Rejection Block rule, bug fix ছাড়া; এটা আসল v8.5.8 নয়। আসল v8.5.8: মোট 1890 signal, +0.03R (USTEC M5: 98, +0.05R)।

| Chart | M signal | M গড় @ 2R | ICT+ | ICT+ গড় @ 2R |
|---|---|---|---|---|
| XAUUSD M1 | 490 → 455 | +0.08 → +0.06 | 913 → 913 | −0.02 → −0.03 |
| XAUUSD M5 | 112 → 105 | −0.05 → +0.02 | 208 → 208 | +0.12 → +0.12 |
| XAUUSD M15 | 33 → 36 | +0.29 → +0.22 | 60 → 60 | −0.17 → −0.17 |
| USTEC M1 | 453 → 433 | +0.01 → −0.05 | 926 → 926 | −0.00 → −0.02 |
| USTEC M5 | 99 → 87 | −0.02 → −0.25 | 257 → 257 | −0.10 → −0.10 |
| USTEC M15 | 29 → 28 | +0.06 → +0.03 | 62 → 62 | +0.05 → +0.05 |
| EURUSD M1 | 429 → 408 | −0.06 → −0.00 | 1005 → 1005 | +0.04 → +0.05 |
| EURUSD M5 | 130 → 112 | +0.24 → +0.21 | 226 → 226 | −0.04 → −0.04 |
| EURUSD M15 | 49 → 44 | +0.04 → +0.07 | 47 → 47 | +0.34 → +0.34 |
| **সব মিলে** | 1824 → 1708 | +0.03 → +0.01 | 3704 → 3704 | 0.00 → 0.00 |

সব মিলে পার্থক্য ভুলের সীমার (95% সীমা প্রায় ±0.07R) ভেতরে। USTEC M5-এ ফল খারাপ দেখাচ্ছে (92টা resolved trade, 95% সীমা প্রায় ±0.27R), তাই এটা প্রমাণিত পরিবর্তন নয়। Spread ধরলে M signal-এর গড় শূন্যের নিচে।

## 7. পরীক্ষা

| পরীক্ষা | ফল |
|---|---|
| Compile (indicator + 2 test ফাইল) | 0 error / 0 warning |
| Live বনাম history (offline simulator, 11 combination: M1–H4, আলাদা setting) | 0 mismatch |
| VWAP / band বনাম আলাদা Python হিসাব (XAUUSD M5, 65,130 bar, তিন anchor) | একই |
| New York ঘড়ি (একই bar, ঘড়ি বদলের সপ্তাহসহ) | 0 ভুল |

**Strategy Tester (2027-01-01)**: XAUUSD M5, 2026-11-17 থেকে 12-02, default setting: 2,671,180 value মেলানো হয়েছে, 0 mismatch, PASS। এটা শুধু repaint test, লাভের প্রমাণ না। VWAP band default-এ off, তাই buffer 18 / 19 এই test-এ খালি ছিল।

**করা হয়নি**: আসল chart-এ দেখা, অন্য symbol / timeframe-এ Strategy Tester, US-তারিখের broker-এ Auto rule।

## 8. Chart-এ যা দেখে জানাবেন

1. Panel-এর নতুন row কাটা পড়ছে কিনা।
2. PD array-র রং শুধু শেষ candle-এর ডানে আছে কিনা, লেখা একটার উপর আরেকটা পড়ছে কিনা।
3. Timeframe বদলালে পুরনো line / box থেকে যাচ্ছে কিনা।
4. VWAP line আর তার লেখা পরিষ্কার কিনা।
