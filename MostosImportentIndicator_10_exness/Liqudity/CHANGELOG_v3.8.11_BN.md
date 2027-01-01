# LQ-SD-PA v3.8.11 — Draw limit + Bottom dashboard ঠিক (Exness Indie)

**Paste করার ফাইল:** `liqudity_trap_trading.v3.8.11_compact.py` (149.0 KB)
**Full source:** `liqudity_trap_trading.v3.8.11.py` · build: `tools/mk_v3811.py` → `tools/mk_compact.py`
v3.8.10 ফাইল অপরিবর্তিত। **Signal, score, zone, Dual Trap, HP S&D — কিছুই বদলায়নি।**

## 1. কেন
Exness এক update-এ সর্বোচ্চ ১০০টি drawing change নেয়; বেশি হলে `exceeded the limit 100 of drawing changes per bar update` error।
v3.8.10-এর changelog-এ "সর্বোচ্চ 77" লেখা ছিল — সেটা ভুল। আসল M1 ডেটায় পুরো সময় realtime ধরে মাপলে 108 পর্যন্ত ওঠে।

## 2. কী বদলেছে
1. **Raid / break হয়ে যাওয়া session line** প্রতি bar-এ আবার আঁকা হয় না। দেখতে একই থাকে।
2. **Dashboard নিজে ছোট হয়।** প্রতি update-এ draw change গোনা হয়। পুরো dashboard আঁকলে ৯০ পার হলে শুধু সেই bar-এ শেষ ৪টি row (`Why L`, `Why S`, `Last signal`, `Stats`) বাদ যায়; পরের bar-এ ফেরে। 5m-এ ১৪০০০ bar-এ row বাদ গেছে: XAUUSD 0, USTEC 4, EURUSD 5 বার। ছোট dashboard-এও ৯৭ পার হলে সেই bar-এ নতুন করে আঁকা হয় না, আগেরটাই থাকে — default setting-এ 5m-এ একবারও হয়নি, EURUSD 1m-এ ১ বার।
3. **`Bottom right` / `Bottom left`** এখন chart-এর ভিতরে বসে। আগে panel নিচে বেরিয়ে যেত।

## 3. নতুন param (সবার শেষে)
`Dashboard height estimate for Bottom positions` (`dash_h`, default **0.62**, ২০ row ধরে)। শুধু Bottom position-এ কাজ করে। নিচের row কাটা গেলে বাড়ান, নিচে বেশি ফাঁকা থাকলে কমান। 0.62 একটি অনুমান, Exness-এ দেখে ঠিক করতে হবে।

## 4. মাপ (mock, default setting, `--bars 15000`, realtime = প্রায় পুরো সময়)
| সর্বোচ্চ draw change | XAUUSD | USTEC | EURUSD |
|---|---|---|---|
| 1m: v3.8.10 → v3.8.11 | 101 → 90 | 97 → 90 | 108 → 90 |
| 5m: v3.8.10 → v3.8.11 | 93 → 90 | 104 → 94 | 102 → 90 |
| 15m: v3.8.10 → v3.8.11 | 98 → 90 | 101 → 91 | 99 → 90 |

- ৩ symbol × ৩ timeframe: ২৪টি plot / alert output হুবহু এক; প্রতি bar-এর পরে chart-এ যা দেখা যায় (রঙ সহ, table বাদে) হুবহু এক।
- Lint 0 error · compact = full ফাইলের AST হুবহু।
- Flag: `--rt 14000` (15m-এ `--rt 4500`)।

## 5. সীমাবদ্ধতা
- **Exness-এ এখনো compile / run করা হয়নি।**
- Setting খুব ভারী করলে (`Max zones per side` 20 + `Max live FVGs` 10 + Unicorn 10) USTEC 5m-এ এখনো 117 হতে পারে (v3.8.10-এ 160)। তখন dashboard প্রায় 18% bar-এ পুরোনো অবস্থায় আটকে থাকে (একটানা 540 bar পর্যন্ত), load-এর পরে প্রথমে নাও দেখা যেতে পারে। Default-এর কাছাকাছি রাখুন।
- Bottom position-এ row বাদ গেলে panel-এর উপরের প্রান্ত সেই bar-এ একটু নড়ে। `dash_h` font size অনুযায়ী বদলায় না — font বড় করলে `dash_h`-ও বাড়ান।

## 6. Chart-এ যা দেখবেন
1. Title-এ `v3.8.11`।
2. Dashboard position `Bottom right` দিন: সব row দেখা যায় কিনা। না গেলে `dash_h` বদলান।
3. কয়েক ঘণ্টা live রেখে দেখুন limit 100 error আসে কিনা।
