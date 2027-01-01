# Reading the chart (v3.8.6)

## Marks and lines
◆ swing sweep · ◈ equal-high / low pool · ◇ previous day / week · ▵ ▿ session low / high raided · ✕ trendline broken · ◦ trap retest · chips `MSS` `CHoCH` `BOS` external, `iCHoCH` `ibos` internal (small). Below the bar = low side.
**A mark is an event, not a signal.** Lines (the 8 buffers, in order): last swing high, last swing low, protected low, protected high, PDH, PDL, PWH, PWL.
Teal band = Silver Bullet window, red = volatility window. `focusMode` hides drawings farther than 4 ATR.
Zone captions: `DEMAND ★HP`, `OB`, `RB`, `IFVG`, `BRK`, `MIT`, `·spent` (no more signals). NEXT BUY / SELL line: `T` + score + kind + price band + distance.

## Signal label
```
A · 72 (base 64)        tier · score shown · score the gate used (only when a Silver Bullet bonus exists)
◉ SETUP A               every source that passed on this bar, one per line
```
| Line | Source |
|---|---|
| `◉ SETUP A` | setup machine |
| `◆ SB NY AM · CE A` | Silver Bullet: window, CE or edge entry, tier |
| `◬ TRAP LT-1+LT-4 · HIGH · retest✓` | trap patterns, class |
| `Demand 50% +OTE` / `Supply 50%` | zone tap with confirmation |
| `CRT` `TSoup` `TL sweep` `IB break` `Doji rev` `HTF 60 CRT` | engines |

Ladder: E / SL / TP1–3. `engine fill = next open` = the real entry differs from the E price. Lots only with `riskMoney`.

## Dashboard (top right)
| Row | Meaning |
|---|---|
| title | version, regime |
| Bias 60 | EMA · D (daily EMA) · str (HTF structure) → result used by the gates; `—` neutral |
| Struct · sweep | internal / external direction · sweeps **in play** with quality |
| Range pos | discount / premium %; `·tight` = range < 2 ATR, PD gate off; OTE |
| Next demand / supply | zone score, kind, distance, fresh |
| Trigger · ◎ HTF POI | events of the last 10 bars · continuation state |
| ◉ Setup L / S | idle / SWEPT / AT POI / SHIFTED / ACTIVE |
| Alignment | score and **engine** tier per side - C while no shift exists; the machine has its own tier |
| Session | window, minutes left, `⚠ vol window` |
| Trade | flat / pending / levels, TP1✓ |
| Verdict | why there is no signal now · ADR % of the average day |

Debug table (`showDbg=true`, bottom right): sweeps raw / effective quality and kind · machine stage with **the reason the last setup ended** ·
score parts C/L/P/T/E · counters · trap state · Silver Bullet and day counters.

## Alerts and journal
Live closed bars only, never on history. On by default: `i_alSignals`, `i_alTrade`, `i_alLT`, `i_alSB`. Off: `i_alSetup`, `i_alTrig`, `i_alLiq`, `i_alCtx`, `i_alPush`.
Experts log: `LQJRNL|sym|tf|L/S|SB·MC·MCc·LT·ENG|tier|sc|k q sh w|regime|E|SL|T2|d` a signal · `LQCE|…` setup has its CE level (possible limit order) ·
`LQEXIT|…|tag|R|bars|mfe|mae|…` a closed trade. With `i_alPush` these go to the phone too.

## "Why no signal" - in this order
1. **How long?** Weeks without a signal on defaults is normal (baselines in `SKILL.md`).
2. Sweep mark there but Setup `idle`: quality < 2, older than 3 bars, against the HTF bias, CHOP, or the other side is locked by a live setup / trade.
3. Stuck at SWEPT: no POI touched - the opposing zone may be far (row Next demand / supply).
4. Stuck at AT POI, then idle: **the usual end**. No MSS / external CHoCH and no displaced CHoCH / CISD with FVG within 15 bars.
5. SHIFTED, no entry: no retest of the FVG yet, or a gate: Verdict shows `gate: …`.
6. CRT / TSoup / SD visible by eye but silent: tier (needs a shift, liquidity and POI together), then score, PD side, bias.
7. Trap ◦ but silent: score < 70, opposite bias, or the M18 gates: 8 traps confirmed on XAUUSD in the baseline window, all 8 stopped by tier and score.
8. `NO · risk … exceeds the cap` / `reward blocked` / `entry slipped`: the plan, not the idea, was refused.
9. Sessions look shifted: `i_srvGmt`. Nothing at all: indicator not attached / Experts log shows an error.

For a past bar: `sim FILE --to "<time just after>" --set showDbg=true --panel --quick` (XAUUSD, USTEC, EURUSD, 2026-10 … 11), and `--events` lists every stage change with reason.

## Which input opens what (measured table in `SKILL.md`)
`shiftSrc` is by far the strongest: `SH_INT` 12–13 shifts per symbol, `SH_CISD` 47–52, default 7–8. `tierMode=TM_ALL` lets raw engines without a shift through (different, weaker trades).
`minScore`, `tierMode=TM_B`, `biasFilter`, `useRegime` alone change nothing in the baseline window.
