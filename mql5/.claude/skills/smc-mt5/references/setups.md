# SMC MT5 signals (v8.5.9)

## Path 1 · M-setups

Flow per side: modules `Bid` (highest rank wins, first bid keeps a tie) → gate / PD → killzone → `MakeSig` (SL, TP1, path) → score → other side →
gap → repeat → limit or print. Rank = tier × 10 + tie-break; only the tier enters the score.

### Zone trigger (most modules)
`zoneOk` = price at a confirmed zone, close beyond its 50 % (`i_zClose`), 50 % tapped (`fl_50`, not KL), and no `⚠SWEEP REQ` unless swept now.
Trigger with `i_entryConfirm = EC_CONF` (default): a reversal candle at the zone (or FVG) **arms** a POI; within `i_poiBars` (8) bars a bull
close ≥ 0.10 ATR above that candle's high with body ≥ 40 %, or a new bull FVG, **fires**. Cancelled by a close 0.15 ATR under the POI low.
`EC_MSS` uses the 5-bar high, `EC_IMM` fires on the reversal candle itself.

| Module | Tier | Needs (buy side) |
|---|---|---|
| M01 | 2 | broken level touched ≥ 2 × before; growing wicks, then strong close back through it (within 8 bars) |
| M02 · C | 2 | same break, shrinking wicks, then pin / engulf with the break |
| M05 · C | 2 | pin bar exactly one bar after the break (blocked by `i_pdCont` on defaults) |
| M08 · C | 2 | BULLISH trend + zone + trigger |
| M09 | 3 | zone + trigger, rejection wick ≥ 65 %, ≥ 2 BSL within 3 ATR above |
| M10 | 2, 3 for PD / PW / SES | sweep bar itself: qualified (or any sweep at a zone), wick ≥ 50 %, close in the upper half; not within 10 bars of a strong break the other way; `i_m10Conf` adds a wait |
| M15 · C | 2 | the breakout candle is a pin that dipped below the level |
| M33 · C | 3 | flipped KL, strong departure, weak arrival, trend and HTF BULL |
| M36 · C | 3 | OB / BRK, weak arrival |
| M37 | 4 | OB / BRK with inducement swept (`IDM✓`) |
| M39 | 3, 4 after sweep → real CHoCH | RCB |
| M40 | 2 | RJB |
| M41 | 4 | strong BOS within 20 bars of a qualified sweep, then (≤ 30 bars) zone or FVG + trigger |
| M42 · C | 4 | OB, strong departure, 50 % tapped, weak arrival |
| M45 | 3, 4 for CHoCH | qualified sweep → BOS / CHoCH within 10 bars → OB / BRK |
| M46 | 3 | CISD with ≥ 1 of HTF rejection, fresh FVG, recent sweep → zone / FVG |
| M51 · C | 3 | trend, strong BOS ≤ 40 bars ago, zone |
| M54 | 4 | demand tap → qualified sweep within 1.5 ATR below it → BOS up → zone |
| M58 | 2 | double bottom (0.15 ATR), close over the neckline |
| M62 | 2 | break failed in 1–2 bars, price back at the level + reversal candle (no POI wait) |
| M68 | 4 | HTF sweep + CHoCH, then zone / FVG |
| M69 | 2 | close above the high of an IFC candle that formed at a zone / sweep (≤ 10 bars ago) |
| M70 | 2 | QM zone |
| M72 | 2 | break → ≥ 4 bars of wicky consolidation within 1.5 ATR → body ≥ 60 % back through |
| M73 · C | 3 | propulsion zone tapped at 50 % |
| M74 | 3, 4 after sweep | real CHoCH or strong BOS, HTF not against: **limit** at the leg's FVG CE, else leg 50 % |

`C` = continuation (`IsCont`, 2674): also blocked at gate WARN when the HTF is against it. M64 only draws trendlines. Filters `fl_M19`
(no reversal after a strong arrival), `fl_M26`, `fl_M31` (off), `fl_M01T`.

### Reject code - buffer 11, Data Window "reject code (long x10 + short)"
| Digit | Meaning | Input |
|---|---|---|
| 1 | no module bid | - |
| 2 | gate STRICT, PD gate, or continuation blocked (against HTF / deep premium) | `i_gate` `i_pdCont` `i_pdDeep` |
| 3 | outside the killzones | `i_ssnFx` `i_ssnOn` |
| 4 | no structural TP1 ≥ 2R, opposing zone / FVG before TP1, or RR below minimum | `i_rrReal` `i_tpPath` `i_minRR` |
| 5 | score below minimum | `i_minScore` |
| 6 | the other side scored higher | - |
| 7 | fewer than 5 bars since the last signal (opposite side needs +2 score) | `i_sigGap` |
| 8 | same module at the same zone within 50 bars | `i_idBars` |
| 9 | limit armed (`⏳`), waiting for the fill | `i_autoRet` `i_m74Bars` |
| 0 | printed | - |

Example: 31 = long side stopped by the killzone, nothing on the short side. The failed module's name is not in any buffer; the sim shows it.

### SL / TP / score - `MakeSig` (2478), `Stop` (2454), `Conf` (2418)
- SL: zone edge or setup extreme (whichever is further, sweep wick included) ∓ 0.15 ATR; else `majorLow` when within 2 ATR. Minimum risk
  = max(20 points, 0.3 ATR).
- TP1 = nearest opposing zone, FVG or qualified liquidity ≥ `i_minRR` (2) R away. Further than 6R: nearest liquidity inside 6R (`LIQ`), else `FAR`
  (−1). None → no signal (`i_rrReal`). TP2 / TP3 = next liquidity at least 1R further.
- Path: an opposing zone / FVG between entry and TP1 kills the signal (`G3_STRICT`); this is the largest filter
  after the killzone. An unswept liquidity pool in between only costs 1 point.
- Score = tier × 2 + 1 + HTF aligned + trend aligned (−1 against) + zone quality (≤ 2) + ≥ 2 targets ahead + sweep / inducement + in HTF FVG + HTF
  discount + location (OTE 2, discount 1, deep wrong side −1, else NY open) − strong arrival 2 − sweep required 2 − RANGE 1 − gate WARN 1 − no POI 1.
  M74 gets up to +4 back (premium entry, LTF-only counter trend, limit at an FVG).
  Print ≥ 8 · A ≥ 9 · A+ ≥ 11, so `B` is exactly score 8 on defaults.

### Limits
M74 always, and any signal whose candle is ≥ `i_autoRet` (1.5) ATR, becomes a limit: entry at the FVG edge / half of the candle, valid 12 bars (M74: 20).
v8.5.9: a limit is not armed when TP1 is already traded, and is cancelled (`TP1 first`) when price reaches TP1 before the entry. `i_entryPx` zone edge / candle 50 % and M10 RETEST are real limits now; M10 BOTH = market entry + a limit.
A POI is dropped when a close breaks its zone. A continuation module that the gate / PD block refuses no longer hides a valid reversal bid on the same bar.
One per side; a new one replaces it. SL is tested before entry: SL reached on the fill bar = `✖ … → SL`, a negative score in buffer 0 / 1. A fill prints a
normal signal on the fill bar. Market entry = close of the signal bar.

## Path 2 · ICT+ (`IxRun`, 3164)

Groups 17–22. Needs no M-module, no score, no killzone. Setup states: 0 hidden-CHoCH zone · 1 waiting for a retest · 2 retested · 3 fired · 4 dead.

### Setup timeframe (`i_ixTf`, 2981–3162)
`IXT_HTF` (default) = HTF pairing; `IXT_CHART` = v8.5.7; `IXT_MANUAL` needs a TF above the chart. In HTF mode each completed setup-TF candle is processed once, on
the first chart bar after its close, with its own pivots (`i_htfSwing`), trend and ATR. Boxes start back at the setup candle - drawn at detection, not repainted.

| Concept | Setup | Zone | Stop reference |
|---|---|---|---|
| Reclaimed Block `RB` | CHoCH; extreme candle of the leg, in its discount half | that candle | zone edge |
| Hidden CHoCH `hCHoCH` | trend → pullback → first FVG; its first candle is the zone; a close through it **before** the regular CHoCH | that candle | extreme since |
| `CISD` | in a trend, close beyond the open of the first candle of the last run; run ≥ `i_ixCdImp` (1.5) ATR; once per run | reference open | run extreme |

hCHoCH and CISD trade **against** the running trend, hence the constant ⚠.

### Retest → confirmation → signal
1. Life: `i_ixWin` (40) setup candles (× TF ratio in chart bars, ≤ 5000); an unbroken hCHoCH zone waits up to 3 × that, or until the trend changes.
2. Invalid: setup-TF close beyond the stop reference (`IXI_CLOSE`; chart close in chart mode) or any wick (`IXI_WICK`).
3. Retest `↺`: price at the zone / level, not on the birth bar. Chart mode also accepts any same-side FVG or zone.
4. On the retest bar or within 3 bars of the last touch: confirmation candle. `IXC_DIR` = any candle in the direction (the default, weak); `IXC_STRONG` = also engulf, pin or close past
   the previous bar. No confirmation → back to waiting.
5. `IxFire` (2903): gate 0 or a required filter (`i_ixFHtf` `i_ixFDisp` `i_ixFFvg` `i_ixFSw`, all off) holds the signal back; the setup stays alive and can fire later; all setups of a side confirmed on the bar make **one** label
   (`RB+CISD H1`).

Score `n✓` = active concepts on the side + HTF reaction + displacement + displacement with FVG + FVG + sweep (within `i_ixFwin` 15 bars). `★` at ≥ `i_ixMin` (3).
`IXM_CONF` prints only ★, `IXM_IND` never shows ★.
SL = widest stop reference ∓ 0.1 ATR (same minimum risk), TP 1R / 2R / 3R; TP3 = nearest liquidity when that is more than 2R away.

Typical fate on M5: 40–50 % of the RB setups expire without a retest; of ~65 hCHoCH zones half are replaced by a newer one and a quarter to a third
never break; 80–90 % of CISD setups fire.
