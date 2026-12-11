# LQ-SD-PA v3.8.10 — Range pos + Dual Trap BUY/SELL উন্নয়ন (Exness Indie)

**Paste করার ফাইল:** `liqudity_trap_trading.v3.8.10_compact.py` (146.9 KB, v3.8.9_compact = 142.5 KB চলেছে)
**Full source:** `liqudity_trap_trading.v3.8.10.py` · build: `tools/mk_v3810.py` → `tools/mk_compact.py`
v3.8.9 ফাইল অপরিবর্তিত।

## 1. Dashboard — Range pos

আগে: `Prem 63%` (শুধু লাল/সবুজ)।
এখন: `Prem 63% · SELL zone ✓ · OTE▼ · 4.1A`

| অংশ | মানে |
|---|---|
| Zone | `Deep Disc` <25% · `Disc` 25–45% · `EQ` 45–55% · `Prem` 55–75% · `Deep Prem` >75% |
| Edge (HTF bias অনুযায়ী) | `SELL zone ✓` = bias ▼ + Prem · `BUY zone ✓` = bias ▲ + Disc · `bias ▲ - wait Disc` / `bias ▼ - wait Prem` = এখন ভুল জায়গা, pullback-এর অপেক্ষা · `sells/buys favoured` = bias নিরপেক্ষ · `no edge (mid-range)` = EQ · `tight <2A - P/D weak` = range ২ ATR-এর ছোট |
| OTE▲ / OTE▼ | দাম 62–79% OTE retrace-এর ভিতরে (buy / sell) |
| `4.1A` | dealing range-এর উচ্চতা, ATR-এ |
| রঙ | Deep = গাঢ়, সাধারণ = হালকা, EQ / tight = ধূসর |

## 2. Dual Trap BUY / SELL (হলুদ/কমলা label)

### 2.1 Quality 0–5 → Grade A / B / C
প্রতি signal-এ ৫টি পয়েন্ট:
1. HTF (`[Dual Trap] HTF`) একই দিকে
2. P/D: BUY Discount-এ / SELL Premium-এ
3. শক্ত confirmation: candle trap = আসল engulfing · structure trap = CHoCH
4. London বা NY session
5. Displacement candle (range ≥ 1 ATR, body ≥ 60%)

`A` = 4–5 · `B` = 3 · `C` = 0–2। Label-এর রঙ: A গাঢ়, B মাঝারি, C ফিকে।

### 2.2 নতুন label
```
DT ▼ SELL B 3/5
E 25864.73  SL 25895.61 (1.8A)
TP1 25833.85  TP2 25802.97
```
- `TP2 2.0R` (সবসময় একই) বাদ → TP1 / TP2-এর আসল দাম, SL দূরত্ব ATR-এ।
- দামের দশমিক: দাম ≥1000 → ২ ঘর, ≥10 → ৩ ঘর (আগে `25895.61038`)। এটা সব label/dashboard-এ প্রযোজ্য (শুধু দেখানো, logic নয়)।

### 2.3 Result tracker
Signal-এর পরে প্রতি closed bar-এ: TP1 হিট → SL entry-তে (BE) · TP2 = জয় · SL = হার · ১০০ bar = timeout।
একই bar-এ SL ও TP দুটোই → SL ধরা হয় (রক্ষণশীল)। ফল label-এর প্রথম লাইনে বসে: `✓TP2`, `✓TP1 → BE`, `✗SL`, `timeout`।

### 2.4 Dashboard
| Row | উদাহরণ |
|---|---|
| Dual Trap | `HTF ▼ Bear · armed C▼ · BUY 0 / SELL 25` |
| DT last | `▼SELL B 3/5 ✓TP2 · open 1` (সবুজ = জয়, লাল = SL) |
| DT win A/B/C | `A 3-1 · B 2-2 · C 4-9 · TP2 5 BE 4 SL 12 · win 43%` (জয়-হার; জয় = TP2 + TP1→BE) |

### 2.5 নতুন param (সবার শেষে)
`[Dual Trap] Min quality 0-5` — default **0** = v3.8.9-এর মতো সব signal (alert marker একই)।
`3` = শুধু B+ · `4` = শুধু A। কয়েক দিন `DT win A/B/C` row দেখে ঠিক করুন — A/B যদি C-এর চেয়ে ভালো জেতে, 3 দিন।

## 3. যাচাই (mock runtime, Exness-এ এখনো চালানো হয়নি)
- ৪ seed × ৪ setting: সব plot/alert output এবং DT ছাড়া সব drawing v3.8.9-এর সঙ্গে হুবহু এক।
- এক update-এ সর্বোচ্চ draw change 77 (সীমা 100)।
- Indie block-scope checker: 0 issue · compact = full ফাইলের AST হুবহু।
- Mock-এ HTF ডেটা নেই, তাই HTF পয়েন্ট শুধু Exness-এ দেখা যাবে।

## 4. Chart-এ যা দেখবেন
1. Range pos row-এ Bias ▼ + Prem হলে `SELL zone ✓`।
2. নতুন DT label-এ grade + TP1/TP2, পুরোনো label-এ ফল (✓/✗)।
3. সমস্যা হলে: `[Dual Trap] Show BUY/SELL labels` বন্ধ করে দেখুন error চলে যায় কিনা, তারপর জানান।
