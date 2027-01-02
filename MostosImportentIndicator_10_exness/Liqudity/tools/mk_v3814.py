"""v3.8.14 = v3.8.11 made smaller for the Exness compiler. Same signals, same plots, same picture (without the Unicorn mark).
Exness answered v3.8.13 with "Something went wrong". Its load follows the amount of CODE (AST nodes), which a compact file
does not reduce: 44,740 nodes ran (v3.8.9), 47,973 and 48,856 failed (SMC P2, PROBE_B), v3.8.13 had 50,591.
- Unicorn, CRT and VWAP live in their own indicator: LQ_ICT_Unicorn_CRT_VWAP (tools/mk_lq_ict.py)
- one typed method per drawing type draws / erases and counts (n_dr); session line halves share ses_line
- never used things removed: PD / PW line objects, hs_fvg (had no effect), unused arguments
usage: python -X utf8 mk_v3814.py   (reads liqudity_trap_trading.v3.8.11.py, writes liqudity_trap_trading.v3.8.14.py)
then:  python -X utf8 mk_compact.py ../liqudity_trap_trading.v3.8.14.py"""
import ast
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
SRC = HERE / 'liqudity_trap_trading.v3.8.11.py'
DST = HERE / 'liqudity_trap_trading.v3.8.14.py'
s = SRC.read_text(encoding='utf-8')


def rep(o, n, c=1):
    global s
    k = s.count(o)
    if k != c:
        sys.exit(f'anchor found {k}x (want {c}): {o[:90]!r}')
    s = s.replace(o, n)


def cut(a, b, n=''):
    """replace from anchor a (included) up to the next anchor b (kept)"""
    global s
    if s.count(a) != 1:
        sys.exit(f'cut anchor found {s.count(a)}x: {a[:70]!r}')
    i = s.index(a)
    s = s[:i] + n + s[s.index(b, i + len(a)):]


# ---------------------------------------------------------------- version
rep("# Liquidity + S/D + Price Action v3.8.11  —  Exness Terminal (Indie) port, PHASE 1\n",
    "# Liquidity + S/D + Price Action v3.8.14  —  Exness Terminal (Indie) port, PHASE 1\n"
    "# v3.8.14 (2027-01-02): less code for the Exness compiler, same signals; Unicorn / CRT / VWAP = separate indicator\n")
rep("@indicator('LQ-SD-PA v3.8.11 EXNESS P1', overlay_main_pane=True)", "@indicator('LQ-SD-PA v3.8.14 EXNESS P1', overlay_main_pane=True)")
rep("TableCell('LQ-SD-PA v3.8.11', text_color", "TableCell('LQ-SD-PA v3.8.14', text_color")

# ---------------------------------------------------------------- chart-TF Unicorn out
cut("@dataclass\nclass UniP:\n", "@dataclass\nclass Hsd:\n")
cut("@param.bool('show_uni'", "@param.bool('dt_on'")
rep("hpoi_next_max, show_uni, uni_win, uni_max, dt_on", "hpoi_next_max, dt_on")
cut("        # ICT Unicorn (breaker after sweep+structure", "        # Dual Trap (own state; closed bars only)")
rep("        self.uni_on = show_uni\n", "")
rep("        if show_uni:\n            self.uni_step(bi, t, h, l, c, uni_win, uni_max)\n", "")
cut("        if is_brk and self.uni_on:\n", "        col = self.c_bear if to_supply else self.c_bull\n")
cut("    # ---- ICT Unicorn: breaker ∩ FVG (mark only)\n", "    # ---- zone registry\n")
cut("        for i in range(len(self.unis)):\n", "        if show_fvg:\n            for i in range(len(self.bfv)):\n")

# ---------------------------------------------------------------- never used
cut("        self.pd_lns: list[LineSegment] = []\n", "        self.last_sig_txt = ''\n")
cut("        if show_pdwl:\n            t0 = t - 86400.0\n", "    def ses_tag(self, ", "\n")
rep("    def refresh_drawings(self, t: float, show_zones: bool, show_fvg: bool, show_ses: bool, show_pdwl: bool) -> None:\n",
    "    def refresh_drawings(self, t: float, show_fvg: bool, show_ses: bool) -> None:\n")
rep("self.refresh_drawings(t, show_zones, show_fvg, show_ses, False)", "self.refresh_drawings(t, show_fvg, show_ses)")
cut("@param.bool('hs_fvg'", "@param.bool('hs_bos'")
rep("hs_sup, hs_dem, hs_fvg, hs_bos, hs_50", "hs_sup, hs_dem, hs_bos, hs_50", 2)
rep("on_d: bool, f_fvg: bool, f_bos: bool", "on_d: bool, f_bos: bool")
rep("                # f_fvg: every OB", "                # every OB")
rep("kind: str, txt: str, left_t: float, t: float) -> None:\n", "kind: str, left_t: float, t: float) -> None:\n")
s, k = re.subn(r"(self\.zone_add\([^\n]*?, '(?:SD|OB|RB|IFVG)'), (?:'[A-Z ]+' if bs2? else '[A-Z]+'|'[A-Z]+'), ", r"\1, ", s)
if k != 8:
    sys.exit(f'{k} zone_add calls changed (want 8)')
rep("self.draw_dash(c, atr, prec, font, sb_ctx, self.ssl_q, self.bsl_q, ssl_in_play, bsl_in_play, dash_pos,", "self.draw_dash(c, atr, prec, font, sb_ctx, dash_pos,")
rep("sb_ctx: bool, ssl_q: int, bsl_q: int, ssl_ip: bool, bsl_ip: bool, dash_pos: str", "sb_ctx: bool, dash_pos: str")
rep("def tl_drop(self, is_up: bool, show: bool)", "def tl_drop(self, is_up: bool)")
rep("self.tl_drop(True, show_tl)", "self.tl_drop(True)")
rep("self.tl_drop(False, show_tl)", "self.tl_drop(False)")
rep("def zone_caption(self, z: Zone, zone_tests: int)", "def zone_caption(self, z: Zone)")
rep("self.zone_caption(z, zone_tests)", "self.zone_caption(z)")
rep("tf_sec: float, zone_tests: int, show_poi: bool", "tf_sec: float, show_poi: bool")
rep("tf_sec, zone_tests, show_poi and htf_live", "tf_sec, show_poi and htf_live")

# ---------------------------------------------------------------- one object for the empty markers of a non-closed bar
i, j = s.index("        if (not self.is_closed_bar) or bi < 25:\n"), s.index("        self.n_dr = 0\n        # ------------------------------------------------------------ MODULE 2/3\n")
head = s[i:j]
if head.count('plot.Marker(math.nan)') != 14:
    sys.exit('early return changed')
s = s[:i] + head.replace('plot.Marker(math.nan)', 'nm').replace(":\n", ":\n            nm = plot.Marker(math.nan)\n", 1) + s[j:]

# ---------------------------------------------------------------- session lines: one method for the high and the low half
for hl, te in (('hi', 'te'), ('lo', 'tl')):
    rep(f"                        {te} = self.s_{hl}_end_t[s] if self.s_{hl}_end_t[s] > 0 else t\n"
        f"                        self.s_{hl}_ln[s].point_b = AbsolutePosition({te}, self.s_{hl}_lvl[s])\n"
        f"                        self.s_{hl}_ln[s].line_style = line_style.DASHED if self.s_{hl}_end_t[s] > 0 else line_style.SOLID\n"
        f"                        self.chart.draw(self.s_{hl}_ln[s])\n"
        f"                        self.n_dr += 1\n",
        f"                        self.ses_line(self.s_{hl}_ln[s], self.s_{hl}_end_t[s], self.s_{hl}_lvl[s], t)\n")
rep("    def ses_tag(self, ",
    "    def ses_line(self, ln: LineSegment, end: float, lvl: float, t: float) -> None:\n"
    "        ln.point_b = AbsolutePosition(end if end > 0 else t, lvl)\n"
    "        ln.line_style = line_style.DASHED if end > 0 else line_style.SOLID\n"
    "        self.chart.draw(ln)\n"
    "        self.n_dr += 1\n\n"
    "    def ses_tag(self, ")

# ---------------------------------------------------------------- draw / erase + count in one typed method per object type
LINE = r'(?:ln2?|self\.(?:eq[hl]_lns|s_(?:hi|lo)_ln|tl_up_ln|tl_dn_ln|tl_old|hs_ln|nx_ln))'
RECT = r'(?:rx|bx|self\.(?:[bs]fx|zbx|dt_bx|hs_bx|hp_bx))'
TEXT = r'(?:lb|sw|nl|zlab|self\.(?:marks|dt_lb|hs_lb|zlb|s_(?:hi|lo)_lb|hp_lb|nx_lb))'
total = len(re.findall(r'self\.chart\.(?:draw|erase)\(', s))
done = 0
for pat, suf in ((LINE, 'l'), (RECT, 'r'), (TEXT, 't')):
    for op, pre in (('draw', 'd'), ('erase', 'e')):
        s, k = re.subn(r'^( +)self\.chart\.' + op + r'\((' + pat + r'(?:\[\w+\])?)\)\n\1self\.n_dr \+= 1$', r'\1self.' + pre + suf + r'(\2)', s, flags=re.M)
        done += k
if total - done != 1:
    sys.exit(f'{total} draw / erase calls, {done} converted (only the dashboard table may stay)')
rep("    # ---- zone registry\n", "".join(
    f"    def {p}{x}(self, o: {ty}) -> None:\n        self.chart.{op}(o)\n        self.n_dr += 1\n\n"
    for x, ty in (('l', 'LineSegment'), ('r', 'Rectangle'), ('t', 'LabelAbs')) for p, op in (('d', 'draw'), ('e', 'erase')))
    + "    # ---- zone registry\n")

rep("        tgt_b = math.nan\n        tgt_s = math.nan\n", "")
rep("                tgt_b = self.dmb_hi\n", "")
rep("                tgt_s = self.dms_lo\n", "")
rep("sl_pad, rr, tgt_b, ", "sl_pad, rr, self.dmb_hi, ")
rep("sl_pad, rr, tgt_s, ", "sl_pad, rr, self.dms_lo, ")

# ---------------------------------------------------------------- repeated expressions -> one local (every later move assigns a NEW position)
def local(fn, nxt, pairs):
    global s
    i = s.index(fn)
    i = s.index('\n', i) + 1
    j = s.index(nxt, i)
    b = s[i:j]
    for name, expr in pairs:
        if re.search(r'\b' + name + r'\b', b) or b.count(expr) < 3:
            sys.exit(f'local {name}: name in use or expression gone')
        b = b.replace(expr, name)
    s = s[:i] + ''.join(f'        {name} = {expr}\n' for name, expr in pairs) + b + s[j:]


local("    def __init__(self, bias_tf, dt_tf):", "    def calc(self, ", [('p0', 'AbsolutePosition(0.0, 0.0)'), ('nan0', 'math.nan')])
local("    def calc(self, ", "    def ny_off(self, ", [('nan0', 'math.nan')])
for hl in ('hi', 'lo'):
    rep(f"        self.s_{hl}_ln[s] = LineSegment(AbsolutePosition(t, self.s_{hl}_lvl[s]), AbsolutePosition(t, self.s_{hl}_lvl[s]), ",
        f"        p_{hl} = AbsolutePosition(t, self.s_{hl}_lvl[s])\n        self.s_{hl}_ln[s] = LineSegment(p_{hl}, p_{hl}, ")
    rep(f"AbsolutePosition(t, self.s_{hl}_lvl[s]), font_size", f"p_{hl}, font_size")
rep("self.bar_index, sn, gi, nm, body, ('▲BUY ' if bull else '▼SELL ') + gd + f' {q}/5' + (' MS' if kind >= 2 else '')))\n",
    "self.bar_index, sn, gi, nm, body, sid))\n")
rep("        self.dt_last = ('▲BUY ' if bull else '▼SELL ') + gd + f' {q}/5' + (' MS' if kind >= 2 else '') + ' open'\n",
    "        self.dt_last = sid + ' open'\n")
rep("        self.dt_fired = True\n", "        self.dt_fired = True\n        sid = ('▲BUY ' if bull else '▼SELL ') + gd + f' {q}/5' + (' MS' if kind >= 2 else '')\n")

DST.write_text(s, encoding='utf-8', newline='\n')
print(f'{DST.name}: {len(s.encode())} bytes, {s.count(chr(10))} lines, {sum(1 for _ in ast.walk(ast.parse(s)))} nodes')
