---
name: lq-sd-pa-indie
description: Working knowledge of the LQ-SD-PA "Liquidity + S/D + Price Action" indicator for the Exness Terminal (Indie v5) - Liqudity/liqudity_trap_trading.vX.Y.Z.py and its _compact paste file. Use this whenever the task touches that indicator - explaining its logic or a dashboard row, answering why a BUY/SELL did or did not print ("signal keno ashlo na"), reading a chart screenshot, tuning a setting, adding a feature or building a new version, or fixing an Exness compile/runtime error - and whenever the user mentions LQ, Liquidity indicator, liquidity trap, Dual Trap, HP S&D, Silver Bullet, Unicorn, Range pos, sweep/MSS/CHoCH of this script, "new version", "compact file" or "Exness e paste". Also use its Indie rules and lint script for the other Exness Indie files in this project (SMC_Pattern, TMA_statigy). Do not start by reading the 190 KB source - this skill has the map.
---

# LQ-SD-PA on Exness (Indie)

An ICT / SMC style indicator: liquidity sweep → point of interest → structure shift → retest entry, with a
score, tiers, a trade tracker, and three add-on modules (ICT Unicorn, Dual Trap, High Probability S&D).
It was ported from a Pine v5 script and now grows only in the Indie file. The owner is a forex trader who
pastes the file into the Exness web terminal; nothing compiles locally, so a wrong edit costs the user a
failed paste and a round trip. Most of this skill exists to prevent that round trip.

Paths below are relative to the project folder `MostosImportentIndicator_10_exness/`.

## Files

| Path | Role |
|---|---|
| `Liqudity/liqudity_trap_trading.v3.8.15.py` | latest full source of the main indicator (3710 lines, 190 KB, 44,723 nodes) — the file to read and to patch from |
| `Liqudity/liqudity_trap_trading.v3.8.15_compact.py` | minified twin (143 KB) — **the file the user pastes**; generated, never edited |
| `Liqudity/LQ_ICT_Unicorn_CRT_VWAP.v1.1.py` (+ `_compact`) | second indicator: HTF Unicorn, HTF CRT, VWAP; built by `tools/mk_lq_ict.py` from v3.8.13 |
| `Liqudity/liqudity_trap_trading.v3.8.6 … v3.8.14*.py` | older versions, kept untouched as fallbacks (v3.8.9 compact is confirmed running on Exness) |
| `Liqudity/tools/mk_*.py` | one patch script per version (`mk_dual_trap`, `mk_hpsd`, `mk_v3810`, `mk_v3811`, `mk_v3812`, `mk_v3813`, `mk_v3814`, `mk_v3815`), `indie_names.py` (renames identifiers by token), plus `mk_compact.py`, `mk_slim.py`, `indie_scope_chk.py` |
| `Liqudity/CHANGELOG_v*_BN.md` | what each version added, in Bangla, for the user |
| `Liqudity/liqudity_trap_trading.v3.8.6.txt` | the original Pine v5 source (reference for intent only) |
| `SMC_Pattern/tools/mock/`, `SMC_Pattern/tools/realdata/data/` | shared mock Indie runtime and real MT5 M1 bars (XAUUSD, USTEC, EURUSD, 2026-09-15 … 12-01) |

Check for a newer version first: `ls Liqudity/liqudity_trap_trading.v*.py`. If one exists, this skill's
line counts and baselines describe an older file — trust the code and update the skill when you finish.

## Reference files — read the one the task needs

| Read | When |
|---|---|
| `references/engine.md` | any question or change about the main logic: sweeps, structure, zones, score, tiers, the setup state machine, gates, plan / risk, trade tracker |
| `references/addons.md` | Unicorn, Dual Trap, HP S&D; also the contract a new add-on module follows |
| `references/display.md` | reading a screenshot, dashboard rows, label formats, plot outputs, the "why no signal" checklist |
| `references/indie-exness.md` | before writing any Indie code, and whenever the user pastes an Exness error |

## How the source is laid out

`grep -n "MODULE\|^    def \|^def \|^class " FILE` prints the whole map in one call; the source comments
carry literal markers (`MODULE 5`, `---- LONG machine`, ...). Read regions, not the file.

1. header comment, imports, helpers (`piv_hi`, `px`, `stage_txt`, ...), dataclasses (`Zone`, `Fvg`, `Uni`,
   `Hsd`, `DtTr`, `HPoi`)
2. `HtfSec` — the `@sec_context` HTF function (EMA side, structure, protected swing of the last closed HTF bar)
3. decorators of `Main`: `@indicator`, 142 `@param`, 24 `@plot`
4. `Main.__init__` — all state
5. `Main.calc` — ~1700 lines, straight-line, modules in order M2/3 → M21; returns the 24 outputs
6. helper methods: sweeps (`sweep_q`, `stamp_ssl`), structure (`struct_step`), tiers and gate text, FVG,
   Unicorn (`uni_*`), Dual Trap (`dt_*`), HP S&D (`hs_*`), zones (`zone_*`, `claim_band`), tracker
   (`trade_open`), drawing (`mark`, `refresh_drawings`, `draw_extras`, `draw_dash`)

The header comment lists trendline and HTF FVG POI engines under "NOT YET"; both exist in the code (M14 and
the HTF POI block). Trust the code over the header.

## Ground rules

These are how the owner works; each has a reason.

- **A change is a new version file.** Never edit a released version in place: the user may have it pasted
  and running, and the old file is the rollback. `vX.Y.Z` → next patch number, old files stay.
- **Change through a patch script** `Liqudity/tools/mk_<feature>.py`: read the previous version, apply
  anchored replacements with the `rep(old, new, count)` helper used in `mk_v3810.py` (it exits when an
  anchor is not found exactly `count` times), write the new file with `newline='\n'`. The script is the
  reviewable record of what changed, and re-running it is how a fix is applied.
- **A new module reads the engine and changes nothing in it.** Own state, own params (title prefix
  `[Module]`), params appended last, and with its switch off the outputs and drawings must equal the
  previous version. That is what lets the user trust an update.
- **Closed bars only.** Everything runs behind the `is_closed_bar` guard; a signal must never depend on an
  unfinished bar or on a pivot that is not yet confirmed. Non-repainting is the feature the user checks first.
- **Bump the version in three places**: header comment, `@indicator(...)` title, dashboard title cell.
- **User-facing documents are in Bangla** with English technical terms (`CHANGELOG_vX.Y.Z_BN.md`: what
  changed, new params and defaults, how it was checked, what to look at on the chart). The user writes in
  Bangla / Banglish; answer in the language they use.
- **Say what was and was not verified.** "Mock OK" is not "runs on Exness". Every changelog and reply states
  that the Exness compile is still pending until the user confirms it.

## Workflows

### Explain logic, a setting, or a missing / unexpected signal
1. Read the matching section of `references/engine.md` or `addons.md`, then the code region it names.
2. For a screenshot, read the dashboard rows with `references/display.md` and follow its checklist; the
   `Why L` / `Why S` text names the exact rule.
3. For "how often / which gate", measure instead of reasoning:
   `python -X utf8 .claude/skills/lq-sd-pa-indie/scripts/lq_mock.py Liqudity/<file>.py --sym XAUUSD --tf 300 --set name=value`
   prints signal counts, the setup funnel (SWEPT → AT POI → SHIFTED → ENTRY) and the tally of reasons
   setups died. Compare two settings by running twice.
4. Answer with the rule, the param that controls it, and its default. Do not present a mock win rate as an
   expected live result.

### Add a feature / build a new version
1. Read `references/indie-exness.md` (size first: v3.8.15 is at the largest code size that ever ran, so a new feature needs an equal cut or goes into the second indicator).
2. Read the regions you will touch; decide where in `calc` the new code sits (after the values it reads).
3. Write `Liqudity/tools/mk_<feature>.py`; run it to produce the new full file.
4. Verify, in this order:
   ```
   python -X utf8 .claude/skills/lq-sd-pa-indie/scripts/lq_lint.py Liqudity/<new>.py
   python -X utf8 .claude/skills/lq-sd-pa-indie/scripts/lq_mock.py Liqudity/<new>.py --compare Liqudity/<old>.py --set <new_switch>=false
   python -X utf8 .claude/skills/lq-sd-pa-indie/scripts/lq_mock.py Liqudity/<new>.py --sym EURUSD --show 8
   python -X utf8 Liqudity/tools/mk_compact.py Liqudity/<new>.py
   python -X utf8 .claude/skills/lq-sd-pa-indie/scripts/lq_lint.py Liqudity/<new>.py
   ```
   The compare run must report outputs and the visible chart IDENTICAL with the feature off (the older "chart
   drawings" line compares draw calls, so skipping a redundant redraw makes it DIFFER harmlessly); the plain run must stay
   under the drawing limit on all three symbols; the second lint confirms the compact twin and its size.
5. Write `CHANGELOG_vX.Y.Z_BN.md`, then delegate to the `lq-indie-auditor` agent (candidate file + new switch name) and
   resolve its blockers before handing over. Tell the user which `_compact.py` to paste and what to look for.
6. Update this skill where the new version made it wrong (file table, counts, baselines, display rows).

### Fix an Exness error
Map the message through the table in `references/indie-exness.md`, fix it in the patch script (or a small
`mk_fix_*.py`), rebuild the full and compact files, re-run lint. Add a new row to that table when the error
is one it does not list — the next session has no other way to learn it.

## The scripts

- `scripts/lq_lint.py FILE.py` — static checks for errors only Exness would otherwise report: param order
  vs `calc` signature, return count vs `@plot` count, `@param_ref` order, `min` / `max` arity, `strptime`,
  block scope, version stamps, compact twin in sync, paste-file size. Works on any Indie file here.
- `scripts/lq_diff.py PREV.py CAND.py` — lists builtins, constructs, keywords and engine-state writes the previous
  version never had: the compile risks neither lint nor mock can see.
- `scripts/lq_mock.py FILE.py [--compare OTHER.py]` — runs the file bar by bar on real data in the mock
  runtime (HTF values are built from chart bars). Fails on any Python exception and on a drawing made on a
  non-closed bar. Its limits are listed in its docstring: it cannot check typing, scope, file size or
  execution time, so a clean run never replaces the lint or the Exness paste.

## Baselines (v3.8.10, defaults, mock, 15 000 × 5m bars ending 2026-11-30)

| Symbol | Main BUY / SELL | Dual Trap BUY / SELL (TP2 · BE · SL) | HP BUY / SELL | Draw changes max (history / realtime) |
|---|---|---|---|---|
| XAUUSD | 0 / 0 | 38 / 203 (66 · 52 · 115) | 15 / 11 | 68 / 89 |
| USTEC | 0 / 1 | 119 / 116 (61 · 46 · 118) | 11 / 17 | 72 / 82 |
| EURUSD | 0 / 0 | 46 / 169 (55 · 45 · 112) | 10 / 30 | 83 / 93 |

Use them to tell a regression from normal behaviour. Two things they show:

- **The main engine is almost silent on defaults.** XAUUSD funnel: SWEPT 241 → AT POI 154 → SHIFTED 8 →
  ENTRY 0. Setups die at stage 1–2 (`sweep undone`, `sweep reclaim lost`, `opposing displacement`,
  `POI tap expired (no shift)`) because the default `shift_src` wants an MSS / external CHoCH, and zone /
  trendline signals need tier A. With `shift_src = "+ CISD"` and `bias_on = false` 91 setups reach SHIFTED,
  6 signals print, and the most common stop after the shift is `gate: score N < 50` (51 times). So "no
  signals" on a user's chart is usually the design at default strictness, not a bug — say which gate, and
  which setting loosens it.
- **The drawing budget** (limit 100): v3.8.10 reached 108 (EURUSD 1m) when nearly all bars run as realtime
  (`--rt 14000`); the default `--rt 300` hides that. v3.8.11 counts its own changes (`n_dr`) and shortens the
  dashboard near the limit: max 94 on 1m / 5m / 15m with defaults, still 117 on USTEC with max_zones=20,
  fvg_keep=10, uni_max=10. Every new `chart.draw` / `chart.erase` must be followed by `self.n_dr += 1`.

## Known open points (as of v3.8.15)

- v3.8.13 failed on Exness ("Something went wrong", 50,591 nodes). LQ ICT v1.0 stopped at the reserved name `sz`. v3.8.15 and LQ ICT v1.1 have not been confirmed there yet (v3.8.9 has); `dash_h` 0.62 is an estimate. Not ported from Pine: HTF turtle soup (HTF CRT exists since v3.8.13 as a mark, not as the Pine signal),
  chart CRT / TBS / inside-bar / doji engines, the Liquidity Trap engine, the debug table, alerts (Indie has
  no alert call — plot markers stand in).
- Dual Trap and HP S&D signals do not pass the main final gate: no news / killzone / daily-limit filter
  applies to them (HP S&D reads only the HTF bias gate). This is by design; mention it when a user asks why
  a Dual Trap printed inside a red volatility window.
