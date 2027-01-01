"""v3.8.11 = v3.8.10 + drawing budget + Bottom dashboard fix. No signal / plot output changes.
- session lines that are already taken are drawn once, not again on every live bar (same picture, up to 6 changes saved)
- every chart.draw / chart.erase is counted per update (n_dr); the dashboard leaves out its last 4 rows on a bar where the
  full table would pass 90 changes, and is not redrawn (old one stays) where even the short table would pass 97
- 'Bottom right' / 'Bottom left': Exness pins a table by its TOP-LEFT corner -> y is computed from param dash_h (last param)
usage: python -X utf8 mk_v3811.py   (reads liqudity_trap_trading.v3.8.10.py, writes liqudity_trap_trading.v3.8.11.py)
then:  python -X utf8 mk_compact.py ../liqudity_trap_trading.v3.8.11.py"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
SRC = HERE / 'liqudity_trap_trading.v3.8.10.py'
DST = HERE / 'liqudity_trap_trading.v3.8.11.py'
s = SRC.read_text(encoding='utf-8')


def rep(o, n, c=1):
    global s
    k = s.count(o)
    if k != c:
        sys.exit(f'anchor found {k}x (want {c}): {o[:90]!r}')
    s = s.replace(o, n)


# ---------------------------------------------------------------- version
rep("# Liquidity + S/D + Price Action v3.8.10  —  Exness Terminal (Indie) port, PHASE 1\n",
    "# Liquidity + S/D + Price Action v3.8.11  —  Exness Terminal (Indie) port, PHASE 1\n"
    "# v3.8.11 (2027-01-01): drawing budget (draw changes counted, dashboard shortens itself near the 100 limit, taken\n"
    "#                       session lines drawn once); Bottom dashboard positions fixed (dash_h). Same signals\n")
rep("@indicator('LQ-SD-PA v3.8.10 EXNESS P1', overlay_main_pane=True)", "@indicator('LQ-SD-PA v3.8.11 EXNESS P1', overlay_main_pane=True)")
rep("TableCell('LQ-SD-PA v3.8.10', text_color", "TableCell('LQ-SD-PA v3.8.11', text_color")

# ---------------------------------------------------------------- param (appended LAST = last calc argument)
rep("0 = all, 3 = B+, 4 = A only')\n",
    "0 = all, 3 = B+, 4 = A only')\n"
    "@param.float('dash_h', default=0.62, min=0.05, max=0.95, step=0.01, title='Dashboard height estimate for Bottom positions, 20 rows (raise if lower rows are cut off)')\n")
rep("hs_mid, hs_lvls, hs_box, zone_clear, dt_min_q):\n", "hs_mid, hs_lvls, hs_box, zone_clear, dt_min_q, dash_h):\n")

# ---------------------------------------------------------------- count every drawing change of this update
n_sites = len(re.findall(r'self\.chart\.(?:draw|erase)\(', s))
s, n_done = re.subn(r'^( +)(self\.chart\.(?:draw|erase)\(.*\))$', r'\1\2\n\1self.n_dr += 1', s, flags=re.M)
if n_sites != n_done:
    sys.exit(f'{n_sites} draw / erase calls but {n_done} counted')
rep("        # dashboard snapshot\n", "        # drawing changes of the current update (Exness limit: 100) + dashboard rows\n"
    "        self.n_dr = 0\n        self.n_row = 0\n        # dashboard snapshot\n")
rep("        # ------------------------------------------------------------ MODULE 2/3\n",
    "        self.n_dr = 0\n        # ------------------------------------------------------------ MODULE 2/3\n")

# ---------------------------------------------------------------- taken session lines: draw once per end time
rep("        self.s_lo_end_t: list[float] = [0.0, 0.0, 0.0]\n",
    "        self.s_lo_end_t: list[float] = [0.0, 0.0, 0.0]\n"
    "        self.s_hi_dr: list[float] = [0.0, 0.0, 0.0]\n"
    "        self.s_lo_dr: list[float] = [0.0, 0.0, 0.0]\n")
for hl, te in (('hi', 'te'), ('lo', 'tl')):
    rep(f"                    {te} = self.s_{hl}_end_t[s] if self.s_{hl}_end_t[s] > 0 else t\n"
        f"                    self.s_{hl}_ln[s].point_b = AbsolutePosition({te}, self.s_{hl}_lvl[s])\n"
        f"                    self.s_{hl}_ln[s].line_style = line_style.DASHED if self.s_{hl}_end_t[s] > 0 else line_style.SOLID\n"
        f"                    self.chart.draw(self.s_{hl}_ln[s])\n"
        f"                    self.n_dr += 1\n",
        f"                    if self.s_{hl}_end_t[s] == 0.0 or self.s_{hl}_end_t[s] != self.s_{hl}_dr[s]:\n"
        f"                        {te} = self.s_{hl}_end_t[s] if self.s_{hl}_end_t[s] > 0 else t\n"
        f"                        self.s_{hl}_ln[s].point_b = AbsolutePosition({te}, self.s_{hl}_lvl[s])\n"
        f"                        self.s_{hl}_ln[s].line_style = line_style.DASHED if self.s_{hl}_end_t[s] > 0 else line_style.SOLID\n"
        f"                        self.chart.draw(self.s_{hl}_ln[s])\n"
        f"                        self.n_dr += 1\n"
        # only a live draw counts as done: the chart may roll back the draw made on the last history bar
        f"                        if self.is_realtime:\n"
        f"                            self.s_{hl}_dr[s] = self.s_{hl}_end_t[s]\n")

# ---------------------------------------------------------------- dashboard: position + row budget
rep("dash_pos, dash_w, dash_compact)\n", "dash_pos, dash_w, dash_compact, dash_h)\n")
rep("dash_pos: str, dash_w: float, compact: bool) -> None:\n", "dash_pos: str, dash_w: float, compact: bool, dash_h: float) -> None:\n")
rep("        tb.position = RelativePosition(va.BOTTOM if is_bottom else va.TOP, ha.LEFT, 0.97 if is_bottom else 0.03, x)\n",
    "        self.n_row = 1\n")
rep("        self.dash.append(TableRow([TableCell(k), TableCell(v, bg_color=bg)]))\n",
    "        self.dash.append(TableRow([TableCell(k), TableCell(v, bg_color=bg)]))\n        self.n_row += 1\n")
rep("        if not compact:\n            self.drow('Why L'",
    "        # a table may count once per cell: 1 + 2 per row\n"
    "        if (not compact) and self.n_dr + 1 + 2 * (self.n_row + 4) <= 90:\n            self.drow('Why L'")
rep("        self.chart.draw(tb)\n        self.n_dr += 1",
    "        # Exness pins a table by its TOP-LEFT corner whatever the anchor says -> top-left point for every position\n"
    "        y = 0.03\n"
    "        if is_bottom:\n"
    "            y = max(0.03, 0.97 - dash_h * float(self.n_row) / 20.0)\n"
    "        tb.position = RelativePosition(va.TOP, ha.LEFT, y, x)\n"
    "        if self.n_dr + 1 + 2 * self.n_row <= 97:\n"
    "            self.chart.draw(tb)\n"
    "            self.n_dr += 1 + 2 * self.n_row")

DST.write_text(s, encoding='utf-8', newline='\n')
print(f'{DST.name}: {len(s.encode())} bytes, {s.count(chr(10))} lines, {n_done} draw / erase calls counted')
