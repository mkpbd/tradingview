# TEMA Trendline EMA Strategy PRO — MetaTrader 5 (Exness MT5)

Native MQL5 chart indicator. No TradingView, Python, DLL or external service. Built from the
specification in `claudeCode.txt`.

| Item | Value |
|---|---|
| Source | `TEMA_Trendline_EMA_Pro.mq5` (compiled with MetaEditor: 0 errors, 0 warnings) |
| Binary | `TEMA_Trendline_EMA_Pro.ex5` |
| Test EA | `tests/TEMA_RepaintTest.mq5` (Strategy Tester: live-vs-history comparison + outcome tally) |
| Validation | `Backtest_Validation.md` |
| Primary symbol / TF | XAUUSD, M1 (also M3 / M5 / M15; any MT5 symbol) |

> Note: this is for the **MT5 desktop terminal**. The Exness *web* Terminal uses the Indie
> language and cannot load `.mq5` files.

---

## 1. Installation

1. Open MetaTrader 5 (Exness) → **File → Open Data Folder**.
2. Go to `MQL5\Indicators\` and create a folder `TEMA` (optional, keeps things tidy).
3. Copy `TEMA_Trendline_EMA_Pro.mq5` **and** `TEMA_Trendline_EMA_Pro.ex5` into it.
4. If you copied only the `.mq5`: open it in MetaEditor (F4 in the terminal) and press **F7**
   (Compile). You should see `0 errors, 0 warnings`.
5. Back in the terminal: **Navigator → Indicators → (refresh / right-click → Refresh)** →
   drag `TEMA_Trendline_EMA_Pro` onto an XAUUSD M1 chart.
6. In the indicator dialog, **Common** tab → tick *Allow DLL imports* is **not** required.
   Nothing external is used.

For push notifications: **Tools → Options → Notifications** → enable and enter your MetaQuotes ID,
then set *Push notification = true* in group 9.

For sounds: the default `alert.wav` ships with MT5 (`Sounds\` folder). Any `.wav` placed in
`<data folder>\Sounds\` can be named in *Sound file*.

### Bangla quick start (সংক্ষিপ্ত)

MT5 → File → Open Data Folder → `MQL5\Indicators\TEMA\` ফোল্ডারে `.mq5` + `.ex5` কপি করুন →
Navigator refresh → XAUUSD M1 চার্টে drag করুন। Default = **Standard** mode, RR 1:1.5।
BUY = লাল (bearish) trendline-এর উপরে candle close + EMA 9 > 13 > 21 + bullish candle।
SELL = সবুজ (bullish) trendline-এর নিচে close + EMA 9 < 13 < 21 + bearish candle।
সব signal **closed candle**-এ আসে, repaint করে না।

---

## 2. How the strategy works

### 2.1 Building blocks

| Block | Implementation |
|---|---|
| EMA 9 / 13 / 21 | Native `iMA(..., MODE_EMA)` handles → `CopyBuffer()` into plot buffers. Periods, colours, width and visibility are inputs. |
| EMA zone | `DRAW_FILLING` between EMA Fast and EMA Slow. Green while Fast > Slow, red otherwise (native semi-transparent fill). |
| Swing points | Swing High at bar P = `high[P]` strictly above the `PivotLeft` bars before it and the `PivotRight` bars after it. Swing Low is the mirror. A pivot is **confirmed** only when the `PivotRight`-th bar after it has closed. |
| Bearish trendline | Drawn through confirmed **lower highs**. Anchor A = first high of the current run of lower highs, anchor B = newest lower high. If any intermediate high pokes above the A→B line, A falls back to the previous high (always a clean line). Extended to the right as a ray. |
| Bullish trendline | Same with confirmed **higher lows**. |
| Breakout / breakdown | A bar **closes** above the bearish line (+ optional point buffer) → *bullish breakout*; a bar closes below the bullish line → *bearish breakdown*. The broken line is cut at the break bar and kept as a dashed historical line (configurable). A pivot forming above/below a line without a close through it = *wick invalidation*; the line is retired and **no** signal is produced. |
| EMA cross | EMA Fast crossing EMA Mid on a closed bar. Remembered as “last cross bar”. |

### 2.2 BUY signal

All on **closed** bars:

1. *Previous direction bearish* — the EMAs were aligned 9 < 13 < 21 at least once within the last
   `Previous-trend lookback` bars (group 1; can be switched off).
2. A valid (unbroken) bearish trendline exists.
3. Price closes above the bearish trendline → **breakout bar** (reference low stored).
4. EMA 9 crossed above EMA 13 within `Bars allowed between breakout and confirmation` bars
   before or after the breakout (group 4; can be switched off).
5. Alignment EMA 9 > EMA 13 > EMA 21.
6. Close above all three EMAs.
7. Bullish candle (close > open).

What each **Trading mode** (group 1) requires after the breakout:

| Mode | Conditions checked on the confirmation bar | Entry |
|---|---|---|
| Aggressive | (4) cross + EMA 9 > EMA 13 | close of that bar |
| **Standard** (default) | (4) + (5) + (6) + (7) | close of that bar |
| Conservative | (4) + (5) + (6), then wait for a **retracement**: a bar whose low touches the retracement EMA (9 or 13), followed by a bullish candle closing back above EMA 9 while EMA 9 > EMA 13 | close of the retracement-confirmation bar |

*Entry mode = EMA retracement* (group 5) adds the same retracement step to Aggressive / Standard.

The setup is dropped (dashboard row *Setup* says why) when: the confirmation window expires, the
retracement window expires, price closes beyond EMA 21 while waiting for the retracement, or the
SL distance would be below the minimum.

### 2.3 SELL signal

Exact mirror: bullish trendline (higher lows) broken by a close below it, EMA 9 crosses below
EMA 13, alignment 9 < 13 < 21, close below all EMAs, bearish candle; conservative = retrace up to
the EMA then a bearish candle closing back below EMA 9.

### 2.4 Stop Loss / Take Profit

| Setting (group 6) | Behaviour |
|---|---|
| SL mode = *Breakout candle* (default) | BUY: SL = lowest of (breakout-candle low, signal-candle low, retracement low) − buffer. SELL: mirror with highs. This guarantees the SL is below/above the entry even when the signal comes a few bars after the breakout. |
| SL mode = *ATR* | SL = entry ∓ ATR(period) × multiplier ∓ buffer. |
| SL mode = *Fixed points* | SL = entry ∓ fixed points ∓ buffer. |
| Minimum SL distance | If the SL distance is 0 or below this many points the signal is **not** generated. |
| Risk : Reward | TP = entry ± SL-distance × RR (default 1.5). |

Points are the symbol's `_Point`, so 2-digit and 3-digit XAUUSD feeds both work; all prices are
shown with the symbol's `_Digits`.

The indicator **never** opens, modifies or closes orders.

---

## 3. What you see on the chart

| Element | Object |
|---|---|
| EMA 9 (blue), EMA 13 (red), EMA 21 (white) | plot buffers |
| EMA zone fill | plot buffer (DRAW_FILLING) |
| Bearish trendline (red) / bullish trendline (lime) | `OBJ_TREND`, name `TEMA_BEARTL_<t1>_<t2>` / `TEMA_BULLTL_...` |
| BUY arrow (lime, 233) below the candle / SELL arrow (red, 234) above | arrow buffers; size = *Signal arrow size* |
| “BUY” / “SELL” label + info line `E .. SL .. TP .. RR 1:1.50` | `OBJ_TEXT`, names `TEMA_LBL_B_<time>`, `TEMA_INF_...`. When the trade resolves the label becomes `BUY [TP]` / `BUY [SL]`. |
| Entry (yellow) / SL (red) / TP (lime) level lines, `Level line length` bars long | `OBJ_TREND`, names `TEMA_ENT_`, `TEMA_SL_`, `TEMA_TP_` |
| Dashboard | `OBJ_RECTANGLE_LABEL` + `OBJ_LABEL` rows, names `TEMA_DASH_*` |

Every object name contains the bar time, so there are no duplicates and all of them disappear
when the indicator is removed (`OnDeinit` → `ObjectsDeleteAll(0, "TEMA_")`).

Data window (Ctrl+D) shows: EMA values, `Signal (+1 BUY / -1 SELL)`, `Entry`, `Stop Loss`,
`Take Profit` on the signal bar — these buffers (7..10) are what an EA can read via `iCustom`.

### Dashboard rows

Indicator name + mode · Symbol · Timeframe (+ current bar time) · Market Trend (BULLISH /
BEARISH / RANGING from the last closed bar) · EMA 9 / 13 / 21 values (forming bar) · EMA
Alignment · Bear Trendline status · Bull Trendline status · Setup (pending setup stage or the
reason the last one was dropped) · Latest Signal · Entry · Stop Loss (+ points) · Take Profit
(+ points) · Risk Reward · Signal Status (OPEN / TP HIT / SL HIT) · Signals / Pivots counters.

---

## 4. Settings guide (9 input groups)

**1. General** — Trading mode (Aggressive / Standard / Conservative); *Bars to calculate*
(0 = whole history, default 5000 — keep it modest on M1); *Require previous trend* + lookback.

**2. EMA** — three periods, applied price, show/hide each EMA, width, EMA zone on/off.

**3. Trendline** — pivot left/right (default 3/3), show trendlines, *Max bars between anchors*
(300), *expires after N bars* without a break (500), *Breakout buffer* in points, keep broken
lines, keep replaced lines, max historical lines, width, style.

**4. Signal** — require EMA 9/13 cross + window (10 bars), show historical signals, latest only,
max signals kept (50), arrows on/off + size, labels on/off, Entry/SL/TP info text, label font.

**5. Entry** — entry mode (close / EMA retrace), retracement EMA (9 or 13), retracement window,
Entry / SL / TP line toggles, line length, width, style.

**6. Risk Management** — RR, SL mode, SL buffer points, ATR period + multiplier, fixed SL points,
minimum SL distance.

**7. Colors & Visual** — every colour: EMA 9/13/21, bull/bear trendline, BUY/SELL arrow,
BUY/SELL label, Entry/SL/TP lines, bull/bear EMA zone. (MT5 chart objects do not support alpha;
the EMA zone fill is the one element the platform draws translucent.)

**8. Dashboard** — on/off, corner, X/Y offset, width, row height, font size, font name,
background, border, text, bullish and bearish colours.

**9. Alerts** — master on/off, popup, push, sound (+ file), and per-event toggles: BUY/SELL
signal, EMA 9/13 crossover, trendline breakout/breakdown, SL/TP hit.

### Suggested presets

| Use | Mode | Entry | SL mode | RR | Notes |
|---|---|---|---|---|---|
| XAUUSD M1 scalping (default) | Standard | Close | Breakout candle | 1.5 | SL buffer 10–20 pts on 2-digit gold |
| XAUUSD M5 | Standard | Close | ATR 14 × 1.5 | 1.5–2 | fewer, cleaner lines |
| Lower frequency | Conservative | (forced retrace) | Breakout candle | 2 | ~half the signals of Standard |
| Fast / more signals | Aggressive | Close | ATR | 1.5 | expect more whipsaws |

---

## 5. Alerts

Each event fires **once per candle** (the bar time is remembered per event type), only on the
bar that has just closed in real time — never while the history is being calculated and never on
the forming bar. The message is `SYMBOL TF | text`, e.g.

```
XAUUSD M1 | BUY signal | Entry 3788.33 SL 3783.15 TP 3796.10 RR 1:1.50 | Standard
XAUUSD M1 | Bearish trendline BREAKOUT, close 3788.33 above line 3786.38
XAUUSD M1 | BUY signal of 2026.12.09 22:39 -> TAKE PROFIT hit @ 3796.10
```

Events: BUY signal, SELL signal, bullish EMA crossover, bearish EMA crossover, trendline
breakout, trendline breakdown, Stop Loss hit, Take Profit hit. SL/TP hits are judged on closed
bars (low ≤ SL / high ≥ TP for BUY); if both are touched inside one bar the SL counts.

---

## 6. Non-repainting explanation

* **Closed bars only.** `OnCalculate` runs the engine for bars `0 .. rates_total-2`. The forming
  bar (`rates_total-1`) is used only for the EMA plots and the dashboard values; no pivot, cross,
  breakout or signal is evaluated on it.
* **Pivot confirmation delay.** A swing at bar P needs `PivotRight` closed bars after it. With the
  default 3 the trendline can only be built 3 bars after the swing, and a breakout is checked
  from the confirmation bar onward. That delay is the price of never moving a pivot.
* **Trendline anchors never move.** A line is created once, from two confirmed pivots. New lower
  highs create a *new* line (the old one is deleted or kept as history); a break cuts the line at
  the break bar. Nothing is redrawn backwards.
* **Signals are stamped where they are decided.** The arrow, label and levels sit on the bar whose
  close satisfied the conditions. Later bars cannot delete or move them (the only deletions are
  the user options *latest signal only* and *max signals kept*).
* **No future data.** All conditions use `[i]` and `[i-1]`; pivots use bars `P-left .. P+right`
  where `P+right` is the current closed bar.
* **Incremental.** `prev_calculated` is honoured: on a new bar only the newly closed bar is
  processed; `CopyBuffer` copies only the new elements. A full rebuild (objects deleted, state
  reset) happens only when the terminal reports `prev_calculated = 0` (history reload / timeframe
  change), and the rebuild reproduces exactly the same signals — verified by the Strategy Tester
  comparison in `Backtest_Validation.md` (0 mismatches over ~675 000 M1 bars).
* **Handles / resources.** Four handles (3 × iMA, 1 × iATR) created in `OnInit`, released in
  `OnDeinit`; `BarsCalculated` is checked before copying so the indicator waits for the handles
  instead of drawing partial data.

What *does* change after the fact, by design: the “BUY” label text gains `[TP]` / `[SL]` when
the trade resolves, and the dashboard's status row — these are annotations, not signals.

---

## 7. Using the signals from an EA

```mql5
// inputs in declaration order; each "input group" line counts as one (string) parameter
int h = iCustom(_Symbol, _Period, "TEMA\\TEMA_Trendline_EMA_Pro",
                "", 1 /*Standard*/, 0 /*all bars*/, true, 30,
                "", 9, 13, 21, PRICE_CLOSE, true, true, true, 1);
double sig[1], en[1], sl[1], tp[1];
CopyBuffer(h, 7, 1, 1, sig);   // last closed bar: +1 BUY, -1 SELL, 0 none
CopyBuffer(h, 8, 1, 1, en);    // entry
CopyBuffer(h, 9, 1, 1, sl);    // stop loss
CopyBuffer(h, 10, 1, 1, tp);   // take profit
```

`tests/TEMA_RepaintTest.mq5` is a complete example of this (plus the consistency check).

---

## 8. Files

```
TMA_statigy/
├── TEMA_Trendline_EMA_Pro.mq5    source
├── TEMA_Trendline_EMA_Pro.ex5    compiled (MetaEditor build on this PC)
├── README.md                     this file
├── Backtest_Validation.md        methodology, results, limitations
├── claudeCode.txt                original specification
└── tests/TEMA_RepaintTest.mq5    Strategy Tester EA (non-repaint + outcome tally)
```
