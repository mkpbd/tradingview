# LQ-SD-PA v3.8.14 + LQ ICT v1.0 — এক indicator ভেঙে দুইটি (Exness Indie)

> **এখন v3.8.15 + LQ ICT v1.1 paste করুন** (`CHANGELOG_v3.8.15_BN.md`)। LQ ICT v1.0 Exness-এ `sz` নামে আটকেছে।

**Paste করার ফাইল দুইটি, আলাদা আলাদা indicator হিসেবে:**
1. `LQ_ICT_Unicorn_CRT_VWAP.v1.0_compact.py` (13.5 KB) — ICT Unicorn, CRT, VWAP
2. `liqudity_trap_trading.v3.8.14_compact.py` (141.5 KB) — মূল indicator

## 1. কেন
v3.8.13 Exness-এ "Something went wrong. Please try again" দিয়েছে; কোনো line number দেয়নি। সবচেয়ে সম্ভাব্য কারণ **code-এর পরিমাণ**। Compact করলে KB কমে, কিন্তু Exness-কে একই পরিমাণ code compile করতে হয়:

| ফাইল | Code node | Exness |
|---|---|---|
| LQ v3.8.9 | 44,740 | চলে |
| SMC P2 | 47,973 | চলেনি |
| SMC PROBE_B | 48,856 | চলেনি |
| LQ v3.8.13 | 50,591 | এই error |
| **LQ v3.8.14** | **44,723** | পরীক্ষা বাকি |
| **LQ ICT v1.0** | **4,879** | পরীক্ষা বাকি |

এটা মাপ থেকে অনুমান, Exness নিজে কারণ বলেনি। আগে KB ধরে "155 KB নিরাপদ" বলা হয়েছিল, সেটা ভুল ছিল।

## 2. কী কোথায়
- **LQ ICT v1.0:** v3.8.13-এর HTF Unicorn, HTF CRT আর v3.8.12-এর VWAP, একই নিয়ম, একই setting (রঙ, width সহ)। নিজের HTF setting আছে (`Auto`: 1m → 15m, 5m → 1h), তাই এটা বদলালে মূল indicator-এর signal বদলায় না।
- **LQ-SD-PA v3.8.14:** v3.8.11-এর সব কিছু (draw limit, Bottom dashboard সহ)। পুরোনো chart-TF Unicorn বাদ। `[HP S&D] FVG / imbalance filter` setting বাদ, কারণ ওটার কোনো কাজ ছিল না। BUY / SELL একই।

## 3. যাচাই (mock)
- v3.8.14 বনাম v3.8.11 (Unicorn off): ১৩টি run (৩ symbol × 1m / 5m / 15m + ভিন্ন setting), ২৪টি output, প্রতিটি আঁকা আর chart-এর চেহারা হুবহু এক।
- LQ ICT বনাম v3.8.13: ৩ symbol × 1m / 5m / 15m, প্রতি bar-এ Unicorn, CRT, label আর VWAP হুবহু এক (0 অমিল)।
- Lint 0 error। v3.8.14-এ v3.8.9-এর বাইরে নতুন কোনো Indie ফিচার নেই।
- LQ ICT-তে `@param.color`, `plot.Line`, `self.volume` আছে: docs-এ আছে, Exness-এ প্রথমবার।
- **Exness-এ এখনো চালানো হয়নি।**
