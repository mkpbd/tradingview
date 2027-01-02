# Exness Terminal (Indie v5): rules this project learned the hard way

The Exness web terminal's indicator editor runs **Indie** (Python syntax, statically typed, its own runtime),
not MQL5 and not Pine. Nothing can be compiled locally, so every rule below was paid for with a failed paste.
Where Exness behaviour and the public docs disagree, Exness wins — it embeds its own Indie build.

Docs: Context7 library `/llmstxt/charting_llms-full_txt` (charting.com/docs, the Indie reference). Look an
API up there before using a call that is not already in the file.

## Contents
1. Error message → cause → fix
2. Language rules
3. Params, plots, outputs
4. Drawing rules
5. Size and time budgets
6. HTF data
7. Windows tooling notes

## 1. Error message → cause → fix

| Exness says | Cause | Fix |
|---|---|---|
| `Line 1: Syntax error` / `Undefined symbol` on a file that is fine | the pasted file is MQL5 / Pine, or the editor still holds an older paste | paste the `_compact.py` Indie file; confirm the version in the chart title |
| `Unknown symbol 'x' ... variable scopes in Indie end with indentation` | **block scope**: `x` was first assigned inside an `if` / `else` / `for` body and used after it — even when both branches assign it | declare `x` before the block. `lq_lint.py` finds these |
| `could not find function definition that matches max call` | `max` / `min` exist only as (a, b), (a, b, c) of one type, or one list | nest the calls; do not mix int and float arguments |
| `import of '_strptime' is not allowed in indicator code` | `datetime.strptime` | parse by hand: `datetime(int(s[0:4]), int(s[5:7]), int(s[8:10])).timestamp()` |
| `returned value #N of Main.calc does not have a corresponding plot decorator` | more return values than `@plot` decorators (or a decorator was lost in an edit) | one `@plot.*` per returned value, in the same order, in **every** `return` |
| `number of indicator outputs (15) must be greater or equal to the number of indicator plots (17)` | `@plot.fill` counts as a plot and needs its own return value | drop the fill (the TEMA port did), or return a value for it once its type is known |
| `exceeded the limit 100 of drawing changes per bar update` | more than 100 `chart.draw` + `chart.erase` in one update | see §4 |
| `Runtime error: Execution timed out` (even with an empty `calc`) | the **file is too large** to load | see §5 |
| ``name `sz` is reserved for a generated import alias and cannot be used`` | Exness keeps some short names for itself; no list exists | rename it, and with it every other 1-3 letter name that LQ v3.8.9 (ran) does not use: `tools/indie_names.py`; `lq_lint.py` lists them |
| `Something went wrong. Please try again` (no line number) | not explained by Exness; seen on v3.8.13, most likely too much code | retry once, then check the node count (§5); a small file that loads rules out the platform |
| Dashboard shows one row at the bottom edge / runs off the right | a `Table` is pinned by its top-left corner whatever anchor is passed | see §4 |
| Zones "missing" although the engine reports them | Pine transparency (4–7 % fill) is invisible on Exness | fill ≥ 0.12, border ≥ 0.6 (`zone_clear`) |
| Prices printed with 5 decimals on an index | `info.price_precision` is not the display precision | cap decimals by price size (done in `calc`: `prec`) |

When the user reports an error: map it through this table, fix the **full** file through a patch script,
rebuild the compact file, and say which line changed. Do not hand-edit `_compact.py`.

## 2. Language rules

- Line 1 is `# indie:lang_version = 5`. Imports used by this file: `math`, `datetime.datetime`,
  `dataclasses.dataclass`, `indie`, `indie.algorithms`, `indie.drawings`.
- Statically typed. Give empty containers a type (`self.zones: list[Zone] = []`); keep a variable one type;
  `float(...)` int values before mixing them into float math where the file already does so.
- Block scope (see table). The pattern in this file: initialise (`hit = False`) above the `if`.
- No `lambda` and no functions passed as values (docs: not supported); `sorted` and `any` are not in the documented
  builtins. Use a loop.
- `@dataclass` classes are fine as records (`Zone`, `Fvg`, `Hsd`, `DtTr`, ...); lists of them are the
  standard container. Stay inside constructs the file already uses — every new construct is a compile risk
  that cannot be tested here.
- No wall clock (`now()` does not exist); time is `self.time[0]` (seconds, UTC). `self.bar_index` counts
  processed bars; there is no "total bars" value.
- State that must survive between bars = attributes set in `__init__`. They are only written on closed
  bars (the `is_closed_bar` guard), which is why no `Var` is needed in `Main`. The `@sec_context` function
  has no `self` state, so it uses `Var[...]` and `MutSeriesF`.
- Series history: `self.high.request_size(520)` in `__init__`; raise it if a new loop looks further back.

## 3. Params, plots, outputs

- **Decorator order is the `calc` signature order.** Indie binds params by position. Append a new
  `@param` after the last existing one and add the same name at the end of `def calc(...)`. Inserting in the
  middle shifts every later argument without any error.
- Params have no group argument: the module goes into the title, `[Dual Trap] ...`, `[HP S&D] ...`.
- `@param.time_frame` values also go to `__init__` (`bias_tf`, `dt_tf`) for `calc_on`.
- No `alert()` / `alertcondition`. An alert hook is a `@plot.marker(..., style=plot.marker_style.NONE)` that
  returns a non-NaN value on the event bar. A new one means: decorator at the end of the plot list, a value
  at the end of **both** returns in `calc` (the early one for non-closed bars and the final one).

- A plot's width is fixed in its decorator. For a width setting, declare one `@plot.line` per width and give a value only
  to the chosen one (VWAP, v3.8.12); colour can follow a param through `plot.Line(value, color=c)`.

## 4. Drawing rules

- **Realtime rollback.** On every intrabar tick the chart is rolled back to its state at the start of the
  bar and `calc` runs again. Anything drawn on a tick disappears; only what a closed-bar update draws stays.
  Hence: draw on closed bars (the engine already only runs there), never build the picture incrementally
  across ticks.
- **100 changes per update.** Each `chart.draw` and `chart.erase` counts; the docs add that in realtime the
  rollback's own commands count too, and a `Table` may count per cell. Keep the mock figure ≤ ~90.
  Ways this file stays under it:
  - fixed pools reused by moving + redrawing instead of erase + new (`zlb` 44 zone captions, `dt_lad` /
    `hs_lad` 5 ladder lines, `nx_ln`, `hp_bx`);
  - trimmed lists (`marks` ≤ 120, `dt_max`, `uni_max`, `fvg_keep`, `max_zones`);
  - the live refresh (`refresh_drawings`, `draw_extras`, `draw_dash`) only runs when
    `is_last_history_bar or is_realtime`.
  If a user hits the limit: `dash_compact` on (−4 rows), then the label switches of the newest module.
- A label whose text is rebuilt every bar must come from a pool. Creating a new label per update and erasing
  the old reference left one caption per bar after a rollback (the "RERERE…" trail fixed in v3.8.7).
- `Table`: always `RelativePosition(va.TOP, ha.LEFT, y, x)` and compute x / y for the corner you want
  (right: `x = 0.995 − dash_w`; bottom: `y = bottom − estimated height`).
- No `extend.right`: a live object gets its right end moved each bar (`refresh_drawings`) or a far-future time.
- `Rectangle` has no text: captions are separate `LabelAbs` objects.

## 5. Size and time budgets

- **Count code, not KB.** The load follows the number of AST nodes; `mk_compact.py` shrinks the bytes, not the code. Tried on
  Exness: 44,740 nodes ran (LQ v3.8.9), 47,973 and 48,856 timed out (SMC P2, PROBE_B with an empty `calc`), 50,591 gave
  "Something went wrong" (LQ v3.8.13, 154 KB compact). Keep a file at or below 44,740; `lq_lint.py` checks it.
  The older "155 KB" rule was wrong: it came from files that were not minified.
- `tools/mk_compact.py X.py` writes `X_compact.py` (comments dropped, 1-space indent, refused unless the AST is identical). The
  user pastes the compact file, the full file is what gets edited.
- Full file → split. A module that reads nothing from the engine becomes its own indicator
  (`LQ_ICT_Unicorn_CRT_VWAP`, v1.0). It also gets its own budget of 100 drawing changes.
- There is also a total execution-time budget. The engine's loops are bounded (zone lists, FVG lists, 500-bar
  range rescan only on a rescan); keep new loops bounded the same way and avoid per-bar work on history that
  only matters live.

## 6. HTF data

```python
@sec_context
@param_ref('bias_len')            # one @param_ref per argument, same order as the arguments
def HtfSec(self, bias_len, ...):
    ...
    s = MutSeriesF.new(value)
    return s[1], ...              # [1] = the last CLOSED HTF candle

self._hb, ... = self.calc_on(HtfSec, time_frame=bias_tf, lookahead=True)   # in __init__
```
`[1]` + `lookahead=True` is the non-repainting pair (same as Pine's `request.security(..., expr[1],
lookahead_on)`). The HTF FVG POI does not use `calc_on`; it aggregates chart bars itself (`h_bucket`,
`htf_close`). Each extra `calc_on` costs load time; reuse `HtfSec` outputs before adding another.

## 7. Windows tooling notes

- Run Python as `python -X utf8` — the sources contain `▲ ▼ ✓ ★ ·` and Bangla docs.
- Put patch scripts in files (`tools/mk_*.py`); non-ASCII text piped through a shell heredoc gets mangled.
- `Path.write_text(..., encoding='utf-8', newline='\n')` — without `newline` Windows writes CRLF.
