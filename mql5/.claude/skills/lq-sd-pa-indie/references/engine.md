# LQ-SD-PA main engine — module by module

Written from `Liqudity/liqudity_trap_trading.v3.8.10.py`. Line numbers move with every version, so find a
module with `grep -n "MODULE 13" FILE` (the markers below are the literal comment text). Names in `code` are
the real identifiers; grep them.

## Contents
1. Frame: how one `calc()` runs
2. Vocabulary
3. Modules M2 – M14 (inputs to the decision)
4. M15A – M16: direction lock, score, tier
5. M17: the master state machine
6. M18 – M18B: gates, conflict rule, plan / risk
7. M19: trade tracker and governance
8. The three signal sources, side by side

---

## 1. Frame

- `class Main(MainContext)`. `__init__(self, bias_tf, dt_tf)` creates every piece of state as a plain
  `self.x` attribute and wires two HTF feeds: `calc_on(HtfSec, time_frame=bias_tf, lookahead=True)` and the
  same function on `dt_tf` (Dual Trap).
- `calc(self, <all 145 params>)` starts with `if (not self.is_closed_bar) or bi < 25: return <cached outputs>`.
  **Everything below that line runs once per closed bar.** That single guard is what makes the indicator
  non-repainting and is why state can live in plain attributes: nothing is mutated on an intrabar tick.
- Order inside `calc`: M2/3 → M4 → M4B → M5 → M6 → M7 → M9 → M10 → M11 → M12 → M13 → Unicorn → Dual Trap →
  HP S&D → HTF FVG POI → NEXT levels → M14 → M15A → M16 → M17 → M18 → M18B → M19 → M20/21 display → return.
  Later modules read what earlier ones computed on the same bar, so a new module must be placed after the
  values it reads.
- `NA = -1000000` is the "no bar" sentinel for bar indices; prices use `math.nan`.
- `self.recent(bar, look)` = event happened within `look` bars. `self.decay(bar, pts, look)` = points that
  fade linearly to 0 over `look` bars.

## 2. Vocabulary

| Term | Meaning here |
|---|---|
| SSL / BSL | sell-side / buy-side liquidity. An **SSL sweep** (low taken, close back above) is **bullish** and arms the LONG side; a BSL sweep arms the SHORT side. |
| `_l` / `_s`, `su_l` / `su_s` | long side / short side; setup stage of each side |
| internal vs external | structure on `piv_len` (5) pivots vs `ext_piv` (12) pivots. Index 0 / 1 in `st_dir`, `st_plo`, `st_phi`. |
| protected low / high | the swing that, if closed through with displacement, flips the structure (CHoCH) |
| anchor | the price band a setup wants to be retested: `su_l_at` (top) / `su_l_ab` (bottom); a zone first, the displacement FVG once one exists (`su_l_fvg_bar != NA`) |
| CE | consequent encroachment = 50 % of the anchor |
| raw quality | `ssl_q_raw` 1–3 from the sweep candle itself; `ssl_q` can be promoted to 4 by a following MSS |
| SB | Silver Bullet: the same machine with its own windows, waits and rules (`sb_tag_l != 0`) |

## 3. Modules M2 – M14

### M2/3 · constants, ATR, candle anatomy (`MODULE 2/3`)
- Hard constants: `STRONG 0.30` (close in the outer 30 % of the bar), `BRK_BODY 0.5`, `MINWICK 0.3`,
  OTE `0.62–0.79`, and the SB set (`SB_LIQ_WAIT 12`, `SB_POI_WAIT 8`, `SB_RET_WAIT 10`, `SB_FVG_MIN 0.10`,
  `SB_ARM_GRACE 5`, `SB_MEM_EXTRA 5`, `SB_BE_BUF 0.15`, `SB_BE_TP1 0.15`), `TRADE_BARS 15` (ladder length).
- `atr` = `Atr(atr_len)` capped at `atr_cap × SMA50(ATR)` (shock cap); falls back to the bar range.
  Every tolerance in the file is "ATR x", so changing `atr_len` / `atr_cap` shifts everything.
- `spr = spread_ticks × tick`; `hi_a` / `lo_a` are ask-side prices (bid chart, buys fill at ask).
- `prec` = decimals for text only (capped: price ≥ 1000 → 2, ≥ 10 → 3).
- Patterns: `bull_pin` / `bear_pin` (wick ≥ 2× body, opposite wick ≤ body, wick ≥ 0.3 ATR), `bull_eng` /
  `bear_eng` (body engulfs the previous opposite body).
- **CISD** (`cisd_up` / `cisd_dn`): tracks the open of the current run of same-colour candles (a neutral
  candle, body ≤ 10 % of range, resets it). `cisd_dn` = a bear candle closing below the open of a bull run of
  ≥ 2 candles, body ≥ 0.5 ATR, close in the low 30 %. Fires once per run.
- **IFC** (`ifc_bull` / `ifc_bear`): takes the 3-bar low by ≥ `near_lvl` ATR, closes above the previous
  mid, in the top 30 %, body ≥ 0.5 ATR.
- `z_bull_conf = bull_pin or bull_eng or ifc_bull or cisd_up` — "a confirmation candle". Used by zone
  signals, trendline signals and the proximal-edge entry.

### M4 · pivots, EQ pools, trendline candidates (`MODULE 4`)
- `piv_hi` / `piv_lo` confirm a pivot `piv_len` bars late. `last_res` / `last_sup` = latest internal
  pivot high / low (plots 0 and 1).
- Two consecutive pivots within `eq_tol × ATR` → an EQH / EQL pool (max 8, dropped after `eq_max_age` bars
  or when traded through).
- A lower pivot high after a pivot high starts a down trendline candidate (`tl_dn_*`); a higher pivot low
  starts an up trendline. A candidate is replaced until it has a touch.

### M4B · session clock (`MODULE 4B`)
All times are New York, DST-aware (`ny_off`), minutes of the day:

| Window | NY time | Variable |
|---|---|---|
| Asia | 20:00–24:00 | `in_asia` |
| London | 02:00–05:00 | `in_lon` |
| New York | 07:00–10:00 | `in_ny` |
| SB London / NY AM / NY PM | 03–04 / 10–11 / 14–15 | `in_sblo` / `in_sbam` / `in_sbpm`, `sb_win_now` 1 / 2 / 3 |
| Volatility ("news") | Mon–Fri 08:25–08:45, 09:55–10:10; Wed 13:55–14:35 | `in_news` |

- `sb_ctx_win` also covers the `sb_pre_min` minutes before a window (arming may start early).
- `news_ok` is false inside a volatility window unless the NY AM Silver Bullet is active.
- `dow_ok` = Monday–Friday. Everything here is disabled on daily+ charts (`intraday`).
- The **day** for PDH / PDL, ADR and the daily trade limit is 00:00 UTC, not NY midnight.

### M5 · liquidity sweeps (`MODULE 5`)
- Swing sweep: low below `last_sup` and close back above it (or a multi-bar reclaim within `reclaim_bars`
  after a close below). One event per level (`ssl_spent`).
- Quality `sweep_q` / `pool_q`: 1 = marginal; 2 = firm close back (≥ ½ `near_lvl` ATR inside) or penetration
  ≥ `near_lvl` ATR; 3 = also closes in the outer 30 % with body ≥ 0.5 ATR.
- Pool kind (`ssl_kind` / `bsl_kind`): 1 swing · 2 EQ pool · 3 PDH/PDL/PWH/PWL · 4 session high / low
  (London, NY; Asia only in SB context). Kind ≥ 2 = "preferred pool" (`sb_pool_pref`, A+ tier).
- `stamp_ssl` / `stamp_bsl` write `last_ssl_bar`, `last_ssl_lvl`, `last_ssl_ext` (the extreme), quality, kind.
- `ssl_in_play` = swept within `sweep_look` bars (+5 in SB context), price still above the level and within
  `sweep_ctx` ATR of it. **No sweep in play → nothing can arm.**
- Chart markers (plots 8 / 9): `◆` swing, `◈` EQ pool, `◇` PD / PW, `▵` / `▿` session.

### M6 · structure (`MODULE 6`, `struct_step`)
- A break only counts with a displacement close: body ≥ `struct_disp × ATR`. A weak close through a level
  leaves the level armed.
- `struct_step(i, ...)` returns `bos_up, bos_dn, ch_up, ch_dn` and maintains direction + protected swing.
  Internal = `bos_up` / `ch_up` (labels `iBOS` / `iCHoCH`), external = `ebos_up` / `ech_up` (`BOS` / `CHoCH`).
- **MSS** = external CHoCH (or internal, if `mss_need_ext` is off) **while a sweep of quality ≥ 2 is in
  play**. An MSS inside `trig_look` bars of the sweep promotes `ssl_q` to 4.
- `l_mss_up`, `l_ch_up`, `l_bos_up`, `l_cisd_up`, `l_ech_up`, `l_ebos_up` remember the bar of the last
  event; `recent_*` = within `trig_look` bars.

### M7 · HTF bias (`MODULE 7`, function `HtfSec`)
- `HtfSec` runs on `bias_tf` and returns values of the **last closed** HTF candle (`series[1]` with
  `lookahead=True`): EMA side, structure direction, protected low, protected high.
- `bias_mode`: `EMA only` · `Structure only` (EMA if no structure yet) · `Structure + EMA` (both must
  agree, otherwise 0 = neutral).
- `neutral_mode` decides a neutral bias: block both, follow the chart's external structure, or allow both.
- Result: `htf_b` (−1 / 0 / +1), `bias_ok_l` / `bias_ok_s` (final gate), `arm_bias_l` / `arm_bias_s`
  (looser, for arming). `bias_on = False` turns the filter into score points only.
- `htf_prot_inval`: a close through the HTF protected swing kills a setup in stages 1–3.

### M9 · ADR (`MODULE 9 (ADR)`)
Average of the last 10 daily ranges. `adr_chase_l` = the day has already done ≥ 120 % of ADR and price is in
the top 30 % of the day: −10 score and no A+.

### M10 · dealing range, premium / discount, OTE (`MODULE 10`)
- Range = high / low from the older of the two latest external pivots to now (5–500 bars).
- `pd_pos` 0–1 (0 = range low). `range_holds` = range ≥ 2 ATR; when it does not hold, premium / discount
  is not enforced anywhere.
- `in_ote_buy` = bullish range (high is more recent than low) and price in the 62–79 % retracement.
- Silver Bullet freezes its own range at window open (`sb_rng_hi` / `sb_rng_lo`, `sb_pd_pos`).

### M11 · regime (`MODULE 11`)
`TRENDING` (external direction + recent external BOS, no opposite CHoCH) · `TRANSITION` (recent external
CHoCH) · `CHOP` (external range and leg both < `chop_rng` ATR, price inside, no thrust) · `RANGING`.
With `use_regime`, CHOP blocks arming and entries unless the sweep is "institutional"
(`inst_sweep_l` = raw quality ≥ 3 + recent MSS) or it is a Silver Bullet.

### M12 · FVG registry (`MODULE 12`, `fvg_add`)
- `bull_fvg` = `low[0] − high[2] ≥ min_zone × ATR`. Lists `bfv` / `sfv` (+ rectangles `bfx` / `sfx`),
  `fvg_keep` per side, removed when filled or older than `fvg_age`.
- A close through an FVG flips it to the other side (IFVG) when `use_ifvg`, and creates an `IFVG` zone.
- `cfb_*` / `cfs_*` = the newest bull / bear FVG as an anchor candidate; `cfb_disp` = its middle candle was a
  displacement.

### M13 · zone engine (`MODULE 13`, `zone_add`, `zone_flip`, `zone_del`, `claim_band`)
One list `self.zones` of `Zone` for both sides, rectangles in the parallel list `self.zbx`.

| kind | Born from | Band |
|---|---|---|
| `SD` | FVG + displacement middle candle (`disp_fact`) | the gap itself, height capped at `max_zone_atr` |
| `OB` | the candle before that displacement, if opposite colour | that candle's range (companion of the SD zone) |
| `RB` | a pivot whose wick swept the prior `2 × piv_len` bars and was rejected ≥ `disp_fact` ATR | the wick |
| `IFVG` | an inverted FVG | the gap |
| `BRK` / `MIT` | a zone closed through once (`show_flip`): breaker if a sweep + structure break backed it, else mitigation | same band, other side |

- `score` 3 (caption `★HP`, "T3") when the internal swing was broken on the creation bar or the bar
  before it, else 2. A breaker also gets 3.
- Life cycle: `tests` counts separate visits; more than `zone_tests` → `signaled` (spent). Touching the
  50 % level sets `tapped50`; a confirmation candle within `confirm_win` bars → **zone signal**
  (`sig_sd_long` / `sig_sd_short`). A close through a flipped zone deletes it.
- `claim_band` trims or deletes opposite-side zones that overlap a new one. Caps: `max_zones` per side,
  2 RBs per side.

### HTF FVG POI and NEXT levels (`MODULE 9 · HTF FVG POI`, `htf_close`)
- The file builds its own HTF candles from chart bars (`poi_tf` Auto: ≤1m → 15m, ≤3m → 30m, ≤5m → 60m,
  ≤10m → 120m, ≤30m → 240m, else D) and keeps up to 3 HTF FVGs per side (`hpd` / `hps`).
- `cont_tap_l` = price tapped the nearest HTF demand POI — an alternative to a chart zone for stage 2.
- `nb_*` / `ns_*` = NEXT BUY / NEXT SELL: nearest unspent zone below / above price (an HTF POI may take the
  slot if it is not taller than `hpoi_next_max` ATR). `ns_bot` is also the TP2 cap for longs.

### M14 · trendline liquidity (`MODULE 14`)
A trendline with ≥ 2 touches that is poked through and rejected with a confirmation candle →
**trendline signal** (`sig_tl_long` / `sig_tl_short`). A close through retires the line.

## 4. M15A – M16

### Direction lock (`MODULE 15A`)
With `one_dir`: an open trade, or a setup at stage ≥ 2, locks the other side out (`lock_ok_l` / `lock_ok_s`).

### Score 0–100 (`MODULE 16`)

| Block | Points (long side) |
|---|---|
| Context `ctx_long` | HTF bias with 10 / neutral 5 · external structure up 10 · session 5 (London / NY / SB), 2 (Asia), 0 (off-hours), 3 on non-intraday · discount half 5 · ADR chase −10 |
| Liquidity `liq_long` | sweep in play 10 · engineered pool swept recently 5 · raw quality ≥ 3 5 |
| POI `poi_long` | inside demand 10 / near 5 · fresh 5 · in OTE 5 (0 on a POI conflict resolved against this side) |
| Trigger `trig_long` | best of decayed MSS 12 / CHoCH 9 / BOS 5, plus a separate CISD 8; max 20 |
| Execution `exec_long` | retest 5 · confirmation candle 5 |

`score_base_l` is the sum. `score_long` adds the Silver Bullet context bonus. **The `min_score` gate uses
`score_base`; the dashboard "Alignment" row shows `score_long`** — inside an SB window they differ.

### Tier (`tier()`), used by zone and trendline signals
C (1) → B (2): trigger and (liq ≥ 10 or poi ≥ 5) → A (3): liq ≥ 10, poi ≥ 10, trigger, exec ≥ 5 →
A+ (4): A and HTF bias aligned (not neutral), London / NY / SB session, raw sweep quality ≥ 3, right side
of the range. `tier_mode` sets the floor `min_rank`.

## 5. M17 · master state machine (`MODULE 17`, `---- LONG machine` / `---- SHORT machine`)

Stages (`stage_txt`): 0 IDLE · 1 SWEPT · 2 AT POI · 3 SHIFTED · 4 ACTIVE. The short machine mirrors the long.

| Step | Condition (long) |
|---|---|
| 0 → 1 arm | sweep in play, this is the sweep bar or within `arm_grace` bars, quality ≥ `min_arm_qual` (or SB arm rules), `arm_bias_l`, direction lock free, not chop-blocked |
| 1 → 2 | price taps the NEXT demand zone (`in_demand and retest_long`, no POI conflict) → anchor = that zone; or taps an HTF POI (`cont_tap_l`, no anchor yet) |
| 1 → 3 fast | `fast_shift` and a shift while the sweep is still in play (skips the POI stage, anchor empty) |
| 2 → 3 | a shift: per `shift_src` (`MSS only` … `+ CISD`), or always a CHoCH / CISD candle with displacement body that leaves an FVG |
| at 3 | the first displacement FVG formed since the shift becomes the anchor (`su_l_fvg_bar`) |
| 3 → 4 entry | one bar after the shift / FVG (`ripe_l`): **CE tap** (ask low ≤ 50 % of the FVG anchor; needs `mc_entry` ≠ proximal) or **proximal tap + confirmation candle** closing above CE in the top 30 % (needs `mc_entry` ≠ `CE (50%) only`) |

Silver Bullet differences: arming needs `sb_qual_*` quality and (with `sb_pool_pref`) a preferred pool; one
SB per window and side; shift = MSS / external CHoCH / displaced CHoCH-CISD (`sb_disp`); waits are the `SB_*`
constants; entry only inside the same window, needs an FVG anchor, HTF bias not against, discount of the SB
range; CE tap or proximal tap + rejection candle.

Every way a setup dies writes `su_l_reason` (dashboard "Why L"):

| Reason text | Cause |
|---|---|
| `sweep undone` | close below the sweep extreme |
| `sweep reclaim lost` | stage ≤ 2 and close back below the swept level − `near_lvl` ATR |
| `opposing displacement` | a displacement candle against the setup (stage ≤ 3) |
| `range swept both ways` | stage 1 and the other side got swept with quality ≥ 2 |
| `POI violated (own anchor)` | close below the zone anchor before an FVG anchor existed |
| `HTF protected low broken` | `htf_prot_inval` |
| `SB window closed` | SB setup outlived its window |
| `sweep expired (no POI tap)` / `POI tap expired (no shift)` / `retest window expired` | `liq_wait` / `poi_wait` / `ret_wait` ran out |
| `anchor FVG violated` / `SB FVG violated` | close below the anchor at stage 3 |
| `gate: ...` | reached entry but the final gate refused (see M18); the setup stays at stage 3 and may retry |
| plan-kill text | see M18B |
| `conflict - higher-rank short won the bar` | see M18 |

Measured on real 5m bars (see SKILL.md baselines): with the default `shift_src` most setups die at stage 1–2
with the first four reasons; very few reach stage 3.

## 6. M18 – M18B

### Final gate (`MODULE 18`)
```
common_l = bias_ok_l and lock_ok_l and kz_ok and news_ok and dow_ok and chop_ok_l and gov_ok and score_ok_l
long_ok  = (common_l and long_cd_ok and mc_pd_ok_l)  or  (sb_sig_long and common_l)
```
- `long_cd_ok`: `master_cd` bars since the last long signal. `mc_pd_ok_l`: discount half (`mc_req_pd`), only
  enforced when the range holds. A Silver Bullet entry skips the cooldown and this P/D gate (it has its own).
- `gov_ok`: `max_trd_day` signals and `max_loss_day` losing trades per UTC day (`use_gov`).
- Machine signals get `mc_tier`: A+ when all of {raw quality ≥ 3, HTF aligned, the shift was an MSS,
  discount, preferred pool, London / NY / SB, no ADR chase}, otherwise A. SB needs at least A.
- Gate refusal on the entry bar puts the setup back to stage 3 with a `gate_txt` reason:
  `gate: tier X below floor`, `gate: score N < M`, `gate: daily signal limit`, `gate: daily loss limit`,
  `gate: cooldown`, `gate: volatility window`, `gate: day filter`, `gate: chop`,
  `gate: short narrative live`, `gate: premium - wrong side of range`, `gate: bias / session`.
- Zone and trendline signals need `long_ok` and `tier_long ≥ eng_rank` (`min_rank`, one higher while an SB
  setup is live).
- **Conflict rule**: long and short on the same bar → rank SB 3 > SETUP 2 > zone / trendline 1 wins; a tie
  cancels both.

### Plan / risk (`MODULE 18B`)
- Entry (`plan_entry`): the CE price for a CE tap; otherwise the close (machine: capped at the anchor
  edge, plus spread for longs).
- Stop: the signal's own stop (machine: below the sweep extreme if that fits `max_risk`, else below the
  anchor; zone: beyond the zone; trendline: beyond the bar), each padded by `sl_pad` ATR.
- Kills (`plan_kill`, shown in "Why"): `entry slipped from the plan price` (`slip_guard`),
  `risk N ATR exceeds the cap` (`max_risk`, unless `risk_mode` = clamp),
  `reward blocked - only N R to the first opposing POI` (`min_rr`; TP2 = `rr_mult` R capped at the NEXT
  opposing POI), `degenerate risk`.

## 7. M19 · tracker (`MODULE 19`, `trade_open`)
- One tracked trade (`trd_*`). A CE or SB signal opens at the plan price on the signal bar. Zone, trendline
  and proximal-confirmation signals are **pending** (`pend_dir`) and fill at the next bar's open after the
  slip / risk / RR checks are repeated there; a failed re-check drops the trade silently (the label stays).
- TP1 = 1R → stop to entry + buffer. TP2 closes a normal trade. An SB trade trails under the external
  protected swing after TP2, runs to TP3 (`max(3, rr_mult + 1)` R or the opposing liquidity), and exits on an
  opposite structure event or at window end before TP1.
- `max_trd_bars` times a trade out. Counters `cnt_long`, `cnt_short`, `cnt_tp1..3`, `cnt_sl`, `cnt_be` feed
  the "Stats" row. A signal that arrives while a trade is open still prints a label and counts, but opens
  nothing.

## 8. The three signal sources

| | Master machine | Zone 50 % | Trendline sweep |
|---|---|---|---|
| Label `src` | `SETUP` (or `SB`) | `Zone 50%` | `TL sweep` |
| Needs a sweep first | yes (it is the arm) | no (only via score / tier) | no |
| Tier used | `mc_tier` (A or A+) | `tier()` C–A+ | `tier()` C–A+ |
| Entry | CE limit or close | close, fills next open | close, fills next open |
| Shares the final gate | yes | yes | yes |

Unicorn, Dual Trap and HP S&D are separate modules with their own state: see `addons.md`.
