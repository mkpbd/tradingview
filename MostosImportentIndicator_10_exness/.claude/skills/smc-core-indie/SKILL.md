---
name: smc-core-indie
description: Working knowledge for analysing the "SMC / ICT Suite" CORE indicator for the Exness Terminal (Indie v5) - SMC_Pattern/SMC_vX.Y.Z_EXNESS_CORE.py (latest v8.5.13 = CORE-18) and its _compact paste file. Use this whenever the task touches that indicator - explaining its logic, a label, a zone caption or a panel row, answering why a UNICORN or ICT+ BUY/SELL did or did not print ("signal keno ashlo na"), reading a chart screenshot of it, measuring how often something happens or which step kills a setup, tuning a setting, reviewing or auditing the code, adding a feature or building a new version, or fixing an Exness error - and whenever the user mentions SMC indicator, SMC CORE, SMC v8.5.x, BOS / CHoCH / CISD / iBOS, OB / BRK / RCB / RJB / QM / KL zones, POOL / EQH / EQL / PDH / PWH levels, ICT Unicorn, ICT+, Reclaimed Block, hidden CHoCH, HTF bias gate, or "SMC analyze". Do not start by reading the 192 KB source - this skill has the map and a measuring script. For the Liquidity (LQ-SD-PA) indicator use lq-sd-pa-indie instead.
---

# SMC / ICT Suite CORE on Exness (Indie)

A Smart Money Concepts indicator ported 1:1 from a Pine v6 script (`SMC_Pattern/SMC_v8.5.4.txt`, 4250 lines).
It draws market structure, FVGs, liquidity levels, eight zone families, HTF bias and a panel, and it prints
BUY / SELL from exactly two engines: **ICT Unicorn** and **ICT+** (Reclaimed Block / Hidden CHoCH / CISD).
The owner is a forex trader who pastes the `_compact.py` file into the Exness web terminal. Nothing compiles
locally, so a wrong edit costs a failed paste and a round trip.

Paths are relative to the project folder `MostosImportentIndicator_10_exness/`.

## The one fact that prevents most wrong answers

The Pine original had 27 setup modules (M01 … M74) with a score, grade and trade engine (layers L6 / L7).
The single-file Indie port timed out on Exness, so it was split: **CORE keeps L0–L5 + panel; the setup
modules went to `SMC_v8.5.4_EXNESS_SIGNALS.py`** and were never carried into later CORE versions. In CORE:

- No `▲ M08 A9 · 2.4R` labels exist. The only BUY / SELL labels are `UNICORN BUY/SELL` and the ICT+ labels.
- Up to v8.5.10 the L6 / L7 state is still declared but never written, so these panel rows are constant: `Signal` =
  `—`, `TP1 / gate` = `—`, `Arrival` = `—`, and the third mark of `4-factor` is always ❌. Do not explain them as
  live readings. **v8.5.11 removed the three rows** and the third mark now shows departure strength (`dep`).
- Params that only fed L6 / L7 do nothing to signals here: `entry_confirm` (text in the `Watch` row only),
  `grade_ap`, `grade_a`, `ltf_pb` (these three removed in v8.5.11), `hpd` (panel % only - except in v8.5.10, where
  `hpd = false` silently disables `pd_sig` = `HTF range` / `Both`; fixed in v8.5.11), `ssn_on` / `ssn_fx` (panel ⛔ mark only -
  **no killzone filter is applied to Unicorn or ICT+**).

## Files

| Path | Role |
|---|---|
| `SMC_Pattern/SMC_v8.5.9_EXNESS_CORE.py` | the version this skill describes: CORE-14, 3948 lines, 192 KB, 107 params, 11 plots |
| `SMC_Pattern/SMC_v8.5.9_EXNESS_CORE_compact.py` | minified twin (140 KB) - **the file the user pastes**; generated, never edited |
| `SMC_Pattern/SMC_v8.5.13_EXNESS_CORE.py` (+ `_compact`, 152 KB) | **latest**, CORE-18 = v8.5.12 + ICT+ CISD on closed HTF candles (`f_cdh`, `cd_add`, param `ix_cd_tf`), 114 params; positions are built through the helper `ap(t, p)`; `CHANGELOG_v8.5.13_CISD_HTF_BN.md`, `tools/mk_cisd_htf.py` |
| `SMC_Pattern/SMC_v8.5.12_EXNESS_CORE.py` (+ `_compact`, 150 KB) | CORE-17 = v8.5.11 + new Rejection Block rule (`rj_new`, `rj_step`) and inducement line (`idm_hit`, `idm_paint`), 113 params; `CHANGELOG_v8.5.12_RJB_IDM_BN.md`, `tools/mk_rjb_idm.py`. Measured: cleaner boxes, no better forward result |
| `SMC_Pattern/SMC_v8.5.11_EXNESS_CORE.py` (+ `_compact`, 143 KB) | CORE-16 = v8.5.10 with fixes (`CHANGELOG_v8.5.11_FIX_BN.md`, `tools/mk_fix_v8511.py`): same signals and drawings on defaults, 108 params, unused setup-engine code removed. Find functions by name, lines are ~270 lower than v8.5.10 |
| `SMC_Pattern/SMC_v8.5.10_EXNESS_CORE.py` (+ `_compact`, 152 KB) | CORE-15 = v8.5.9 + PD array (premium / EQ / discount / OTE draw, panel matrix, PD filter for Unicorn / ICT+). Read `CHANGELOG_v8.5.10_PD_ARRAY_BN.md` before answering about it; line numbers below shift |
| `SMC_Pattern/SMC_v8.5.4 … v8.5.7*.py` | older versions, untouched fallbacks. v8.5.4 CORE + SIGNALS is the only pair with M01–M74 |
| `SMC_Pattern/tools/mk_*.py` | one patch script per feature (`mk_unicorn_htf.py` built v8.5.9 from v8.5.7), plus `mk_compact.py` |
| `SMC_Pattern/tools/mock/`, `tools/realdata/` | mock Indie runtime; real MT5 M1 bars (XAUUSD, USTEC, EURUSD, 2026-09-15 … 12-01); `rd.py`, `chk.py`, `draw_uni.py` |
| `SMC_Pattern/CHANGELOG_v*_BN.md`, `README_EXNESS_BN.md` | what each version added, in Bangla, for the user |
| `../MostosImportentIndicator_9_ex_tirminal/SMC_Pattern/EXNESS_Indie/` | second copy the user keeps in sync - copy new version files there too |

Check for a newer version first: `ls SMC_Pattern/SMC_v*_EXNESS_CORE.py`. If the task names a version, work on
that one; this skill's line numbers and baselines are for v8.5.9 - trust the code and update the skill after.

## Reference files - read the one the task needs

| Read | When |
|---|---|
| `references/engine.md` | structure (BOS / CHoCH / CISD), FVG, move strength, liquidity, zones, HTF bias, gate, premium / discount, trendlines - rules, constants, the param behind each |
| `references/setups.md` | ICT Unicorn (Classic / HTF / Chart) and ICT+ : detection, state machine, filters, score, entry / SL / TP, trade tracker; the contract a new module follows |
| `references/display.md` | reading a screenshot: labels, zone captions, level lines, colours, panel rows, plot outputs, draw budget, the "why no signal" checklists |
| `../lq-sd-pa-indie/references/indie-exness.md` | before writing any Indie code, and whenever the user pastes an Exness error (shared rules for all Indie files here) |

## How the source is laid out (v8.5.9 line numbers)

`grep -n "^    def \|^def \|^class \|# ----" FILE` prints the whole map. Read regions, not the file.

| Lines | What |
|---|---|
| 1–20 | header: BUILD stamp (line 2), layer list. It still lists L6 / L7 - those are not in this file |
| 33–356 | helpers (`piv_hi`, `lst_piv_hi`, `px`, `ca`), dataclasses `Fvg` `Liq` `Zone` `ZS` `Sig` `Uni` `UniP` `UxS` `UxP` `IxS`, caption builders `lvl_text`, `z_text` |
| 362–495 | `@indicator`, 107 `@param`, 11 `@plot` (background + 10 hidden ICT+ markers) |
| 497–978 | `Main.__init__` - all state and colours |
| 980–1605 | `Main.calc`: fixed constants (981–1030) → guards → clocks / HTF candle builder (1084) → orchestration (1200): L0 candle, `f_fvg`, `f_structure`, strength, sessions, `f_liq`, `f_zones`, `f_ux` + `f_uni`, `f_htf`, gate, PD, `f_uni_sig`, IDM sweep, `f_ix`, trendlines → labels (1452) → structure lines (1555) → return |
| 1610–1737 | `ny_off` (US DST), `bt` (bar → time), `reset_bar` (clears every per-bar flag) |
| 1742–1871 | `f_fvg`, `leg_origin`, `move_strength` |
| 1883–2105 | `f_structure` |
| 2110–2317 | liquidity: `add_level`, `lv_resolve`, `f_liq` |
| 2322–2788 | zones: `z_add`, `z_style`, `f_zones` |
| 2793–3233 | Unicorn: `uni_arm` (Classic), `f_ux` / `ux_mss` (setup TF), `f_uni` (life), `f_uni_sig` (entry + tracker) |
| 3240–3572 | ICT+: `ix_new`, `ix_flt`, `f_ix`, `ix_fire` |
| 3577–3688 | `f_htf`, `f_gate`, `nearest_liq` |
| 3693–3948 | drawing: `add_label`, `ev_line`, `htf_lines`, `draw_tl`, budget guards `ok_d` / `ok_e`, `draw_panel`, `draw_legend` |

About 50 former inputs are hard-coded at the top of `calc` (`disp_body`, `eq_tol`, `sweep_win`, `kl_min`,
`zone_age`, `htf_swing`, …) because Indie timed out with 192 inputs. When the user asks "which setting
controls X" and X is one of those, the honest answer is "fixed in code, value N" - `engine.md` lists them.

## Ground rules

- **A change is a new version file.** Never edit a released version in place; the old file is the rollback.
- **Change through a patch script** `SMC_Pattern/tools/mk_<feature>.py` that reads the previous version,
  applies anchored replacements (each anchor must match exactly once, else exit) and writes with
  `newline='\n'`. Then `python -X utf8 SMC_Pattern/tools/mk_compact.py SMC_Pattern/<new>.py`.
- **A new module reads the engine and changes nothing in it**: own state, own params with a `[Module]` title
  prefix appended after the last `@param`, and with its switch off the drawings and outputs must equal the
  previous version (`--compare`). That parity is what lets the user trust an update.
- **Closed bars only.** `calc` returns early on an unfinished bar (only the panel redraws). A signal must not
  depend on an unfinished chart bar, an unfinished HTF candle, or an unconfirmed pivot.
- **Bump the version** in the BUILD stamp (line 2) and the `@indicator` title, and add a `vX.Y.Z = ...` history line to
  the header (its title line says v8.5.7 up to v8.5.10 and no version from v8.5.11; the stamp's date is the port date).
- **User-facing documents are in Bangla** with English technical terms. The user writes Bangla / Banglish;
  answer in the language they use.
- **Say what was and was not verified.** "Mock OK" is not "runs on Exness". The changelogs record no Exness
  confirmation for v8.5.9 / v8.5.10 / v8.5.11 - ask the user before claiming either runs there.

## Workflows

### Explain logic, a label, a panel row, a setting
1. Read the matching section of `references/engine.md` / `setups.md` / `display.md`, then the code region it
   names if the detail matters.
2. Answer with the rule, the param (or fixed constant) that controls it, and its default.

### "Why did / didn't a signal print", "how often", "which step kills it"
1. Use the checklist at the end of `references/display.md`.
2. Measure instead of reasoning:
   ```
   python -X utf8 .claude/skills/smc-core-indie/scripts/smc_mock.py SMC_Pattern/<file>.py --sym XAUUSD --tf 300 --set name=value --show 8
   ```
   It prints structure / sweep / zone counts, the Unicorn funnel (MSS → sweep ok → zone → signal), the ICT+
   funnel (setups → retested → confirmed → fired, with the reason a confirmed retest was not printed), a
   forward test, and the draw budget. Compare two settings by running twice or with `--compare` on the same
   file and `--set-b`.
3. Never present a forward-test number as an expected live result: it is in-sample, without spread.

### Review / audit the file
Run lint, then the mock on all three symbols, then read the regions the task is about:
```
python -X utf8 .claude/skills/lq-sd-pa-indie/scripts/lq_lint.py SMC_Pattern/<file>.py
for s in XAUUSD USTEC EURUSD; do python -X utf8 .claude/skills/smc-core-indie/scripts/smc_mock.py SMC_Pattern/<file>.py --sym $s; done
```
Compare against the baselines below. Report findings as: rule / observed numbers / affected lines / risk.

### Add a feature / build a new version
1. Read `../lq-sd-pa-indie/references/indie-exness.md` (size first: v8.5.13 compact is 152 KB, ~3 KB of room; a
   207 KB single file timed out, 155 KB is known to run).
2. Write `SMC_Pattern/tools/mk_<feature>.py`, run it, then verify in this order:
   ```
   python -X utf8 .claude/skills/lq-sd-pa-indie/scripts/lq_lint.py SMC_Pattern/<new>.py
   python -X utf8 .claude/skills/smc-core-indie/scripts/smc_mock.py SMC_Pattern/<new>.py --compare SMC_Pattern/<old>.py --set <new_switch>=false
   python -X utf8 .claude/skills/smc-core-indie/scripts/smc_mock.py SMC_Pattern/<new>.py --tf 60 --bars 20000 --rt 3000
   python -X utf8 SMC_Pattern/tools/mk_compact.py SMC_Pattern/<new>.py
   python -X utf8 .claude/skills/lq-sd-pa-indie/scripts/lq_lint.py SMC_Pattern/<new>.py
   ```
   The compare must say outputs and drawings IDENTICAL; every run must stay under 100 draw changes with zero
   "refused by the file guard"; the second lint checks the compact twin and its size.
3. Non-repaint check for anything that reads HTF candles: `python -X utf8 SMC_Pattern/tools/realdata/chk.py`
   (edit its `OLD` / `NEW`) compares a full run with truncated runs.
4. Write `CHANGELOG_vX.Y.Z_<FEATURE>_BN.md`, add the row to `README_EXNESS_BN.md`, copy the files to the
   `_9_ex_tirminal` folder, tell the user which `_compact.py` to paste and what to look for.
5. Update this skill where the new version made it wrong.

### Fix an Exness error
Map the message through the table in `../lq-sd-pa-indie/references/indie-exness.md`, fix it in the patch
script, rebuild full + compact, re-run lint. Add a row to that table for an error it does not list.

## The scripts

- `scripts/smc_mock.py FILE.py [--compare OTHER.py]` - described above; its docstring lists the limits of
  the mock (no typing, scope, size or time checks; no realtime rollback). Exit code 2 = over the draw limit
  or a compare difference.
- `../lq-sd-pa-indie/scripts/lq_lint.py FILE.py` - static checks that only Exness would otherwise report
  (param order vs `calc` signature, return count vs `@plot` count, `min` / `max` arity, block scope, compact
  twin in sync, paste size). Verified clean on v8.5.9.
- `../lq-sd-pa-indie/scripts/lq_diff.py PREV.py CAND.py` - builtins and constructs the previous version
  never used: the compile risks neither lint nor mock can see.

The changelogs' signal tables use **all** bars (`--bars 0`, e.g. EURUSD 5m 15 840), the table below the last 15 000:
EURUSD ICT+ exp 2R is −0.01 on the first and +0.01 on the second. v8.5.10 / v8.5.11 give the same signals on defaults.

## Baselines (v8.5.9, defaults, mock, last 15 000 × 5m bars ending 2026-11-30)

| Symbol | CHoCH (real) | BOS (strong) | Sweeps (qualified) | New OB / RCB / QM / RJB | Unicorn zones → signals (exp 2R) | ICT+ signals (exp 2R) | Labels with ⚠ | Draw max hist / rt |
|---|---|---|---|---|---|---|---|---|
| XAUUSD | 264 (161) | 371 (32) | 855 (209) | 21 / 189 / 78 / 588 | 16 → 11 (+1.00) | 499 (−0.08) | 442 / 510 | 54 / 69 |
| USTEC | 239 (144) | 387 (31) | 836 (201) | 22 / 180 / 49 / 593 | 22 → 13 (+0.50) | 462 (+0.03) | 418 / 475 | 41 / 67 |
| EURUSD | 230 (151) | 386 (41) | 826 (188) | 27 / 179 / 44 / 488 | 23 → 18 (+0.41) | 484 (+0.01) | 444 / 502 | 50 / 74 |

XAUUSD 1m, 20 000 bars, 3000 realtime: draw max 41 / 76. Refused draws: 0 in every run.

What the numbers say - use them to tell a regression from normal behaviour:

- **Order blocks are rare by design** (≈ 20 per 2.5 months on 5m): an OB needs a displaced BOS whose leg is
  "strong" (only ~8–10 % of BOS are) plus an FVG next to the OB candle. "No OB on my chart" is usually that.
- **ICT+ prints about 10 signals a day on 5m and is a coin flip on defaults** (expectancy ≈ 0 at every target, all
  three symbols). Unicorn on the HTF setup is rare (≈ 1 a week) and positive in-sample, on 9–17 trades.
- **~88 % of BUY / SELL labels carry ⚠** under the default `gate = WARN`: all three ICT+ concepts are
  reversal patterns, so they fire against the entering-bar LTF trend almost by definition. With
  `gate = STRICT` + `ix_mode = Confluence` on XAUUSD: ICT+ 499 → 139 (exp 2R −0.39), Unicorn 11 → 1. STRICT
  does not select the better trades here; say so when the user wants to "remove the grey signals".
- `gate = OFF` prints the same signals with no ⚠ and no grey (XAUUSD: 499 fired, 0 of 510 marked): the mark is
  cosmetic. `gate = STRICT` alone: ICT+ 499 → 160 (exp 2R −0.35). `ix_f_htf = true`: 499 → 196 (exp 2R +0.02) - fewer
  signals without the STRICT loss, still no edge.
- Under STRICT the "confirmed but not printed" count is attempts, not setups: a blocked setup stays alive and
  retries on every confirmation candle until it expires.

## Known open points (v8.5.9)

- Dead panel rows and inert params listed at the top of this file (rows and three params gone in v8.5.11).
- `ok_d()` refuses a draw above 85 changes in one update and nothing repaints it later. Defaults never trigger it;
  `All events` + S/R + candle tags + legend did on EURUSD (bar 1752 of the default window). v8.5.11 makes the PD
  range draw all-or-nothing and lets the panel / legend skip an update without room (before: 105-121 changes on 1m
  with every label switch + legend); other objects still have no retry.
- Unicorn and ICT+ each track **one** open trade; a new signal replaces the previous one in the panel.
  `Unicorn trade` / `ICT+` rows therefore under-report when signals cluster.
- `Zone.weak` is never set (always False); the "weak" caption and grey style for it cannot appear.
- Trendlines (M64) are always drawn (`draw_tl_on = True`, no param); `tl_anchor` only moves the anchors.
- Default `lbl_mode = Signals only` hides BOS / CHoCH / CISD / SWEEP text labels (their lines still draw);
  users often read this as "structure is not detected". `Key events` shows them.
- The HTF pairing for the panel / bias and for the Unicorn setup TF is the same `hm`; `htf_mode = Manual`
  changes both.
- Not portable from Pine: alerts (10 hidden plot markers stand in), label tooltips, volume key-level test.
