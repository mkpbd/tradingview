"""Add ICT Unicorn Model (bull + bear) to CORE. Read-only consumer of the existing engine:
 OB (L4) broken by a CLOSE -> BRK (existing code)  +  qualified liquidity sweep (L3 swept_low_bar / swept_high_bar)
 after the OB formed and <= uni_win bars before the break  +  same-direction FVG (L2) of the displacement leg
 (middle candle from sweep bar .. break bar + 1)  =>  Unicorn zone = breaker ∩ FVG (overlap only).
usage: python mk_unicorn.py CORE.py"""
import re, sys, ast

p = sys.argv[1]
s = open(p, encoding='utf-8').read()


def rep(o, n, c=1):
    global s
    k = s.count(o)
    assert k == c, (o[:90], k)
    s = s.replace(o, n)


# ---- data
rep("def new_zs() -> ZS:\n", '''@dataclass
class Uni:
    top: float
    bottom: float
    bull: bool
    idx: int
    born: int
    tapped: bool
    dead: bool
    dead_at: int


@dataclass
class UniP:
    top: float
    bottom: float
    bull: bool
    sw: int
    brk: int


def new_zs() -> ZS:
''')
# ---- params (+ calc signature in the same order)
rep("@param.str('tl_anchor', default='Wick', options=['Wick', 'Body'], title='Trendline anchor')\n",
    "@param.str('tl_anchor', default='Wick', options=['Wick', 'Body'], title='Trendline anchor')\n"
    "@param.int('uni_win', default=30, min=3, max=200, title='ICT Unicorn: liquidity sweep at most N bars before the breaker close')\n")
rep("@param.bool('d_qm', default=True, title='QM')\n",
    "@param.bool('d_qm', default=True, title='QM')\n"
    "@param.bool('d_uni', default=True, title='ICT Unicorn zones (breaker ∩ FVG) + panel row')\n")
rep("ob_hp_only, tl_anchor, htf_mode,", "ob_hp_only, tl_anchor, uni_win, htf_mode,")
rep("d_rjb, d_qm, d_htf,", "d_rjb, d_qm, d_uni, d_htf,")
# one more panel row (~0.03): keep the Bottom-right panel bottom where it was
rep("@param.float('dash_h', default=0.48,", "@param.float('dash_h', default=0.51,")
# ---- state
rep("        self.z_cap: list[LabelAbs] = []\n", '''        self.z_cap: list[LabelAbs] = []
        # ---- ICT Unicorn (breaker ∩ FVG)
        self.c_uni = color.rgba(255, 215, 0, 1.0)
        self.uni_on = True
        self.uni_win = 30
        self.uni_p: list[UniP] = []
        self.unis: list[Uni] = []
        self.uni_bx: list[Rectangle] = []
        self.uni_lb: list[LabelAbs] = []
''')
rep("        self.n_dr = 0\n        self.box_t = box_t\n",
    "        self.n_dr = 0\n        self.uni_on = d_uni\n        self.uni_win = uni_win\n        self.box_t = box_t\n")
# ---- run after L4 zones (same closed bar as the breaker conversion)
rep("d_rjb, d_qm)\n        if dbg <= 2:\n",
    "d_rjb, d_qm)\n        if d_uni:\n            self.f_uni()\n        if dbg <= 2:\n")
# ---- arm at the existing OB -> BRK conversion (close beyond the OB)
rep("                        self.ft_evt_dn = 'BRK▼'\n",
    "                        self.ft_evt_dn = 'BRK▼'\n                        if self.uni_on:\n                            self.uni_arm(z, False)\n")
rep("                        self.ft_evt_up = 'BRK▲'\n",
    "                        self.ft_evt_up = 'BRK▲'\n                        if self.uni_on:\n                            self.uni_arm(z, True)\n")
# ---- engine methods
rep("    # =========================================================================\n    # L5 HTF\n", '''    # =========================================================================
    # ICT Unicorn Model: breaker (OB broken by a close, after a qualified sweep) ∩ FVG of the displacement
    # =========================================================================
    def uni_arm(self, z: Zone, bull: bool) -> None:
        # bull: bearish OB closed above after a sell-side sweep · bear: bullish OB closed below after a buy-side sweep
        bi = self.bar_index
        sw = self.swept_low_bar if bull else self.swept_high_bar
        if sw >= z.idx and bi - sw <= self.uni_win:
            self.uni_p.append(UniP(z.top, z.bottom, bull, sw, bi))

    def uni_cap(self, u: Uni) -> str:
        return ('UNICORN▲' if u.bull else 'UNICORN▼') + (' tapped' if u.tapped else '') + (' ✖' if u.dead else '')

    def uni_add(self, u: Uni) -> None:
        col = self.c_uni
        rx = Rectangle(AbsolutePosition(self.bt(u.idx), u.top), AbsolutePosition(self.t_far, u.bottom), line_color=ca(col, 20), bg_color=ca(col, max(self.box_t - 15, 0)))
        rx.line_width = 2
        lb = LabelAbs(self.uni_cap(u), AbsolutePosition(self.bt(u.idx), u.top), font_size=self.zf, text_color=col, bg_color=color.TRANSPARENT, callout_position=self.cap_cp)
        if self.live and self.ok_d():
            self.chart.draw(rx)
        if self.live and self.ok_d():
            self.chart.draw(lb)
        self.unis.append(u)
        self.uni_bx.append(rx)
        self.uni_lb.append(lb)

    def uni_del(self, i: int) -> None:
        if self.live and self.ok_e():
            self.chart.erase(self.uni_bx[i])
        if self.live and self.ok_e():
            self.chart.erase(self.uni_lb[i])
        self.unis.pop(i)
        self.uni_bx.pop(i)
        self.uni_lb.pop(i)

    def f_uni(self) -> None:
        bi = self.bar_index
        h = self.high[0]
        l = self.low[0]
        c = self.close[0]
        # FVG of the displacement leg: middle candle from the sweep bar to the bar after the break
        # (the break candle's own FVG is known one bar later) -> keep the breaker armed 2 bars
        for k in range(len(self.uni_p) - 1, -1, -1):
            q = self.uni_p[k]
            b_h = 0.0
            b_t = math.nan
            b_b = math.nan
            b_i = 0
            for g in self.fvgs:
                if g.is_bull != q.bull or g.idx < q.sw or g.idx > q.brk + 1:
                    continue
                ot = min(q.top, g.top)
                ob = max(q.bottom, g.bottom)
                if ot - ob > b_h:
                    b_h = ot - ob
                    b_t = ot
                    b_b = ob
                    b_i = g.idx
            if b_h > 0.0:
                self.uni_add(Uni(b_t, b_b, q.bull, b_i, bi, False, False, 0))
                self.uni_p.pop(k)
            elif bi - q.brk >= 2:
                self.uni_p.pop(k)
        for i in range(len(self.unis) - 1, -1, -1):
            u = self.unis[i]
            if u.dead:
                if bi - u.dead_at > 50:
                    self.uni_del(i)
                continue
            if u.born >= bi:
                continue
            if (u.bull and c < u.bottom) or ((not u.bull) and c > u.top):
                u.dead = True
                u.dead_at = bi
                rx = self.uni_bx[i]
                rx.point_b = AbsolutePosition(self.t_now, u.bottom)
                rx.bg_color = ca(self.c_inv, 90)
                rx.line_color = ca(self.c_inv, 60)
                rx.line_style = line_style.DASHED
                lb = self.uni_lb[i]
                lb.text = self.uni_cap(u)
                lb.text_color = self.c_inv
                if self.live and self.ok_d():
                    self.chart.draw(rx)
                if self.live and self.ok_d():
                    self.chart.draw(lb)
            elif (not u.tapped) and ((u.bull and l <= u.top) or ((not u.bull) and h >= u.bottom)):
                u.tapped = True
                lb2 = self.uni_lb[i]
                lb2.text = self.uni_cap(u)
                if self.live and self.ok_d():
                    self.chart.draw(lb2)
        while len(self.unis) > 12:
            self.uni_del(0)

    def uni_txt(self, prec: int) -> str:
        for i in range(len(self.unis) - 1, -1, -1):
            u = self.unis[i]
            if not u.dead:
                return ('BULL ' if u.bull else 'BEAR ') + px(u.bottom, prec) + '–' + px(u.top, prec) + (' · tapped' if u.tapped else ' · fresh') + ' · ' + str(self.eng_bi - u.born) + 'b ago'
        return '—'

    # =========================================================================
    # L5 HTF
''')
# ---- panel row
rep("        self.prow('Watch', w_txt, fg)\n",
    "        if self.uni_on:\n            self.prow('Unicorn', self.uni_txt(prec), self.c_uni)\n        self.prow('Watch', w_txt, fg)\n")
rep("#   IDM✓, ★★, ⚠SWEEP REQ) · L5 HTF", "#   IDM✓, ★★, ⚠SWEEP REQ, ICT Unicorn = breaker ∩ FVG) · L5 HTF")
s = re.sub(r"(# BUILD SMC-v8\.5\.4-EXNESS-\w+-)(\d+)", lambda m: m.group(1) + str(int(m.group(2)) + 1), s, count=1)
ast.parse(s)
open(p, 'w', encoding='utf-8', newline='\n').write(s)
print(p, s.split('\n')[1][:45], len(s.encode('utf-8')), 'bytes')
