# Changing the LQ MT5 file

## Invariants - breaking one causes repaint or a silent regression
1. `OnCalculate` processes bars `g_lastDone+1 … rates_total-2` once each. The forming bar is in the arrays and must not be read.
   Inside modules use `O(k) H(k) L(k) C(k)`, k ≥ 0 = bars back from the bar being processed.
2. HTF values come from `FeedPrev` = last **completed** HTF bar. `FeedIdx` itself points at the bar that contains now: reading it is lookahead.
   Feeds are reloaded on every new bar with a sliding window: **feed indices shift, times do not**. Store times.
3. `NA` is NaN: every comparison with it is false. `PMin` / `PMax` return NA when **either** value is NA: a stop built with them vanishes, use `if(!isna(x)) s = MathMin(s, x)`. Test with `isna()`. Empty ints are `NAI` (INT_MIN): test with `isnai()` before subtracting.
4. Every global that survives a bar needs a line in `ResetState()`, else a history reload (timeframe change, reconnect) starts dirty.
   `lint` reports missing ones; an array that is only pushed to counts too.
5. Module order in `ProcessBar` is part of the logic: M3 M4 M4B M5 M6 M7 M9 M10 M11 M12 M13 M14 M16 M16B M17 M18 M19, then drawing.
   Some modules read the previous bar's value of a later one on purpose (`dirLock`, `pNbTop`). Do not reorder.
6. `ARemove` shifts indices: loop downwards, keep no index across a removal.
7. Objects only through `LineNew` / `BoxNew` / `Mark` / `LblNew` (prefix, cap, deletion). Fills belong on the canvas (`BoxNew`).
8. Pixel positions are true only for one view: anything placed in pixels must be covered by `ViewSig`.
9. `Notify` and `Journal` only: both are silent on history. A direct `Alert` fires thousands of times at load.
10. Buffers stay `EMPTY_VALUE` on the forming bar.

## MQL5 facts that cost time here
- **`input group` counts as a parameter in `iCustom`**: pass `""` for it, also for the first group. Wrong list → error 4002. Simplest: no parameters.
- In the tester `TimeGMT()` equals server time → set `i_srvGmt` (MetaQuotes-Demo +2 winter / +3 summer, Exness 0).
- Structs and arrays go by reference (`const X &x`, `const int &a[]`); there is no reference to an array element - index each time.
- Keep the file UTF-8 with BOM: labels contain ◉ ◆ ◬. Do not rewrite it with a tool that changes the encoding.
- Hidden / `INDICATOR_CALCULATIONS` buffers can be read with `CopyBuffer`; the repo tool uses that for its probe.
- New buffer: `#property indicator_buffers` / `indicator_plots`, label lines, `SetIndexBuffer`, `EMPTY_VALUE` initialisation, append at the end.

For any other MQL5 API detail look it up (Context7 `/websites/mql5_en_book`, mql5.com/docs).

## New version recipe
1. `git status --short liqudity`; copy to `liqudity/LQ_v<new>_MT5.mq5`. Change the seven stamps: header line 2, `#property copyright`,
   `#property version`, `PFX`, `CVNAME`, dashboard title `c0[0]`, `INDICATOR_SHORTNAME`; also the description lines.
2. Append inputs in a new group at the end, default chosen on purpose; off = old behaviour.
3. `lint` → 0 errors, every warning explained. `compile` → 0 errors, 0 warnings.
4. Regression, switch off: `sim NEW --compare OLD --set <switch>=false --sym XAUUSD,USTEC,EURUSD --tf M5 --brief`, again with `--tf M15` and `--tf M1 --from 2026.11.16`.
   The defaults print no signal and prove little, so always add `--variant "$OPEN"` and `--variant "$OPEN mcEntryMode=MC_PRX"` with
   `OPEN="shiftSrc=SH_CISD biasFilter=BF_OFF tierMode=TM_B minScore=35 mcReqPD=false"`. Every COMPARE line must say IDENTICAL, no INPUT ORDER message.
   Long / short symmetry: `sim --data` with price-inverted bars (`K - price`, high and low swapped) must give the mirrored events; it found 29 unmatched signals in v3.8.7, 1 in v3.8.8.
5. Switch on, same settings: exit code 0 (live = history), and the events must differ from switch off where the feature claims an effect - otherwise it does nothing.
6. `CHANGELOG_v<new>_MT5_BN.md`: what changed, new inputs, measured counts with the command, what is not verified.
7. `lq-mt5-auditor` agent. Then `compile --deploy`, tell the user to remove and re-attach the indicator and what to look at.
8. Terminal closed: `test NEW --variant "..."` in the background → exit 0. Terminal open: ask the user to close it.

If `sim` or `test` says a hook line was not found, the code around the probe points moved: adapt `instrument()` / `transpile()` in
`scripts/lq_mt5.py`. A C++ build error points to an MQL5 function missing in `scripts/sim/mql_shim.h`: add it there.

## Errors
| Message | Cause here |
|---|---|
| `undeclared identifier` | global declared below its first use is fine in MQL5, a misspelled enum name is not |
| `possible loss of data due to type conversion` | `datetime` / `long` to `int`; cast on purpose |
| `array out of range` (Experts log) | index kept across `ARemove`, or k reaching before bar 0. The sim stops with the same message |
| `cannot load custom indicator [4002]` / `4802` | iCustom parameter list / path: `LQ\\LQ_v3.8.8_MT5` with the .ex5 under `MQL5/Indicators/LQ/` |
| chart shows the old version | not deployed, or indicator not removed and attached again |
| tool: MetaTrader is running | the tester needs a closed terminal; ask the user |
| tool: MetaTrader updated itself | the launch was used up by LiveUpdate; close that window, run again |
| tester waits ~9 minutes | login expired ("Invalid account"); the user logs in once |
| slow on load | `i_calcBars` too large |
