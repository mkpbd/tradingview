# SMC CORE on the chart (v8.5.9): what every mark means

Use this to read a screenshot and to answer "why is there no …". Rules behind each mark are in `engine.md`
and `setups.md`.

## Colours

| Colour | Used for |
|---|---|
| green `(8,153,129)` | bullish: structure, bull FVG, bull OB / KL★, SSL lines, support trendline, TP lines |
| red `(242,54,69)` | bearish mirror; SL line |
| grey `(120,123,134)` | weak / fake / internal / broken / dead, PDH / PDL / PWH / PWL, plain KL, **signals against the gate** |
| orange `(255,152,0)` | POOL / EQH / EQL lines (thick dashed), RJB zones |
| purple | BRK (breaker) |
| cyan | RCB (reclaimed block) |
| pink | QM |
| blue `(41,98,255)` | HTF candle H / L / O / C levels, entry line |
| gold `(255,215,0)` | everything Unicorn; the panel rows `Unicorn`, `Unicorn trade`, `ICT+` |
| faint green / red background | HTF bias BULL / BEAR (`d_bg`) |

## Text labels on candles

One label above and one below per bar at most; the first matching row wins. `lbl_mode`: `Signals only`
(default) prints only rows marked S; `Key events` adds K; `All events` adds A. Labels on the same side
closer than `min_gap` (6) bars are dropped unless they are structure / CISD / sweep rows; close labels are
stacked further from price.

| Label | Mode | Meaning |
|---|---|---|
| `CHoCH▲` / `CHoCH▼` | K | change of character with an FVG in the leg (real). `CHoCH✕▲` = a qualified sweep ≤ 10 bars before |
| `CHoCH?▲` | A | CHoCH whose leg left no FVG (fake), grey |
| `BOS▲ ·2FVG` | K | break of structure, strong leg with 2 unmitigated FVGs |
| `BOS▲` | K | displaced BOS, leg not strong (grey) |
| `BOS▲ weak` | K + `d_weak_bos` | break without displacement, pending |
| `iBOS▲` | A | internal break against the trend |
| `CISD▲` / `CISD▲★` | A, or K when ★ | engine CISD; ★ = 2 of: HTF rejection or sweep, FVG ≤ 3 bars, qualified sweep ≤ 5 bars. Hidden when with the trend unless `d_cisd_all` |
| `SWEEP✕ PDH` | K | liquidity sweep of that level kind; plain BSL / SSL only with `d_liq_all` |
| `✖SWEEP` | A | wick through the structure swing, close back, no liquidity level resolved |
| `BRK▲` / `BRK▼` | S | an order block was closed through and became a breaker |
| `FLIP S→R`, `PROP▲`, `⚠SWEEP REQ` | A | KL★ flipped; propulsion reset; OB / BRK touched a second time |
| `T5 no-FVG`, `T3 invalid` | A + `d_ob_diag` | why a BOS produced no order block |
| `HTF SWEEP↓` / `↑`, `HTF MANIP▲` / `▼` | K | on the first bar after the HTF candle that did it |
| `PB✓` | `d_pb` | valid pullback |
| `IFC▲ MAN▲ PIN▲ ENG▲ SS` | `d_candle` | candle patterns (debug) |
| `▲ UNICORN BUY · 3R` | S | Unicorn entry; `⚠` + grey = against the gate; number = TP3 in R |
| `▲ CISD BUY · 2✓ · 3R` | S | ICT+ entry: concept(s) · score · TP3 in R. `★` instead of ▲ / ▼ = confluence met |
| `★ ICT BUY · RB+CISD · 4✓ · 3R` | S | ICT+ in `Confluence` mode |
| `hCHoCH▲`, `CISD▼` (small text, no fill) | `ix_ev` | ICT+ setup created - **not** an entry |
| `↺` | `ix_retest` | ICT+ setup retested, waiting for the confirmation candle |
| `✖` (small grey) | `ix_ev` | ICT+ setup invalidated |

Two different CISD marks exist: the engine's `CISD▲` (needs a prior sweep, hidden in `Signals only`) and the
ICT+ `CISD▲` event mark (needs an established opposite trend and a 1.5 ATR leg). They fire on different bars.

## Lines

| Line | Meaning |
|---|---|
| solid green / red, swing → break bar | BOS |
| dotted grey, swing → break bar | weak break or iBOS |
| dashed grey, swing → bar | wick sweep of the structure swing |
| solid (real) / dashed grey (fake) | CHoCH level |
| dotted red / green, short | CISD reference open |
| long dashed red / green to the right | current `major_high` / `major_low` (protected swing) |
| dotted thin red / green to the right | BSL / SSL (unresolved). Cut + faded dotted = swept; cut + grey solid = run or expired |
| thick dashed orange with caption | POOL (`POOL·EQH`, `POOL·BSL·ext`) |
| grey | PDH / PDL / PWH / PWL |
| blue solid / dotted / dashed | last HTF candle high & low / open / close |
| solid 2px green / red diagonal | trendline (grey and cut when broken) |
| blue solid + red dashed + green dashed / dotted, 30 bars | entry, SL, TP1 / TP2, TP3 of a Unicorn or ICT+ signal |

## Zone boxes and captions (`z_text`)

Caption = kind + side + flags, e.g. `OB▲★ T1 IDM✓`, `BRK▼ ⚠SWEEP REQ`, `KL★ FLIP`, `RJB▲ ?`.

| Part | Meaning |
|---|---|
| `OB▲` / `OB▼` + `T1` `T1b` `T2` `G2` | order block and which candle rule picked it. No `★` → dashed box (no liquidity hunt) |
| `★` after OB | high probability: qualified sweep next to the OB |
| `BRK` `RCB` `QM` `RJB` | breaker, reclaimed block, quasimodo, rejection block |
| `S` / `R` / `KL` / `KL★` | pivot wick zone; key level score 3 / 4 (border 2px / 3px) |
| `FLIP` | support ↔ resistance flipped once |
| `⚠SWEEP REQ` | touched twice - used up, grey border |
| `?` | RJB not yet confirmed by a BOS |
| `IDM✓` | inducement in front of the zone was taken |
| `⇈PROP` | propulsion: reset to fresh after a reaction that left an FVG |
| `★★` | a near miss in front of the zone was swept |

Box fill fades slightly once tapped; a broken zone turns grey and its right edge is cut at the break bar.
Live boxes reach `ext_bars` (1000) bars to the right - Indie has no extend-right.

FVG: borderless green / red box, erased at mitigation (kept faded grey with `d_fvg_mit`).

Unicorn: gold box `UNICORN▲ 60m` (TF suffix in HTF mode) → `tapped` → grey dashed `✖`. With `uni_full`:
dashed pale gold breaker box, dotted green / red FVG box, `✕ SSL` / `✕ BSL` at the sweep, dotted leg line,
dotted CE line. ICT+: dashed green / red box = hidden-CHoCH detection zone; dashed line = hCHoCH break
level or CISD reference.

v8.5.12: dashed green / red line `IDM · RCB▲` = untaken inducement of the nearest drawn zone below / above price (one per side);
`IDM✕` = taken here (last 20); `RJB▲ raid · CHoCH` caption sits at the wick tip; Watch row adds `IDM <price>` or `IDM✓`.

## Panel rows (`draw_panel`, 3820)

v8.5.11: no `Signal` / `TP1 / gate` / `Arrival` rows; `4-factor` reads `(HTF·trend·dep·liq)` with a live third mark;
`PD array` adds `· EQ <price>` / `· in OTE` and a `PD arrays ▲ / ▼` matrix row (both only with `pd_matrix` on).
v8.5.10 has no `Regime` row (its `· range` is in `LTF structure`).

| Row | Shows | Note |
|---|---|---|
| Chart / HTF | `5 → 60 · 14548 bars` | bars processed since `start_date` |
| LTF structure | BULLISH / BEARISH / RANGE | coloured cell |
| HTF bias | BULL / BEAR / NEUTRAL, `⚠` when it opposes the LTF trend | |
| Regime | trend, `· range` when 20 quiet bars span ≤ 3 ATR | |
| Last event | `CHoCH▲ (real)`, `BOS▼ weak`, `CISD▲`, `SWEEP POOL·EQH` + bars ago | |
| Move phase | IMPULSIVE / RETRACEMENT / RANGE | |
| Active zone | zone at price per side: `Bull OB (fresh) · Bear KL★ (×3) ⚠SWEEP REQ` | only on a bar touching it |
| Arrival | **always `—` in CORE** | L6 state never written |
| Nearest BSL / SSL | nearest unresolved level above / below | the TP3 candidates |
| 4-factor | `watch ✅❌❌✅ (HTF·trend·dep/arr·liq)` for the bias side | third mark **always ❌** in CORE |
| Signal | **always `—` in CORE** | setup modules live in the SIGNALS file |
| PD array | `34% of leg · discount (buy side) · 60 71%` (+ `deep`) / `beyond leg (expansion)` | LTF leg, then HTF range |
| Session | `London` / `NY` / `Asia` / `— (outside killzones)`, `⛔` when the (unused) filter would block, `>00:00 open` | informational |
| TP1 / gate | **always `—` in CORE** | |
| Unicorn | newest live zone: side, TF, price band, fresh / tapped, bars ago | `d_uni` |
| Unicorn trade | `BUY @ … · SL … · TP a / b / c · TP1 ✔ running · 12b ago` | one trade only |
| ICT+ | the last signal with its state, or the last setup event `… · waiting retest` | |
| Watch | for the HTF-bias side: nearest valid zone beyond price + `sweep SSL x first` when liquidity sits between + the `entry_confirm` word | a hint, not a signal |

Position: Exness pins a table by its top-left corner, so `dash_pos` is computed from `dash_w` / `dash_h`
estimates. Panel cut off at the bottom → raise `dash_h`; cut off at the right → raise `dash_w`; or use
`Custom X / Y`.

## Plot outputs (11)

0 = background tint. 1–10 are hidden markers carrying the close price on the bar of the event (alert
stand-ins): 1 / 2 bullish / bearish Reclaimed Block setup, 3 / 4 hidden bullish / bearish CHoCH, 5 / 6
bullish / bearish CISD setup, 7 / 8 confirmed BUY / SELL, 9 / 10 bullish / bearish confluence.
(In the code these are `ix_mk[0..9]`.)

## Draw budget

Exness allows 100 drawing changes per bar update. Every draw goes through `ok_d()` (refuses above 85) and
every erase through `ok_e()` (above 95); the panel costs `2 × rows + 1` (19 rows → 39) and the legend 17,
on the last bar only. History bars change < 55 objects; realtime peaks at 69–76 in the mock. A refused
draw is not retried. "exceeded the limit 100 of drawing changes" from Exness → lower `max_labels` /
`max_lines`, turn off `uni_full` or the legend, and measure with the mock.

## Why is there no … (checklists)

**Nothing at all / almost empty chart**
1. `start_date` is later than the visible bars, or `dbg_stop` is not `All layers`.
2. "Execution timed out" → move `start_date` closer; the engine draws through history.

**No BOS / CHoCH text** → default `lbl_mode = Signals only`; lines are still there. Set `Key events`.
A CHoCH with no label in `Key events` is a fake one (`CHoCH?`, needs `All events`).

**No order block after a BOS** → the leg was not strong (most are not) or no FVG next to the candle - the code
labels both `T5 no-FVG` (lines 2457 and 2497), so the label cannot tell them apart - or the candle overlaps its
FVG (`T3 invalid`). `d_ob_diag` + `All events` shows the label.

**No UNICORN zone** (HTF mode) - in funnel order:
1. No setup-TF close through an unbroken setup-TF swing, or the MSS candle's body < 50 % (`uni_disp`).
2. The leg before it did not take the previous opposite swing (no sweep), or the sweep is older than `uni_win`.
3. No FVG in the rally overlapping the breaker by ≥ `uni_minsz` × setup ATR within 2 setup candles.
4. Too little history: HTF swings need `2 × uni_piv + 1` closed HTF candles after `start_date`.

**UNICORN zone but no signal**
1. Price never came back before the zone died (setup-TF close through it, chart close beyond the sweep,
   `uni_life` passed).
2. `Close confirm`: the retest bar did not close in the signal colour beyond CE.
3. `gate = STRICT` (or `pd_gate`) blocked it - under WARN it would print grey.
4. `uni_sig` off, or the zone already gave its one signal.

**ICT+ setup mark (`hCHoCH`, `CISD`, RB zone) but no BUY / SELL**
1. No retest within `ix_win` (40) bars, or invalidated first (`✖`).
2. Retested (`↺`) but no confirmation candle within 3 bars (`ix_conf = Strong candle` is stricter).
3. Gate 0 under STRICT / `pd_gate`.
4. A mandatory filter (`ix_f_*`) failed, or `ix_mode = Confluence` with score < `ix_min`.
5. `ix_lbl` off (the marker and lines still fire).

**Too many signals / grey signals** → ICT+ is a reversal engine: most signals oppose the LTF trend, so WARN
paints them grey. Options and their measured effect are in SKILL.md (baselines). Prefer raising `ix_min`
with `ix_mode = Confluence` or switching a concept off over promising that STRICT improves results.

When the checklist does not settle it, run `scripts/smc_mock.py` with the user's symbol, timeframe and
settings and read the funnel.
