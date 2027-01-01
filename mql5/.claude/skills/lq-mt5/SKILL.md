---
name: lq-mt5
description: Working knowledge of the "LQ-SD-PA" Liquidity + Supply/Demand + Price Action indicator for MetaTrader 5 (native MQL5) - liqudity/LQ_vX.Y.Z_MT5.mq5 (latest v3.8.6). Use this whenever the task touches that file - explaining its logic, a label (◉ SETUP A, ◆ SB NY AM, ◬ TRAP LT-1, TSoup, IB break), a zone or dashboard row, why a BUY / SELL did or did not print ("signal keno ashlo na"), reading an MT5 screenshot of it, measuring which gate kills setups, tuning an input, adding a feature or building a new version, compiling, running the Strategy Tester, reading it from an EA with iCustom, or fixing an MQL5 error - and whenever the user mentions LQ, liquidity indicator, liquidity trap, Silver Bullet or sweep / MSS / POI machine together with MT5 / MetaTrader / MQL5 / .mq5. Do not start by reading the 4175-line source - this skill has the map and a script that runs the real code on real bars. Not for the Exness Indie version (lq-sd-pa-indie) or the SMC / ICT Suite (smc-mt5).
---

# LQ-SD-PA on MetaTrader 5 (MQL5)

Closed-bar port of a Pine v6 script. One signal comes from one of four **sources**, all judged by the same gates:

1. **Setup machine** (`MC`, label `◉ SETUP`): sweep → POI tap → structure shift → retest entry. The heart of the indicator.
2. **Silver Bullet** (`SB`, `◆ SB`): the same machine inside three one-hour New York windows, with its own clocks and exits.
3. **Liquidity trap** (`LT`, `◬ TRAP`): patterns LT-1 … LT-7, wait, retest, confirmation.
4. **Engines** (`ENG`): SD zone, CRT, turtle soup, trendline sweep, inside bar, doji, HTF CRT / TBS. Raw candidates, mostly filtered out.

The owner is a forex trader who watches the chart and writes Bangla / Banglish. Paths are relative to the `mql5/` folder that holds
`.claude/`. The folder name really is spelled `liqudity`.

## Files

| Path | Role |
|---|---|
| `liqudity/LQ_v3.8.6_MT5.mq5` | **latest**, 4175 lines, 237 inputs in 31 groups, 8 buffers. This skill's line numbers are for it |
| `liqudity/README_LQ_v3.8.6_MT5_BN.md` | install and use, in Bangla |
| `%APPDATA%/MetaQuotes/Terminal/<id>/MQL5/Indicators/LQ/` | deployed copy the chart uses - the repo file alone changes nothing on the chart |

Check for a newer version first (`ls liqudity/LQ_v*_MT5.mq5`). In another version find code by function name, not by line.
Different from the Exness Indie file: this one has the traps LT-1…7, CRT / TBS / IB / doji engines, debug table, alerts and journal;
it does not have Unicorn, Dual Trap or HP S&D. Never carry a rule or number over from the Indie skill.

## Reference files

| Read | When |
|---|---|
| `references/engine.md` | rules with inputs: sweeps, structure, bias, zones, score and tier, machine, Silver Bullet, traps, gates, tracker |
| `references/display.md` | reading a screenshot: marks, labels, dashboard, debug table, alerts, journal, "why no signal" |
| `references/mql5-rules.md` | before writing code: invariants, MQL5 traps, iCustom, tester, new-version recipe, errors |

## Source layout (v3.8.6)

`grep -nE '^(void|int|bool|double|string) ?[A-Za-z_]+\(' FILE` prints the map. Read regions, not the file.

| Lines | What |
|---|---|
| 60–119 / 124–421 | enums / inputs |
| 428–525 | `NA` = NaN, `NAI` = empty int, bar access `O(k) H(k) L(k) C(k) A(k)` (k bars back from `g_bi`), pivots, array helpers |
| 529–865 | colours, chart objects, `BoxNew` (canvas), `Mark`, `LblNew` pills |
| 870–1203 | NY clock and sessions, HTF feeds (`FeedLoad`, `FeedIdx`, `FeedPrev`), HTF engines, `HtfAuto` |
| 1212–1363 | constants, `ResolveProfile`, most engine state |
| 1383 / 1430 / 1496 / 1638 | M3 candles · M4 pivots, EQ pools, trendlines · M4B Silver Bullet clock · M5 sweeps |
| 1778 / 1835 / 1878 | M6 structure · M7 bias · M9 HTF CRT / TBS / POI / ADR |
| 1914 / 1947 / 1981 / 2353 | M10 dealing range · M11 regime · M12 FVG · M13 zones (`ZoneUpdate` 2123, `ZoneCreate` 2204) |
| 2371 / 2539 / 2642 | M14 engines · M16 score (`f_tier` 2522) · M16B traps |
| 2808 / 3084 / 3226 | M17 setup machine · M18 gates and plan (`f_gateKill` 3066) · M19 trade tracker |
| 3413–3795 | `Visual`, `LastBarDraw`, `Dashboard` 3697, `DebugTable` 3766 |
| 3808 / 3875 / 3969 | `Alerts` + journal · `ProcessBar` (module order) · `ResetState` |
| 4023–4175 | `OnInit`, `LoadFeeds`, `OnCalculate` |

## Measure, do not guess

```
T=.claude/skills/lq-mt5/scripts/lq_mt5.py            # always: python -X utf8 -B $T ...
$T sim liqudity/LQ_v3.8.6_MT5.mq5 --sym XAUUSD,USTEC,EURUSD                     # funnel, kill reasons, gates, repaint check
$T sim FILE --sym XAUUSD,USTEC,EURUSD --brief --variant "shiftSrc=SH_CISD" --variant "minScore=35"   # one line per run
$T sim FILE --set showDbg=true --to "2026.11.20 16:00" --panel --quick          # dashboard + debug table at a moment
$T sim NEW --compare OLD --set newSwitch=false                                 # regression of a new version
$T inputs FILE --grep sweep      ·      $T lint FILE      ·      $T compile FILE [--deploy]
$T test FILE --variant "..."                                                    # real Strategy Tester; MetaTrader closed
```

`--compare` repeats every variant with the old file and says IDENTICAL or lists the differing events (exit 3).
`sim` runs the `.mq5` itself (translated to C++) on real M1 bars: seconds per batch. Put all questions in one command. Exit 1 = live
differs from history or a runtime error, 2 = could not run. `test` runs the same probe in MetaTrader: once per release, in the
background, with the user's agreement when their terminal is open.

## Baselines (v3.8.6, M5, live window 2026-10-12 … 11-30, ~9 500–10 400 bars per symbol, GMT+2 data)

| Defaults | armed L / S | reached POI | reached SHIFTED | signals |
|---|---|---|---|---|
| XAUUSD | 71 / 192 | 35 / 111 | 3 / 5 | **0** |
| USTEC | 105 / 167 | 62 / 103 | 2 / 5 | **0** |
| EURUSD | 98 / 197 | 73 / 127 | 1 / 7 | **0** |

Also 0 on M15 (same window) and M1 (from 11-16). Live = history = re-opened chart in all these runs.

| One change from defaults | XAUUSD / USTEC / EURUSD signals | reached SHIFTED |
|---|---|---|
| `minScore=0`, `tierMode=TM_B`, `biasFilter=BF_OFF`, `useRegime=false`, `minArmQual=1`, `symProfile=PROF_XAU` (each alone) | 0 / 0 / 0 | 7–20 |
| `shiftSrc=SH_INT` | 0 / 1 / 0 | 12 / 13 / 13 |
| `mcReqPD=false` | 2 / 0 / 1 | 8 / 7 / 8 |
| `shiftSrc=SH_CISD` | 3 / 4 / 4 | 47 / 49 / 52 |
| `tierMode=TM_ALL` | 7 / 6 / 5 | 8 / 7 / 8 |
| `shiftSrc=SH_CISD biasFilter=BF_OFF minScore=35` | 9 / 12 / 13 | 75 / 77 / 75 |
| the same + `tierMode=TM_B mcReqPD=false` | 21 / 27 / 27 | 78 / 77 / 77 |

What the numbers say:

- **No signal for weeks on defaults is the design, not a bug.** The bottleneck is the shift after the POI tap (`shiftSrc=SH_EXT`, 15 bars):
  511 POI taps against 23 shifts. Engines need the same kind of trigger for tier A.
- Lowering only the score or only the tier changes nothing, because those gates come after the bottleneck.
- Tracker results of the relaxed rows were positive on all three symbols (+1 to +20 R, 21–26 closed trades each), but that is one
  in-sample window, no spread, settings picked after seeing it. **On M15 the loosest row lost**: XAUUSD −5.2 R (9 trades), EURUSD −3.9 R (5).
  Never present it as an edge.

## Ground rules

- **A change is a new version file**; the old one stays as rollback. Seven version stamps change with it (`mql5-rules.md`; `lint` checks them).
- **Closed bars only.** Nothing may read the forming bar or an unfinished HTF bar (`FeedPrev` gives the last completed one).
- New module = own state + own switch. With the switch off `sim --compare` must show the same signals and events as the old version.
- **The terminal belongs to the user.** Never close or restart it. Compiling works while it is open, the tester does not - ask.
- Deploying replaces what runs on the chart: do it when asked or as part of delivering a new version, and say so.
- Compiled / linted / simulated / tester-run / seen on a chart are five different claims. Say which one is true.
- Documents for the user are in Bangla with English technical terms; code comments in English.

## Workflows

**Explain or "why no signal"** - checklist in `display.md`. For a given time run `sim` with `--to` just after it, `--panel` and
`showDbg=true`, or ask for a screenshot with the debug table on. Name the rule, the input and its default.

**Tune** - defaults first, one input per variant, three symbols in one command, then the combination. Report counts, closed trades
and the window. Say what the looser gate lets in.

**New version** - recipe in `mql5-rules.md`: copy → edit → lint → compile → compare with the switch off → three symbols with it on →
changelog in Bangla → `lq-mt5-auditor` agent → deploy → tester when the terminal is closed. Then correct this skill where it became wrong.

**Fix a compile / runtime error** - table in `mql5-rules.md`.

## Known open points (v3.8.6)

- **Signals are in no buffer** (0–7 are levels only). An EA cannot read BUY / SELL with iCustom, and a repaint test on buffers cannot see
  signals. Only alerts, labels and the `LQJRNL|` journal carry them. An EA needs a new version with appended signal buffers.
- `i_srvGmt=-99` (auto) is always 0 in the Strategy Tester: sessions shift unless the broker is GMT+0. Set it in tests.
- One offset is used for all history: on a broker with its own DST, sessions on the other side of the change are one hour off.
- HTF structure uses only the loaded window: with few `i_calcBars` the first bias needs time to form.
- Not verified: appearance on a live chart.
