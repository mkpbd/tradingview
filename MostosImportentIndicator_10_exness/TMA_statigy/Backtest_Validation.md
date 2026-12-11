# Backtest & Validation — TEMA Trendline EMA Strategy PRO (MT5)

## 1. Signal validation methodology

### 1.1 Non-repaint / live-vs-history consistency (automated)

`tests/TEMA_RepaintTest.mq5` runs in the MT5 Strategy Tester:

1. Handle **A** of the indicator is created at the start of the test and read on every new bar,
   so the indicator follows its incremental real-time path (`prev_calculated > 0`, one closed
   bar per call, alerts active).
2. When the test ends, handle **B** is created with an input that changes nothing in the logic
   (EMA width). MT5 treats it as a new instance and it recalculates the **whole** history in one
   pass (`prev_calculated = 0`).
3. Buffers 0..10 (EMA 9/13/21, zone ×2, BUY arrow, SELL arrow, signal, entry, SL, TP) of A and B
   are compared on every closed bar. Any difference means a signal appeared, moved or vanished
   between the live path and the history path — i.e. repainting.
4. The EA then walks forward from every signal bar to the first bar that touches TP or SL
   (SL wins a tie) and prints a win/loss tally per side, the average SL distance and the average
   number of bars to exit.

Run it: Strategy Tester → Expert `TEMA\TEMA_RepaintTest` → symbol / timeframe → *Open prices
only* is enough (the indicator uses closed bars) → Start → read the **Journal**.
Headless: `terminal64.exe /config:tester.ini` with `[Tester] Expert=TEMA\TEMA_RepaintTest …`
and `[TesterInputs] TMode=1`.

### 1.2 Manual chart checks (to do on a live chart)

| # | Check | Expected |
|---|---|---|
| M1 | Attach on XAUUSD M1, let 30+ bars form | Arrows/labels never appear on the forming bar; a new signal appears only after a bar closes |
| M2 | Note a signal's bar time, entry, SL, TP; press F5 / change TF and back | Same bar, same prices (full rebuild reproduces it) |
| M3 | Scroll back 2000 bars | Trendlines connect only confirmed swing points; no line anchored on the last `PivotRight` bars |
| M4 | Compare the dashboard EMA values with the Data Window | Identical |
| M5 | Switch to a 3-digit XAUUSD symbol (e.g. `XAUUSDm` if your account has it) | Points inputs scale with `_Point`; prices show 3 decimals |
| M6 | Set *Show latest signal only* | Older arrows/labels/lines removed, newest kept |
| M7 | Set *Max historical signals* = 5 | At most 5 signal sets on the chart, oldest removed first |
| M8 | Remove the indicator | All `TEMA_*` objects disappear |
| M9 | Alerts: enable popup, wait for a bar close that produces a cross/breakout/signal | One popup per event per bar; nothing during the initial load |

---

## 2. Test results (this PC, Exness demo history)

Environment: MT5 build on this PC, MetaEditor compile `0 errors, 0 warnings`, Strategy Tester
*Open prices only*, EA window 2026.11.24 → 2026.12.10, indicator inputs = defaults except mode
and *Bars to calculate = 0* (whole history, so both instances start on the same bar).

### 2.1 Repaint test

| Run | Symbol / TF | Values compared | Mismatches | Result |
|---|---|---|---|---|
| Aggressive | XAUUSD M1 | 7 425 627 | 0 | PASS |
| Standard | XAUUSD M1 | 7 425 627 | 0 | PASS |
| Conservative | XAUUSD M1 | 7 425 627 | 0 | PASS |
| Standard | EURUSD M1 | 7 934 894 | 0 | PASS |

(11 buffers × ~675 000 / ~721 000 closed M1 bars, 2025.01.02 → 2026.12.09.)

### 2.2 Outcome tally (raw signals, TP/SL first touch, no spread, no costs)

| Mode | Symbol | Signals | BUY W / L | SELL W / L | Win rate | Avg SL (pts) | Avg bars to exit |
|---|---|---|---|---|---|---|---|
| Aggressive | XAUUSD M1 | 24 471 | 4 787 / 7 347 | 5 033 / 7 304 | 40.1 % | 304 | 13.2 |
| Standard | XAUUSD M1 | 17 581 | 3 473 / 5 365 | 3 638 / 5 105 | 40.4 % | 376 | 19.7 |
| Conservative | XAUUSD M1 | 9 327 | 1 837 / 2 792 | 1 991 / 2 707 | 41.0 % | 454 | 28.2 |
| Standard | EURUSD M1 | 9 939 | 1 841 / 3 108 | 1 998 / 2 992 | 38.6 % | 46 | 31.1 |

Reading the numbers:

* With RR 1:1.5 the break-even win rate is 40 %. The raw, unfiltered M1 signal set is therefore
  **around break-even before spread and commission**, i.e. it has no edge on its own. This is
  the expected behaviour of a mechanical trendline-break + EMA template on M1: it is a
  *signal framework*, and the trader's filters (session, higher-timeframe bias, news, spread)
  are what turn it into a strategy.
* Conservative mode removes ~half the signals and has the best win rate and the widest SL;
  Aggressive has the most signals, smallest SL and fastest exits.
* On XAUUSD M1 the Standard mode produces roughly 35 signals per trading day; on EURUSD ~20.
  Use M5 / M15, a larger *Pivot left/right* (5/5), *Breakout buffer* > 0 or *Require previous
  trend* with a shorter lookback to thin them out.
* The tally counts every signal, including overlapping ones in the same direction. It is a
  property of the signal logic, not a portfolio simulation.

---

## 3. Test results template (fill in for your own runs)

```
Date ............ : ____-__-__
Build ........... : TEMA_Trendline_EMA_Pro v1.00  (compile: __ errors / __ warnings)
Broker / account  : Exness ______ (demo / real), server GMT ___
Symbol / TF ..... : ________ / ____    digits ___   point ______
History window .. : ____-__-__ -> ____-__-__   (closed bars: ______)
Mode / Entry .... : Aggressive | Standard | Conservative  /  Close | EMA retrace
SL mode / RR .... : Candle | ATR | Fixed  /  1 : ___   SL buffer ___ pts   Min SL ___ pts
Pivots L/R ...... : ___ / ___    Break window ___   Retrace window ___

Repaint test ...  : values compared ________  mismatches ____  -> PASS / FAIL
Outcome tally ..  : signals ____  BUY __ W / __ L   SELL __ W / __ L   win rate ___ %
                    avg SL ____ pts   avg bars to exit ____
Manual checks ..  : M1 [ ] M2 [ ] M3 [ ] M4 [ ] M5 [ ] M6 [ ] M7 [ ] M8 [ ] M9 [ ]
Notes ..........  :
```

---

## 4. Known limitations

1. **Pivot delay.** A swing is confirmed `PivotRight` bars late (default 3). Trendlines and
   therefore breakouts are only possible after that delay; a very fast reversal can break the
   "line" before it exists, and no signal is produced for it.
2. **Trendline value vs drawn line.** Breakouts are computed on a bar-index slope (constant
   price change per bar). The `OBJ_TREND` object is drawn through the same two pivot times, so
   it matches on continuous data but can drift slightly across weekend / session gaps where MT5
   interpolates by time.
3. **One pending setup at a time.** A new breakout in either direction replaces the pending
   setup. One signal per breakout.
4. **SL from the breakout candle** can be far from the entry when the breakout candle is large
   or the confirmation arrives several bars later (see the 2026.12.09 22:17 SELL in the tester
   log: SL 33 $ away on gold). Use the ATR or Fixed SL mode, or a tighter *Break window*, when
   that matters.
5. **Outcome tally ignores spread, commission, slippage and overlapping positions.** It is a
   logic check, not a P&L backtest. The indicator does not trade; a real backtest needs an EA
   (section 7 of the README shows how to read the buffers).
6. **Alerts in the Strategy Tester** are written to the Journal only; push/sound do not fire
   there.
7. **Transparency.** MT5 chart objects (lines, labels, rectangle labels) have no alpha channel;
   only the EMA zone fill (DRAW_FILLING) is translucent.
8. **History rebuilds.** When MT5 reloads history (`prev_calculated = 0`) all objects are deleted
   and recreated from scratch. The result is identical (section 2.1), but the chart flickers once
   and the *alert once per bar* memory is reset, so an event on the most recent closed bar may
   alert again after such a reload.
9. **Not run on a live chart by the author.** Everything above was verified in the Strategy
   Tester and by compiling; the manual checks in section 1.2 are for the live-chart pass.
