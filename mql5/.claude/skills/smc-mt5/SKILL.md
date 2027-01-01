---
name: smc-mt5
description: Working knowledge of the "SMC / ICT Suite" indicator for MetaTrader 5 (native MQL5) - smc/SMC_vX.Y.Z_MT5.mq5 (latest v8.5.9) with its repaint-test EA. Use this whenever the task touches that file - explaining its logic, a label (M08 A9, ⏳▲ M74, ★ CISD M15 BUY), a zone caption or panel row, why a BUY / SELL did or did not print ("signal keno ashlo na"), reading an MT5 chart screenshot of it, measuring which module or gate kills setups, tuning an input, adding a feature or building a new version, compiling with MetaEditor, running the Strategy Tester, reading it with iCustom, or fixing an MQL5 error - and whenever the user mentions SMC with MT5 / MetaTrader / MQL5, M01-M74 setups, reject code, killzone filter, ICT+, Reclaimed Block, hidden CHoCH, CISD, its VWAP or PD array. Do not start by reading the 5300-line source - this skill has the map and a script that runs the real code on real bars. Not for the Exness Indie version (smc-core-indie) or the Liquidity indicator.
---

# SMC / ICT Suite on MetaTrader 5 (MQL5)

Closed-bar port of a Pine v6 script (SMC v8.5.4) plus the ICT+ module. It draws structure, FVG, liquidity, zones, HTF bias and
a panel, and prints trades from **two independent signal paths**:

1. **M-setups** (M01 … M74): 26 modules bid per bar and side → one winner → gates → SL / TP / score → `▲ M08 A9 · 2.4R`.
2. **ICT+** (Reclaimed Block / Hidden CHoCH / CISD): setup found on a higher timeframe → retest → confirmation candle →
   `★ CISD H1 SELL ⚠ · 3✓ · 3.0R`. Ignores killzones, score, TP1 rules and signal gaps of path 1.

Ask which path a question is about: they share the engine and nothing else. The owner is a forex trader who watches the chart
and writes Bangla / Banglish. Paths below are relative to the `mql5/` folder that holds `.claude/`.

## Files

| Path | Role |
|---|---|
| `smc/SMC_v8.5.9_MT5.mq5` | **latest**, 5333 lines, 268 inputs, 20 buffers. This skill's line numbers are for it |
| `smc/SMC_v8.5.8_MT5.mq5` | previous version, before the full audit (about 60 bugs fixed after it) |
| `smc/SMC_v8.5.7_MT5.mq5`, `SMC_v8.5.4_MT5.mq5` | fallbacks: ICT+ on the chart TF; no ICT+. Never edit |
| `smc/tests/SMC_v8.5.9_RepaintTest.mq5` | EA for the Strategy Tester: live path vs full history, all buffers |
| `smc/tests/SMC_v8.5.9_Snap.mq5`, `SMC_v8.5.8_VisSnap.mq5` | script: chart counts + PNG; EA for the visual tester |
| `smc/CHANGELOG_v*_BN.md` | what each version added, in Bangla |
| `%APPDATA%/MetaQuotes/Terminal/<id>/MQL5/{Indicators,Experts,Scripts}/SMC/` | deployed copies the chart uses - the repo file alone changes nothing on the chart |

Check for a newer version first (`ls smc/SMC_v*_MT5.mq5`). In another version find code by function name, not by line.

## Reference files

| Read | When |
|---|---|
| `references/engine.md` | structure, FVG, strength, liquidity, zones, HTF, gate, PD array, sessions: rules and inputs |
| `references/setups.md` | the M-modules, POI confirmation, reject codes, SL / TP / score, limits; ICT+ pipeline |
| `references/display.md` | reading a screenshot: labels, captions, lines, panel rows, buffers, "why no signal" checklists |
| `references/mql5-rules.md` | before writing code: invariants, MQL5 traps, iCustom, compile / tester errors, new-version recipe |

## Source layout (v8.5.9)

`grep -nE '^(//\||void|int|bool|double|string|Move|Sig) ' FILE` prints the map. Read regions, not the file. Lines are approximate after later edits.

| Lines | What |
|---|---|
| 85–195 / 198–545 | enums / inputs (groups 17–22 ICT+, 23 Rejection Block, 24 PD array, 25 server clock, 26 VWAP) |
| 550–870 | `NA` = NaN helpers, bar series `O(k) H(k) L(k) C(k)` (k bars back from `g_bi`), chart objects, `BoxNew`, labels |
| 874–1175 | structs `Cndl St Fvg Liq Zone ZS Ctx Sx Feat Sig` and all global state |
| 1176–1395 | server clock (`SrvRule`, `SrvOffset`, `SrvToUtc`), sessions, HTF feeds (`FeedLoad`, `FeedIdx`), `HtfAuto` |
| 1397–2595 | engines: `CandleCalc` `Structure` 1483 `FvgEngine` 1664 `LiqEngine` 1774 `ZonesEngine` 2125 (new RJB rule `RjNew` 2089, `RjStep`) `HtfEngine` 2523 `Gate` |
| 2596–3004 | trade engine: `NearestOpp` `PathBlock` `Conf` `Stop` `MakeSig` `Ident` `Bid`; buffers + `VwStep` 2948 |
| 3005–3860 | ICT+; PD array (`PdCalc` `PdList` `PdDraw` `PdAlert`) 3211–3405; ICT+ on the setup TF 3485; `IxRun` 3678 |
| 3862–4860 | `ProcessBar`: everything once per closed bar, in order |
| 4861–5130 | panel, canvas `Render`, `EndPass`, `ResetAll` |
| 5133–5333 | `OnInit`, `OnChartEvent`, `OnDeinit`, `OnCalculate` |

## Measure, do not guess

`scripts/smc_sim.py` translates the `.mq5` itself to C++ and runs it on 2.5 months of real M1 bars (first run of a file about
8 s, then 1-2 s). It needs no terminal. Put independent runs in parallel.

```
SIM=.claude/skills/smc-mt5/scripts/smc_sim.py
python -X utf8 $SIM smc/SMC_v8.5.9_MT5.mq5 --sym XAUUSD --tf M5 --show 10          # counts, which gate kills which module, forward test
python -X utf8 $SIM FILE --tf M5 --set i_gate=G3_STRICT --set i_ssnFx=false         # inputs by code name; enum names, true / false
python -X utf8 $SIM FILE --from 2026-11-24 --to 2026-11-26T14:00 --labels 20 --panel # what the chart showed at a moment
python -X utf8 $SIM NEW --compare OLD --set new_switch=false                         # regression: must be IDENTICAL (OLD skips inputs it lacks)
python -X utf8 $SIM NEW --live 1500                                                  # repaint / lookahead check
python -X utf8 .claude/skills/smc-mt5/scripts/mt5_tool.py status|compile|deploy|tester ...   # MetaEditor + terminal
```

How far to trust it: on M5 it gives the same ICT+ result as the separately written Indie port (499 signals, 2R 152/496) and the
engine counts agree to within 1 %. The recorded Strategy Tester run (40 ICT+ signal bars, 2026-11-17 to 12-02, M1) covers two days
more than the bar files (35 to 11-30), so it is consistent, not an exact match. That run is v8.5.8; v8.5.9 passed on M5, same dates
(2027-01-01, 0 mismatches, 9 ICT+ signal bars). Without a login the tester waits about 9 minutes on history first. The sim is not a compile check, sees no drawing
problems, ignores spread, plays a MetaQuotes server (EU summer time, `--gmt` = offset at the last bar), and another broker's candles differ.

## Baselines (v8.5.9, defaults, all loaded bars, 2026-09-15 … 11-30, 77 days)

| Chart | CHoCH (real) | BOS (strong) | sweeps (qual.) | new OB / RCB / QM | M printed (1R wins) | ICT+ fired | ICT+ with ⚠ |
|---|---|---|---|---|---|---|---|
| XAUUSD M5 | 262 (159) | 384 (33) | 893 (223) | 25 / 189 / 77 | 19 (9/20) | 52 | 48 |
| USTEC M5 | 245 (148) | 400 (31) | 888 (219) | 24 / 185 / 50 | 20 (7/22) | 53 | 47 |
| EURUSD M5 | 253 (161) | 420 (47) | 945 (226) | 33 / 196 / 48 | 10 (7/10) | 52 | 48 |

One year (2026-01-02 … 12-11, 9 charts M1 / M5 / M15, no spread): M 1708 printed, 2R +0.01R (s.e. 0.034); ICT+ 3704, 2R 0.00R. After spread both are negative.
v8.5.8 on the same bars: 1890 M, +0.03R; about 56 % of its M signals are on the same bar in v8.5.9. There is **no proven edge**; the v8.5.9 changes are corrections.
The numbers in the list below were measured on v8.5.8 (77 days); directions still hold, counts are a little lower now.

What the numbers say:

- **M-setups are rare: 0.2–0.4 per day on M5.** Of about 640 candidate bars per symbol, half fall outside the killzones
  (`i_ssnFx` is on for forex / CFD symbols, metals and indices included), a quarter fail SL / TP1 / path, an eighth fail the
  gate / PD block. "No signal for two days" is normal behaviour.
- What changes the count (XAU / USTEC / EUR on M5, default 27 / 19 / 15): `i_tpPath=G3_WARN` 77 / 62 / 63, `i_ssnFx=false`
  56 / 58 / 48, `i_entryConfirm=EC_IMM` 37 / 29 / 26, `i_minRR=1.5` 38 / 27 / 22, `i_gate=G3_OFF` 32 / 23 / 17,
  `i_minScore=7` 31 / 26 / 18, `i_gate=G3_STRICT` 10 / 10 / 3. None of them shows an edge that holds on all three symbols.
- **M05 never prints on defaults**: a pin bar one bar after a break closes at the top of its leg, which the continuation block
  (`i_pdCont`) calls deep premium. With the block off it fails score or TP1 instead.
- **ICT+ on HTF setups fires ~0.7 a day on M5, ~3 on M1; on the chart TF (`IXT_CHART` = v8.5.7) 6–7 and ~33.** ~90 % carry ⚠:
  the three concepts are reversals, so they fire against the gate by nature. The ★ gave no consistent gain (2R: −0.12 / +0.11 / +0.39 against +0.06 / 0.00 / +0.38 for all).
- Samples of 15–50 trades prove nothing. Quote wins / resolved with every expectancy, call it in-sample and without spread.

## Ground rules

- **A change is a new version file**, old ones stay as rollback. New file, new `PFX`, `CVNAME`, short name, `#property version`.
- **New modules read the engine and write only their own state**; inputs are appended after the last input, buffers after the last
  buffer. With its switch off a new version must be IDENTICAL to the previous one in `smc_sim.py --compare`.
- **Closed bars only.** Nothing may read `gH[g_last]` (the forming bar) or a feed candle later than `hk-1`.
- **The terminal belongs to the user.** Never close or restart it. Compiling works while it is open; the tester does not - ask.
- Deploying replaces what runs on the user's chart: do it when asked or when it is part of delivering a new version, and say so.
- Say what was verified: compiled / simulated / tester-passed / seen on a chart are four different claims.
- Documents for the user are in Bangla with English technical terms; code comments in English.

## Workflows

**Explain or "why no signal"** - read the matching reference; for a given time run the sim with `--to` just after it, `--labels`
and `--panel`, or ask the user for the Data Window value `reject code` of that bar (`setups.md`). Name the rule, the input and its default.

**Tune** - defaults first, one input per run, three symbols in parallel, then the combination. Report counts with wins / resolved.

**New version** - follow the recipe in `references/mql5-rules.md`: copy → edit → compile → compare with the switch off → live check
→ three symbols with it on → test EA → changelog in Bangla → deploy → tester when the terminal is closed. Before handing over, have
the `smc-mt5-auditor` agent check it. Then correct this skill where the version made it wrong.

**Fix a compile / runtime error** - table in `references/mql5-rules.md`.

## Known open points (v8.5.9)

- Not seen on a real chart when this was written: panel width, PD strip, text overlap, object clean-up on a timeframe change.
- No result tracking for M-setups: the panel `Signal` and `TP1 / gate` rows are filled only on the signal bar itself. ICT+ tracks one trade; a new signal replaces it.
- Inputs without effect (their comments say so): `i_dojiMax`, `i_largeMult`, `i_longWick`, "Core only"; `i_rjbWick`, `i_rjbBars`, `i_rjbPend` only with the old RJB rule;
  `i_ssnScore` while the killzone filter is on; `i_rangeLen` / `i_rangeMax` change only the panel text; `i_volLen` only with `i_klVol`; `Zone.weak` is never set.
- Auto summer time reads H1 history of last March. Without that history, or on 24/7 symbols, it goes by the server name (MetaQuotes = EU, else US); European-hours indices on EU brokers may need `i_srvDst` by hand.
- Tapped zones never expire (only untouched ones, 500 bars). Judged intended in the 2027-01 audit: TP1 path check ignores a zone that already holds the entry; the ICT+ stop can lie inside the signal candle.
- `Bars to calculate` = 5000 is 3.5 days of M1: older setups are missing by design, and the first HTF trend needs time to form.
- Setup TF structure (ICT+) is simpler than the chart engine: no weak-break wait, no RANGE state.

## Settled questions - do not research again on the same data

- **VWAP** (day / week / New York, bands): no value as filter, level or target on 2026 bars (116 tests, frozen rules failed Aug–Dec). It is a reference line only. Open idea for bars after 2026-12-11:
  ICT+ on its own side of the day VWAP (+0.19R over the year, kept group not proven profitable).
- **PD half filter and the new RJB rule**: no edge in the hold-out. All of 2026 is used up for choosing such rules.
- Year bars exported from the terminal's `.hcc` files contain finished **daily candles at 00:00**: remove them, they leak the future.
