# LQ-SD-PA v3.8.15 + LQ ICT v1.1 — নাম ঠিক (Exness Indie)

**Paste করার ফাইল দুইটি, আলাদা আলাদা indicator হিসেবে:**
1. `LQ_ICT_Unicorn_CRT_VWAP.v1.1_compact.py` (14.2 KB) — ICT Unicorn, CRT, VWAP
2. `liqudity_trap_trading.v3.8.15_compact.py` (142.7 KB) — মূল indicator

## কেন
LQ ICT v1.0-এ Exness বলেছে: ``name `sz` is reserved for a generated import alias and cannot be used``। Exness কিছু ছোট নাম নিজের জন্য রাখে, কিন্তু তালিকা docs-এ নেই।

## কী বদলেছে
শুধু code-এর ভিতরের নাম। v3.8.9 Exness-এ চলে, তাই তার ছোট নামগুলো নিরাপদ ধরা হয়েছে; তার বাইরের সব ১–৩ অক্ষরের নাম লম্বা করা হয়েছে (যেমন `sz` → `min_size`)। Setting, রঙ, signal, চেহারা আগের মতোই। কী কোথায় আছে: `CHANGELOG_v3.8.14_BN.md`।

## যাচাই (mock)
- ২০টি run (৩ symbol × 1m / 5m / 15m, দুই indicator, ভিন্ন setting সহ): LQ ICT v1.1 = v1.0, v3.8.15 = v3.8.14, output ও আঁকা হুবহু এক।
- Lint 0 error, 0 warning। Lint এখন এই ধরনের নামও ধরে।
- **Exness-এ এখনো চালানো হয়নি।**
