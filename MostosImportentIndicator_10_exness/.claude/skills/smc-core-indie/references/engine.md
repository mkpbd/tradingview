# SMC CORE engine (v8.5.9) - layers L0 … L5

Everything runs once per **closed** chart bar, in the order below. `aV` / `atr` = ATR(`atr_len`, default 14).
"Fixed" = hard-coded at `calc` lines 981–1030, not a setting. Every `ft_*` / `st_*` flag is a per-bar flag
cleared by `reset_bar()` at the start of the next bar.

Contents: guards · clocks and HTF candles · L0 candle · L2 FVG · L1 structure · move strength · L3 liquidity ·
L4 zones · L5 HTF bias · gate · premium / discount · trendlines · fixed constants

## Guards (calc 1045–1063)

1. Unfinished bar → only the panel redraws (on the last bar); nothing else runs.
2. `time < start_date` → skipped entirely (`start_date` default `2026-10-15`; empty = all history). The
   engine has no memory of bars before that date - early swings, PDH / PDL and HTF bias need days to form.
3. `dbg_stop` (DIAGNOSTIC) stops the pipeline after a layer: `0` nothing, `1` structure, `2` + FVG /
   liquidity / zones / Unicorn zones, `3`+ everything (options 3 and 4 behave like `All layers` in CORE).
4. Warm-up: `bar_index < 2 * swing_len + 4` or ATR not ready.

## Clocks and HTF candles (1084–1199)

- New York offset is DST-aware (`ny_off`). Forex day starts **17:00 New York**; `sym_kind = Crypto / stocks`
  uses UTC midnight. Day / week ids come from that clock.
- HTF pairing `hm` (minutes), `htf_mode`:

  | Chart TF | Conservative (default) | Aggressive |
  |---|---|---|
  | ≤ 1m | 15 | 15 |
  | ≤ 3m | 30 | 30 |
  | ≤ 5m | 60 | 30 |
  | ≤ 15m | 240 | 60 |
  | ≤ 30m | 240 | 240 |
  | ≤ 4h | D | D |
  | ≤ D | W | W |

  `Manual` uses `htf_manual`.
- **HTF candles are built from chart bars** (no `@sec_context`): the running candle is `hc_*`; when the
  bucket changes it is pushed to `hh_o/h/l/c` (last 40 kept) and `new_htf = True` on that chart bar - the
  first bar of the next HTF candle. Everything HTF reads only these closed candles, so it cannot repaint,
  and the first HTF candle after `start_date` may be partial.
- PDH / PDL and PWH / PWL are the previous day / week high / low from the same clock (`show_pd` intraday
  only, `show_pw`).
- Sessions in New York time: Asia 20:00–24:00, London 02:00–05:00, NY 07:00–10:00. The first bar of the
  NY day stores `ny_open` (midnight open).

## L0 candle (1208–1232)

`ref_hi` / `ref_lo` = current swing high / low (fallback: previous bar).

| Name | Rule |
|---|---|
| pin bull / bear | wick ≥ 2 × body, wick ≥ 55 % of range, opposite wick ≤ body |
| engulf | body engulfs the previous opposite-colour body |
| IFC (inducement) | trades through `ref_lo` / `ref_hi`, closes in the other colour, wick ≥ 2 × body |
| manip | takes the previous low and closes above the previous high (wick ≥ 30 %), or the mirror |
| shooting star | bearish pin within 1 ATR of `ref_hi` |

They only feed the `d_candle` debug tags and the ICT+ `Strong candle` confirmation.

## L2 FVG (`f_fvg`, 1742)

- Bullish gap: `low[0] > high[2]` and gap ≥ 0.10 ATR (fixed `fvg_min`); anchored on the middle bar
  (`idx = bar − 1`). Bearish mirror. Sets `ft_new_bull_fvg` / `ft_new_bear_fvg`.
- Mitigation by `fvg_mode`: `TOUCH` (default) = price reaches the near edge, `50%` = the midpoint, `FULL` =
  the far edge. A gap cannot be mitigated on the bar that confirms it.
- Mitigated boxes are erased unless `d_fvg_mit`; records are dropped 300 bars after mitigation (fixed
  `fvg_age`) or beyond `max_fvg` (40).
- `ft_at_bull_fvg` / `ft_at_bear_fvg` (calc 1377): the bar overlaps a live gap and closes on the right side
  of its far edge.

## L1 structure (`f_structure`, 1883)

State: `cur_high` / `cur_low` (latest confirmed pivots, `swing_len` 5 each side, so they are known 5 bars
late), `prev_*`, `hi_type` (HH / LH), `lo_type` (HL / LL), `trend` (BULLISH / BEARISH / RANGE),
`major_high` / `major_low` (protected swing = origin of the last break leg).

Break = **close** beyond the swing (a wick beyond with a close back is `st_bull_sweep` / `st_bear_sweep`).
Displacement test `disp_ok` (`disp_gate = Candle`): body ≥ 50 % of range **and** range ≥ 0.6 ATR; the break
also counts as displaced when the close is ≥ 0.3 ATR past the level.

| Event | Rule |
|---|---|
| CHoCH▲ | trend BEARISH and (close > `major_high`, or break of `cur_high` while the last low is an HL), displaced |
| BOS▲ | trend not BEARISH, break of `cur_high`, displaced |
| weak break | CHoCH / BOS condition met without displacement → pending 3 bars (`pend_bars`); a later close beyond the level promotes it to the real event, else it lapses |
| iBOS▲ | trend BEARISH and a plain break of `cur_high` (internal, no trend change) |
| failed break | within 2 bars the close returns through the broken level; 2 failures in a row (`fail_max`) → RANGE |
| RANGE | also after 40 bars without BOS / CHoCH (`range_bars`) |

Mirror for the down side. One event per bar; if both sides break on one bar the larger excursion wins.
On BOS / CHoCH: `leg_origin` finds the lowest low (bull) since the broken swing → new `major_low`,
`trend` flips, `leg_idx` marks the leg start for move strength and zones.

- **Valid pullback** `st_pb_up`: after a new high-making bar, a later bar trades below that bar's low (mirror
  `st_pb_dn`). Label `PB✓` with `d_pb`.
- **CISD**: the open of the first candle of the current up-run becomes `cisd_up_ref` when price makes a new
  high for the leg; a **close** below it = `st_cisd_bear` (once per reference). With `cisd_sweep` (default
  on) it also needs a qualified high sweep within `arm_bars` (30). Mirror for bullish CISD.
- `st_move_phase`: IMPULSIVE (close beyond the current swing in trend direction) / RETRACEMENT / RANGE.

## Move strength (`move_strength`, 1835; calc 1246–1263)

Measured on the leg from `leg_idx` to the break bar (max 150 bars). **Strong** needs all four: ≥ 1
unmitigated FVG in the leg's direction, body efficiency (Σ body / Σ range) ≥ 0.55, colour flips ≤ 35 % of
bars, speed (net move per bar) ≥ 0.35 ATR.

- `mv_strong` → `BOS▲ ·nFVG` label (else plain / `weak`), `Last event` "strong / weak", and the OB rule.
- On a CHoCH the same test gives `choch_real` = the leg left ≥ 1 FVG. Not real → label `CHoCH?`, dashed
  grey line, panel "(fake)".

## L3 liquidity (`f_liq`, 2193)

Level kinds: `BSL` / `SSL` (every confirmed swing high / low; `·ext` when it is the 50-bar extreme),
`EQH` / `EQL` (a new swing within 0.10 ATR of a live same-side level merges into it and makes it a **POOL**),
`PDH` / `PDL`, `PWH` / `PWL`, `SESH` / `SESL` (Asia range, created when Asia ends, `ssn_lvl`). A level also
becomes a POOL at 3 touches (a touch = within 0.15 ATR, at most one per 3 bars).

Resolution when price trades beyond a level:

| Outcome | Rule |
|---|---|
| SWEEP | wick beyond, **close back** on the origin side (same bar, or within the 2-bar pend window) |
| RUN | close beyond with body ≥ 60 % of range and ≥ 0.25 ATR past the level; or still beyond when the pend window ends |

A sweep is **qualified** (`ft_swept_high_q` / `ft_swept_low_q`, stamps `swept_high_bar` / `swept_low_bar`)
when the level is a POOL, a PDH / PDL / PWH / PWL / SESH / SESL, or - with `sweep_qual = Include external` -
an `·ext` swing. Plain BSL / SSL sweeps are unqualified (~75 % of all sweeps on 5m).

`idm_sweep` (calc 1333): an unqualified low sweep is upgraded (kind prefixed `IDM·`) when price sits at a
confirmed bullish zone, HTF bias is BULL and price is in discount. Mirror for highs.

Qualified sweeps feed: CISD arming, the `✕` suffix on CHoCH labels (sweep ≤ 10 bars earlier), OB `★`
(high probability), Classic Unicorn, and the ICT+ sweep condition.

Levels: `max_levels` 30 (plain done / unpooled ones are dropped first); resolved ones linger 200 bars.
`nearest_liq(long, price)` = nearest unresolved high above (long) / low below (short) - the TP3 target.

## L4 zones (`f_zones`, 2420)

All zones are capped at 3 ATR height (fixed). A new zone overlapping a live one of the same kind and side is
merged into it (not for SR / RJB).

| Kind | Born when | Box |
|---|---|---|
| `SR` (S / R) | every confirmed swing | wick of the pivot candle (high → body top, or body bottom → low). Drawn only with `d_sr`, or as **KL** once scored |
| `KL` / `KL★` | a BOS whose leg starts at that SR: score = 1 + leg FVG + strong leg + no older zone in the same price band within 50 bars. Shown when ≥ 3 (`kl_min`); `KL★` = 4 | same box, thicker border |
| `OB` | a **BOS with a strong leg**; candle = last opposite-colour candle before the displacement (`T1`; `T1b` if not the leg extreme; `T2` if it is an inside bar → its mother; `G2` if a small-body candle engulfed by the next → both). Needs an FVG within 3 bars after it (`T5 no-FVG` otherwise - the same label a not-strong leg gets) and must not overlap that FVG (`T3 invalid`) | candle range |
| `OB★` (hp) | the OB with a qualified same-side sweep from 10 bars before it to 2 bars after | - |
| `BRK` | an OB closed through → flips side (also arms Classic Unicorn) | same box, dashed |
| `RCB` | a CHoCH: the candle at the leg origin (the LL / HH), only if it lies in the discount half of the leg (`rcb_fib`) | that candle's range |
| `QM` | after a CHoCH▲, within 60 bars price trades below the latest confirmed swing low → zone from that low to the new low (mirror) | |
| `RJB` | previous candle with a wick ≥ 50 % of range and the next bar staying off its body → the wick. Pending (`?`): deleted after 2 bars without an FVG next to it, confirmed by a same-side BOS, expires after 15 bars | wick |

**v8.5.12, `rjb_rule` default:** `RJB` candidate = previous bar whose wick is a 5-bar extreme, >= `rjb_min` (0.30) ATR, not exceeded
by the next bar, in the right half of the leg (`rj_pd`), with an untaken 5/5 swing run in the last 4 bars (`rjb_raid`). It stays
invisible and unused until a CHoCH / BOS within `rjb_shift` (30) bars, then is drawn and lives 200 bars. The row above = `Old`.
`IDM✓` is also set when one candle takes the inducement and reaches the zone (v8.5.11 and older miss that, 14-24 % of cases), and
the swing must be younger than the zone. IDM feeds no signal or score: on taps it helped RCB slightly and hurt RJB, unproven.

Life of a zone:

- **tapped** when price enters; `fifty_hit` at the midpoint; a new **touch** counts when the previous bar
  was outside and ≥ 3 bars passed. Second touch → `⚠SWEEP REQ` (the zone is used up; wants a sweep first).
- `IDM✓`: a swing formed in front of the zone was taken without touching the zone.
- `★★` (near miss swept): price came within 0.5 ATR, turned, and that turn point was later swept.
- `⇈PROP` (propulsion): after a 50 % tap, a fresh same-side FVG forms 0.8–2.4 ATR off the zone within 10
  bars → the zone is reset to fresh with priority +3.
- **Close through**: SR flips side once (`FLIP`, event `FLIP S→R` for KL★), OB → BRK, every other kind is
  broken (greyed, box cut, deleted 20 bars later). Untapped zones are deleted after 500 bars.
- Caps: `max_zones` 30 SR and 60 total.

**Zone at price** (`ft_zb` long side, `ft_zs` short side): among zones touched this bar that are confirmed
(or pending RJB), not broken and - for SR - KL ≥ 3 or `sr_trade`, the highest priority wins: OB 6, BRK 5,
RCB / QM 4, RJB 3, KL 2, SR 1 (+3 if PROP). Sets `ft_at_demand` / `ft_at_support` / `ft_at_supply` /
`ft_at_resist`; shown in the panel row `Active zone` and read by ICT+ retests.

## L5 HTF bias (`f_htf`, 3577)

Runs its state update once per closed HTF candle (`new_htf`), on pivots of 3 HTF candles each side (fixed
`htf_swing`):

- `h_trend` BULL / BEAR / NEUTRAL: a displaced HTF **close** (body ≥ 50 % of range) through the current HTF
  swing sets or continues the trend; CHoCH = close through the protected level, or a swing break with an
  HL / LH in place. Starts NEUTRAL until the first displaced break.
- HTF FVG (3 HTF candles), kept 50 HTF candles or until a chart close through it → `ft_in_htf_fvg_b/_s`.
- HTF sweep of the HTF swing (wick beyond, close back), valid 3 HTF candles → `ft_htf_sweep_up/_dn`.
- Last closed HTF candle: `manip` (takes the prior candle's extreme and closes beyond its other side, wick
  ≥ 30 %), `rej` (wick ≥ 50 % with the matching colour).
- `d_bg` tints the background by bias; `d_htf` draws the last `c_look` (3) HTF candles' H / L / O / C.

## Gate (`f_gate`, 3659; calc 1302–1329)

For a signal side: `htf_ok` = bias NEUTRAL or with the side; `tr_ok` = LTF trend RANGE or with the side.
The LTF trend read is the one **entering the bar** (`gate_trend`, default) so a CHoCH bar is judged against
the old trend.

| `gate` | both ok | otherwise |
|---|---|---|
| OFF | 2 | 2 |
| WARN (default) | 2 | 1 → signal printed grey with ⚠ |
| STRICT | 2 | 0 → signal blocked |

`pd_gate` (default off) additionally sets the long gate to 0 outside discount and the short gate to 0
outside premium, whatever `gate` says.

## Premium / discount (calc 1305–1359)

Dealing range of the current LTF leg: bullish trend = `major_low` → highest high since; bearish =
lowest low since → `major_high`; RANGE = current swing low → high. `ft_pd_pct` 0 … 1, `discount` ≤ 0.5,
`premium` ≥ 0.5, `ft_pd_beyond` when price is outside the range. The HTF range (`hpd`) gives
`ft_htf_pd_pct` the same way from the HTF protected swing; "deep" = beyond 75 % / under 25 %. In v8.5.9
both are panel information, plus `pd_gate` and the IDM sweep upgrade. v8.5.10 draws them.

## Trendlines (M64, calc 1402–1451)

Support line through the last two swing lows when the second is higher (resistance: two lower highs);
anchors on wicks or bodies (`tl_anchor`). Valid with 2 touches, fresh while ≤ 250 bars old, within 10 ATR of
price and not steeper than 0.5 ATR per bar; a close 0.3 ATR beyond breaks it (line greyed and cut). Drawn
always; in CORE nothing trades off it.

## Fixed constants worth knowing

| Constant | Value | Meaning |
|---|---|---|
| `disp_body` / `disp_rng` / `disp_dist` | 0.5 / 0.6 / 0.3 | displacement candle body share, range × ATR, close distance × ATR |
| `pend_bars` / `fail_bars` / `fail_max` / `range_bars` | 3 / 2 / 2 / 40 | weak-break window, failed-break window, failures → RANGE, quiet bars → RANGE |
| `fvg_min` / `fvg_age` | 0.10 / 300 | min gap × ATR, bars kept after mitigation |
| `body_eff` / `mix_max` / `speed_min` / `max_move` | 0.55 / 0.35 / 0.35 / 150 | strong-leg test |
| `eq_tol` / `touch_tol` / `touch_cd` / `ext_lb` | 0.10 / 0.15 / 3 / 50 | equal-level merge, touch distance, touch cooldown, external look-back |
| `run_body` / `run_close` | 0.60 / 0.25 | RUN candle test |
| `zone_max_h` / `zone_age` / `sweep_win` | 3.0 / 500 / 10 | zone height cap, untapped life, OB★ sweep window |
| `rjb_wick` / `rjb_bars` / `qm_bars` | 0.50 / 15 / 60 | rejection wick share, RJB confirm window, QM window |
| `kl_left` / `kl_min` | 50 / 3 | key-level look-back, min score shown |
| `prop_win` / `prop_imp` | 10 / 0.8 | propulsion window and impulse × ATR |
| `htf_swing` / `sweep_val` / `rej_w` / `manip_wick` | 3 / 3 / 0.50 / 0.30 | HTF pivot, HTF sweep validity, rejection wick, manipulation wick |
| `range_len` / `range_max` / `pd_deep` | 20 / 3.0 / 0.75 | panel "range" test, deep premium / discount |
