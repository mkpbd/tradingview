"""Exness Indie: 'exceeded the limit 100 of drawing changes per bar update'.
Adds a per-update draw budget + an incremental repaint job to CORE and SIGNALS.
usage: python mk_draw_budget.py CORE.py SIGNALS.py"""
import re, sys, ast

CORE_REPAINT = '''    def ok_d(self) -> bool:
        # Exness allows 100 drawing changes per bar update: normal draws stop at 80 (rest repainted later)
        if self.n_dr >= 80:
            self.dirty = True
            return False
        self.n_dr += 1
        return True

    def ok_e(self) -> bool:
        # erases / panel keep the last headroom (hard stop 97)
        if self.n_dr >= 97:
            return False
        self.n_dr += 1
        return True

    def repaint(self, te: float) -> None:
        # incremental repaint of every live object (newest first), max ~80 changes per update;
        # the job continues on the next update (tick / bar) until done
        n1 = len(self.zones)
        n2 = n1 + len(self.lv)
        n3 = n2 + len(self.fvgs)
        n4 = n3 + len(self.labs)
        n5 = n4 + len(self.lns)
        n6 = n5 + len(self.trade_lns)
        n7 = n6 + len(self.h_lns)
        total = n7 + 1
        i = self.rp_i
        while i < total and self.n_dr < 76:
            if i < n1:
                k = n1 - 1 - i
                z = self.zones[k]
                if z.has_bx:
                    if not z.broken:
                        self.z_bx[k].point_b = AbsolutePosition(te, z.bottom)
                    self.chart.draw(self.z_bx[k])
                    self.chart.draw(self.z_cap[k])
                    self.n_dr += 2
            elif i < n2:
                k = n2 - 1 - i
                L = self.lv[k]
                if L.has_ln:
                    if not L.done:
                        self.lv_ln[k].point_b = AbsolutePosition(te, L.price)
                    self.chart.draw(self.lv_ln[k])
                    self.n_dr += 1
                if L.has_lb:
                    self.chart.draw(self.lv_lb[k])
                    self.n_dr += 1
            elif i < n3:
                k = n3 - 1 - i
                g = self.fvgs[k]
                if g.has_bx:
                    if not g.mitigated:
                        self.fvg_bx[k].point_b = AbsolutePosition(te, g.bottom)
                    self.chart.draw(self.fvg_bx[k])
                    self.n_dr += 1
            elif i < n4:
                self.chart.draw(self.labs[n4 - 1 - i])
                self.n_dr += 1
            elif i < n5:
                self.chart.draw(self.lns[n5 - 1 - i])
                self.n_dr += 1
            elif i < n6:
                self.chart.draw(self.trade_lns[n6 - 1 - i])
                self.n_dr += 1
            elif i < n7:
                k = n7 - 1 - i
                hl = self.h_lns[k]
                if self.h_ext[k]:
                    hl.point_b = AbsolutePosition(te, hl.point_a.price)
                self.chart.draw(hl)
                self.n_dr += 1
            else:
                if self.hi_on:
                    self.chart.draw(self.hi_line)
                    self.n_dr += 1
                if self.lo_on:
                    self.chart.draw(self.lo_line)
                    self.n_dr += 1
                if self.tl_sup_on:
                    if self.tl_sup_ext and self.tf_sec > 0:
                        self.tl_sup_ln.point_b = AbsolutePosition(te, self.tl_sup_p + self.tl_sup_k * (te - self.tl_sup_t) / self.tf_sec)
                    self.chart.draw(self.tl_sup_ln)
                    self.n_dr += 1
                if self.tl_res_on:
                    if self.tl_res_ext and self.tf_sec > 0:
                        self.tl_res_ln.point_b = AbsolutePosition(te, self.tl_res_p + self.tl_res_k * (te - self.tl_res_t) / self.tf_sec)
                    self.chart.draw(self.tl_res_ln)
                    self.n_dr += 1
            i += 1
        self.rp_i = -1 if i >= total else i

    def live_draw(self, ext_bars: int, d_panel: bool, d_legend: bool, dash_pos: str, dash_w: float, dash_h: float, dash_font: int, grade_ap: int, grade_a: int, pd_deep: float, entry_confirm: str, kl_min: int, ret_bars: int, m74_bars: int) -> None:
        if not self.live:
            self.live = True
            self.rp_i = 0
        if self.bar_index != self.last_refresh:
            self.last_refresh = self.bar_index
            if self.rp_i < 0:
                self.rp_i = 0
                self.dirty = False
        elif self.rp_i < 0 and self.dirty:
            self.rp_i = 0
            self.dirty = False
        if self.rp_i >= 0:
            self.repaint(self.time[0] + float(ext_bars) * self.tf_sec)
'''

SIG_REPAINT = '''    def ok_d(self) -> bool:
        # Exness allows 100 drawing changes per bar update: normal draws stop at 80 (rest repainted later)
        if self.n_dr >= 80:
            self.dirty = True
            return False
        self.n_dr += 1
        return True

    def ok_e(self) -> bool:
        if self.n_dr >= 97:
            return False
        self.n_dr += 1
        return True

    def repaint(self) -> None:
        # incremental repaint (newest first), max ~80 changes per update; continues next update
        n1 = len(self.labs)
        total = n1 + len(self.trade_lns)
        i = self.rp_i
        while i < total and self.n_dr < 78:
            if i < n1:
                self.chart.draw(self.labs[n1 - 1 - i])
            else:
                self.chart.draw(self.trade_lns[total - 1 - i])
            self.n_dr += 1
            i += 1
        self.rp_i = -1 if i >= total else i

    def live_draw(self, d_panel: bool, dash_pos: str, dash_w: float, dash_h: float, dash_font: int, grade_ap: int, grade_a: int, entry_confirm: str, kl_min: int) -> None:
        if not self.live:
            self.live = True
            self.rp_i = 0
        elif self.rp_i < 0 and self.dirty:
            self.rp_i = 0
            self.dirty = False
        if self.rp_i >= 0:
            self.repaint()
'''


def patch(p, block, is_core):
    s = open(p, encoding='utf-8').read()

    def rep(o, n, cnt=1):
        nonlocal s
        k = s.count(o)
        assert k == cnt, (p, o[:70], k)
        s = s.replace(o, n)
    # 1. guard every live draw / erase
    s, nd = re.subn(r"if self\.live:\n(\s+)self\.chart\.draw\(", r"if self.live and self.ok_d():\n\1self.chart.draw(", s)
    s, ne = re.subn(r"if self\.live:\n(\s+)self\.chart\.erase\(", r"if self.live and self.ok_e():\n\1self.chart.erase(", s)
    print(p, 'guarded draws', nd, 'erases', ne)
    # 2. reset counter at the start of every calc() call
    rep("        atr_s = Atr.new(atr_len)\n", "        atr_s = Atr.new(atr_len)\n        self.n_dr = 0\n")
    rep("        self.live = False\n", "        self.live = False\n        self.n_dr = 0\n        self.rp_i = -1\n        self.dirty = False\n")
    # 3. replace render_all + head of live_draw by budgeted repaint
    a = s.index("    def render_all(self) -> None:")
    b = s.index("        if d_panel:\n", a)
    s = s[:a] + block + s[b:]
    # 4. panel / legend tables: hard budget
    s, nt = re.subn(r"\n        self\.chart\.draw\(tb\)\n", "\n        if self.ok_e():\n            self.chart.draw(tb)\n", s)
    print(p, 'tables guarded', nt)
    if is_core:
        assert 'last_refresh' in s
    s = re.sub(r"(# BUILD SMC-v8\.5\.4-EXNESS-\w+-)(\d+)", lambda m: m.group(1) + str(int(m.group(2)) + 1), s, count=1)
    ast.parse(s)
    # every remaining chart.draw/erase must be budgeted or inside repaint
    for m in re.finditer(r"\n([^\n]*)\n(\s+)self\.chart\.(draw|erase)\(", s):
        prev = m.group(1)
        if 'ok_d()' not in prev and 'ok_e()' not in prev:
            ctx_start = s.rfind('\n    def ', 0, m.start())
            fn = s[ctx_start:ctx_start + 40].strip().split('(')[0]
            assert fn in ('def repaint',), ('unguarded draw in', fn, prev)
    open(p, 'w', encoding='utf-8', newline='\n').write(s)
    print(p, 'ok', s.split('\n')[1][:50])


patch(sys.argv[1], CORE_REPAINT, True)
patch(sys.argv[2], SIG_REPAINT, False)
