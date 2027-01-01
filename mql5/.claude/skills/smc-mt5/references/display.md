# Reading the chart, panel and buffers (SMC MT5 v8.5.9)

## Labels
| Text | Meaning |
|---|---|
| `▲▲ M37 A+12 · 3.4R` / `▲ M08 A9` / `· M10 B8` | M-setup buy: module, grade + score, TP1 in R. `▼▼ ▼` sell. Grey = gate WARN |
| `⏳▲ M74 LONG @ price` | limit armed, no trade yet. Becomes `⏳ … filled`, `expired`, `replaced` or `→ ✖ SL` |
| `✖ M74 filled → SL` | limit filled and stopped on one bar: a loss |
| `▲ RB H1 BUY · 2✓ · 3.0R` / `★ …` | ICT+ signal: concepts, setup TF, confluence count, TP3 in R. `★` = count ≥ minimum. `⚠` + grey = against the gate |
| `RB▲ H1` `hCHoCH▼ H1` `CISD▼ H1` (small text) | ICT+ setup found - **not an entry** |
| `↺` · `✖ CISD` | ICT+ retest, waiting for confirmation · setup invalidated |
| `BOS▲ ·2FVG`, `CHoCH✕▲`, `CHoCH?`, `iBOS`, `SWEEP✕ PDH`, `HTF MANIP▲`, `RUN — avoid` | engine events. Hidden on the default `Label density = Signals only` although their lines draw: "structure is not detected" usually means this |

`✕` in a CHoCH label = qualified sweep in the 10 bars before; `·2FVG` = open FVGs in the leg.
One engine label per side and bar; priority signal > CHoCH > BOS > CISD > sweep. Labels under the panel are hidden on purpose. At most 200 labels:
many ICT+ signals push old ones out. The tooltip of a signal label holds entry, SL, TP1–3, score and the reason text.

## Lines and boxes
- Solid blue entry, dashed red SL, dashed green TP1–3 (20 bars). Solid green / red = BOS or real CHoCH; dotted grey = weak / internal; dashed grey = sweep or
  fake CHoCH. Dashed red / green to the last bar = major high / low. Blue O / H / L / C rays = last HTF candles.
- Dotted thin = BSL / SSL, thick dashed orange = pool, grey = PDH / PDL / PWH / PWL.
- Captions: `OB▲★ T1` `BRK▼` `RCB▲` `RJB▼ ?` `QM▲` `KL★`, suffixes ` FLIP`, ` ⚠SWEEP REQ`, ` IDM✓`, ` ⇈PROP`, ` ★★` (see engine.md). Dashed border = breaker, flipped,
  unconfirmed or OB without a sweep. Grey = broken. Borderless box = FVG. Background tint = HTF bias.
- Right of the last bar: red / green strip = premium / discount of the leg, dashed line = EQ, dotted box = OTE, blue lines = HTF range (`i_pdDraw`). Yellow line = VWAP (`i_vw`; empty for the first 30 minutes of a period).
- `RJB▲ raid · CHoCH` = rejection block whose wick ran a swing, confirmed by a CHoCH. `D32` / `P68` in an ICT+ label = % of the leg.
- ICT+ dashed box `RB▲ H1`, `hCHoCH▼ zone H1`; dashed line = CISD level. Dotted grey box = dead setup.

## Panel (last **closed** bar)
| Row | Read as |
|---|---|
| LTF structure / HTF bias | trend now / HTF trend; `⚠` = they disagree |
| Regime · Move phase | trend + `range` · impulsive / retracement |
| Active zone · Arrival | zone price is touching now · weak ✔ or strong ✘ leg into it. `—` most of the time |
| 4-factor | HTF · trend · strong departure with weak arrival · liquidity ahead; `watch` = no signal, for the HTF side |
| Signal · TP1 / gate | filled **only when the last closed bar printed an M-signal**; `—` is normal |
| PD array | % of the leg · HTF % (`deep` = beyond 75 / 25) |
| Session | killzone now; `⛔` or `outside killzones` = M-setups cannot print on forex / CFD |
| Watch | pending limit, or the nearest HTF-side zone - a suggestion, not a signal |
| Sell arrays ▲ / Buy arrays ▼ | two nearest arrays above / below price, distance in ATR. `✓` right half of the leg, `✓✓` also of the HTF range |
| ICT+ H1 | last ICT+ signal with result (`open`, `TP1 ✔ running`, `✖ SL`) |
| ICT+ setup | newer setup event and its state (`waiting retest` / `waiting confirm` / `ended`), else SL and TP1–3 of the last signal |

## Buffers (iCustom / Data Window; `EMPTY_VALUE` = none)
0 / 1 long / short score (0 = no signal, > 0 on the signal or limit-fill bar, < 0 = limit filled and stopped on that bar; test `v > 0 && v != EMPTY_VALUE`) · 2 zones · 3 levels · 4 break touches · 5 CISD reliability · 6 zone departure · 7 PD % · 8 displacement ·
9 internal break · 10 weak break · **11 reject code** · 12 arrival · 13 HTF PD % · **14 ICT+ signal** ±1, ±2 = ★ · **15 ICT+ event bits** 1 RB▲ 2 RB▼ 4 hCHoCH▲ 8 hCHoCH▼ 16 CISD▲ 32 CISD▼ · **16 RJB bits** 1 bull 2 bear confirmed, 4 bull 8 bear first retest · 17 VWAP, 18 / 19 ±1 SD.
Read shift 1: the forming bar is always empty. Entry, SL and TP are in no buffer.

## Why no M-signal?
1. Look up the reject code of that bar (setups.md). On a screenshot: 2. session row outside killzones? 3. trend / HTF against a continuation module?
4. PD `deep`? 5. opposing zone or FVG between price and the next liquidity (code 4)? 6. zone `⚠SWEEP REQ`, `?`, or 50 % not tapped? 7. reversal candle came but no
confirming close within 8 bars? 8. `⏳` still waiting?
## Why no ICT+ signal?
1. Setup TF: was there an event label at all (setups need a closed H1 / M15 candle)? 2. Event but no `↺` → never retested. 3. `↺` but no candle in the direction within 3 bars.
4. `✖` invalidated or older than its life. 5. `i_gate = STRICT` or a required filter. 6. Older than `Bars to calculate`.
## Nothing at all on the chart
Experts log first. Then: HTF history still loading (retries each tick), fewer than 30 bars, wrong file deployed (`mt5_tool.py status`), objects of another version with another prefix.
Alerts come only from bars that close while the indicator runs: never for history or for bars missed during a disconnect.
