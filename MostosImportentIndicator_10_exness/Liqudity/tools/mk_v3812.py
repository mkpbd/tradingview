"""v3.8.12 = v3.8.11 + VWAP line (own state, read by nothing else: signals do not change).
- VWAP of HLC3 x volume, anchored per day (00:00 UTC, same day as PDH / PDL) or week (Monday); closed bars only
- colour = @param.color; width = @param.int 1-4. @plot.line has a fixed width, so there is one plot per width and only
  the chosen one gets values. Plots cost no drawing changes (limit 100)
- a bar without volume counts as 1; the first bar of a period is left empty so two periods are not joined by a line
usage: python -X utf8 mk_v3812.py   (reads liqudity_trap_trading.v3.8.11.py, writes liqudity_trap_trading.v3.8.12.py)
then:  python -X utf8 mk_compact.py ../liqudity_trap_trading.v3.8.12.py"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
SRC = HERE / 'liqudity_trap_trading.v3.8.11.py'
DST = HERE / 'liqudity_trap_trading.v3.8.12.py'
s = SRC.read_text(encoding='utf-8')


def rep(o, n, c=1):
    global s
    k = s.count(o)
    if k != c:
        sys.exit(f'anchor found {k}x (want {c}): {o[:90]!r}')
    s = s.replace(o, n)


# ---------------------------------------------------------------- version
rep("# Liquidity + S/D + Price Action v3.8.11  —  Exness Terminal (Indie) port, PHASE 1\n",
    "# Liquidity + S/D + Price Action v3.8.12  —  Exness Terminal (Indie) port, PHASE 1\n"
    "# v3.8.12 (2027-01-02): VWAP line (day / week anchor, colour and width in the settings). Same signals\n")
rep("@indicator('LQ-SD-PA v3.8.11 EXNESS P1', overlay_main_pane=True)", "@indicator('LQ-SD-PA v3.8.12 EXNESS P1', overlay_main_pane=True)")
rep("TableCell('LQ-SD-PA v3.8.11', text_color", "TableCell('LQ-SD-PA v3.8.12', text_color")

# ---------------------------------------------------------------- params (appended LAST = last calc arguments)
rep("20 rows (raise if lower rows are cut off)')\n",
    "20 rows (raise if lower rows are cut off)')\n"
    "@param.bool('vw_on', default=True, title='[VWAP] Show VWAP')\n"
    "@param.str('vw_anchor', default='Day', options=['Day', 'Week'], title='[VWAP] Restart every')\n"
    "@param.color('vw_color', default=color.rgba(255, 214, 0, 1.0), title='[VWAP] Line colour')\n"
    "@param.int('vw_width', default=2, min=1, max=4, title='[VWAP] Line width (1-4)')\n")
rep("zone_clear, dt_min_q, dash_h):\n", "zone_clear, dt_min_q, dash_h, vw_on, vw_anchor, vw_color, vw_width):\n")

# ---------------------------------------------------------------- plots: appended LAST, one per width, in both returns
rep("class Main(MainContext):\n",
    "".join(f"@plot.line('vw{w}', title='VWAP (width {w})', color=color.rgba(255, 214, 0, 1.0), line_width={w})\n" for w in (1, 2, 3, 4))
    + "class Main(MainContext):\n")
i, j = s.index("    def calc(self, "), s.index("    def ny_off(self, ")
body, n_ret = re.subn(r"^( +return (?:res_out, sup_out, ).*)$",
                      r"\1, plot.Line(self.vwap_w(1), color=vw_color), plot.Line(self.vwap_w(2), color=vw_color), "
                      r"plot.Line(self.vwap_w(3), color=vw_color), plot.Line(self.vwap_w(4), color=vw_color)", s[i:j], flags=re.M)
if n_ret != 2:
    sys.exit(f'{n_ret} calc returns found (want 2)')
s = s[:i] + body + s[j:]

# ---------------------------------------------------------------- state + update
rep("        # session tags\n",
    "        # VWAP (own state): period id, sum price x volume, sum volume, value shown, width shown (0 = off)\n"
    "        self.vw_id = -1\n        self.vw_pv = 0.0\n        self.vw_v = 0.0\n        self.o_vw = math.nan\n        self.vw_w = 0\n"
    "        # session tags\n")
rep("        self.lf = lbl_font\n", "        self.lf = lbl_font\n        self.vw_w = vw_width if vw_on else 0\n")
rep("        week_id = (day_id + 3) // 7\n",
    "        week_id = (day_id + 3) // 7\n        self.vwap_step(day_id if vw_anchor == 'Day' else week_id, (h + l + c) / 3.0, self.volume[0])\n")
rep("    def ny_off(self, ",
    "    # ---- VWAP\n"
    "    def vwap_step(self, pid: int, p: float, v: float) -> None:\n"
    "        vol = v\n"
    "        if isnan(vol) or vol <= 0.0:\n"
    "            vol = 1.0\n"
    "        first = pid != self.vw_id\n"
    "        if first:\n"
    "            self.vw_id = pid\n"
    "            self.vw_pv = 0.0\n"
    "            self.vw_v = 0.0\n"
    "        self.vw_pv += p * vol\n"
    "        self.vw_v += vol\n"
    "        self.o_vw = math.nan if first else self.vw_pv / self.vw_v\n\n"
    "    def vwap_w(self, w: int) -> float:\n"
    "        if w == self.vw_w:\n"
    "            return self.o_vw\n"
    "        return math.nan\n\n"
    "    def ny_off(self, ")

DST.write_text(s, encoding='utf-8', newline='\n')
print(f'{DST.name}: {len(s.encode())} bytes, {s.count(chr(10))} lines')
