"""Indie realtime model (docs): every intrabar update ROLLS BACK the chart to the start of the bar,
so drawings made on ticks vanish; only drawings made on closed-bar calc() calls persist.
=> draw objects when they are created / changed (history included, few changes per bar),
   give live objects a far right end (no extend.right in Indie), panel redrawn on every last-bar call.
usage: python mk_rollback_safe.py CORE.py SIGNALS.py"""
import re, sys, ast


def bump(s):
    return re.sub(r"(# BUILD SMC-v8\.5\.4-EXNESS-\w+-)(\d+)", lambda m: m.group(1) + str(int(m.group(2)) + 1), s, count=1)


def common(rep):
    rep("        self.live = False\n", "        self.live = True     # draw on closed bars as objects change (realtime ticks are rolled back by Indie)\n")
    rep("        if self.n_dr >= 25:\n", "        if self.n_dr >= 85:\n")
    rep("        if self.n_dr >= 40:\n", "        if self.n_dr >= 95:\n")
    rep("Exness allows 100 drawing changes per bar update (table cells may count each, and close + tick may share one update): normal draws stop at 25, rest repainted on later ticks",
        "Exness allows 100 drawing changes per bar update (safety cap; normal closed bars change < 30)")


def patch_core(p):
    s = open(p, encoding='utf-8').read()

    def rep(o, n, c=1):
        nonlocal s
        k = s.count(o)
        assert k == c, (p, o[:80], k)
        s = s.replace(o, n)
    common(rep)
    rep("@param.int('ext_bars', default=12, min=0, max=200, title='Live zones / levels extend N bars right of the last bar')",
        "@param.int('ext_bars', default=1000, min=10, max=5000, title='Live zones / levels / FVG reach N bars to the right (Indie has no extend.right)')")
    rep("        self.t_now = 0.0\n", "        self.t_now = 0.0\n        self.t_far = 0.0\n        self.hi_px = math.nan\n        self.lo_px2 = math.nan\n")
    rep("        self.t_now = t\n", "        self.t_now = t\n        self.t_far = t + float(ext_bars) * self.tf_sec\n")
    # far right ends at creation
    rep("AbsolutePosition(self.t_now, g.bottom), line_color=color.TRANSPARENT", "AbsolutePosition(self.t_far, g.bottom), line_color=color.TRANSPARENT")
    rep("AbsolutePosition(self.t_now, price), color=ca(self.lvl_color(L2), self.line_t)", "AbsolutePosition(self.t_far, price), color=ca(self.lvl_color(L2), self.line_t)")
    rep("self.z_bx.append(Rectangle(AbsolutePosition(self.bt(idx), zt), AbsolutePosition(self.t_now, zbm)))", "self.z_bx.append(Rectangle(AbsolutePosition(self.bt(idx), zt), AbsolutePosition(self.t_far, zbm)))")
    rep("        self.z_bx[i].point_b = AbsolutePosition(self.t_now, z.bottom)\n        self.z_style(i)\n", "        self.z_bx[i].point_b = AbsolutePosition(self.t_far, z.bottom)\n        self.z_style(i)\n")
    rep("        t2 = t + self.tf_sec\n", "        t2 = self.t_far\n")
    # major high / low lines: redraw only when the level changes
    rep("""            if not isnan(self.major_high):
                self.hi_line.point_a = AbsolutePosition(self.bt(self.major_high_idx), self.major_high)
                self.hi_line.point_b = AbsolutePosition(t, self.major_high)
                self.hi_line.color = ca(self.c_bear, 50)
                self.hi_line.line_style = line_style.DASHED
                self.hi_on = True
            if not isnan(self.major_low):
                self.lo_line.point_a = AbsolutePosition(self.bt(self.major_low_idx), self.major_low)
                self.lo_line.point_b = AbsolutePosition(t, self.major_low)
                self.lo_line.color = ca(self.c_bull, 50)
                self.lo_line.line_style = line_style.DASHED
                self.lo_on = True
""", """            if (not isnan(self.major_high)) and self.major_high != self.hi_px:
                self.hi_px = self.major_high
                self.hi_line.point_a = AbsolutePosition(self.bt(self.major_high_idx), self.major_high)
                self.hi_line.point_b = AbsolutePosition(self.t_far, self.major_high)
                self.hi_line.color = ca(self.c_bear, 50)
                self.hi_line.line_style = line_style.DASHED
                self.hi_on = True
                if self.live and self.ok_d():
                    self.chart.draw(self.hi_line)
            if (not isnan(self.major_low)) and self.major_low != self.lo_px2:
                self.lo_px2 = self.major_low
                self.lo_line.point_a = AbsolutePosition(self.bt(self.major_low_idx), self.major_low)
                self.lo_line.point_b = AbsolutePosition(self.t_far, self.major_low)
                self.lo_line.color = ca(self.c_bull, 50)
                self.lo_line.line_style = line_style.DASHED
                self.lo_on = True
                if self.live and self.ok_d():
                    self.chart.draw(self.lo_line)
""")
    # trendlines: far end along the slope; a broken line ends at its last valid point
    rep("            self.tl_sup_ln.point_b = AbsolutePosition(t, tl_s)\n",
        "            self.tl_sup_ln.point_b = AbsolutePosition(self.t_far, tl_s + slope_s * (self.t_far - t) / self.tf_sec)\n")
    rep("            self.tl_res_ln.point_b = AbsolutePosition(t, tl_r)\n",
        "            self.tl_res_ln.point_b = AbsolutePosition(self.t_far, tl_r + slope_r * (self.t_far - t) / self.tf_sec)\n")
    rep("            self.tl_sup_ext = False\n            self.tl_sup_ln.color = ca(self.c_inv, 60)\n",
        "            self.tl_sup_ext = False\n            self.tl_sup_ln.point_b = AbsolutePosition(self.tl_sup_t, self.tl_sup_p)\n            self.tl_sup_ln.color = ca(self.c_inv, 60)\n")
    rep("            self.tl_res_ext = False\n            self.tl_res_ln.color = ca(self.c_inv, 60)\n",
        "            self.tl_res_ext = False\n            self.tl_res_ln.point_b = AbsolutePosition(self.tl_res_t, self.tl_res_p)\n            self.tl_res_ln.color = ca(self.c_inv, 60)\n")
    # live_draw = panel only (every last-bar call: tick drawings are rolled back, so redraw each time)
    a = s.index("    def repaint(self, te: float) -> None:")
    b = s.index("    def prow(self, k: str", a)
    s = s[:a] + """    def live_draw(self, ext_bars: int, d_panel: bool, d_legend: bool, dash_pos: str, dash_w: float, dash_h: float, dash_font: int, grade_ap: int, grade_a: int, pd_deep: float, entry_confirm: str, kl_min: int, ret_bars: int, m74_bars: int) -> None:
        if d_panel:
            self.draw_panel(dash_pos, dash_w, dash_h, dash_font, grade_ap, grade_a, pd_deep, entry_confirm, kl_min)
        if d_legend:
            self.draw_legend(dash_font)

""" + s[b:]
    s = bump(s)
    ast.parse(s)
    open(p, 'w', encoding='utf-8', newline='\n').write(s)
    print(p, s.split('\n')[1][:45])


def patch_sig(p):
    s = open(p, encoding='utf-8').read()

    def rep(o, n, c=1):
        nonlocal s
        k = s.count(o)
        assert k == c, (p, o[:80], k)
        s = s.replace(o, n)
    common(rep)
    rep("class Main(MainContext):\n", "@plot.background(title='(none)', color=color.TRANSPARENT)\nclass Main(MainContext):\n")
    a = s.index("    def repaint(self) -> None:")
    b = s.index("    def prow(self, k: str", a)
    s = s[:a] + """    def live_draw(self, d_panel: bool, dash_pos: str, dash_w: float, dash_h: float, dash_font: int, grade_ap: int, grade_a: int, entry_confirm: str, kl_min: int) -> None:
        if d_panel:
            self.draw_panel(dash_pos, dash_w, dash_h, dash_font, grade_ap, grade_a, entry_confirm, kl_min)

""" + s[b:]
    s = bump(s)
    ast.parse(s)
    open(p, 'w', encoding='utf-8', newline='\n').write(s)
    print(p, s.split('\n')[1][:45])


patch_core(sys.argv[1])
patch_sig(sys.argv[2])
