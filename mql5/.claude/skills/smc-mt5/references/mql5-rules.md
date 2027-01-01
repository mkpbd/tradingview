# Changing the SMC MT5 file

## Invariants - breaking one of these causes repaint or a silent regression
1. `OnCalculate` processes bars `g_lastDone+1 … rates_total-2` once each. `gH[g_last]` (forming bar) is visible in the arrays and must not be read. A pivot is
   valid at bar j only with centre j-n.
2. Feeds (`FeedLoad`, `FeedIdx`) are reloaded on every new bar: **feed indices shift, candle times do not**. Store times. Newest usable candle = `FeedIdx(f, gT[g_bi]) - 1`.
3. `NA` is NaN: every comparison with it is false. Test with `isna()` before arithmetic; `x != NA` is always true.
4. New state needs a line in `ResetAll()` (or `IxReset()`), else a history reload (timeframe change, reconnect) starts dirty. Per-bar flags reset in `ft.Reset()` / `st.Reset()`.
5. `ARemove` shifts indices: loop downwards, never keep an index across a removal. `ixS` is capped at 16, `g_zones` at 60, `g_fvgs` at 40.
6. New objects through `LineNew` / `TextNew` / `BoxNew` / `Lbl` (prefix, FIFO cap, deletion). Every list of names needs a cap. Filled rectangles XOR in MT5: fills belong on the
   canvas (`BoxNew`), never `OBJPROP_FILL`.
7. `Notify` only: it is silent on history (`g_live`). A direct `Alert` fires thousands of times at load.
8. A new module reads engine state after it is final (where `IxRun` is called) and writes none of `g_cx g_sx ft st g_zones g_lv g_fvgs`.

## MQL5 facts that cost time here
- **`input group` counts as a parameter in `iCustom`**: pass `""` for it. Wrong count or type → `cannot load custom indicator [4002]`. Simplest: no parameters (defaults).
- Buffers: `#property indicator_buffers` and `indicator_plots`, the label / type lines, `SetIndexBuffer`, the loop in `OnInit`, both `EMPTY_VALUE` blocks in `OnCalculate`.
- Structs and arrays are passed by reference only: `const X &x`, `const int &a[]`. There is no reference to an array element (`Zone &z = g_zones[i]` fails): index each time.
- Local names may hide the functions `O H L C` - call them before declaring such a variable, or use other names.
- File must stay UTF-8 (BOM) - labels contain ▲ ★ ⏳. Do not rewrite it with a tool that changes the encoding.
- Arrays from `OnCalculate` are set non-series here: index 0 = oldest. `CopyBuffer` in an EA uses shift 0 = forming bar.
- In the Strategy Tester `TimeGMT()` equals server time. v8.5.9 assumes GMT+2 / +3 there when the symbol has no Sunday session and prints it; older versions ran with offset 0 (sessions 2–3 h off).
- An object text shows 63 characters at most: keep panel values shorter.
- `PFX` carries an instance id (v8.5.9): on a timeframe change the new copy can start before the old `OnDeinit`. The canvas name must not start with `PFX`, `ResetAll` deletes that prefix.
- `DRAW_LINE` buffers need `EMPTY_VALUE` on every path, also before an early `return` in `OnCalculate`. A dash / dot style needs width 1.
- Boxes are painted in list order and overwrite each other; `BoxRec.bg = true` puts a fill under all others.
- A comment with `word =` inside an `enum` breaks the simulator's translator.
- A non-visual test has no chart: check drawings on a real chart or in the visual tester.

For any other MQL5 API detail, look it up (Context7 or mql5.com/docs) instead of relying on memory.

## New version recipe
1. `git status --short smc`; copy the latest file to `smc/SMC_v<new>_MT5.mq5`. Change: header lines, `#property version` / `description`, `PFX`, `CVNAME`, `INDICATOR_SHORTNAME`.
2. Append inputs in a new group at the end, default chosen on purpose; off = old behaviour.
3. `mt5_tool.py compile FILE` → 0 errors, 0 warnings.
4. `smc_sim.py NEW --compare OLD --set <switch>=false` on XAUUSD, USTEC, EURUSD (parallel) → IDENTICAL. With the switch on: list what changed and why.
5. `smc_sim.py NEW --tf M1 --from 2026-11-17 --live 1500` and M5 `--live 1000` → PASS, switch on.
6. Copy the test EA and Snap script, change `IND`, `SNAME`, `PFX`, file names, `NB` (buffers); compile them.
7. `CHANGELOG_v<new>_<FEATURE>_BN.md`: what changed, new inputs, measured counts with the command, what is not verified.
8. `smc-mt5-auditor` agent. Then `compile --keep` and `deploy` (indicator and tests), tell the user what to look at.
9. Terminal closed: `mt5_tool.py tester SMC_v<new>_RepaintTest --from 2026.11.17 --to 2026.12.02` → `PASS … 0 mismatches`. Terminal open: ask the user to close it or to run the EA.

If `smc_sim.py` says the hook line was not found, the line `B11[i] = rejL * 10 + rejS;` or its neighbours changed: adapt `transpile()`. A C++ build error points to an MQL5
function missing in `scripts/sim/mql_shim.h`: add it there.

## Errors
| Message | Cause here |
|---|---|
| `undeclared identifier` after moving code | a variable declared later in `ProcessBar`, or a missing enum name |
| `parameter conversion not allowed` | array or struct passed without `&`; `const` missing |
| `possible loss of data due to type conversion` | `datetime` / `long` to `int`; cast on purpose |
| `array out of range` (Experts log, indicator stops) | index kept across `ARemove`, or an offset before bar 0. The sim stops with the same message |
| `cannot load custom indicator [4002]` / `4802` | iCustom parameter list / path: must be `SMC\\SMC_v8.5.9_MT5` with the .ex5 under `MQL5/Indicators/SMC/` |
| chart shows the old version | .ex5 not deployed, or the indicator must be removed and attached again |
| slow on load | `Bars to calculate` too large; a loop over all bars inside `ProcessBar` |
