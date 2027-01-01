# Engine rules (v3.8.6) - long side, short is the mirror

Everything runs once per closed bar. `atr` = ATR(`atrLen` 14), capped at `atrCapIn` 1.5 × its 50-bar average. Distances are × ATR.
With `symProfile` other than Manual the profile **replaces** `extPivIn dispFactIn minZoneIn nearLvlIn slPadIn sweepCtxIn poiNearIn
trigLookIn chopRngIn`: changing those inputs then does nothing (`ResolveProfile`, 1227).

## Candles (M3, 1383)
Confirmation candle `zoneBullConf` = pin bar, engulfing, IFC or CISD (`cisdAsConf`). CISD = close through the opening price of the last run
of ≥ 2 opposite candles, body ≥ 0.5, close in the outer 30 %. "Displacement" = body ≥ `dispFactIn` 1.2.

## Liquidity (M4 1430, M5 1638)
- Swing levels: pivots of `pivLen` 5 (known 5 bars late), external `extPivIn` 12.
- Swing sweep = wick beyond the last swing and close back, or a close beyond that is reclaimed within `reclaimBars` 4. One per level until price moves 3 ATR away.
- Other pools: equal highs / lows (`eqTol` 0.15, ≤ 8, age `eqMaxAge` 240), previous day / week, London / NY session high-low; Asia only in Silver Bullet context.
- Kind: 1 swing, 2 equal level, 3 PD / PW, 4 session. Quality: 1 weak, 2 valid (firm close back or ≥ 0.25 beyond), 3 strong (valid + close in
  the outer 30 % + body ≥ 0.5), 4 institutional (after an MSS; effective grade only,
  score and A+ use the raw one). Volume adds a grade only with `useVol=true` (off); `volQual` and `volMult` do nothing without it.
- **In play** = ≤ `sweepLook` 12 bars old (+5 in SB context), price on the right side and within `sweepCtxIn` 3.

## Structure, bias, range, regime
- M6 (1778): BOS / CHoCH against the protected swing, breaking body ≥ `structDisp` 0.5; internal and external. **MSS** = external CHoCH
  (`mssNeedExt`) with a sweep of quality ≥ 2 in play.
- M7 (1835): `htfB` from `biasFilter` (H1) EMA 50 and HTF structure; `BM_BOTH`: they disagree → 0 = neutral. Neutral + `NM_FOLLOW` → follow the
  external chart structure. Entries need `biasOk`, arming uses the looser `armBias` (any neutral).
- M9 (1878): HTF CRT / turtle soup, HTF FVG as POI, ADR chase (day range ≥ `adrMax` 1.2 and price in its outer 30 % → −10 points).
  HTF (`htfSel` auto): M1→M15, ≤M3→M30, M5→H1, ≤M10→H2, ≤M30→H4, else D1.
- M10 (1914): dealing range from external pivots; `pdPos` < 0.5 discount. `rangeHolds` when ≥ 2 ATR. OTE 62–79 %.
- M11 (1947): TRENDING / TRANSITION / CHOP / RANGING. CHOP = no trend event in 40 bars, external range < `chopRngIn` 6, no thrust.

## Zones (M12 1981, M13 2353)
| Kind | Made by |
|---|---|
| SD (`★HP` = with a break, score 3, else 2) | displacement candle that leaves an FVG |
| OB | the opposite candle before that displacement |
| RB (≤ 2 per side) | body-to-wick of a swept pivot with displacement away |
| IFVG | violated FVG |
| BRK / MIT | zone closed through: breaker when a sweep and structure agree, else mitigation |
| HTF | HTF FVG, only as NEXT level |

Height 0.15–2 ATR, `maxZones` 6 per side, newest wins an overlap. Spent after `zoneMaxTests` 2 visits. SD signal = 50 % tap + confirmation within
`confirmWin` 5 bars; **a zone gives one raw signal, also when the gates block it**.

## Engines (M14, 2371) - raw candidates
CRT (3 candles), turtle soup (`tbsLen` 20), trendline sweep (≥ 2 touches), inside-bar break, doji reversal, HTF CRT / TBS, SD. They draw nothing until the gates pass.

## Score (M16, 2539), 0–100
| Part | Max | Points |
|---|---|---|
| Context | 30 | HTF bias 10 (neutral 5), external direction 10, session NY / London / SB 5 (Asia 2), PD side 5, ADR chase −10 |
| Liquidity | 20 | sweep in play 10, engineered pool 5, quality ≥ 3: 5 |
| POI | 20 | in zone 10 / near 5, fresh 5, OTE 5 |
| Trigger | 20 | MSS 12, CHoCH 9, BOS 5, separate CISD +8; fades over `trigLookIn` 10 bars |
| Execution | 10 | zone retest 5, confirmation candle 5 |

`minScore` 50 tests this base score. The Silver Bullet bonus is display only (label shows `(base N)`).

**Engine tier** (`f_tier` 2522): trigger = MSS or external CHoCH within 10 bars (`SH_INT` / `SH_CISD` also admit CHoCH / CISD). C = no trigger ·
B = trigger + liquidity ≥ 10 or POI ≥ 5 · A = liquidity ≥ 10, POI ≥ 10, trigger, execution ≥ 5 · A+ = A + HTF bias, good session, raw quality ≥ 3, PD side.
**Machine tier** (`f_mcTier` 3052) is never below A.

## Setup machine (M17, 2808)
| Stage | Gets there | Dies here |
|---|---|---|
| 1 SWEPT | sweep in play, ≤ `armGrace` 3 bars old, quality ≥ `minArmQual` 2, `armNeedHtf`, no CHOP, no lock; or ◎ continuation: HTF POI tap with bias and HTF structure aligned | no POI tap in `liqWait` 20 bars; opposite sweep quality ≥ 2 |
| 2 AT POI | price in the next zone or the HTF POI (`PS_OTE`: OTE too) | no shift in `poiWait` 15 bars; close beyond its zone |
| 3 SHIFTED | `shiftSrc` event (default MSS / external CHoCH), **or** displaced internal CHoCH / CISD leaving an FVG (`mcDispShift`). `fastShift`: straight from stage 1 | no retest in `retWait` 20 bars; anchor closed through |
| 4 ACTIVE | retest of the anchor: tap of the shift FVG's 50 % (`CE`), or edge touch + confirmation closing past the CE in the outer 30 % | trade ends |

Dies in any stage 1–3: close beyond the sweep wick ("sweep undone"), opposing displacement candle (not at stage 3 while the anchor holds), HTF protected
swing broken; stages 1–2: reclaim lost by 0.25. An entry killed by a gate goes back to stage 3 with a new clock; killed by the plan it ends.

## Silver Bullet
Windows 03–04, 10–11, 14–15 New York, arming from `sbPreMin` 15 min before. Min quality 3 / 2 / 3, preferred pool (kind ≥ 2), clocks 12 / 8 / 10.
Shift also by CHoCH / CISD with body ≥ 0.8. Entry only inside the window on the shift FVG; HTF bias and PD of the range locked at window start. An unfilled
setup dies at the close. Bypasses cooldown and the PD gate, nothing else. While live, other engines need one tier more.

## Traps (M16B, 2642)
Arm → WAITING ≤ `ltWaitBars` 25 → retest → confirmation candle or shift → own score ≥ 70 (`ltMinCls`).
LT-1 compression then expansion break (long) · LT-4 wicks under a strong break's high (long) · LT-2 weak poke after a sell displacement · LT-3 wick-cluster
pool left below · LT-5 wick break · LT-6 weak break of structure · LT-7 break into supply (all short). Then the **engine tier and all M18 gates** apply as well,
so HIGH 85 can still be silent; the trap is then used up (ACTIVE, cooldown, level done). `ltVeto`: a WAITING trap mutes opposite engine signals, not the machine.

## Gates and plan (M18, 3084)
Gates: bias · one direction (`oneDir`) · killzone (`useKZ` off) · volatility windows 08:25–08:45, 09:55–10:10, Wed 13:55–14:35 NY · Mon–Fri · cooldown `masterCd` 15
bars per side · CHOP · `sbOnly` · day limit 4 signals / 2 losses · premium / discount (`mcReqPD`, **also for engines and traps**) · score. Then tier ≥ `tierMode` A.
Long and short on one bar: Silver Bullet > machine > engine; equal → none.

Plan: entry CE price, else close · stop beyond structure + 0.25 · rejected when entry slipped > 0.5, risk > `maxRiskAtr` 1.5, or net RR to TP2 < `minRR` 1.5.
TP1 1R, TP2 `rrMult` 2R but cut at the first opposing zone, TP3 the first opposing zone / swing when ≥ 2R away, else 3R.

## Tracker (M19, 3226)
One trade at a time. CE entries fill at the CE; all others at the **next open**, re-checked there (`untrk` counts those not taken). Stop is tested before target in the same
bar. TP1 → stop to break-even + 0.15; TP2 closes, except Silver Bullet (runner to TP3, trailing, structure or window-close exit). Ends after 80 bars. Exit tags SL BE TP2 TP3 STR TIME EXP.
