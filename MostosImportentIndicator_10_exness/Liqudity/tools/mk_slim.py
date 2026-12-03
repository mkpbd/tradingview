# Step 2 of the v3.8.8 build (run after mk_dual_trap.py, before mk_compact.py):
# removes dead code from liqudity_trap_trading.v3.8.8.py IN PLACE. Behaviour unchanged:
#   unused imports, unused function ny_offset_h, state that is written but never read,
#   and the two identical early returns merged into one.
# Every edit is an exact unique-anchor replacement; the script stops if any anchor is missing.
import sys
from pathlib import Path

P = Path(__file__).resolve().parent.parent / 'liqudity_trap_trading.v3.8.8.py'
s = P.read_text(encoding='utf-8')
if 'SLIM' in s.split('\n')[5]:
    sys.exit('already slimmed')


def rep(old: str, new: str = '') -> None:
    global s
    n = s.count(old)
    if n != 1:
        sys.exit(f'anchor found {n}x: {old[:90]!r}')
    s = s.replace(old, new)


rep("#                      reads existing engine values only, never changes existing signals/trades\n",
    "#                      reads existing engine values only, never changes existing signals/trades\n"
    "#                      SLIM: dead code removed (unused imports/function, write-only state) — same behaviour\n")
# unused imports
rep("MutSeriesF, SeriesF, Var, TimeFrame, Color\n", "MutSeriesF, SeriesF, Var, Color\n")
rep("from indie.drawings import LabelAbs, LabelRel, AbsolutePosition,", "from indie.drawings import LabelAbs, AbsolutePosition,")
# unused function (ny_off() method is the one in use)
i0 = s.index("def ny_offset_h(ts: float) -> int:\n")
i1 = s.index("    return -5\n\n\n", i0) + len("    return -5\n\n\n")
s = s[:i0] + s[i1:]
# write-only state: init lines
for ln in ("        self.nbar = 0\n",
           "        self.atr_hist: list[float] = []\n",
           "        self.atr_raw_hist: list[float] = []\n",
           "        self.last_res_bar = NA\n",
           "        self.last_sup_bar = NA\n",
           "        self.s_hi_t: list[float] = [0.0, 0.0, 0.0]\n",
           "        self.close_hist: list[float] = []\n",
           "        self.nb_top_prev = math.nan\n",
           "        self.ns_bot_prev = math.nan\n",
           "        self.cnt_exp = 0\n",
           "        self.cnt_untracked = 0\n",
           "        self.sum_r = 0.0\n",
           "        self.pd_drawn = False\n",
           "        self.tl_up_live = False\n",
           "        self.tl_dn_live = False\n",
           "        self.d_ses = ''\n",
           "        self.d_adr = math.nan\n"):
    rep(ln)
# write-only state: store sites
rep("            self.last_res_bar = bi - piv_len\n")
rep("            self.last_sup_bar = bi - piv_len\n")
rep("                self.tl_up_live = True\n")
rep("                self.tl_dn_live = True\n")
rep("                    self.sum_r -= 1.0\n")
rep("                        self.sum_r += abs(self.trd_tp2 - self.trd_entry) / max(abs(self.trd_tp1 - self.trd_entry), tick)\n")
rep("                    self.sum_r += abs(self.trd_tp3 - self.trd_entry) / max(abs(self.trd_tp1 - self.trd_entry), tick)\n")
rep("            self.cnt_exp += 1\n            self.trd_dir = 0\n", "            self.trd_dir = 0\n")
rep("            filled = False\n")
rep("                    filled = True\n            if not filled:\n                self.cnt_untracked += 1\n", "")
rep("            else:\n                self.cnt_untracked += 1\n            # ---- MODULE 20", "            # ---- MODULE 20")
rep("        self.d_ses = ('SB ' + sb_win_txt(sb_ctx_win)) if sb_ctx else ('London' if in_lon else ('NY' if in_ny else ('Asia' if in_asia else 'off-session')))\n")
rep("        self.d_adr = day_rng / adr if ((not isnan(adr)) and adr > 0) else math.nan\n")
# one early return instead of two identical ones
RET = ("            return res_out, sup_out, self.o_plo, self.o_phi, self.o_pdh, self.o_pdl, self.o_pwh, self.o_pwl, plot.Marker(math.nan), plot.Marker(math.nan), "
       "plot.Background(color.TRANSPARENT), plot.Background(color.TRANSPARENT), plot.Marker(math.nan), plot.Marker(math.nan), plot.Marker(math.nan), plot.Marker(math.nan)\n")
rep("        if not self.is_closed_bar:\n" + RET + "        bi = self.bar_index\n        avail = bi + 1\n        if bi < 25:\n" + RET,
    "        bi = self.bar_index\n        avail = bi + 1\n        if (not self.is_closed_bar) or bi < 25:\n" + RET)

P.write_text(s, encoding='utf-8', newline='\n')
print(f'{P.name}: {len(s.encode())} bytes, {s.count(chr(10))} lines')
