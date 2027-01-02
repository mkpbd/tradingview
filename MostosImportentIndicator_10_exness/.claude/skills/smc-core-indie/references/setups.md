# SMC CORE signal engines (v8.5.9): ICT Unicorn and ICT+

These are the only two sources of BUY / SELL in CORE. Both read the engine (`engine.md`) and write nothing
back into it. Both use the same gate (`ft_gate_up` / `ft_gate_dn`: 2 aligned, 1 WARN → grey + ⚠, 0 blocked),
the same stop / target recipe, and a one-trade tracker each. Neither applies the killzone filter.

Shared recipe: SL = reference extreme ∓ 0.1 ATR · risk R = |entry − SL| · TP1 = 1R · TP2 = 2R · TP3 = 3R, or
the nearest unresolved opposite liquidity level (`nearest_liq`) when that lies more than 2R away. The label
shows TP3 in R (`· 3R`, `· 4.6R`). Lines: entry blue solid, SL red dashed, TP1 / TP2 green dashed, TP3 green
dotted, 30 bars long, last 5 trades kept (shared list `trade_lns`).

Tracker (from the bar after entry): SL touched first → `✖ SL` or `TPn ✔ then SL`; else targets in order →
`TPn ✔ running`, `TP3 ✔`. SL and a target on the same bar count as SL.

## ICT Unicorn

Switches: `d_uni` (zones + panel row), `uni_sig` (signals), `uni_full` (full model draw), `uni_tf`
(`HTF` default / `Chart` / `Classic`).

### Setup TF rules (`uni_tf = HTF` or `Chart`) - `f_ux`, `ux_mss` (2864–2999)

The setup series is the closed HTF candles (`HTF`: the suite pairing, e.g. 5m → 1h) or the chart bars
(`Chart`). Checked once per new closed setup candle. Bullish (bearish is the mirror):

1. Swings: pivots of `uni_piv` (2) setup candles each side; the last 12 highs and lows are kept.
2. **MSS**: a setup candle **closes above** the newest unbroken swing high, is an up candle, and with
   `uni_disp` (on) has a body ≥ 50 % of its range. Older swing highs it also clears are marked broken.
3. **Sweep**: the lowest low between that swing high and the MSS candle must be **below the newest swing
   low that formed before the swing high** (sell-side liquidity taken), and at most `uni_win` (30) setup
   candles before the MSS. That low is `ext` - the stop reference, drawn as `✕ SSL`.
4. **Breaker** = the last up-close candle at or within 5 candles before the swing high (its high / low).
5. **FVG** of the rally: any bullish 3-candle gap whose first candle is at or after the sweep; the one with
   the largest overlap with the breaker wins. The MSS candle's own gap is only known one candle later, so a
   pending setup waits **2 setup candles**, then is dropped.
6. **Unicorn zone = breaker ∩ FVG**, and the overlap must be ≥ `uni_minsz` (0.25) × setup-TF ATR (mean range
   of the last 14 setup candles).

Life (`f_uni`, 3065): the zone dies (`✖`, grey, box cut) when a **setup-TF candle closes** through it, when a
**chart** candle closes beyond the sweep extreme, or after `uni_life` (30) setup candles. `tapped` when
price first enters it. Dead zones are erased 50 chart bars later; max 12 zones.

### Classic rules (`uni_tf = Classic`, = v8.5.7) - `uni_arm`, `f_uni`

An engine OB is closed through (→ BRK) while a qualified sweep happened **after the OB formed** and at most
`uni_win` chart bars before the break; an engine FVG between the sweep bar and the bar after the break
overlaps the breaker (any overlap). Dies on a chart close through the zone. On real data this almost never
occurs (0–1 zones per symbol in 2.5 months) - that is why the setup-TF rules exist.

### Entry (`f_uni_sig`, 3137)

Every chart bar, for each live zone without a signal, within the entry window
(`uni_life × setup TF ÷ chart TF` chart bars, min 20):

- `uni_entry = Close confirm` (default): the bar trades into the zone, closes in the signal colour and
  closes at or beyond CE (zone midpoint). Entry = close.
- `Limit @ CE (50%)`: the bar reaches CE. Entry = CE (or the open if it gapped through).

Then the gate: 0 → skipped this bar, the zone stays armed and can fire on a later bar. Otherwise the zone is
marked used (one signal per zone, one signal per bar), SL = `ext` ∓ 0.1 ATR, label
`▲ UNICORN BUY · 3R` (grey with `⚠` under WARN).

Funnel on XAUUSD 5m defaults (mock, 2.5 months): 120 MSS candidates → 38 with the sweep → 16 zones → 12
tapped → 11 signals. The overlap and sweep tests remove most candidates; the retest rarely fails.

## ICT+ (`f_ix`, `ix_fire`, 3240–3572)

Three concepts create **setups** (`IxS`); every setup then goes through the same retest → confirmation
machine. Switches `ix_rb`, `ix_hc`, `ix_cd`. Max 16 setups alive.

State `st`: 0 = hidden-CHoCH zone waiting for its break · 1 = waiting for a retest · 2 = retested ·
3 = fired · 4 = dead.

### 1 · Reclaimed Block (kind 0)
On a CHoCH bar, each live engine `RCB` zone on the CHoCH side not seen before becomes a setup (state 1).
Zone = the RCB box; invalidation / stop reference = its far edge. No own drawing (the RCB box is the
engine's). Marker 0 / 1.

### 2 · Hidden CHoCH (kind 1)
Counter-trend. In a BULLISH trend: after a valid pullback (`st_pb_up`), the first new bullish FVG (≥ 2 bars
later) marks its **first candle** as a detection zone for a SELL setup (state 0; box with `ix_hc_zone`).
While the entering-bar trend is still BULLISH and no regular bearish CHoCH printed, a **close below that
candle's low** (and still above `major_low`, i.e. before the regular CHoCH) = hidden CHoCH▼ → state 1, label
`hCHoCH▼`, marker 3. Stop reference = highest high since the zone candle. The zone is cancelled if the trend
changes first or after `3 × ix_win` bars. A newer detection zone replaces an unbroken older one. Mirror in
a BEARISH trend → BUY, marker 2.

### 3 · CISD in an established trend (kind 2)
Bearish CISD needs the entering-bar trend BULLISH: a close below the engine's `cisd_up_ref` (the open of the
first candle of the up-run; wick instead with `ix_cd_close` off), once per reference, and the delivery leg
(reference → highest high since) must be ≥ `ix_cd_imp` (1.5) × ATR. SELL setup, state 1, reference level
drawn dashed with `ix_cd_lvl`, label `CISD▼`, marker 5. Stop reference = the leg high. Mirror → BUY,
marker 4. This is independent of the engine's own `CISD` label (which needs a sweep, not a trend).

**v8.5.13, `ix_cd_tf = HTF` (default):** CISD is searched on closed HTF candles instead (`f_cdh`, once per HTF candle, pairing `hm`):
trend = HTF bias before that candle, reference = open of the first candle of the series that made the leg extreme, leg >= `ix_cd_imp` x
mean range of 14 HTF candles, one per reference. Label / line / signal carry the TF (`CISD▼ 1h`). Retest = the level only; life =
`ix_win` HTF candles; `Close` invalidation = HTF close. 1h+ charts (pairing D / W) keep the chart-TF CISD unless HTF is Manual. Engine CISD labels, lines and the `Last event` entry are hidden in this mode.

### Retest → confirmation
For every setup in state 1 or 2, each bar:

1. Older than `ix_win` (40) bars since it entered state 1 → dead.
2. Invalidation: close (`ix_inval = Close`) or wick beyond the stop reference → dead, label `✖`.
3. **Retest** (not on the bar it armed): RB - price enters the zone. hCHoCH - price enters the zone, **or**
   the bar is at a same-side FVG or at a same-side engine zone (`ft_at_*`). CISD - price returns to the
   reference level, or the same FVG / zone condition. → state 2, mark `↺` (`ix_retest`).
4. In state 2, within 3 bars of the last retest: a **confirmation candle** in the signal direction
   (`ix_conf = Direction candle`: any bullish / bearish close; `Strong candle`: also engulfing, pin, or a
   close beyond the previous bar's high / low). No confirmation in 3 bars → back to state 1.

All setups of one side confirmed on the same bar fire as **one** signal (names joined: `RB+hCHoCH+CISD`);
SL = the widest stop reference among them.

### Filters, score, modes (`ix_fire`, `ix_flt`)

Five conditions, each worth 1 point; four can also be made mandatory:

| # | Condition | Mandatory switch |
|---|---|---|
| A | HTF rejection: HTF rejection wick, HTF sweep, HTF manipulation candle, or price inside an HTF FVG | `ix_f_htf` |
| B | displacement within `ix_fwin` (15) bars: a strong BOS leg, or a wide candle (range ≥ 1.2 ATR, body ≥ 60 %) that left an FVG | `ix_f_disp` |
| B+ | that displacement candle left an FVG | - |
| C | FVG confirmation: at a same-side FVG now, or one formed within 3 bars | `ix_f_fvg` |
| D | qualified liquidity sweep within `ix_fwin` bars | `ix_f_sw` |

**Score** = number of concepts with a live setup on that side (0–3, not only the ones firing) + points
A, B, B+, C, D → 1 … 8. Confluence is met when score ≥ `ix_min` (3).

| `ix_mode` | Prints | Label |
|---|---|---|
| Individual | every confirmed setup | `▲ RB BUY · 2✓ · 3R` |
| Confluence | only when confluence is met | `★ ICT BUY · RB+CISD · 4✓ · 3R` |
| Combined (default) | every confirmed setup; ★ replaces ▲ / ▼ when confluence is met | `★ CISD SELL · 5✓ · 3.4R` |

Order of checks in `ix_fire`: gate 0 → mandatory filters → Confluence mode below `ix_min` → (setups are
consumed here) → risk ≤ 0. A signal blocked by the first three leaves the setups alive: they can fire on a
later confirmation candle while still inside the 3-bar retest window or after a new retest.

Marker numbers in this file are `ix_mk` indices (plot output = index + 1; output 0 is the background).
Outputs: markers 6 / 7 (confirmed BUY / SELL) on every printed signal, 8 / 9 when confluence is met;
`ix_alert` off blanks all ten markers. `ix_lbl`, `ix_lines` switch the label and the trade lines.

Numbers on XAUUSD 5m defaults (mock, 2.5 months): setups RB 199 · hCHoCH zones 698 (202 broke) · CISD 306 →
499 signals (CISD 228, hCHoCH 127, RB 80, combinations 64); score distribution centred on 3–5; 345 of 499
reached confluence. Forward expectancy ≈ 0 at 1R / 2R / 3R on all three symbols.

## Contract for a new signal module

- Own dataclass, own lists, own params (`[Name] …` titles) appended after the last `@param`; new `calc`
  arguments in the same order at the end of the signature.
- Call site in `calc` after everything it reads: after `f_htf` and the gate for anything gated; before the
  labels block if it sets `ft_evt_*`.
- Draw through `if self.live and self.ok_d(): self.chart.draw(x)` and erase through `ok_e()`; keep every
  drawing in a capped list and erase what falls off. Budget: measure with `smc_mock.py --tf 60 --rt 3000`.
- Use `self.bt(idx)` for x-coordinates and `self.t_far` for "extend right"; cut a finished object at
  `self.t_now`.
- Reuse the shared recipe (`nearest_liq`, `uni_lines`, `add_label`) so stops, targets and labels read the
  same as the existing engines. A new plot output needs a `@plot` decorator **and** a value in every one of
  the seven `return` statements of `calc`.
- With the module's switch off, `smc_mock.py NEW --compare OLD --set switch=false` must report IDENTICAL.
