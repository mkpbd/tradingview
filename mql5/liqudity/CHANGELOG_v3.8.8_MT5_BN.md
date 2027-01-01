# LQ-SD-PA v3.8.8 (MT5) — Supply/demand zone, trap ও reversal ঠিক করা

ফাইল: `LQ_v3.8.8_MT5.mq5` · আগের `LQ_v3.8.7_MT5.mq5` অপরিবর্তিত, দরকারে ফিরে যাওয়া যাবে।

**এক কথায়:** zone, trap আর চার্টের লেখায় অনেকগুলো ভুল ছিল, সেগুলো ঠিক করা হয়েছে। এখন চার্টে দেখা যায় কোন zone ভেঙে আবার ফিরে এসেছে (**zone trap**), কোথায় শুধু wick গেছে (**wick trap**), আর BUY দিকের trap-ও ধরা পড়ে। **এগুলো কী ঘটেছে তার তথ্য, entry signal নয়।** Default setting-এ signal এখনও প্রায় আসে না, আগের মতোই।

## ১. কী ভুল ছিল, কী ঠিক হলো

**Supply / demand zone**
| আগে | এখন |
|---|---|
| zone থেকে signal এলে score হিসাব হতো অন্য zone দিয়ে | নিজের zone দিয়েই হিসাব |
| যে candle-এ zone তৈরি হলো, সেটাকেই "retest" ধরা হতো (প্রায় ২৫% ক্ষেত্রে) | জন্মের candle retest নয় |
| filter-এ আটকে যাওয়া signal-ও zone খরচ করে ফেলত | শুধু চার্টে আসা signal zone খরচ করে (`·used`) |
| "next zone" alert-এর প্রায় অর্ধেক ভুল ছিল | আগে থেকে চার্টে থাকা zone ছুঁলে তবেই alert |
| দাম কাছে ফিরলেও অনেক FVG লুকানো থাকত | আবার দেখা যায় |
| শেষ হয়ে যাওয়া zone নতুনের মতো দেখাত | ফিকে রং |
| stop অনেক সময় zone-এর wick-এর ভেতরে পড়ত | সবচেয়ে দূরের wick-এর বাইরে |

**Liquidity trap (LT)**
| আগে | এখন |
|---|---|
| trap-এর stop প্রায় ৯০% ক্ষেত্রে trap-এর নিজের wick-এর ভেতরে | wick-এর বাইরে। তাই stop বড়, সীমাও আলাদা: 3.5 ATR |
| LT-4 কখনোই তৈরি হতো না | কাজ করে |
| BUY / SELL-এর pattern অসমান ছিল | দুই দিকেই সমান। নতুন pattern-এর নামে `m` (LT-5m, LT-7m …) |
| level ভেঙে গেলেও trap বেঁচে থাকত | level থেকে ১ ATR-এর বেশি ওপারে close হলে trap শেষ (LT-7 / LT-7m হলে zone-এর ওপারে close হলেই) |
| যে trap নিজে trade করতে পারবে না, সেও উল্টো দিকের signal আটকাত | আর আটকায় না |
| alert ভুল trap-এর নাম বলত | BUY / SELL, সঠিক নাম ও দাম |

**সময় ও চার্ট**
- Broker-এর server summer time বদলালে পুরোনো session, Silver Bullet window ১ ঘণ্টা সরে যেত, ফলে চার্ট আবার খুললে signal-ও বদলাত। ঠিক হয়েছে। Exness-এর GMT+0 server-এ এই সমস্যা আগেও ছিল না।
- চার্ট scroll বা zoom করার পর `BOS`, `Lon H`, session band অনেক সময় ভুল জায়গায় দাঁড়িয়ে থাকত। এখন এক সেকেন্ডের মধ্যে ঠিক জায়গায় ফেরে।

## ২. চার্টের নতুন লেখা
| লেখা | মানে |
|---|---|
| `zone trap` | candle zone ভেঙে বন্ধ হয়েছিল, কিন্তু ৮ candle-এর মধ্যে আবার ওপাশে ফিরে বন্ধ হয়েছে |
| `wick trap` | শুধু wick zone পার হয়েছে, candle বন্ধ হয়েছে ফিরে এসে |
| `reversal` | zone ছুঁয়ে জোরালো উল্টো candle (default-এ লুকানো) |
| `MIT ·break?` `BRK ·break?` | zone এইমাত্র ভেঙেছে (zone mark Off থাকলে এই লেখা আসে না), টিকবে কি না এখনও জানা নেই। ৮ candle পরে `·break?` মুছে যায় |
| `·used` | এই zone থেকে signal এসে গেছে |
| `DEMAND ·BOS` | structure ভেঙে তৈরি zone (আগে লেখা থাকত `★HP`) |
| ধূসর `◬ … refused: কারণ` | trap নিশ্চিত হয়েছিল, কিন্তু filter আটকেছে, কেন তা-ও লেখা |

সবুজ লেখা demand-এ, লাল লেখা supply-এ। Dashboard-এ নতুন ঘর **Trap · zone**: অপেক্ষায় থাকা trap, আর শেষ zone trap বা wick trap কত candle আগে (২০ candle পর্যন্ত)। দাম zone-এর ভেতরে থাকলে "Next demand / supply" ঘরে `INSIDE`।

## ৩. নতুন input (সবার নিচে, group "Zones, traps, reversals (v3.8.8)")
| Input | Default | কাজ |
|---|---|---|
| Zone and engine fixes | on | off = v3.8.7-এর নিয়ম |
| Stops beyond the real extreme | on | off = আগের stop |
| Trap engine fixes | on | off = আগের trap নিয়ম |
| Traps on both sides | on | দুই দিকের নতুন pattern: BUY-এ LT-2m, 3m, 5m, 6m, 7m; SELL-এ LT-1m, LT-4m |
| Max risk for trap signals | 3.5 ATR | trap-এর stop এর চেয়ে দূরে হলে trap নিশ্চিত হয় না |
| Show a confirmed trap that the gates refused | on | ধূসর `refused` লেখা |
| Mark what price did at a zone | trap only | Off / trap / সব (reversal সহ) |
| Zone trap: closed back within N bars | 8 | |
| Keep the newest N zone marks | 40 | |
| Alert: zone trap | **off** | |
| Stronger zone colours | on | |
| Server summer time | Auto | GMT offset নিজে লিখলে শীতের offset দিন, সাথে US বা EU বাছুন |

প্রথম চারটা off করলে signal-এর নিয়ম হুবহু v3.8.7-এর মতো। যে broker-এর server-এ summer time আছে, সেখানে পুরোনো session-এর সময়ও আগের মতো চাইলে "Server summer time" → None দিন; তাতে আগের সময়ের ভুলটাও ফিরে আসবে।

## ৪. সংখ্যায় (Oct–Nov 2026, XAUUSD + USTEC + EURUSD)
**প্রতি symbol-এ দিনে কতগুলো mark:** M5-এ zone trap ১০–১১, wick trap ১৪–১৬ · M15-এ ৩ ও ৫ · M1-এ ৫৫ ও ৭৫ (M1-এ বেশি, `Off` রাখাই ভালো)।

**ভাঙা zone-এর প্রায় ৪৫% আট candle-এর মধ্যে ফিরে আসে।** তাই zone ভাঙা মাত্রই break-এর দিকে ঢোকা ঝুঁকির।

**Signal** (ঢিলা setting: `shiftSrc=SH_CISD biasFilter=BF_OFF tierMode=TM_B minScore=35 mcReqPD=false`, spread ধরে):
| | v3.8.7-এর নিয়ম | v3.8.8 |
|---|---|---|
| M5 | 67 signal, 64 trade শেষ, +5.3 R | 85 signal, 78 trade শেষ, +4.9 R |
| M15 | 22 signal, 21 trade শেষ, −7.4 R | 31 signal, 29 trade শেষ, −0.1 R |
| M1 (16–30 Nov) | 52 signal, 42 trade শেষ, +4.5 R | 85 signal, 62 trade শেষ, +8.9 R |

এত অল্প trade-এ এই পার্থক্য কাকতালীয় হতে পারে; **লাভ বাড়ে, এমন প্রমাণ নেই।** Zone, zone trap বা reversal mark দেখে সরাসরি ঢুকলেও কোনো বাড়তি সুবিধা পাওয়া যায়নি: এলোমেলো জায়গায় আঁকা box-ও একই ফল দিয়েছে। Default setting-এ M5 ও M15-এ signal ০টা; M1-এ spread ছাড়া ১টা (−1 R), spread ধরলে ০টা।

## ৫. চার্টে লাগানো
1. Navigator → Indicators → LQ → **LQ_v3.8.8_MT5** (না দেখালে right-click → Refresh)।
2. চার্ট থেকে v3.8.7 সরান, তারপর v3.8.8 বসান। নিজের setting থাকলে আগে "Save" করে নতুনটায় "Load" করুন।
3. লেখা বেশি মনে হলে "Mark what price did at a zone" → Off।

## ৬. পরীক্ষা
| পরীক্ষা | ফল |
|---|---|
| MetaEditor compile | 0 error, 0 warning |
| প্রথম চার switch off করে v3.8.7-এর সাথে তুলনা (simulator) | ৬৩ / ৬৩ একই signal ও event |
| Live বনাম history (repaint), সাধারণ ও চরম setting | ১৬৫ / ১৬৫ একই |
| উল্টানো দামের ডেটায় BUY / SELL সমান কি না | ১২৮ signal-এর ১টা মেলেনি (v3.8.7-এ ৯৮-এর ২৯টা) |
| আসল MT5 চার্টে ছবি (XAUUSD M5, market বন্ধ) | লেখা, zone, dashboard ঠিক জায়গায় |
| আসল Strategy Tester (XAUUSD M5, 2–30 Nov 2026) | default ও ঢিলা setting: live = history = নতুন করে খোলা চার্ট; ১৪টা signal simulator-এর সাথে একই। এই test-এর পরে শুধু চার্টে আঁকার ক্রম আর server সময় জানার retry বদলেছে; শেষ build-এ tester আবার চালানো শেষ হয়নি (MetaTrader মাঝপথে বন্ধ হয়ে যায়), তবে simulator-এ আগের build-এর সাথে ৩৬ / ৩৬ একই |

**যাচাই হয়নি:** চলতি market, alert popup হাতে-কলমে, এবং live server-এর সময় নিজে থেকে চেনা (terminal-এর demo login মেয়াদোত্তীর্ণ; শুধু simulator-এ দেখা)। চার্টে session এক ঘণ্টা সরা মনে হলে "Server summer time" হাতে বাছুন। Auto শুধু GMT+2 / +3 server-এ কাজ করে। Crypto-তে নিয়ম চেনা যায় না (US ধরে নেয়; MetaQuotes server হলে EU), আর GER40-এর মতো ইউরোপীয় index-এ ভুল চিনতে পারে; সেখানে US বা EU হাতে বাছুন।
