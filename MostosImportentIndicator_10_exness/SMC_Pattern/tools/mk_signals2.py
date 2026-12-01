"""Pass 2 on SIGNALS: drop dead output (setup notes — Indie has no tooltips), write-only state, comments,
and fold the 27 always-True en_mXX flags. Engine decisions are unchanged."""
import sys, re, ast

p = sys.argv[1]
s = open(p, encoding='utf-8').read()


def rep(old, new, count=1):
    global s
    n = s.count(old)
    if n != count:
        raise SystemExit(f'expected {count} hit(s), got {n}: {old[:90]!r}')
    s = s.replace(old, new)


def cut(start, end, new=''):
    global s
    if s.count(start) != 1:
        raise SystemExit(f'cut start not unique: {start[:80]!r}')
    a = s.find(start)
    b = s.find(end, a)
    if b < 0:
        raise SystemExit(f'cut end not found: {end[:80]!r}')
    s = s[:a] + new + s[b:]


# ---- 1. bid(): keep (is_long, cond, name, sc) — rewrite every call through the AST
tree = ast.parse(s)
lines = s.split('\n')
edits = []
for node in ast.walk(tree):
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == 'bid' and len(node.args) == 5:
        args = ', '.join(ast.get_source_segment(s, a) for a in node.args[:4])
        assert node.lineno == node.end_lineno
        edits.append((node.lineno - 1, node.col_offset, node.end_col_offset, f'self.bid({args})'))
for ln, c0, c1, txt in sorted(edits, reverse=True):
    lines[ln] = lines[ln][:c0] + txt + lines[ln][c1:]
s = '\n'.join(lines)
print('bid calls rewritten:', len(edits))
rep("    def bid(self, is_long: bool, cond: bool, name: str, sc: int, note: str) -> None:", "    def bid(self, is_long: bool, cond: bool, name: str, sc: int) -> None:")
rep("                self.bl_t = note\n", '')
rep("                self.bs_t = note\n", '')
rep("        self.bl_t = ''\n", '', count=2)
rep("        self.bs_t = ''\n", '', count=2)
# f_sig: no note
rep("def f_sig(self, trend_str: str, name: str, tier: int, note: str, is_long: bool,", "def f_sig(self, trend_str: str, name: str, tier: int, is_long: bool,")
rep("self.bl_n, int(self.bl_s / 10), self.bl_t, True,", "self.bl_n, int(self.bl_s / 10), True,")
rep("self.bs_n, int(self.bs_s / 10), self.bs_t, False,", "self.bs_n, int(self.bs_s / 10), False,")
n0 = s.count('\n')
s = re.sub(r"\n[ ]+(g|sig_l|sig_s)\.note = [^\n]*", '', s)
print('note lines removed:', n0 - s.count('\n'))
cut("        m74_note = ''\n", "        # A — price action\n")
# blk>0 branch lost its first line only; make sure "if blk > 0:" still has a body
assert re.search(r"if blk > 0:\n\s+if path_mode == 'STRICT'", s), 'blk body'

# ---- 2. en_mXX (all True) -> one flag. Pine: e = (en or all_on) and not all_off == not all_off
s = re.sub(r"\n        en_m\d\d = True", '', s)
s = re.sub(r"\n        e\d\d = \(\(en_m\d\d or en_a\) and not en_x\)", '', s)
rep("        en_a = set_mode == 'All on' or set_mode == 'Core only'\n        en_x = set_mode == 'All off'\n",
    "        eon = set_mode != 'All off'     # every setup toggle defaults ON (Pine), so only 'All off' changes it\n")
s = re.sub(r"\be(01|02|05|08|09|10|15|33|36|37|39|40|41|42|45|46|51|54|58|62|64|68|69|70|72|73|74)\b", 'eon', s)

# ---- 3. write-only state (fed the CORE panel / structure labels only)
cut("        # panel: last structural event\n", "        # P7b features\n")
rep("        self.ft_in_range = False\n        if self.is_last_bar and self.bars_since_evt >= range_len:\n            self.ft_in_range = (self.hh_n(range_len, 0) - self.ll_n(range_len, 0)) <= atr * range_max\n", '')
rep("        range_len = 20\n        range_max = 3.0\n", '')
rep("            self.break_lo = l\n            self.break_hi = h\n", '')
rep('''        self.st_trend = self.trend
        if self.trend == 'RANGE':
            self.st_move_phase = 'RANGE'
        elif (self.trend == 'BULLISH' and (not isnan(self.cur_high)) and c >= self.cur_high) or (self.trend == 'BEARISH' and (not isnan(self.cur_low)) and c <= self.cur_low):
            self.st_move_phase = 'IMPULSIVE'
        else:
            self.st_move_phase = 'RETRACEMENT'
''', "        self.st_trend = self.trend\n")
for a in ['break_hi', 'break_lo', 'fifty_prev', 'ft_choch_real', 'ft_disp_bear', 'ft_disp_bull', 'ft_in_range',
          'last_evt', 'last_evt_bar', 'last_refresh', 'st_move_phase', 'mv_body_eff', 'leg_px', 'bl_t', 'bs_t',
          'ft_new_ob_hp', 'ft_new_prop', 'ft_htf_manip_bull', 'ft_htf_manip_bear']:
    # drop the plain one-line assignments `self.X = ...` (all of them are write-only here)
    s = re.sub(r"\n[ ]+self\." + a + r"(: [^=\n]+)? = [^\n]*", '', s)
# statements that only assigned write-only attrs may leave an empty block: check below via ast

# ---- 4. comments inside the class (keep the file header block)
head_end = s.find('import math')
body = s[head_end:]
body = re.sub(r"\n[ ]*# [^\n]*", '', body)
body = re.sub(r"\n[ ]*#\n", '\n', body)
s = s[:head_end] + body

# empty-block guard
try:
    ast.parse(s)
except SyntaxError as e:
    ctx = s.split('\n')[max(0, e.lineno - 4):e.lineno + 1]
    raise SystemExit(f'syntax error after pass 2 line {e.lineno}: {e.msg}\n' + '\n'.join(ctx))
open(p, 'w', encoding='utf-8', newline='\n').write(s)
print('ok', s.count('\n'), 'lines', len(s.encode('utf-8')), 'bytes')
