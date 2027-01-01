# SMC MT5 engine (v8.5.9)

Runs once per closed bar in `ProcessBar`. "ATR" = RMA(14) of the chart TF. Input defaults in brackets. Bull side described; bear is the mirror.

## Order inside ProcessBar (3338)
HTF / D1 / W1 indices → sessions → `ft.Reset()` → `CandleCalc` → `FvgEngine` → `Structure` → leg strength → Asia levels → `LiqEngine` →
`ZonesEngine` → `HtfEngine` → `Gate` → PD array → internal-sweep promotion → HTF dealing range → arrival → breakout state → FVG touch flags →
M41 / M45 / M46 arming → **`IxRun` (ICT+)** → M54, trendlines → M-setups → signal build → labels / lines → alerts → buffers.
`preTrend` is the trend before this bar: the gate reads it by default (`i_gateTrend` = entering bar).

## Candles - `CandleCalc` (1241)
- Pin: wick ≥ `i_pinMult` (2) × body, ≥ `i_pinRatio` (0.55) of range, other wick ≤ body. Engulf: body covers the previous body.
- IFC: low below the last swing low, bull close, lower wick ≥ 2 × body. Manip: sweeps the previous low and closes above its high.
- Reversal candle for setups (`revBull`) = pin, engulf, IFC or manip.

## Structure - `Structure` (1327)
- Swing: pivot with `i_swingLen` (5) bars each side, known 5 bars later. `curHigh` / `curLow` = last confirmed swings.
- **BOS up**: first close above `curHigh` with displacement: body ≥ `i_dispBody` (0.5) of range and range ≥ 0.6 ATR, or close ≥ 0.3 ATR
  beyond the level. Without it: *weak* break, pending `i_pendBars` (3) bars for a further close, no trend change.
- **CHoCH up** (trend BEARISH): close above `majorHigh` (origin of the last bear leg), or above `curHigh` when the last low was an HL.
  A break inside a bear trend that is neither = internal BOS (`iBOS`), no trend change.
- `majorLow` = lowest low of the leg that broke up (`LegOrigin`, 490 bars at most).
- RANGE: `i_rangeBars` (40) bars without BOS / CHoCH, or `i_failMax` (2) breaks that closed back within 2 bars. The next displaced break either way is then a BOS, not a CHoCH.
- Real CHoCH = at least one open FVG inside the leg; otherwise label `CHoCH?`, panel `(fake)`.
- Valid pullback: a bar takes out the low of the bar that made the high.
- A CHoCH / failed weak break marks a swing as broken only when price closed beyond it (v8.5.9).
- CISD: close through the open of the first candle of the run that made the extreme; engine version needs a qualified sweep
  in the last 30 bars (`i_cisdSweep`); a break bar does not count as a new extreme of the other side (v8.5.9). ICT+ uses the same reference with other conditions.

## FVG and strength - `FvgEngine` (1501), `MoveStrength` (1568)
- Three-candle gap ≥ `i_fvgMin` (0.10) ATR. Mitigated on first touch (`FM_TOUCH`), 50 % or full. Max 40 kept, mitigated ones leave first.
- `atBullFvg`: price in an open gap, or one mitigated on this very bar, closing at or above its bottom.
- **Strong leg**: ≥ 1 open FVG, body / range ≥ 0.55, colour flips ≤ 0.35, net speed ≥ 0.35 ATR per bar. Only ~9 % of BOS qualify, so order
  blocks are rare by design.

## Liquidity - `LiqEngine` (1681)
- Levels: BSL / SSL (swings), EQH / EQL (two within 0.10 ATR = POOL), PDH / PDL, PWH / PWL, SESH / SESL (Asia range when it ends). A level
  touched 3 times becomes POOL. Max 30, finished levels leave first. Several levels swept on one bar: PD / PW / SES names win. A pool keeps its outer price.
- **SWEEP**: wick beyond, close back, at once or within `i_failBars` (2) bars. **RUN**: body ≥ 0.6 and close ≥ 0.25 ATR beyond, or still
  beyond after 2 bars.
- **Qualified** sweep = pool, PD / PW / SES level, or external swing with `SQ_EXT`. An internal sweep is promoted when it happens at a
  confirmed zone, HTF aligned, in discount (`i_idmSweep`). Only qualified sweeps arm M41 / M45 and the CISD.

## Zones - `ZonesEngine` (1898), `ZAdd` (1857)
| Kind | Born from | Dies |
|---|---|---|
| `OB` | strong BOS; opposite candle at the leg origin with an FVG within 3 bars (types T1, T1b, T2, G2). `★` = sweep within 10 bars before it | close through → becomes `BRK` of the other side |
| `BRK` | broken OB | close through |
| `RCB` | CHoCH; leg-extreme candle in the discount half of the leg (`i_rcbFib`) | close through |
| `QM` | after a CHoCH price trades below the last low within 60 bars: old low to new low | close through |
| `RJB` | default rule `RJR_ICT`: wick ≥ `i_rjbMin` (0.30) ATR at a 5-bar extreme that ran an older 5/5 swing within 4 bars (`i_rjbRaid`), right half of the leg, next bar does not exceed it. Invisible until a CHoCH / BOS within `i_rjbShift` (30) bars. `RJR_OLD`: wick ≥ 50 % of range + FVG, `?` until a BOS | not confirmed, close through, 200 bars after confirmation |
| `SR` / `KL` / `KL★` | swing wick; key-level score 3 / 4+ set by the next BOS (1 + FVG + strong + hidden interest + volume) | first break flips it (`FLIP`), second kills it |

- Height capped at `i_zoneMaxH` (3) ATR. Same-kind overlap is not added twice (except SR, RJB). Untouched for 500 bars → removed.
- Second separate touch → `⚠SWEEP REQ`: no direct reversal until liquidity is swept (`fl_SwR`). `fl_50`: price must have reached 50 %.
- `IDM✓` inducement low before the zone swept · `★★` near miss then sweep · `⇈PROP` used, left again with an FVG (next tap = M73).
- Zone at price (`ft.zb` / `ft.zs`): best priority OB 6, BRK 5, RCB / QM 4, RJB 3, KL 2; +3 when propulsion.
- Arrival: leg into the zone strong → `arr = -1` (bad), otherwise `+1` (weak arrival, good).

## HTF - `HtfEngine` (2258), `HtfAuto` (1218)
- Pairing `i_mode`: M1 → M15, M2–M3 → M30, M5 → H1, M15 → H4, M30 → H4, H1–H4 → D1, D1 → W1. Aggressive: M5 → M30, M15 → H1. ICT+ setups use the same
  TF by default, so `i_mode` moves both.
- Only completed candles: feed index `hk-1`, `hk-2`, `hk-3`, evaluated on the first chart bar of a new HTF candle.
- Bias BULL / BEAR: displaced HTF close (body ≥ 50 %) through the last HTF pivot (`i_htfSwing` 3) or the protected level; NEUTRAL only at the start.
- Flags: HTF sweep (valid 3 HTF bars), manip candle, rejection wick ≥ 50 %, last HTF FVG per side.

## Gate, PD array, sessions
- **Gate** (2321): aligned when HTF bias and trend are each on the side or neutral / RANGE. 2 pass, 1 = WARN (default; grey `⚠` label),
  0 = STRICT block. `i_pdGate` also gives 0.
- PD: position of the close in the current leg; ≤ 50 % discount. Beyond the leg = `pdBeyond`, neither. Deep = `i_pdDeep` (0.75 / 0.25).
  HTF dealing range gives a second %. Continuation modules are blocked in deep premium (buy) / discount (sell) by `i_pdCont`.
- Killzones in New York time: Asia 20–00, London 02–05, NY 07–10. Filter on when `i_ssnOn`, or `i_ssnFx` and the symbol is forex / CFD and
  not crypto (`DetectFxCfd`, 4520). Any of the three sessions passes. **M-setups only; ICT+ ignores it.**
- Server time → UTC: `SrvOffset()` reads the offset (`i_srvGmt` −99 = auto; typed = winter offset) and `i_srvDst` the summer-time dates. Auto: a GMT+2 / +3 server follows US or EU dates, found by `SrvRule()`
  from the Friday close / Monday open in the March weeks when only the US has changed. MetaQuotes-Demo = EU. Re-read until connected. Strategy Tester: offset assumed (+2 / +3) when there is no Sunday session.
- HTF protected level = true extreme of the HTF leg (v8.5.9). `PdCalc`: leg and HTF range for drawing and `i_pdSig` (off).
- `VwStep` (after the NY open line): VWAP of closed bars, tick volume, buffers 17–19; read by nothing else.
