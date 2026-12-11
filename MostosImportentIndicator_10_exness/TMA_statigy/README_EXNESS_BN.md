# TEMA Trendline EMA Strategy PRO v1.00 — Exness Terminal (Indie) port

MT5 ফাইল `TEMA_Trendline_EMA_Pro.mq5`-এর একই engine, Exness web Terminal-এর Indie ভাষায়।
Exness Terminal `.mq5` লোড করতে পারে না; সেখানে paste করতে হবে এই Python-like ফাইল।

| ফাইল | কাজ |
|---|---|
| `TEMA_Trendline_EMA_Pro_EXNESS.py` | পূর্ণ source (764 লাইন, comments সহ) — পড়ার/এডিটের জন্য |
| `TEMA_Trendline_EMA_Pro_EXNESS_compact.py` | **Exness-এ paste করার ফাইল** (28 KB, AST-identical) |
| `tools/run_mock.py` | mock Indie runtime-এ আসল MT5 M1 bar দিয়ে টেস্ট (signal, win rate, draw budget) |

## 1. Exness-এ লোড

1. Exness Terminal → chart → **Indicators → Create / Script editor** (Indie editor)।
2. `TEMA_Trendline_EMA_Pro_EXNESS_compact.py`-এর পুরো টেক্সট paste → **Save / Add to chart**।
3. XAUUSD M1 (বা M3/M5/M15) chart-এ লাগান। Default = Standard mode, RR 1 : 1.5।
4. `Execution timed out` এলে `[1 General] Calculate from date` এ কাছের তারিখ দিন (যেমন `2026-12-01`)।

## 2. চার্টে কী দেখবেন

- EMA Fast (নীল) / Mid (লাল) / Slow (সাদা) লাইন। **EMA লাইনের রং plot style থেকে বদলান** (Indie-তে plot রং param দিয়ে বাঁধা যায় না)। EMA zone fill এই port-এ নেই (Indie `@plot.fill` নিজস্ব return value চায়, type অজানা; MT5 build-এ আছে)।
- Bearish trendline (লাল, lower highs) / Bullish trendline (lime, higher lows)। ভাঙলে dashed হয়ে break bar-এ কাটা থাকে।
- **BUY** / **SELL** label (candle-এর নিচে/উপরে) + `E .. SL .. TP .. RR 1:1.50` info label + Entry (হলুদ) / SL (লাল) / TP (lime) dotted level line।
- BUY / SELL circle marker (plot marker, size 3)।
- Dashboard table (18 সারি): Trend, EMA মান, Alignment, Bear/Bull trendline state, Setup state (pending/skip কারণ), Latest signal, Entry/SL/TP, RR, Signal status (OPEN / TP HIT / SL HIT), Signals / Pivots count।
- Trade resolve হলে label টেক্সট `BUY [TP]` / `BUY [SL]` হয়।

## 3. Signal logic (MT5 ফাইলের সাথে এক)

BUY (সব closed candle-এ):
1. আগের trend bearish (EMA 9 < 13 < 21 গত `trend_look` bar-এর মধ্যে; বন্ধ করা যায়)
2. valid bearish trendline আছে
3. candle close trendline-এর উপরে → breakout bar
4. EMA 9 × 13 cross up, breakout-এর `brk_win` bar আগে/পরে
5. EMA 9 > 13 > 21
6. close তিন EMA-র উপরে
7. bullish candle

| Mode | Confirmation bar-এ লাগবে | Entry |
|---|---|---|
| Aggressive | cross + EMA 9 > 13 | ওই bar-এর close |
| Standard (default) | cross + alignment + close above + bullish candle | ওই bar-এর close |
| Conservative | cross + alignment + close above, তারপর **retrace**: low EMA 9/13 ছোঁয় → bullish candle close EMA 9-এর উপরে | retrace-confirm bar-এর close |

`[5 Entry] Entry mode = EMA retrace` দিলে Aggressive/Standard-এও retrace step যোগ হয়। SELL = পুরো mirror।

SL: *Breakout candle* mode = min(breakout low, signal low, retrace low) − buffer (BUY); *ATR* = entry ∓ ATR×mult; *Fixed ticks*। SL distance < `min_sl` হলে signal হয় না। TP = SL distance × RR।

## 4. Alerts (Indie-র সীমা)

Indie-তে `alert()` নেই। তাই 8টা **marker output** (style NONE, চার্টে অদৃশ্য) event বহন করে:
BUY signal, SELL signal, bullish EMA cross, bearish EMA cross, trendline breakout, trendline breakdown, SL hit, TP hit।
Exness alert dialog-এ indicator-এর ওই output-এ "value is not NaN / crosses" alert বসান (Exness-এ custom-indicator alert সাপোর্ট নিশ্চিত নয় — আগের LQ/SMC port-এর মতোই)।

## 5. Non-repaint / Exness-safe design

- engine শুধু `is_closed_bar`-এ চলে; forming bar-এ কেবল provisional EMA মান return হয়, কোনো state/drawing বদলায় না (mock test-এ প্রতি bar-এ একটা intrabar call দিয়ে assert করা)।
- pivot `piv_r` bar পরে confirm; trendline anchor কখনো সরে না; signal যে bar-এ decide হয় সেখানেই থাকে।
- সব drawing closed bar-এ তৈরি (Exness intrabar rollback-এ হারায় না); live trendline-এর ডান প্রান্ত `ext_bars` দূরে (extend নেই)।
- প্রতি update সর্বোচ্চ 38 drawing change (Exness limit 100) — dashboard শুধু last bar-এ আঁকা হয়।
- Table TOP-LEFT pin: bottom position-এ `y = 0.99 − dash_h`, right-এ `x = 0.995 − dash_w`।
- block-scope checker (`indie_scope_chk.py`): 0 issue। `datetime.strptime` নেই (parse_ymd হাতে লেখা)। Indie-র `max`/`min` শুধু 2 argument নেয় (nested করা)।

## 6. Mock test (আসল MT5 M1 bar, SMC_Pattern/tools/realdata/data)

```
python -X utf8 tools/run_mock.py Standard 60
```

| Symbol | TF | Bars | Mode | Signals | Win rate (TP/SL first touch) | MT5 tester (ref) |
|---|---|---|---|---|---|---|
| XAUUSD | M1 | 72 726 | Aggressive | 2 642 | 40.9 % | 40.1 % |
| XAUUSD | M1 | 72 726 | Standard | 1 886 | 40.5 % | 40.4 % |
| XAUUSD | M1 | 72 726 | Conservative | 1 052 | 42.4 % | 41.0 % |
| XAUUSD | M5 | 14 548 | Standard | 369 | 40.1 % | – |
| EURUSD | M1 | 79 156 | Standard | 902 | 41.1 % | 38.6 % |
| USTEC | M1 | 74 873 | Standard | 1 973 | 40.3 % | – |

Signal density ও win rate MT5 build-এর সাথে মেলে (MT5 ~2 বছর data, mock ~2.5 মাস — তাই সংখ্যা আলাদা, হার এক)। RR 1.5-এ breakeven = 40 % → raw signal-এ নিজস্ব edge নেই; session / HTF filter লাগবে (MT5 `Backtest_Validation.md` দেখুন)।

## 7. এখনো যা করা হয়নি

- Exness compile round 1: `max(a,b,c,d)` → 2-arg nested (fixed); round 2: `@plot.fill` output count error → fill বাদ (fixed)। `@param.color` এখনো Exness-এ unverified।
- `[7 Colors]` param শুধু drawing-এর রং বদলায়; EMA line/marker রং plot style থেকে।
