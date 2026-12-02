"""ICT Unicorn full model visual (CORE-11, new file v8.5.5). Needs CORE-10 (mk_unicorn_sig.py).
Per Unicorn, on top of the gold overlap box: sweep mark (x SSL / x BSL at the leg extreme), the breaker
box (OB from its bar to the break close, dashed), the displacement FVG box, the leg line (sweep -> break)
and the CE 50% line (dotted, extends right, cut when the zone dies). Param 'ICT Unicorn: full model'.
usage: python mk_unicorn_full.py CORE-10.py OUT.py"""
import sys, ast

s = open(sys.argv[1], encoding='utf-8').read()


def rep(o, n, c=1):
    global s
    k = s.count(o)
    assert k == c, (o[:90], k)
    s = s.replace(o, n)


rep("# BUILD SMC-v8.5.4-EXNESS-CORE-10 (", "# BUILD SMC-v8.5.5-EXNESS-CORE-11 (")
rep("#  SMC / ICT SUITE v8.5.4  —  Exness Terminal (Indie) port\n",
    "#  SMC / ICT SUITE v8.5.5  —  Exness Terminal (Indie) port  (v8.5.5 = v8.5.4 + ICT Unicorn full model draw)\n")
# extra geometry carried from the breaker arm to the zone
rep("    ext: float\n    sig: bool\n\n\n@dataclass\nclass UniP:\n    top: float\n    bottom: float\n    bull: bool\n    sw: int\n    brk: int\n    ext: float\n",
    "    ext: float\n    sig: bool\n    sw: int\n    brk: int\n    kt: float\n    kb: float\n    ki: int\n    ft: float\n    fb: float\n\n\n"
    "@dataclass\nclass UniP:\n    top: float\n    bottom: float\n    bull: bool\n    sw: int\n    brk: int\n    ext: float\n    ki: int\n")
rep("@param.str('uni_entry', default='Close confirm', options=['Close confirm', 'Limit @ CE (50%)'], title='ICT Unicorn entry')\n",
    "@param.str('uni_entry', default='Close confirm', options=['Close confirm', 'Limit @ CE (50%)'], title='ICT Unicorn entry')\n"
    "@param.bool('uni_full', default=True, title='ICT Unicorn: full model draw (sweep ✕, breaker, FVG, leg, CE 50% line)')\n")
rep("tl_anchor, uni_win, uni_sig, uni_entry, htf_mode,", "tl_anchor, uni_win, uni_sig, uni_entry, uni_full, htf_mode,")
rep("        self.uni_lb: list[LabelAbs] = []\n",
    "        self.uni_lb: list[LabelAbs] = []\n"
    "        self.uni_full = True\n"
    "        self.uni_kx: list[Rectangle] = []\n"
    "        self.uni_fx: list[Rectangle] = []\n"
    "        self.uni_sw: list[LabelAbs] = []\n"
    "        self.uni_lg: list[LineSegment] = []\n"
    "        self.uni_ce: list[LineSegment] = []\n")
rep("        self.uni_sig_on = d_uni and uni_sig\n",
    "        self.uni_sig_on = d_uni and uni_sig\n        self.uni_full = d_uni and uni_full\n")
rep("self.ll_n(n, 0) if bull else self.hh_n(n, 0)))\n",
    "self.ll_n(n, 0) if bull else self.hh_n(n, 0), z.idx))\n")
# remember the winning FVG's own box
rep("            b_i = 0\n            for g in self.fvgs:",
    "            b_i = 0\n            g_t = math.nan\n            g_b = math.nan\n            for g in self.fvgs:")
rep("                    b_i = g.idx\n",
    "                    b_i = g.idx\n                    g_t = g.top\n                    g_b = g.bottom\n")
rep("                self.uni_add(Uni(b_t, b_b, q.bull, b_i, bi, False, False, 0, q.ext, False))\n",
    "                self.uni_add(Uni(b_t, b_b, q.bull, b_i, bi, False, False, 0, q.ext, False, q.sw, q.brk, q.top, q.bottom, q.ki, g_t, g_b))\n")
# create + draw the model parts
rep("        self.unis.append(u)\n        self.uni_bx.append(rx)\n        self.uni_lb.append(lb)\n",
    '''        self.unis.append(u)
        self.uni_bx.append(rx)
        self.uni_lb.append(lb)
        # full model: breaker (OB -> break close), displacement FVG, sweep mark, leg, CE 50%
        t_b = self.bt(u.brk)
        kx = Rectangle(AbsolutePosition(self.bt(u.ki), u.kt), AbsolutePosition(t_b, u.kb), line_color=ca(col, 35), bg_color=ca(col, 92))
        kx.line_style = line_style.DASHED
        fc = self.c_bull if u.bull else self.c_bear
        fx = Rectangle(AbsolutePosition(self.bt(u.idx - 1), u.ft), AbsolutePosition(self.bt(u.born), u.fb), line_color=ca(fc, 40), bg_color=ca(fc, 85))
        fx.line_style = line_style.DOTTED
        t_s = self.bt(u.sw)
        sw = LabelAbs('✕ SSL' if u.bull else '✕ BSL', AbsolutePosition(t_s, u.ext), font_size=self.zf, text_color=col, bg_color=color.TRANSPARENT, callout_position=callout_position.BOTTOM_RIGHT if u.bull else callout_position.TOP_RIGHT)
        lg = LineSegment(AbsolutePosition(t_s, u.ext), AbsolutePosition(t_b, u.kt if u.bull else u.kb), color=ca(col, 30), line_style=line_style.DOTTED, line_width=1)
        ce = (u.top + u.bottom) * 0.5
        cl = LineSegment(AbsolutePosition(self.bt(u.idx), ce), AbsolutePosition(self.t_far, ce), color=ca(col, 25), line_style=line_style.DOTTED, line_width=1)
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
''')
rep("        self.unis.pop(i)\n        self.uni_bx.pop(i)\n        self.uni_lb.pop(i)\n",
    '''        if self.uni_full and self.live:
            if self.ok_e():
                self.chart.erase(self.uni_kx[i])
            if self.ok_e():
                self.chart.erase(self.uni_fx[i])
            if self.ok_e():
                self.chart.erase(self.uni_sw[i])
            if self.ok_e():
                self.chart.erase(self.uni_lg[i])
            if self.ok_e():
                self.chart.erase(self.uni_ce[i])
        self.unis.pop(i)
        self.uni_bx.pop(i)
        self.uni_lb.pop(i)
        self.uni_kx.pop(i)
        self.uni_fx.pop(i)
        self.uni_sw.pop(i)
        self.uni_lg.pop(i)
        self.uni_ce.pop(i)
''')
# dead zone: cut the CE line where the zone died
rep("                lb.text_color = self.c_inv\n",
    '''                lb.text_color = self.c_inv
                cl = self.uni_ce[i]
                cl.point_b = AbsolutePosition(self.t_now, (u.top + u.bottom) * 0.5)
                if self.uni_full and self.live and self.ok_d():
                    self.chart.draw(cl)
''')
ast.parse(s)
open(sys.argv[2], 'w', encoding='utf-8', newline='').write(s)
print('ok', len(s.encode('utf-8')))
