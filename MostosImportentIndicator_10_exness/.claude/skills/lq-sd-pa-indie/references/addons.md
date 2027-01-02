# Add-on modules: ICT Unicorn, Dual Trap, HP S&D

All three follow one contract, and a new module should follow it too:

- own state, own drawings, own `[Module]`-prefixed params;
- **read** engine values, never write them — they do not arm the master machine, open the tracked trade,
  use the daily limits, or pass through the final gate (M18) unless they read a gate value explicitly;
- with the module switched off, plot outputs and drawings are identical to the version before it existed.

They run after the zone engine (M13), in this order, on closed bars only.

## HTF Unicorn + CRT (own indicator LQ ICT since v3.8.14) — `hx_close`, `hx_uni`, `hx_mss`, `uni_add`, `crt_add`, `hx_live`

Marks only. Both run on the closed HTF candles of the HTF FVG POI builder (`poi_tf`, Auto: 1m→15m, 3m→30m, 5m→1h, 10m→2h,
15m / 30m→4h, else D), known one chart bar after the HTF close. Changing `poi_tf` also changes the POI and so main signals.
v3.8.7–v3.8.12 had a chart-TF Unicorn instead (breaker zone ∩ FVG, `uni_step`).

- **Unicorn** (`show_uni`, `uni_win` 30, `uni_sz` 0.25, `uni_full`, `uni_max`): 2-candle pivots → leg that runs the earlier
  opposite swing (`✕ SSL` / `✕ BSL`) → HTF close through the swing with body ≥ 50 % → breaker = last candle of the swing's
  colour (dashed) → largest FVG overlap of the leg, waits 2 HTF candles (dotted) → zone. Same zone counts as SMC v8.5.9 `HTF`.
  ` ·tapped` on first touch; ` ✖` on an HTF close through, a chart close beyond the sweep, or 30 HTF candles.
- **CRT** (`crt_on`, `crt_rng` 1.2, `crt_life` 3, `crt_max`): candle 1 range ≥ 1.2 HTF ATR, candle 2 takes exactly one side and
  closes inside; target = other side. Ends ` ✓target`, ` ✖` (chart close beyond the sweep), ` ·expired`. Measured edge ≈ 0.

## Dual Trap (v3.8.8, graded in v3.8.10) — `dt_step`, `dt_q`, `dt_fire`, `dt_track`, `dt_extra_ok`

Direction filter: `hd` = structure direction of `HtfSec` on `dt_tf` (EMA side if no structure yet). With
`dt_htf_on`, buys need `hd ≥ 0`, sells `hd ≤ 0`. `dt_cd` = same-side cooldown in bars.

### A. Candlestick trap (`dt_candle`; state `dcb_*` buy, `dcs_*` sell)
- Arm (buy): the bar pokes below the previous low by ≥ `dt_sens` ATR, closes back above it, and its low is
  the lowest of `dt_swing + 1` bars. Remembered: previous high (`dcb_ref`), swept level, extreme.
- Fire: within `dt_win` bars a bull bar closes above `dcb_ref`, with confirmation per the switches —
  `dt_eng`: engulfing or close above the trap bar's high; `dt_wick`: the trap bar had a ≥ 50 % rejection
  wick, or the bar is a pin. Both switches off = no confirmation needed.
- Disarm: close below the extreme or the window runs out.

### B. Market-structure trap (`dt_ms`; state `dmb_*` buy, `dms_*` sell; own pivots `dt_sh` / `dt_sl`)
Buy sequence, 3 steps inside `dt_ms_win` bars:
1. false breakout: poke above the swing high, close back below (`dmb_st = 1`);
2. breakdown: low goes below the swing low by the poke distance (`dmb_st = 2`);
3. the bearish move fails: close back above the swing low, and with `dt_choch` an internal / external
   CHoCH up must have printed since step 2.
Dashboard shows the progress as `MS▲2/3`. Label prefix `MS-DT`, dashed zone box, TP3 = the swing high if
it is ≥ `rr_mult` R away.

### Optional extra filters (`dt_extra_ok`)
`dt_fvg`: a same-side FVG formed since the trap started. `dt_ob`: an `OB` / `SD` zone of that side overlaps
the band between the swept level, the extreme and the close.

### Quality and grade (`dt_q`)
One point each: HTF direction agrees · right half of the dealing range (buy in discount) · strong
confirmation (candle trap: real engulfing; structure trap: CHoCH seen) · London or NY session ·
displacement candle (range ≥ 1 ATR, body ≥ 60 %). Grade A = 4–5, B = 3, C = 0–2.
`dt_min_q` (default 0 = everything) drops signals below a quality.

### Plan and tracker (`dt_fire`, `dt_track`, dataclass `DtTr`)
- Entry = close, SL = extreme ∓ `sl_pad` ATR, TP1 = 1R, TP2 = `rr_mult` R, TP3 = `max(3, rr_mult + 1)` R.
- Label: `DT ▼ SELL B 3/5` / `E … SL … (1.8A)` / `TP1 … TP2 …`; `✕` at the sweep extreme.
- Tracker, closed bars: TP1 hit → stop to entry; TP2 = win; stop = loss (`✓TP1 → BE` if TP1 came first);
  100 bars = `timeout`. SL and TP on the same bar counts as SL. The result is written onto the first line of
  the label if that label is still among the last `dt_max`.
- Counters: `dt_n[0..3]` (buy candle, sell candle, buy structure, sell structure), `dt_w` / `dt_p` / `dt_ls`
  (TP2 / BE / SL), per grade `dt_gw` / `dt_gl`.
- Alert proxies: plots 12–15 (`dt_mk[0..3]`), non-NaN on the signal bar.

## High Probability Supply & Demand (v3.8.9) — `hs_step`, `hs_fire`, `hs_end`, `hs_cap`; dataclass `Hsd`

Needs `show_zones` on: it qualifies zones the engine just created, it does not detect its own.

1. **Register** on the creation bar: the engine's new `OB` zone (preferred) or, if there is none, the `SD`
   zone. Max 8 tracked (`hss`).
2. **Score 0–6**: displacement (`hs_disp` ATR body) · FVG (always 1: every OB / SD zone is born from one,
   so `hs_fvg` changes nothing) · BOS on the creation bar · fresh (zone has no tests) · liquidity swept
   (before creation within `sweep_look`, or afterwards in front of the zone) · near-miss sweep
   (price came within 0.5 ATR without touching, left by ≥ 1 ATR, later swept that turn → `STRONG`).
3. **Shown** once score ≥ `hs_min` (and BOS present when `hs_bos`): filled box, dashed 50 % line, caption
   `HP▲ DEMAND Q5 · wait 50%`.
4. **Mitigation**: the 50 % level (`hs_50`) or first touch → status `50% ✓ · wait confirm`.
5. **Confirmation** within 10 bars, price at the zone: any / all (`hs_c_mode`) of the selected
   `hs_c_pin`, `hs_c_eng`, `hs_c_rej` (wick ≥ 50 %), `hs_c_st` (BOS / CHoCH), `hs_c_fvg`; plus
   `bias_ok_l` / `bias_ok_s` from M7, plus a sweep when `hs_liq`.
6. **Signal**: label `▲ HP BUY +SWEEP Q5` (`STRONG` for a near-miss sweep), SL beyond the zone and the bar,
   ladder lines with `hs_lvls`.

End states in the caption / dashboard: `BUY ✓`, `SELL ✓`, `✖ invalid` (closed through, or the engine
removed / flipped the zone), `no confirm` (10 bars), `stale` (`hs_fresh`), `spent` (`hs_touch`), `✖ no risk`.
No result tracker (unlike Dual Trap).

Alert proxies: plots 16–23 = `hs_mk[0..7]`: new supply, new demand, supply 50 % mitigated, demand 50 %
mitigated, bearish sweep + confirmation, bullish sweep + confirmation, confirmed SELL, confirmed BUY.

## VWAP (own indicator LQ ICT since v3.8.14) — `vwap_step`, `vwap_w`; params `vw_on`, `vw_anchor`, `vw_color`, `vw_width`

Display only. HLC3 x `self.volume`, restarted per UTC day or Monday week, updated on closed bars; zero / missing volume
counts as 1. NaN on the first bar of a period. Four plots, one per width, no drawing changes.
