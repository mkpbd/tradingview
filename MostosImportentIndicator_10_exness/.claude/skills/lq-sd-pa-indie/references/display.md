# What the chart and dashboard show (v3.8.10)

Use this to read a screenshot, or to answer "what does this row / label mean". Update it when a label,
verdict or row changes.

## Plot outputs (order = order of the `@plot` decorators = order in every `return` of `calc`)

| # | Output | Notes |
|---|---|---|
| 0, 1 | last swing high / low | thin red / green lines (`show_levels`) |
| 2, 3 | protected low / high (external) | thick lines (`show_prot`) |
| 4–7 | PDH, PDL, PWH, PWL | silver (`show_pdwl`) |
| 8, 9 | sell-side / buy-side sweep marker | text `◆` swing · `◈` EQ pool · `◇` PD / PW · `▵` `▿` session |
| 10 | Silver Bullet window background | teal |
| 11 | volatility window background | red |
| 12–15 | Dual Trap: BUY candle, SELL candle, BUY structure, SELL structure | alert proxies |
| 16–23 | HP S&D: 8 events (see `addons.md`) | style NONE, alert proxies |
| 24–27 | VWAP, width 1 / 2 / 3 / 4 (v3.8.12) | only the chosen `vw_width` has values |

Indie has no `alert()` call; a marker that is non-NaN on the event bar is the only alert hook.

## Chart objects

| Looks like | Is |
|---|---|
| Filled green / red box from a past bar to now | demand / supply zone. `SD` = stronger fill, `OB` = thinner. Dashed border = flipped (`BRK` breaker / `MIT` mitigation) |
| Small caption at a zone edge | `DEMAND ★HP` / `SUPPLY ★HP` (SD zone, score 3), or the kind `OB` `RB` `IFVG` `BRK` `MIT`; suffix ` ·tested`, ` ·spent`. A plain score-2 SD zone has no caption until spent |
| Faint dotted box | chart-TF FVG (recoloured when it inverts to an IFVG) |
| Thick dotted line | EQH (red) / EQL (green) pool |
| Thin line with a tag `Asia H`, `Lon L raided`, `NY H broken` | session high / low: purple Asia, blue London, orange NY; dashed once taken |
| Chip `MSS` `CHoCH` `BOS` (coloured), `iCHoCH` `iBOS` (grey) | structure events; grey = internal |
| Dashed line + label `BUY T3 2650.10-2652.40 (1.2A) fresh HTF` | NEXT BUY / NEXT SELL level: nearest unspent POI, its score, distance in ATR |
| Dashed box `HTF 60 demand · fresh` / `· x2` | HTF FVG POI and how many times it was visited |
| Dotted → solid → dashed sloped line | trendline: candidate → touched → broken |
| Big label `BUY A SETUP 62` / `E … SL …` / `TP2 2.0R` + 5 lines | **main engine signal**: side, tier, source (`SETUP`, `SB`, `Zone 50%`, `TL sweep`), score; ladder = entry (blue), SL (red), TP1–TP3 (green) |
| Purple box `UNICORN ▲ 15m` (+ dashed breaker, dotted FVG, `✕ SSL`) | HTF ICT Unicorn zone |
| Light-blue box + dashed line, `CRT ▲ 1h ✓target` | HTF CRT: candle-1 range, target |
| Cyan / orange box + label `DT ▲ BUY B 3/5`, `✕` at the extreme | Dual Trap (`MS-DT` = structure trap, dashed box); first line gains `✓TP2`, `✓TP1 → BE`, `✗SL`, `timeout` |
| Filled box + dashed mid line `HP▲ DEMAND Q5 · wait 50%`, label `▲ HP BUY STRONG Q5` | HP S&D zone and signal |

## Dashboard rows (`draw_dash`), top to bottom

| Row | Example | How to read |
|---|---|---|
| title · regime | `LQ-SD-PA v3.8.10 · TRENDING` | regime from M11; red = CHOP |
| `Bias 60` | `▲ Bull · D ▲ Bull · str — Neut → ▲ Bull` | HTF EMA side · daily EMA side · HTF structure → final `htf_b`. The number is `bias_tf` in minutes |
| `Struct · sweep` | `int ▲ ext ▼ · SSL Q3` | internal / external direction; sweep in play with quality, or `no sweep` |
| `Range pos` | `Prem 63% · SELL zone ✓ · OTE▼ · 4.1A` | band (`Deep Disc` < 25, `Disc` < 45, `EQ` 45–55, `Prem` ≤ 75, `Deep Prem`) · edge vs HTF bias · OTE · range height in ATR. `tight <2A - P/D weak` = range too small, P/D not enforced |
| `Next demand` / `Next supply` | `T3 · 1.2 ATR · fresh · HTF` | score, distance or `INSIDE`, untouched, from the HTF POI |
| `Trigger · HTF POI` | `MSS ▲ · in HTF demand` | latest structure trigger inside `trig_look`; HTF POI tap |
| `Setup L / S` | `swept  /  idle` | master machine stage per side; ` SB` = Silver Bullet setup |
| `Alignment` | `L 55 (B)  S 30 (C)` | score incl. SB bonus and the engine tier (see the `min_score` caveat in `engine.md` §4) |
| `Session` | `London · SB London 23m` | session; SB window and minutes left, `(pre)` before it opens |
| `Trade` | `LONG 2651.20 · SL 2648.90 · TP1 hit` | tracked trade, `pending (next open)`, or `flat` |
| `Verdict` | see below | one-line summary; red when it starts with `NO` |
| `Dual Trap` | `HTF ▼ Bear · armed C▼ MS▲2/3 · BUY 3 / SELL 25` | HTF direction for DT · armed traps · totals |
| `DT last` | `▼SELL B 3/5 ✓TP2 · open 1` | last Dual Trap and its result; open tracked traps |
| `DT win A/B/C` | `A 3-1 · B 2-2 · C 4-9 · TP2 5 BE 4 SL 12 · win 43%` | wins–losses per grade (win = TP2 or TP1 → BE) |
| `HP S&D` | `D Q5 50% ✓ · wait confirm · S — · last BUY @2651.20 Q5` | newest live demand / supply HP zone and the last HP signal |
| `Why L` / `Why S` | `POI tap expired (no shift)` | last reason the setup of that side died or was gated |
| `Last signal` | `BUY A SETUP @2651.20` | |
| `Stats` | `L/S 4/6 · TP 5/3/1 · SL 3 · BE 2` | main engine only |

The last four rows are hidden by `dash_compact`, and since v3.8.11 also for a single bar when the full table would pass
90 drawing changes.

### Verdict strings
`IN TRADE · LONG` · `WAIT · retest of the anchor (long)` (stage 3) · `SETUP · SWEPT long` / `SETUP · AT POI
short` · `NO · chop regime` · `NO · no sweep in play` · `NO · POI conflict resolved to longs|shorts|nobody` ·
`NO · waiting for POI / shift`; suffix ` · ADR 85%` = today's range as a share of the 10-day average.

## Answering "why is there no BUY / SELL here?"

Walk the chain in this order; the first "no" is the answer.
1. Chart timeframe intraday? Weekend (NY time)? Inside a red volatility window?
2. `Struct · sweep`: a sweep in play on the right side (SSL for a buy)? Quality ≥ `min_arm_qual`?
3. `Bias` row final arrow vs the side; `neutral_mode` if it is neutral.
4. `Setup L / S` stage and `Why L` / `Why S` — the reason text maps 1:1 to a rule (`engine.md` §5–6).
5. Stage 3 with no entry: is there a displacement FVG after the shift (the anchor)? Was it retested to CE,
   or to the edge with a confirmation candle, within `ret_wait` bars?
6. `gate: ...` text: the named gate. `gate: score N < M` compares the base score, not the Alignment number.
7. For a zone or trendline signal: the engine tier in `Alignment` must reach `tier_mode`.
8. A label printed but `Trade` stays `flat`: a pending fill failed its re-check at the next open.

If the screenshot does not show the dashboard rows needed, say which rows are missing instead of guessing.
When the question is about behaviour over many bars, measure it: `scripts/lq_mock.py` prints the setup
funnel and the tally of reasons.
