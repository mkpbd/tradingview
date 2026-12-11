"""ICT Unicorn on a setup timeframe (v8.5.9 / CORE-14, from v8.5.7 CORE-13).
Setup TF = HTF (suite HTF pairing: 1m->15m, 3m->30m, 5m->1h, 15m->4h, Manual = HTF setting) / Chart / Classic (v8.5.7 rules).
HTF + Chart use the ICT sequence on CLOSED setup-TF candles:
  swing high -> down leg sweeps the swing low that formed before it -> setup-TF CLOSE above the swing high (MSS,
  optional displacement body) -> breaker = last up-close candle at the swing high -> bullish FVG of the rally leg
  -> Unicorn = breaker ∩ FVG (bearish mirrored).
Entry stays on the chart TF (existing 'ICT Unicorn entry': Close confirm / Limit @ CE). Zone dies on a setup-TF close
through it, a chart close beyond the sweep extreme, or after 'life' setup-TF bars.
usage: python -X utf8 mk_unicorn_htf.py SMC_v8.5.7_EXNESS_CORE.py SMC_v8.5.9_EXNESS_CORE.py"""
import sys, ast

s = open(sys.argv[1], encoding='utf-8').read()


def rep(o, n, c=1):
    global s
    k = s.count(o)
    assert k == c, (o[:90], k)
    s = s.replace(o, n)


rep("# BUILD SMC-v8.5.7-EXNESS-CORE-13 (", "# BUILD SMC-v8.5.9-EXNESS-CORE-14 (")
rep("#  v8.5.7 = + ICT+ : Reclaimed Block / Hidden CHoCH / CISD setups, confluence filters, signal modes, alert markers)\n",
    "#  v8.5.7 = + ICT+ : Reclaimed Block / Hidden CHoCH / CISD setups, confluence filters, signal modes, alert markers;\n"
    "#  v8.5.9 = ICT Unicorn on a setup timeframe (HTF / Chart / Classic), entry on the chart timeframe)\n")
rep("@indicator('SMC v8.5.7 CORE EXNESS', overlay_main_pane=True)", "@indicator('SMC v8.5.9 CORE EXNESS', overlay_main_pane=True)")

rep("\n\n@dataclass\nclass IxS:", '''


@dataclass
class UxS:
    p: float       # swing price (setup TF)
    i: int         # setup-bar number
    broken: bool


@dataclass
class UxP:
    bull: bool     # pending Unicorn: MSS seen, waiting for the FVG of the leg (2 setup bars)
    kt: float      # breaker candle high / low
    kb: float
    tk: float      # breaker candle open time
    ts: float      # sweep candle open time
    tm: float      # MSS candle open time
    ext: float     # sweep extreme
    lvl: float     # swing level broken by the MSS close
    i_sw: int      # setup-bar number of the sweep extreme
    i_ms: int      # setup-bar number of the MSS close


@dataclass
class IxS:''')

# ---------------------------------------------------------------- params (appended LAST = calc signature order)
P = [
    "@param.str('uni_tf', default='HTF', options=['HTF', 'Chart', 'Classic'], title='ICT Unicorn: setup timeframe (HTF = suite HTF pairing 1m>15m 5m>1h 15m>4h or Manual · Chart · Classic = v8.5.7 rules)')",
    "@param.int('uni_piv', default=2, min=1, max=10, title='ICT Unicorn: swing pivot = setup-TF bars each side')",
    "@param.int('uni_life', default=30, min=3, max=300, title='ICT Unicorn: zone life in setup-TF bars (entry window too)')",
    "@param.float('uni_minsz', default=0.25, min=0.0, max=3.0, step=0.05, title='ICT Unicorn: min overlap height x setup-TF ATR')",
    "@param.bool('uni_disp', default=True, title='ICT Unicorn: MSS candle must be a displacement (body >= 50% of its range)')",
]
NAMES = ['uni_tf', 'uni_piv', 'uni_life', 'uni_minsz', 'uni_disp']
rep("@param.bool('ix_alert', default=True, title='[ICT+] Alert outputs (10 hidden markers)')\n",
    "@param.bool('ix_alert', default=True, title='[ICT+] Alert outputs (10 hidden markers)')\n" + '\n'.join(P) + '\n')
rep("ix_lbl, ix_lines, ix_alert):", "ix_lbl, ix_lines, ix_alert, " + ', '.join(NAMES) + "):")

# ---------------------------------------------------------------- state
rep("        # ---- ICT+ (Reclaimed Block / Hidden CHoCH / CISD)\n", '''        # ---- ICT Unicorn on a setup timeframe (v8.5.9)
        self.uni_mode = 0          # 0 Classic (v8.5.7) · 1 HTF · 2 Chart
        self.uni_tfl = ''
        self.uni_lf = 30
        self.uni_swin = 100
        self.ux_o: list[float] = []
        self.ux_h: list[float] = []
        self.ux_l: list[float] = []
        self.ux_c: list[float] = []
        self.ux_t: list[float] = []
        self.ux_n = 0
        self.ux_t_cur = 0.0
        self.ux_new = False
        self.ux_cl = math.nan
        self.ux_sh: list[UxS] = []
        self.ux_sl: list[UxS] = []
        self.ux_p: list[UxP] = []
        # ---- ICT+ (Reclaimed Block / Hidden CHoCH / CISD)
''')
rep("        self.uni_full = d_uni and uni_full\n",
    "        self.uni_full = d_uni and uni_full\n"
    "        self.uni_mode = 0 if uni_tf == 'Classic' else (1 if uni_tf == 'HTF' else 2)\n")

# ---------------------------------------------------------------- call: setup-TF engine before the zone lifecycle
rep("        if d_uni:\n            self.f_uni()\n",
    "        if d_uni and self.uni_mode != 0:\n            self.f_ux(new_htf, hm, uni_piv, uni_life, uni_minsz, uni_disp, t)\n"
    "        if d_uni:\n            self.f_uni()\n")
# Classic arming only in Classic mode
rep("        bi = self.bar_index\n        sw = self.swept_low_bar if bull else self.swept_high_bar\n",
    "        if self.uni_mode != 0:\n            return\n        bi = self.bar_index\n        sw = self.swept_low_bar if bull else self.swept_high_bar\n")
rep("        return ('UNICORN▲' if u.bull else 'UNICORN▼') + (' tapped'", "        return ('UNICORN▲' if u.bull else 'UNICORN▼') + self.uni_tfl + (' tapped'")
# lifecycle: setup-TF invalidation
rep("            if (u.bull and c < u.bottom) or ((not u.bull) and c > u.top):\n                u.dead = True\n", '''            kill = (u.bull and c < u.bottom) or ((not u.bull) and c > u.top)
            if self.uni_mode != 0:
                # setup-TF rules: dies on a setup-TF CLOSE through the zone, a chart close beyond the sweep, or old age
                kill = (self.ux_new and ((u.bull and self.ux_cl < u.bottom) or ((not u.bull) and self.ux_cl > u.top))) or (u.bull and c < u.ext) or ((not u.bull) and c > u.ext) or self.ux_n - u.ki > self.uni_lf
            if kill:
                u.dead = True
''')
rep("            if u.dead or u.sig or u.born >= bi or bi - u.born > 100:", "            if u.dead or u.sig or u.born >= bi or bi - u.born > self.uni_swin:")

MOD = '''
    # =========================================================================
    # ICT Unicorn on a setup timeframe (v8.5.9): HTF candles (suite pairing) or chart bars, closed candles only
    # =========================================================================
    def ux_push(self, o: float, h: float, l: float, c: float, t0: float) -> None:
        self.ux_o.append(o)
        self.ux_h.append(h)
        self.ux_l.append(l)
        self.ux_c.append(c)
        self.ux_t.append(t0)
        self.ux_n += 1
        if len(self.ux_c) > 150:
            self.ux_o.pop(0)
            self.ux_h.pop(0)
            self.ux_l.pop(0)
            self.ux_c.pop(0)
            self.ux_t.pop(0)

    def f_ux(self, new_htf: bool, hm: int, piv: int, life: int, minsz: float, disp: bool, t: float) -> None:
        sec = float(hm) * 60.0 if self.uni_mode == 1 else self.tf_sec
        self.uni_lf = life
        self.uni_swin = max(int(float(life) * sec / self.tf_sec), 20)
        self.uni_tfl = ''
        if self.uni_mode == 1:
            self.uni_tfl = ' ' + (str(hm) + 'm' if hm < 60 else (str(int(hm / 60)) + 'h' if hm < 1440 else self.htf_lbl))
        self.ux_new = False
        if self.ux_t_cur == 0.0:
            self.ux_t_cur = t
        if self.uni_mode == 1:
            nh = len(self.hh_c)
            if (not new_htf) or nh < 1:
                return
            self.ux_push(self.hh_o[nh - 1], self.hh_h[nh - 1], self.hh_l[nh - 1], self.hh_c[nh - 1], self.ux_t_cur)
            self.ux_t_cur = t
        else:
            self.ux_push(self.open[0], self.high[0], self.low[0], self.close[0], t)
        self.ux_new = True
        n = len(self.ux_c)
        k = n - 1
        base = self.ux_n - n
        self.ux_cl = self.ux_c[k]
        # setup-TF ATR (mean range of the last 14 setup candles)
        satr = 0.0
        na = min(n, 14)
        for q in range(n - na, n):
            satr += self.ux_h[q] - self.ux_l[q]
        satr = satr / float(na)
        # confirmed swings (pivot `piv` setup candles each side)
        j = k - piv
        if j >= piv:
            ph = True
            pl = True
            for q2 in range(j - piv, j + piv + 1):
                if q2 != j:
                    if self.ux_h[q2] >= self.ux_h[j]:
                        ph = False
                    if self.ux_l[q2] <= self.ux_l[j]:
                        pl = False
            if ph:
                self.ux_sh.append(UxS(self.ux_h[j], base + j, False))
                if len(self.ux_sh) > 12:
                    self.ux_sh.pop(0)
            if pl:
                self.ux_sl.append(UxS(self.ux_l[j], base + j, False))
                if len(self.ux_sl) > 12:
                    self.ux_sl.pop(0)
        # MSS: setup-TF CLOSE through the newest unbroken swing (older swings it also clears are spent)
        rg = self.ux_h[k] - self.ux_l[k]
        body_ok = (not disp) or (rg > 0 and abs(self.ux_c[k] - self.ux_o[k]) >= 0.5 * rg)
        sel = -1
        for i in range(len(self.ux_sh) - 1, -1, -1):
            if (not self.ux_sh[i].broken) and self.ux_c[k] > self.ux_sh[i].p:
                self.ux_sh[i].broken = True
                if sel < 0:
                    sel = i
        if sel >= 0 and body_ok and self.ux_c[k] > self.ux_o[k]:
            self.ux_mss(True, self.ux_sh[sel].p, self.ux_sh[sel].i, base, k)
        sel2 = -1
        for i2 in range(len(self.ux_sl) - 1, -1, -1):
            if (not self.ux_sl[i2].broken) and self.ux_c[k] < self.ux_sl[i2].p:
                self.ux_sl[i2].broken = True
                if sel2 < 0:
                    sel2 = i2
        if sel2 >= 0 and body_ok and self.ux_c[k] < self.ux_o[k]:
            self.ux_mss(False, self.ux_sl[sel2].p, self.ux_sl[sel2].i, base, k)
        # pending: FVG of the leg (first candle at / after the sweep) overlapping the breaker
        for pi in range(len(self.ux_p) - 1, -1, -1):
            p = self.ux_p[pi]
            a0 = max(p.i_sw - base, 0)
            best = 0.0
            b_t = math.nan
            b_b = math.nan
            g_t = math.nan
            g_b = math.nan
            jf = -1
            for j2 in range(a0 + 2, n):
                gt = math.nan
                gb = math.nan
                if p.bull and self.ux_l[j2] > self.ux_h[j2 - 2]:
                    gt = self.ux_l[j2]
                    gb = self.ux_h[j2 - 2]
                if (not p.bull) and self.ux_h[j2] < self.ux_l[j2 - 2]:
                    gt = self.ux_l[j2 - 2]
                    gb = self.ux_h[j2]
                if not isnan(gt):
                    ot = min(p.kt, gt)
                    ob = max(p.kb, gb)
                    if ot - ob > best:
                        best = ot - ob
                        b_t = ot
                        b_b = ob
                        g_t = gt
                        g_b = gb
                        jf = j2
            if jf >= 0 and best >= minsz * satr:
                bi = self.bar_index
                u = Uni(b_t, b_b, p.bull, bi, bi, False, False, 0, p.ext, False, bi, bi, p.kt, p.kb, self.ux_n, g_t, g_b)
                self.uni_add_t(u, p.tk, p.tm + sec, self.ux_t[jf - 2], self.ux_t[jf] + sec, self.ux_t[jf - 1], p.ts, p.tm + sec, p.lvl)
                self.ux_p.pop(pi)
            elif self.ux_n - 1 - p.i_ms >= 2:
                self.ux_p.pop(pi)

    def ux_mss(self, bull: bool, lvl: float, si: int, base: int, k: int) -> None:
        iH = si - base
        if iH < 0 or iH >= k - 1:
            return
        # sweep extreme of the leg between the swing and the MSS candle
        iL = iH + 1
        for q in range(iH + 1, k):
            if (bull and self.ux_l[q] < self.ux_l[iL]) or ((not bull) and self.ux_h[q] > self.ux_h[iL]):
                iL = q
        ext = self.ux_l[iL] if bull else self.ux_h[iL]
        if k - iL > self.uni_win:
            return
        # liquidity: the leg must run the newest opposite swing that formed before the swing
        pr = math.nan
        if bull:
            for i in range(len(self.ux_sl) - 1, -1, -1):
                if isnan(pr) and self.ux_sl[i].i < si:
                    pr = self.ux_sl[i].p
        else:
            for i2 in range(len(self.ux_sh) - 1, -1, -1):
                if isnan(pr) and self.ux_sh[i2].i < si:
                    pr = self.ux_sh[i2].p
        if isnan(pr) or (bull and ext >= pr) or ((not bull) and ext <= pr):
            return
        # breaker = last up-close (bull) / down-close (bear) candle at or just before the swing
        jb = -1
        for q2 in range(iH, max(iH - 5, -1), -1):
            if jb < 0 and ((bull and self.ux_c[q2] > self.ux_o[q2]) or ((not bull) and self.ux_c[q2] < self.ux_o[q2])):
                jb = q2
        if jb < 0:
            jb = iH
        self.ux_p.append(UxP(bull, self.ux_h[jb], self.ux_l[jb], self.ux_t[jb], self.ux_t[iL], self.ux_t[k], ext, lvl, base + iL, base + k))

    def uni_add_t(self, u: Uni, tk0: float, tk1: float, tf0: float, tf1: float, tz: float, ts: float, tm: float, lvl: float) -> None:
        # same objects as uni_add, positioned by setup-TF candle times
        col = self.c_uni
        rx = Rectangle(AbsolutePosition(tz, u.top), AbsolutePosition(self.t_far, u.bottom), line_color=ca(col, 20), bg_color=ca(col, max(self.box_t - 15, 0)))
        rx.line_width = 2
        lb = LabelAbs(self.uni_cap(u), AbsolutePosition(tz, u.top), font_size=self.zf, text_color=col, bg_color=color.TRANSPARENT, callout_position=self.cap_cp)
        if self.live and self.ok_d():
            self.chart.draw(rx)
        if self.live and self.ok_d():
            self.chart.draw(lb)
        self.unis.append(u)
        self.uni_bx.append(rx)
        self.uni_lb.append(lb)
        kx = Rectangle(AbsolutePosition(tk0, u.kt), AbsolutePosition(tk1, u.kb), line_color=ca(col, 35), bg_color=ca(col, 92))
        kx.line_style = line_style.DASHED
        fc = self.c_bull if u.bull else self.c_bear
        fx = Rectangle(AbsolutePosition(tf0, u.ft), AbsolutePosition(tf1, u.fb), line_color=ca(fc, 40), bg_color=ca(fc, 85))
        fx.line_style = line_style.DOTTED
        sw = LabelAbs('✕ SSL' if u.bull else '✕ BSL', AbsolutePosition(ts, u.ext), font_size=self.zf, text_color=col, bg_color=color.TRANSPARENT, callout_position=callout_position.BOTTOM_RIGHT if u.bull else callout_position.TOP_RIGHT)
        lg = LineSegment(AbsolutePosition(ts, u.ext), AbsolutePosition(tm, lvl), color=ca(col, 30), line_style=line_style.DOTTED, line_width=1)
        ce = (u.top + u.bottom) * 0.5
        cl = LineSegment(AbsolutePosition(tz, ce), AbsolutePosition(self.t_far, ce), color=ca(col, 25), line_style=line_style.DOTTED, line_width=1)
        if self.uni_full and self.live:
            if self.ok_d():
                self.chart.draw(kx)
            if self.ok_d():
                self.chart.draw(fx)
            if self.ok_d():
                self.chart.draw(sw)
            if self.ok_d():
                self.chart.draw(lg)
            if self.ok_d():
                self.chart.draw(cl)
        self.uni_kx.append(kx)
        self.uni_fx.append(fx)
        self.uni_sw.append(sw)
        self.uni_lg.append(lg)
        self.uni_ce.append(cl)
'''
rep("\n    def uni_del(self, i: int) -> None:\n", MOD + "\n    def uni_del(self, i: int) -> None:\n")

rep("                return ('BULL ' if u.bull else 'BEAR ') + px(u.bottom, prec)", "                return ('BULL' if u.bull else 'BEAR') + self.uni_tfl + ' ' + px(u.bottom, prec)")

ast.parse(s)
open(sys.argv[2], 'w', encoding='utf-8', newline='').write(s)
print('ok', len(s.encode('utf-8')))
