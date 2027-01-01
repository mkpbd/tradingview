---
name: lq-mt5
description: Working knowledge of the "LQ-SD-PA" Liquidity + Supply/Demand + Price Action indicator for MetaTrader 5 (native MQL5) - liqudity/LQ_vX.Y.Z_MT5.mq5 (latest v3.8.8). Use this whenever the task touches that file - explaining its logic, a label (◉ SETUP A, ◆ SB NY AM, ◬ TRAP LT-1, TSoup, IB break), a zone or dashboard row, why a BUY / SELL did or did not print ("signal keno ashlo na"), reading an MT5 screenshot of it, measuring which gate kills setups, tuning an input, adding a feature or building a new version, compiling, running the Strategy Tester, reading it from an EA with iCustom, or fixing an MQL5 error - and whenever the user mentions LQ, liquidity indicator, liquidity trap, Silver Bullet or sweep / MSS / POI machine together with MT5 / MetaTrader / MQL5 / .mq5. Do not start by reading the 4744-line source - this skill has the map and a script that runs the real code on real bars. Not for the Exness Indie version (lq-sd-pa-indie) or the SMC / ICT Suite (smc-mt5).
---

# LQ-SD-PA on MetaTrader 5 (MQL5)

Closed-bar port of a Pine v6 script. One signal comes from one of four **sources**, all judged by the same gates:

1. **Setup machine** (`MC`, label `◉ SETUP`): sweep → POI tap → structure shift → retest entry. The heart of the indicator.
2. **Silver Bullet** (`SB`, `◆ SB`): the same machine inside three one-hour New York windows, with its own clocks and exits.
3. **Liquidity trap** (`LT`, `◬ TRAP`): patterns LT-1 … LT-7 and their mirrors (suffix `m`, v3.8.8), wait, retest, confirmation.
4. **Engines** (`ENG`): SD zone, CRT, turtle soup, trendline sweep, inside bar, doji, HTF CRT / TBS. Raw candidates, mostly filtered out.

The owner is a forex trader who watches the chart and writes Bangla / Banglish. Paths are relative to the `mql5/` folder that holds
`.claude/`. The folder name really is spelled `liqudity`.

## Files

| Path | Role |
|---|---|
| `liqudity/LQ_v3.8.8_MT5.mq5` | **latest**, 4744 lines, 252 inputs in 33 groups, 8 buffers. This skill's line numbers are for it |
| `liqudity/LQ_v3.8.7_MT5.mq5` | rollback. v3.8.8 with `zEngFix zStopFix ltFix ltMirror` all false gives the same events |
| `liqudity/LQ_v3.8.6_MT5.mq5` | older rollback. Same signals as v3.8.7, without the Range pos display |
| `liqudity/CHANGELOG_v3.8.8_MT5_BN.md` | zone / trap / reversal fixes, zone marks, new inputs, measured counts, in Bangla |
| `liqudity/CHANGELOG_v3.8.7_MT5_BN.md` | what the Range pos row, EQ line and range alert mean, in Bangla |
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

## Source layout (v3.8.8)

`grep -nE '^(void|int|bool|double|string) ?[A-Za-z_]+\(' FILE` prints the map. Read regions, not the file.

| Lines | What |
|---|---|
| 60–119, 423, 431–436 / 124–450 | enums / inputs (v3.8.8 group from 438) |
| 457–554 | `NA` = NaN, `NAI` = empty int, bar access `O(k) H(k) L(k) C(k) A(k)` (k bars back from `g_bi`), pivots, array helpers |
| 558–894 | colours, chart objects, `BoxNew` (canvas), `Mark`, `LblNew` pills |
| 899–1331 | NY clock and sessions, HTF feeds (`FeedLoad`, `FeedIdx`, `FeedPrev`), HTF engines, `HtfAuto` |
| 1340–1501 | constants, `ResolveProfile`, most engine state |
| 1530 / 1577 / 1645 / 1787 | M3 candles · M4 pivots, EQ pools, trendlines · M4B Silver Bullet clock · M5 sweeps |
| 1927 / 1984 / 2030 | M6 structure · M7 bias · M9 HTF CRT / TBS / POI / ADR |
| 2066 / 2108 / 2142 / 2602 | M10 dealing range (HTF one: `HtfRangeCalc` 1187) · M11 regime · M12 FVG · M13 zones (`ZoneUpdate` 2348, `ZoneCreate` 2439) |
| 2620 / 2788 / 2904 | M14 engines · M16 score (`f_tier` 2771) · M16B traps |
| 3155 / 3433 / 3595 | M17 setup machine · M18 gates and plan (`f_gateKill` 3415) · M19 trade tracker |
| 3782–4290 | `Visual`, `LastBarDraw`, Range pos (`RangeRow` 4119, `RangeDraw` 4153), `Dashboard` 4185, `DebugTable` 4261 |
| 4303 / 4413 / 4520 | `Alerts` + journal · `ProcessBar` (module order) · `ResetState` |
| 4583–4744 | `OnInit`, `LoadFeeds`, `OnCalculate` |

## Measure, do not guess

```
T=.claude/skills/lq-mt5/scripts/lq_mt5.py            # always: python -X utf8 -B $T ...
$T sim liqudity/LQ_v3.8.8_MT5.mq5 --sym XAUUSD,USTEC,EURUSD                     # funnel, kill reasons, gates, repaint check
$T sim FILE --sym XAUUSD,USTEC,EURUSD --brief --variant "shiftSrc=SH_CISD" --variant "minScore=35"   # one line per run
$T sim FILE --set showDbg=true --to "2026.11.20 16:00" --panel --quick          # dashboard + debug table at a moment
$T sim NEW --compare OLD --set newSwitch=false                                 # regression of a new version
$T inputs FILE --grep sweep      ·      $T lint FILE      ·      $T compile FILE [--deploy]
$T sim FILE --dst eu                                                            # live server clock with summer time; default = typed fixed offset, as `test`
$T test FILE --variant "..."                                                    # real Strategy Tester; MetaTrader closed
```

`--compare` repeats every variant with the old file and says IDENTICAL or lists the differing events (exit 3).
`sim` runs the `.mq5` itself (translated to C++) on real M1 bars: seconds per batch. Put all questions in one command. Exit 1 = live
differs from history or a runtime error, 2 = could not run. `test` runs the same probe in MetaTrader: once per release, in the
background, with the user's agreement when their terminal is open.

## Baselines (v3.8.8, M5, live window 2026-10-12 … 11-30, ~9 500–10 400 bars per symbol, GMT+2 data)

| Defaults | armed L / S | reached POI | reached SHIFTED | signals |
|---|---|---|---|---|
| XAUUSD | 68 / 193 | 41 / 138 | 2 / 6 | **0** |
| USTEC | 106 / 165 | 74 / 126 | 3 / 7 | **0** |
| EURUSD | 99 / 193 | 77 / 144 | 0 / 8 | **0** |

Also 0 on M15 (same window); M1 (from 11-16) 1 signal, −1 R. v3.8.6 / v3.8.7: 0 everywhere, a few taps fewer. Live = history = re-opened chart in all these runs.

| One change from defaults | XAUUSD / USTEC / EURUSD signals | reached SHIFTED |
|---|---|---|
| `minScore=0`, `biasFilter=BF_OFF`, `useRegime=false`, `minArmQual=1`, `symProfile=PROF_XAU` (each alone) | 0 / 0 / 0 | 8–19 |
| `tierMode=TM_B` | 0 / 0 / 1 | 8 / 10 / 8 |
| `shiftSrc=SH_INT` | 0 / 1 / 0 | 14 / 18 / 15 |
| `mcReqPD=false` | 2 / 0 / 1 | 8 / 10 / 8 |
| `shiftSrc=SH_CISD` | 3 / 3 / 3 | 49 / 52 / 50 |
| `tierMode=TM_ALL` | 9 / 8 / 11 | 8 / 10 / 8 |
| `shiftSrc=SH_CISD biasFilter=BF_OFF minScore=35` | 9 / 9 / 13 | 76 / 82 / 75 |
| the same + `tierMode=TM_B mcReqPD=false` ("OPEN") | 24 / 33 / 39 | 81 / 82 / 76 |

What the numbers say:

- **No signal for weeks on defaults is the design, not a bug.** The bottleneck is the shift after the POI tap (`shiftSrc=SH_EXT`, 15 bars):
  600 POI taps against 26 shifts. Engines need the same kind of trigger for tier A.
- Lowering only the score or only the tier changes nothing, because those gates come after the bottleneck.
- OPEN with spread (20 / 150 / 8 ticks), old rules → v3.8.8: M5 +5.3 → +4.9 R (67 → 85 signals), M15 −7.4 → −0.1 R (22 → 31), M1 +4.5 → +8.9 R (52 → 85).
  One in-sample window, settings picked after seeing it: that is noise around zero. Never present it as an edge.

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

## Known open points (v3.8.8)

- **Signals are in no buffer** (0–7 are levels only). An EA cannot read BUY / SELL with iCustom, and a repaint test on buffers cannot see
  signals. Only alerts, labels and the `LQJRNL|` journal carry them. An EA needs a new version with appended signal buffers.
- `i_srvGmt=-99` (auto) is always 0 in the Strategy Tester: sessions shift unless the broker is GMT+0. Set it in tests.
- Server summer time is worked out per bar (`SrvRule`, `i_srvDst`), from H1 hours around the US change in March. Checked on synthetic feeds and with `--dst eu|us`,
  **not on a live server** (login expired). Auto cannot tell the rule on 24/7 symbols and reads European-hours indices (GER40) as US: pick US / EU by hand there; offline the clock is provisional (offset 0) until connected.
- **Zones and zone marks show no edge**: 45 % of closed breaks are taken back within 8 bars, zones did no better than random boxes, and fresh / score / kind do not
  separate good from bad. Call zone trap, wick trap and reversal facts, never signals. HP S&D and Dual Trap of the Exness file were judged not worth porting.
- Known and left: when a used zone and a new displacement zone overlap on the signal bar, the new zone is not drawn (1 bar in 9 test runs, no signal affected).
- HTF structure uses only the loaded window: with few `i_calcBars` the first bias needs time to form.
- **Premium / discount shows no edge here**: over 53 days on three symbols, entries on the "right" side, in OTE, or agreeing with the H1 range did
  not do better. Call the Range pos row a location, never a signal. Room to each edge is the useful number (the nearer edge is usually hit first).
- Seen on a real chart only as screenshots of XAUUSD M5 with the market closed.
