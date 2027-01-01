---
name: smc-mt5
description: Working knowledge of the "SMC / ICT Suite" indicator for MetaTrader 5 (native MQL5) - smc/SMC_vX.Y.Z_MT5.mq5 (latest v8.5.8) with its repaint-test EA. Use this whenever the task touches that file - explaining its logic, a label (M08 A9, ⏳▲ M74, ★ CISD M15 BUY), a zone caption or panel row, why a BUY / SELL did or did not print ("signal keno ashlo na"), reading an MT5 chart screenshot of it, measuring which module or gate kills setups, tuning an input, adding a feature or building a new version, compiling with MetaEditor, running the Strategy Tester, reading it with iCustom, or fixing an MQL5 error - and whenever the user mentions SMC with MT5 / MetaTrader / MQL5, M01-M74 setups, reject code, killzone filter, ICT+, Reclaimed Block, hidden CHoCH or CISD. Do not start by reading the 4710-line source - this skill has the map and a script that runs the real code on real bars. Not for the Exness Indie version (smc-core-indie) or the Liquidity indicator.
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
| `smc/SMC_v8.5.8_MT5.mq5` | **latest**, 4710 lines, 245 inputs in 24 groups, 16 buffers. This skill's line numbers are for it |
| `smc/SMC_v8.5.7_MT5.mq5`, `SMC_v8.5.4_MT5.mq5` | fallbacks: ICT+ on the chart TF; no ICT+. Never edit |
| `smc/tests/SMC_v8.5.8_RepaintTest.mq5` | EA for the Strategy Tester: live path vs full history, all buffers |
| `smc/tests/SMC_v8.5.8_Snap.mq5`, `_VisSnap.mq5` | script: chart counts + PNG; EA for the visual tester |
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

## Source layout (v8.5.8)

`grep -nE '^(//\||void|int|bool|double|string|Move|Sig) ' FILE` prints the map. Read regions, not the file.

| Lines | What |
|---|---|
| 78–160 / 165–459 | enums / inputs (group numbers are not in file order; groups 17–22 = ICT+) |
| 465–548 | `NA` = NaN helpers, bar series `O(k) H(k) L(k) C(k)` (k bars back from `g_bi`), pivots, array helpers |
| 551–798 | colours, chart objects, `BoxNew` (fill on canvas), filled labels (`OBJ_EDIT`) |
| 804–1098 | structs `Cndl St Fvg Liq Zone ZS Ctx Sx Feat Sig` and all global state |
| 1103–1236 | sessions / DST, HTF feeds (`FeedLoad`, `FeedIdx`), `HtfAuto` pairing |
| 1241–2327 | engines: `CandleCalc` `Structure` `FvgEngine` `MoveStrength` `LiqEngine` `ZonesEngine` `HtfEngine` `Gate` |
| 2333–2695 | trade engine: `NearestOpp` `PathBlock` `Conf` `Stop` `MakeSig` `Ident` `Bid`, `Notify`, `IsCont` |
| 2707–3333 | ICT+: `IxNew` `IxEnd` `IxFlt` `IxFire`, `IxHtfCandle` (setup-TF structure), `IxRun` |
| 3338–4195 | `ProcessBar`: everything once per closed bar, in order. L6 setups from 3646, signal build 3931, labels 4048, alerts 4158, buffers 4175 |
| 4200–4518 | panel, legend, canvas `Render`, `EndPass`, `ResetAll` |
| 4542–4709 | `OnInit`, `OnChartEvent`, `OnDeinit`, `OnCalculate` |

## Measure, do not guess

`scripts/smc_sim.py` translates the `.mq5` itself to C++ and runs it on 2.5 months of real M1 bars (first run of a file about
8 s, then 1-2 s). It needs no terminal. Put independent runs in parallel.

```
SIM=.claude/skills/smc-mt5/scripts/smc_sim.py
python -X utf8 $SIM smc/SMC_v8.5.8_MT5.mq5 --sym XAUUSD --tf M5 --show 10          # counts, which gate kills which module, forward test
python -X utf8 $SIM FILE --tf M5 --set i_gate=G3_STRICT --set i_ssnFx=false         # inputs by code name; enum names, true / false
python -X utf8 $SIM FILE --from 2026-11-24 --to 2026-11-26T14:00 --labels 20 --panel # what the chart showed at a moment
python -X utf8 $SIM NEW --compare OLD --set new_switch=false                         # regression: must be IDENTICAL (OLD skips inputs it lacks)
python -X utf8 $SIM NEW --live 1500                                                  # repaint / lookahead check
python -X utf8 .claude/skills/smc-mt5/scripts/mt5_tool.py status|compile|deploy|tester ...   # MetaEditor + terminal
```

How far to trust it: on M5 it gives the same ICT+ result as the separately written Indie port (499 signals, 2R 152/496) and the
engine counts agree to within 1 %. The recorded Strategy Tester run (40 ICT+ signal bars, 2026-11-17 to 12-02, M1) covers two days
more than the bar files (35 to 11-30), so it is consistent, not an exact match. The sim is not a compile check, sees no drawing
problems, ignores spread, and another broker's candles differ.

## Baselines (v8.5.8, defaults, all loaded bars, 2026-09-15 … 11-30, 77 days)

| Chart | CHoCH (real) | BOS (strong) | sweeps (qual.) | new OB / RCB / QM / RJB | M printed (1R wins) | ICT+ fired (2R wins, exp) | ICT+ with ⚠ |
|---|---|---|---|---|---|---|---|
| XAUUSD M5 | 263 (160) | 371 (32) | 847 (208) | 21 / 189 / 78 / 588 | 27 (12/28) | 52 (18/51, +0.06) | 47 |
| USTEC M5 | 239 (144) | 387 (31) | 832 (201) | 22 / 180 / 49 / 593 | 19 (7/20) | 53 (17/51, 0.00) | 47 |
| EURUSD M5 | 244 (159) | 408 (44) | 875 (203) | 29 / 191 / 48 / 513 | 15 (7/16) | 52 (24/52, +0.38) | 48 |
| XAUUSD M1 | 1206 (771) | 1862 (199) | 3984 (804) | 146 / 936 / 277 / 2965 | 115 (66/122) | 223 (72/221, −0.02) | 199 |
| EURUSD M1 | 1318 (836) | 1940 (233) | 3856 (858) | 132 / 1035 / 296 / 2470 | 80 (35/83) | 204 (81/203, +0.20) | 188 |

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

## Known open points (v8.5.8)

- **Limits stopped on their fill bar are losses outside every buffer** (label `✖ M74 filled → SL` and an alert only). The sim
  reports them as `filled+SL on the same bar`; an EA reading buffer 0 / 1 never sees them.
- No result tracking for M-setups: the panel `Signal` and `TP1 / gate` rows are filled only on the signal bar itself. ICT+ tracks
  one trade; a new signal replaces it.
- `Setup master mode` "Core only" is the same as "All on" (`En(…, true)` for every module).
- Inputs without effect: `i_dojiMax`, `i_largeMult`, `i_longWick` (flags computed, never read); `i_ssnScore` while the killzone filter
  is on; `i_rangeLen` / `i_rangeMax` change only the panel text `range`; `i_volLen` only with `i_klVol`; `i_haramiMax` only with
  `EC_IMM`; `i_starProx` only the `SS` candle tag. `Zone.weak` is never set.
- One server-to-UTC offset is read at start and used for all history: bars on the other side of a server DST change have their
  sessions one hour off.
- `Bars to calculate` = 5000 is 3.5 days of M1: older setups are missing by design, and the first HTF trend needs time to form.
- Setup TF structure (ICT+) is simpler than the chart engine: no weak-break wait, no RANGE state.
