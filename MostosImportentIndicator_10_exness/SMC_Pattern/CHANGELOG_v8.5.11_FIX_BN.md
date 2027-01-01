# SMC v8.5.11 CORE — v8.5.10-এর ভুল ঠিক করা

**Exness-এ paste করুন:** `SMC_v8.5.11_EXNESS_CORE_compact.py` (**143.4 KB**; v8.5.10 ছিল 151.7 KB)। এটা পড়ার জন্য নয়।
**পড়া বা বদলানোর জন্য:** `SMC_v8.5.11_EXNESS_CORE.py` (197.8 KB)। দুটো একই program (AST মিলিয়ে দেখা)।
**Build:** `tools/mk_fix_v8511.py` (v8.5.10 → v8.5.11), তারপর `tools/mk_compact.py SMC_v8.5.11_EXNESS_CORE.py`
**Version:** `CORE-16`, indicator-এর নাম `SMC v8.5.11 CORE EXNESS`। v8.5.10 ফাইল অপরিবর্তিত।

⚠ **Exness-এ এখনো compile বা চালানো হয়নি।** সব পরীক্ষা mock runtime-এ, আসল MT5 data দিয়ে।

**এক কথায়:** default setting-এ signal আর chart-এর আঁকা v8.5.10-এর হুবহু সমান। বদলেছে panel, একটা filter-এর ভুল, একটা আঁকার ভুল, আর ফাইলের আকার।

---

## 1. PD filter চুপ করে বন্ধ হয়ে যেত — ঠিক করা
`PD array: Unicorn / ICT+ BUY only in discount…` = `HTF range` (বা `Both`) দিলে filter HTF % পড়ত এমন জায়গা থেকে, যেটা panel-এর `hpd` setting off করলে খালি হয়ে যায়। ফলে `hpd` off থাকলে HTF filter কিছুই আটকাত না, কোনো সতর্কতাও দেখাত না। এখন filter নিজের হিসাব নিজে রাখে।

5m, `pd_sig = HTF range`, Unicorn / ICT+ signal সংখ্যা (প্রতি symbol-এ শেষ 15 000 পর্যন্ত bar):

| Symbol | v8.5.10, hpd on | v8.5.10, hpd **off** | v8.5.11, hpd on | v8.5.11, hpd **off** |
|---|---|---|---|---|
| XAUUSD | 7 / 302 | **11 / 499** (filter বন্ধ) | 7 / 302 | 7 / 302 |
| USTEC | 11 / 297 | **13 / 462** (filter বন্ধ) | 11 / 297 | 11 / 297 |
| EURUSD | 12 / 329 | **18 / 484** (filter বন্ধ) | 12 / 329 | 12 / 329 |

## 2. PD box-এর কিছু অংশ হারিয়ে যেতে পারত — ঠিক করা
এক bar-এ অনেক কিছু আঁকা হলে (Exness-এর 100 সীমার জন্য ফাইলের নিজের limit 85) PD range-এর কিছু অংশ বাদ পড়ত, কিন্তু code ধরে নিত সব আঁকা হয়েছে। তাই range না বদলানো পর্যন্ত বাকি অংশ আর আসত না।
আসল data-য় ধরা পড়েছে: EURUSD 5m, `All events` + S/R + candle tag + legend on, এক bar-এ 81-এ ঢুকে 85-এ আটকে গেছে। এখন পুরো set-এর জায়গা না থাকলে পরের bar-এ একসাথে আঁকে। Default setting-এর কোনো test run-এ এটা ঘটেনি।

**সব label + legend on করলে 100 সীমা পার হতো — ঠিক করা।** Panel আর legend আঁকার আগে জায়গা আছে কিনা দেখা হতো না। 1m chart-এ সব label switch + legend on করলে v8.5.10 এক update-এ 105 / 120 / 121 change করত (XAUUSD / USTEC / EURUSD), মানে Exness-এ "exceeded the limit 100 of drawing changes" error আসতে পারত। এখন জায়গা না থাকলে ওই update-এ panel / legend আঁকা বাদ থাকে, আগেরটাই দেখা যায়, পরের tick-এ নতুন করে আঁকা হয়। এখন সর্বোচ্চ 97। Default setting-এ এটা কাজে লাগে না, panel আগের মতোই।

## 3. Panel
- **`Regime` row ফিরে এসেছে**, `LTF structure` row আগের (v8.5.9) মতো। `PD array: panel matrix` off করলে `PD array` row-তেও `EQ` লেখা আসে না।
- **৩টা row বাদ: `Signal`, `TP1 / gate`, `Arrival`।** এগুলো CORE-এ সবসময় `—` দেখাত, কারণ M01–M74 setup engine আছে শুধু `SMC_v8.5.4_EXNESS_SIGNALS.py`-এ। CORE-এর আসল signal দেখুন `Unicorn trade` আর `ICT+` row-তে।
- **`4-factor`-এর ৩ নম্বর চিহ্ন** আগে সবসময় ❌ ছিল (arrival হিসাব CORE-এ নেই)। এখন দেখায় দাম যে zone ছুঁয়েছে সেটা কতটা শক্ত, `(HTF·trend·dep·liq)`: OB / BRK / RJB / KL হলে zone থেকে বের হওয়ার move শক্ত ছিল কিনা, RCB / QM হলে CHoCH আসল ছিল কিনা। ওই bar-এ কোনো zone না ছুঁলে ❌।
- Row সংখ্যা 19 → 17। তাই প্রতি tick-এ 4টা কম drawing change। Panel একটু ছোট; নিচে ফাঁকা লাগলে `Panel height estimate` কমান (যেমন 0.57 → 0.51)।
- Legend-এর প্রথম row এখন CORE-এর আসল label বোঝায় (`▲ ▼ ★` = UNICORN / ICT+ signal)।

## 4. আকার: 151.7 → 143.4 KB
SIGNALS-এর জন্য রাখা ১২০টার বেশি অব্যবহৃত variable, আর ৩টা অকেজো setting (`LTF-only trend flip = pullback`, `A+ >=`, `A >=`) বাদ। এগুলো CORE-এ কিছুই করত না। Exness-এর জানা সীমা (~155 KB) থেকে এখন প্রায় 12 KB দূরে।

## 5. Setting-এর নাম ঠিক করা (কাজ একই)
এই ৪টা setting CORE-এ কোনো signal আটকায় না, শুধু panel-এর লেখা বদলায়। নাম দেখে উল্টো মনে হতো, তাই এখন নামেই লেখা আছে:

| আগে | এখন |
|---|---|
| Only signal inside a killzone | Panel Session row: mark bars outside killzones (no effect on signals) |
| Killzone filter auto-on for forex / CFD symbols | Panel Session row: killzone mark auto-on for forex / CFD |
| HTF dealing range: discount / premium +1… | Panel PD array row: show HTF range % |
| Zone entry trigger | Panel Watch row: entry trigger text (no effect on signals) |

নতুন কোনো setting নেই। কোনো default বদলায়নি।

---

## 6. যাচাই (mock, XAUUSD / USTEC / EURUSD, 5m, শেষ 15 000 পর্যন্ত bar)
| Test | ফল |
|---|---|
| Default: v8.5.11 বনাম v8.5.10 (আঁকা + output) | **হুবহু এক** (87 187 / 91 871 / 87 412 change) |
| `pd_sig = Both`: বনাম v8.5.10 | **হুবহু এক** (84 867 / 89 847 / 85 228) |
| সব PD feature off: বনাম v8.5.9 | **হুবহু এক** (60 033 / 61 575 / 60 888) |
| সব label + legend on: বনাম v8.5.10 | XAUUSD, USTEC এক। EURUSD আলাদা, কারণ উপরের ২ নম্বর ভুলটা সেখানে ঠিক হয়েছে; output এক |
| Panel-এর লেখা, শেষ 3000 bar | বাদ দেওয়া ৩ row, `Regime` / `LTF structure` আর `4-factor`-এর ৩ নম্বর চিহ্ন ছাড়া সব row এক (PD off বনাম v8.5.9, default বনাম v8.5.10) |
| Repaint: পুরো data বনাম 6001 / 9000 / 12000 bar-এ কাটা; default আর `pd_sig = Both` + `hpd` off | কাটার আগের সব Unicorn আর ICT+ signal **হুবহু এক** |
| প্রতি update-এ সর্বোচ্চ drawing change, 5m (সীমা 100) | 65 / 63 / 70 (v8.5.10: 69 / 67 / 74) |
| একই, 1m, 20 000 bar, 3000 realtime | 72 / 79 / 77 (v8.5.10: 76 / 83 / 81) |
| একই 1m, সব label + legend on | **97 / 97 / 97** (v8.5.10: 105 / 120 / 121, সীমার উপরে) |
| Compact বনাম full (EURUSD) | হুবহু এক |
| Lint | 0 error, 0 warning |
| আলাদা audit (`smc-indie-auditor`) | blocker নেই; panel / legend-এর সীমার ঝুঁকি আর `4-factor`-এর লেখা ওখানেই ধরা পড়েছে, দুটোই এরপর ঠিক করা |

Panel-এর লেখা আর repaint পরীক্ষা একবারের script দিয়ে করা, repo-তে রাখা হয়নি। সব ফল এই শেষ build-এর।

## 7. যা বদলায়নি
- ICT+ এখনো 5m-এ গড়ে প্রায় 0R। এই version signal-এর মান বদলায় না, শুধু ভুল ঠিক করে।
- Paste করার পর পুরনো setting নিজে থেকে আসে না। নিজের বদলানো setting আবার দিন।

## 8. Chart-এ কী দেখবেন
1. Chart title `SMC v8.5.11 CORE EXNESS`।
2. Panel-এ `Regime` row আছে, `Signal` / `TP1 / gate` / `Arrival` নেই।
3. Error এলে line নম্বর সহ পুরো লেখাটা পাঠান।
