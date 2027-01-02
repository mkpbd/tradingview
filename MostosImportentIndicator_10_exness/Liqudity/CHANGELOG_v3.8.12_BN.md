# LQ-SD-PA v3.8.12 — VWAP (Exness Indie)

> **এই version paste করবেন না:** code-এর পরিমাণ (47,789 node) চলার জানা সীমার উপরে। VWAP এখন LQ ICT v1.0-এ, দেখুন `CHANGELOG_v3.8.14_BN.md`।

**Paste করার ফাইল:** `liqudity_trap_trading.v3.8.12_compact.py` (150.6 KB)
**Full source:** `liqudity_trap_trading.v3.8.12.py` · build: `tools/mk_v3812.py` → `tools/mk_compact.py`
v3.8.11 ফাইল অপরিবর্তিত। **Signal, score, zone, Dual Trap, HP S&D কিছুই বদলায়নি** — VWAP শুধু দেখার লাইন, কোনো signal এটা পড়ে না।

## 1. নতুন setting (তালিকার একদম শেষে)
| Setting | Default | কাজ |
|---|---|---|
| `[VWAP] Show VWAP` | on | লাইন দেখাবে / লুকাবে |
| `[VWAP] Restart every` | Day | `Day` = প্রতিদিন 00:00 UTC থেকে নতুন হিসাব (PDH / PDL-এর একই দিন) · `Week` = সোমবার 00:00 UTC |
| `[VWAP] Line colour` | হলুদ | যেকোনো রঙ |
| `[VWAP] Line width (1-4)` | 2 | লাইনের মোটা / চিকন |

## 2. হিসাব
- VWAP = Σ((High + Low + Close) / 3 × volume) ÷ Σ volume।
- Volume = Exness chart যে volume দেয়। Forex / gold-এ এটা সাধারণত tick volume, আসল exchange volume নয়; তাই TradingView বা অন্য broker-এর VWAP-এর সঙ্গে সামান্য ফারাক হতে পারে। কোনো bar-এ volume না থাকলে সেটা 1 ধরা হয়।
- শুধু বন্ধ হওয়া bar-এ বদলায়, পরে আর বদলায় না (repaint নেই)। চলতি bar-এ শেষ বন্ধ bar-এর মান থাকে।
- নতুন দিন / সপ্তাহের প্রথম bar-এ লাইন ফাঁকা থাকে, যাতে দুই দিনের লাইন জোড়া না লাগে। তাই **D1 chart-এ `Day` দিলে VWAP দেখা যাবে না** (প্রতিটি bar-ই নতুন দিন) — D1-এ `Week` দিন। W1 chart-এ `Week`-ও খালি থাকবে। Intraday chart-এ সমস্যা নেই।
- Chart-এর একদম প্রথম দিন / সপ্তাহের VWAP অসম্পূর্ণ, কারণ তার আগের bar নেই।

## 3. Plot তালিকায় ৪টি VWAP কেন
Indie-তে plot line-এর width setting দিয়ে বদলানো যায় না। তাই width 1–4-এর চারটি line আছে; আপনি যেটা বাছেন শুধু সেটাই মান পায়। বদলাবেন `[VWAP] Line width` দিয়ে। রঙও `[VWAP] Line colour` থেকে বদলাবেন, plot style থেকে নয় — setting-এর রঙটাই বসে।

## 4. যাচাই (mock)
- ৩ symbol × 1m / 5m / 15m: আগের ২৪টি output ও chart-এর চেহারা v3.8.11-এর হুবহু এক; draw change বাড়েনি (সর্বোচ্চ 94)।
- VWAP আলাদা হিসাবের সঙ্গে মেলানো হয়েছে (Day / Week, width 1–4, volume সহ ও ছাড়া): 0 অমিল। Test ডেটায় আসল volume নেই, bar-এর range দিয়ে চালানো হয়েছে।
- Lint 0 error · compact = full ফাইলের AST হুবহু।
- **Exness-এ এখনো compile / run করা হয়নি।** এই ফাইলে প্রথমবার ব্যবহার: `@param.color`, `plot.Line`, `self.volume` (তিনটিই Indie docs-এ আছে)।

## 5. Chart-এ যা দেখবেন
1. Title-এ `v3.8.12`, chart-এ হলুদ VWAP লাইন।
2. `[VWAP] Line colour` ও `Line width` বদলালে লাইন বদলায় কিনা।
3. Error এলে message-টা হুবহু পাঠান।
