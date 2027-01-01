# LQ-SD-PA v3.8.7 (MT5) — Range pos উন্নত

ফাইল: `LQ_v3.8.7_MT5.mq5` · আগের `LQ_v3.8.6_MT5.mq5` অপরিবর্তিত, দরকারে ফিরে যাওয়া যাবে।

**এক কথায়:** dashboard-এর "Range pos" ঘর এখন বলে দাম range-এর কোথায়, কোন দামের ওপারে গেলে BUY / SELL-এর দিক খোলে, আর উপরে-নিচে কতটা জায়গা আছে। চার্টে EQ line যোগ হয়েছে। **Signal, zone, SL/TP, tracker কিছুই বদলায়নি।**

## ১. Range pos ঘর
আগে: শুধু discount / premium %। এখন:

```
Disc 37% · wait SELL > 3574.05 (0.7 ATR)
high +3.7 · low -2.2 ATR · H1 Deep Disc 22%
```

| লেখা | মানে |
|---|---|
| `Deep Disc` `Disc` `EQ` `Prem` `Deep Prem` + % | range-এর ভেতরে দামের জায়গা। 0% = নিচের মাথা, 100% = উপরের মাথা, EQ = মাঝখান |
| `SELL side > P` | bias SELL, আর দাম EQ (`P`)-এর উপরে। premium / discount filter SELL আটকাবে না |
| `wait SELL > P (0.7 ATR)` | bias SELL, কিন্তু দাম এখনো নিচে। `P`-এর উপরে উঠতে 0.7 ATR বাকি |
| `BUY side < P` / `wait BUY < P` | একই কথা, BUY-এর জন্য |
| `no side (bias)` | bias কোনো দিকই অনুমতি দিচ্ছে না |
| `gate off` / `tight, gate off` / `gate waived` | filter বন্ধ / range খুব ছোট (2 ATR-এর কম) বলে বন্ধ / HTF trend মিলেছে বলে ছাড় |
| `OTE▲` `OTE▼` | দাম 62–79% retracement এলাকায়, bias-এর দিকে |
| `high +3.7 · low -2.2 ATR` | range-এর উপর ও নিচের মাথা কত ATR দূরে |
| `H1 Deep Disc 22%` | বড় timeframe-এর range-এ অবস্থান (M1, M5 → H1; M15 → H4)। শুধু তথ্য, কোনো filter এটা ব্যবহার করে না |

তৃতীয় লাইন মাঝে মাঝে আসে:

| লেখা | মানে |
|---|---|
| `⚠ SELL CE … in Disc · likely blocked` | setup তৈরি, কিন্তু entry-র দাম ভুল পাশে — সম্ভবত signal হবে না |
| `◆ SB range: …` | Silver Bullet এই মুহূর্তে আলাদা range দিয়ে বিচার করছে |
| `new range (5b ago) · was 24%` | নতুন swing এসে range বদলেছে, তাই % হঠাৎ লাফ দিয়েছে |

রং: সবুজ / লাল = দাম স্পষ্টভাবে অনুমোদিত পাশে, কমলা = ⚠ সতর্কতা, ধূসর = বাকি সব। যেমন শুধু BUY অনুমোদিত অথচ দাম premium-এ → ধূসর।

## ২. চার্টে EQ line
- মাঝখানের দাম dash-dot line-এ, বাঁ মাথায় লেখা `EQ 3708.73 · SELL above`।
- EQ শেষ বন্ধ candle পর্যন্ত হিসাব। নতুন swing confirm হলে range বদলায়, EQ-ও সরে। এটা repaint নয়।

## ৩. নতুন input (group "Range pos (v3.8.7)")
| Input | Default | কাজ |
|---|---|---|
| Detailed Range pos row | on | off দিলে v3.8.6-এর ছোট লেখা |
| Draw the dealing range on the chart | EQ only | Off / EQ / সব (range high, low ও OTE box সহ) |
| Alert: close on the allowed side of the range | **off** | bias এক দিকে থাকলে এবং candle EQ পার হয়ে সেই দিকে বন্ধ হলে একবার জানায় |

Alert আবার তৈরি হয় দাম উল্টো পাশে 60% / 40% পার হলে। পরিমাপে প্রতি symbol-এ দিনে: M5 প্রায় ৭টা, M15 ২–৩টা, M1 ৩৫–৩৮টা। M5 বা তার উপরে চালানো ভালো।

## ৪. ব্যবহার করার আগে জানুন
- **Range pos একটা অবস্থান, signal নয়।** ৫৩ দিনের XAUUSD, USTEC, EURUSD ডেটায় "সঠিক" পাশে থাকা, OTE-তে থাকা বা H1-এর সাথে মিল — কোনোটাতেই বাড়তি সুবিধা পাওয়া যায়নি। তাই ঘরে "SELL zone ✓" ধরনের লেখা রাখিনি।
- সবচেয়ে কাজের সংখ্যা **দুই মাথার দূরত্ব**: যে মাথা কাছে, দাম সাধারণত আগে সেটাই ছোঁয়। Target বসানোর আগে দেখুন।
- Default setting-এ setup signal খুব কম (Oct–Nov 2026-এ ০টা), v3.8.6-এর মতোই।

## ৫. চার্টে লাগানো
1. Navigator → Indicators → LQ → **LQ_v3.8.7_MT5** (না দেখালে right-click → Refresh)।
2. চার্ট থেকে v3.8.6 সরান, তারপর v3.8.7 বসান। নিজের setting থাকলে আগে "Save" করে নতুনটায় "Load" করুন।

## ৬. পরীক্ষা
| পরীক্ষা | ফল |
|---|---|
| MetaEditor compile | 0 error, 0 warning |
| v3.8.6-এর সাথে তুলনা (simulator; ৩ symbol × M1/M5/M15 × ৪ setting) | ৩৬ / ৩৬ একই signal ও event |
| Live বনাম history (repaint) | ৭২ / ৭২ একই |
| আসল MT5 চার্টে ছবি (XAUUSD M5, market বন্ধ) | ঘর, EQ line ও লেখা ঠিক জায়গায় |
| আসল Strategy Tester (XAUUSD M5, 2–30 Nov 2026, default + ঢিলা setting) | live = history = নতুন করে খোলা চার্ট; simulator-এর সাথে event মিলেছে (শুরুর candle-এর ১–২টা event ছাড়া) |

**যাচাই হয়নি:** চলতি market-এ চার্টের চেহারা, alert popup হাতে-কলমে, অন্য broker / symbol।
