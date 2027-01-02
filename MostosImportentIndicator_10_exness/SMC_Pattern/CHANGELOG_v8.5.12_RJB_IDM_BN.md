# SMC v8.5.12 CORE — Rejection Block (RJB) আর Inducement (IDM)

**Exness-এ paste করুন:** `SMC_v8.5.12_EXNESS_CORE_compact.py` (**149.9 KB**)। এটা পড়ার জন্য নয়।
**পড়া বা বদলানোর জন্য:** `SMC_v8.5.12_EXNESS_CORE.py` (207.2 KB)। দুটো একই program (AST মিলিয়ে দেখা)।
**Build:** `tools/mk_rjb_idm.py` (v8.5.11 → v8.5.12), তারপর `tools/mk_compact.py SMC_v8.5.12_EXNESS_CORE.py`
**Version:** `CORE-17`, indicator-এর নাম `SMC v8.5.12 CORE EXNESS`। v8.5.11 ফাইল অপরিবর্তিত।

⚠ **Exness-এ এখনো compile বা চালানো হয়নি।** সব পরীক্ষা mock runtime-এ, আসল MT5 data দিয়ে।

**এক কথায়:** chart পরিষ্কার হলো আর IDM এখন চোখে দেখা যায়। **এতে লাভ বাড়ে, এমন প্রমাণ পাওয়া যায়নি** (section 4)।

---

## 1. Analysis: আগে কী ভুল ছিল
XAUUSD / USTEC / EURUSD, 5m আর 1m, 2026-09-14 → 11-30:

| সমস্যা (v8.5.11) | মাপ |
|---|---|
| RJB box কোনো swing-এর মাথায় নয় (5 bar-এর extreme না) | 65–69% |
| RJB box কখনো confirm হয়েছে | মাত্র 9–12% |
| Confirm হওয়ার আগেই (`?`) price ছুঁয়েছে, তবু zone হিসেবে গোনা হয়েছে | 19–26% |
| Inducement নেওয়া হয়েছে কিন্তু `IDM✓` লেখা আসেনি | 14–24% |
| IDM level কোথায়, chart-এ আঁকা | কখনোই না |

`IDM✓` বাদ পড়ত যখন **একই candle** inducement নিয়ে zone-ও ছুঁত। অথচ এটাই সবচেয়ে পরিচিত IDM move।

## 2. Rejection Block: নতুন নিয়ম (default)
Box খোঁজার নিয়ম MT5 v8.5.9-এর মতোই। তফাত: MT5-এর retest alert এখানে নেই, আর `IDM✓`-এর ভুলটা MT5-এ এখনো আছে, তাই দুই জায়গায় `IDM✓` আলাদা দেখাতে পারে। Bullish (bearish হলে উল্টো):
1. **Raid:** price আগের একটা 5/5 swing low-এর নিচে গেছে, wick candle-এ বা তার আগের 3 bar-এ।
2. **Wick:** candle-এর low আগের 5 bar-এর সবচেয়ে নিচে, পরের candle তার নিচে যায়নি, নিচের wick অন্তত 0.30 ATR।
3. **জায়গা:** leg-এর discount অর্ধেকে (bearish হলে premium)।
4. **Confirm:** 30 bar-এর মধ্যে CHoCH বা BOS। **তার আগে box আঁকা হয় না**, কোনো signal-ও তাকে দেখে না।
5. Confirm-এর পর 200 bar থাকে, বা close box-এর ওপারে গেলে শেষ।

Box = শুধু wick। লেখা box-এর বাইরে, wick-এর মাথায়: `RJB▲ raid · CHoCH`।

5m-এ আঁকা box: **588 / 593 / 513 → 151 / 141 / 170** (XAUUSD / USTEC / EURUSD), অর্থাৎ দিনে প্রায় 3টা। সবগুলোই confirmed।

## 3. IDM (Inducement)
IDM = zone-এর সামনের ছোট swing, যেখানে তাড়াহুড়ো করা trader-দের stop থাকে। Price আগে সেটা নেয়, তারপর zone-এ আসে।
- **Dashed line `IDM · RCB▲`**: এখনো না-নেওয়া inducement। Price-এর নিচে আর উপরে সবচেয়ে কাছের একটা করে zone-এর জন্য (সবুজ = buy দিক, লাল = sell দিক)।
- **`IDM✕`**: যেখানে নেওয়া হয়েছে (শেষ 20টা)।
- **`IDM✓`** ঠিক করা: একই candle-এ নিলেও এখন ধরা পড়ে। পরীক্ষায় 2103টা ক্ষেত্রের 0টা বাদ।
- Swing-টা zone-এর পরে তৈরি হতে হবে।
- Panel **Watch** row-তে `IDM 4117.50` (বাকি) বা `IDM✓` (নেওয়া হয়েছে)।

**পড়ার নিয়ম:** zone-এর সামনে IDM line থাকলে সেটা আগে নেওয়ার কথা। line নেওয়ার আগে zone-এর entry-তে ঢুকলে ওই move-এ আটকে যেতে পারেন।

## 4. লাভ কি বাড়ে? মাপা ফল
Zone প্রথমবার ছুঁলে zone-এর কিনারায় entry, SL box-এর ওপারে, target 2R। Spread ধরা হয়নি। গড় R:

| | পুরনো | নতুন |
|---|---|---|
| RJB, 5m (3 symbol) | 72/171 · +0.26 | 121/313 · +0.16 |
| RJB, 1m (3 symbol) | 202/532 · +0.14 | 295/802 · +0.10 |

- **নতুন RJB-তে প্রতি trade-এর গড় বাড়েনি, একটু কম দেখাচ্ছে** (পার্থক্য ভুলের সীমার ভেতরে)। পেয়েছেন পরিষ্কার chart, edge নয়।
- **IDM নিলে RCB zone একটু ভালো**: 404/1049 (+0.16) বনাম 266/778 (+0.03); ৬টা chart-এর ৬টাতেই একই দিক। ICT+ RB signal-এও তাই (+0.01 বনাম −0.23)। কিন্তু 1m আর 5m একই সময়ের data, আর অনেকগুলো জিনিস একসাথে দেখা হয়েছে, তাই এটা **ইঙ্গিত, প্রমাণ নয়**।
- **RJB-তে উল্টো**: IDM ছাড়া ভালো (+0.25 বনাম +0.04)। তাই IDM-কে signal filter বা score-এ ঢোকানো হয়নি।

## 5. নতুন settings (তালিকার শেষে)
| Setting | Default |
|---|---|
| [RJB] Rejection Block rule | `Raid + CHoCH / BOS` (পুরনো = `Old (wick + FVG)`) |
| [RJB] Min wick height x ATR | 0.30 |
| [RJB] CHoCH / BOS within N bars | 30 |
| [RJB] Wick must run an older swing | on |
| [IDM] Inducement line + IDM✕ | on |

## 6. যা বদলেছে, যা বদলায়নি
- Unicorn signal: এক।
- ICT+ signal: 5m-এ পুরো data-য় 499 / 461 / 504 (আগে 499 / 462 / 504)। কারণ ICT+ retest RJB zone-ও দেখে, আর এখন confirm না হওয়া RJB গোনা হয় না। কিছু signal-এর bar / score সামান্য আলাদা হতে পারে।
- `Rejection Block rule` = Old আর IDM line off দিলে v8.5.11-এর সমান। একমাত্র পার্থক্য: ঠিক করা `IDM✓` লেখা।

## 7. যাচাই
| Test | ফল |
|---|---|
| Old rule + IDM off বনাম v8.5.11: zone, signal, label, FVG, প্রতিটা bar (45 367 bar) | 0 পার্থক্য (`IDM✓` লেখা বাদে) |
| Repaint: পুরো data বনাম 6001 / 9000 / 12000 bar-এ কাটা | box, IDM, label **হুবহু এক** |
| প্রতি update-এ সর্বোচ্চ drawing change (সীমা 100): 5m / 1m default | 66 / 65 / 74 · 72 / 81 / 79 |
| একই, 1m, সব label + legend on | 97 / 95 / 97 |
| Compact বনাম full | হুবহু এক |
| Lint | 0 error, 0 warning |

আলাদা audit (`smc-indie-auditor`): blocker নেই। তার পরামর্শে IDM line-এর list আগের ফাইলের মতো করে লেখা হয়েছে, যাতে compile error-এর ঝুঁকি কমে; উপরের সব test এরপর আবার চালানো।

Parity, repaint আর section 1 / 4-এর মাপ একবারের script দিয়ে করা, repo-তে রাখা হয়নি।

## 8. সীমাবদ্ধতা
- ফাইল এখন 149.9 KB; Exness-এ চলেছে বলে জানা সীমা ~155 KB। পরের বড় feature-এর আগে জায়গা বানাতে হবে।
- IDM line একসাথে প্রতি দিকে একটাই। বাকি zone-এর IDM দেখা যায় শুধু caption-এর `IDM✓`-এ।
