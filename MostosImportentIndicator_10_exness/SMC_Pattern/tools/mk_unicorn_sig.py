"""ICT Unicorn BUY / SELL signal (CORE-10). Needs CORE-9 (mk_unicorn.py).
Retest of a live Unicorn zone -> entry (close confirm, or limit at CE 50%), SL beyond the leg extreme
(swept low / high between sweep and breaker close) - 0.1 ATR, TP1 1R / TP2 2R / TP3 3R or opposing liquidity
when it lies beyond 2R. HTF gate (existing `gate` param + PD gate): STRICT blocks, WARN = grey label + ⚠.
One signal per zone, one per bar. Entry/SL/TP lines 30 bars long, last 5 trades kept. Panel row 'Unicorn trade'.
usage: python mk_unicorn_sig.py CORE.py"""
import re, sys, ast

p = sys.argv[1]
s = open(p, encoding='utf-8').read()


def rep(o, n, c=1):
    global s
    k = s.count(o)
    assert k == c, (o[:90], k)
    s = s.replace(o, n)


rep("    dead_at: int\n\n\n@dataclass\nclass UniP:\n    top: float\n    bottom: float\n    bull: bool\n    sw: int\n    brk: int\n",
    "    dead_at: int\n    ext: float\n    sig: bool\n\n\n@dataclass\nclass UniP:\n    top: float\n    bottom: float\n    bull: bool\n    sw: int\n    brk: int\n    ext: float\n")
rep("@param.int('uni_win', default=30, min=3, max=200, title='ICT Unicorn: liquidity sweep at most N bars before the breaker close')\n",
    "@param.int('uni_win', default=30, min=3, max=200, title='ICT Unicorn: liquidity sweep at most N bars before the breaker close')\n"
    "@param.bool('uni_sig', default=True, title='ICT Unicorn: BUY / SELL signal on zone retest (entry / SL / TP lines)')\n"
    "@param.str('uni_entry', default='Close confirm', options=['Close confirm', 'Limit @ CE (50%)'], title='ICT Unicorn entry')\n")
rep("tl_anchor, uni_win, htf_mode,", "tl_anchor, uni_win, uni_sig, uni_entry, htf_mode,")
rep("@param.float('dash_h', default=0.51,", "@param.float('dash_h', default=0.54,")
rep("        self.uni_lb: list[LabelAbs] = []\n", '''        self.uni_lb: list[LabelAbs] = []
        self.uni_sig_on = True
        self.ut_side = 0
        self.ut_open = False
        self.ut_bar = NA_I
        self.ut_e = math.nan
        self.ut_sl = math.nan
        self.ut_tp1 = math.nan
        self.ut_tp2 = math.nan
        self.ut_tp3 = math.nan
        self.ut_best = 0
        self.ut_state = ''
''')
rep("        self.uni_win = uni_win\n        self.box_t = box_t\n",
    "        self.uni_win = uni_win\n        self.uni_sig_on = d_uni and uni_sig\n        self.box_t = box_t\n")
# leg extreme (sweep .. break) for the stop
rep("            self.uni_p.append(UniP(z.top, z.bottom, bull, sw, bi))\n",
    "            n = min(bi - sw + 1, 500)\n            self.uni_p.append(UniP(z.top, z.bottom, bull, sw, bi, self.ll_n(n, 0) if bull else self.hh_n(n, 0)))\n")
rep("                self.uni_add(Uni(b_t, b_b, q.bull, b_i, bi, False, False, 0))\n",
    "                self.uni_add(Uni(b_t, b_b, q.bull, b_i, bi, False, False, 0, q.ext, False))\n")
# signal after the HTF / PD gate is known
rep("        # E-3 context-qualified internal sweep\n",
    "        if d_uni and uni_sig:\n            self.f_uni_sig(atr, uni_entry, filled, fill_t, max_labels, lbl_off, t)\n        # E-3 context-qualified internal sweep\n")
rep("    def uni_txt(self, prec: int) -> str:\n", '''    def f_uni_sig(self, aV: float, mode: str, filled: bool, fill_t: int, mx: int, lbl_off: float, t: float) -> None:
        bi = self.bar_index
        o = self.open[0]
        h = self.high[0]
        l = self.low[0]
        c = self.close[0]
        # open trade: SL first (conservative), then TP1..TP3
        if self.ut_open and bi > self.ut_bar:
            lg = self.ut_side == 1
            if (lg and l <= self.ut_sl) or ((not lg) and h >= self.ut_sl):
                self.ut_open = False
                self.ut_state = '✖ SL' if self.ut_best == 0 else ('TP' + str(self.ut_best) + ' ✔ then SL')
            else:
                tps: list[float] = [self.ut_tp1, self.ut_tp2, self.ut_tp3]
                while self.ut_best < 3 and ((lg and h >= tps[self.ut_best]) or ((not lg) and l <= tps[self.ut_best])):
                    self.ut_best += 1
                if self.ut_best == 3:
                    self.ut_open = False
                    self.ut_state = 'TP3 ✔'
                elif self.ut_best > 0:
                    self.ut_state = 'TP' + str(self.ut_best) + ' ✔ running'
        for i in range(len(self.unis) - 1, -1, -1):
            u = self.unis[i]
            if u.dead or u.sig or u.born >= bi or bi - u.born > 100:
                continue
            ce = (u.top + u.bottom) * 0.5
            ent = math.nan
            if u.bull:
                if mode == 'Close confirm':
                    if l <= u.top and c > o and c >= ce:
                        ent = c
                elif l <= ce:
                    ent = min(o, ce)
            else:
                if mode == 'Close confirm':
                    if h >= u.bottom and c < o and c <= ce:
                        ent = c
                elif h >= ce:
                    ent = max(o, ce)
            if isnan(ent):
                continue
            g = self.ft_gate_up if u.bull else self.ft_gate_dn
            if g == 0:
                continue
            sl = u.ext - aV * 0.1 if u.bull else u.ext + aV * 0.1
            risk = (ent - sl) if u.bull else (sl - ent)
            u.sig = True
            if risk <= 0:
                continue
            dd = 1.0 if u.bull else -1.0
            tp3 = ent + dd * 3.0 * risk
            lq = self.nearest_liq(u.bull, ent)
            if (not isnan(lq)) and abs(lq - ent) > 2.0 * risk:
                tp3 = lq
            self.ut_side = 1 if u.bull else -1
            self.ut_open = True
            self.ut_bar = bi
            self.ut_e = ent
            self.ut_sl = sl
            self.ut_tp1 = ent + dd * risk
            self.ut_tp2 = ent + dd * 2.0 * risk
            self.ut_tp3 = tp3
            self.ut_best = 0
            self.ut_state = 'open'
            col = (self.c_bull if u.bull else self.c_bear) if g == 2 else self.c_inv
            txt = ('▲ UNICORN BUY' if u.bull else '▼ UNICORN SELL') + (' ⚠' if g == 1 else '') + ' · ' + f1(abs(tp3 - ent) / risk) + 'R'
            y = l - aV * lbl_off * 3.0 if u.bull else h + aV * lbl_off * 3.0
            self.add_label(u.bull, y, txt, col, filled, fill_t, mx, t)
            self.uni_lines(t, ent, sl, self.ut_tp1, self.ut_tp2, tp3)
            break

    def uni_lines(self, t: float, ent: float, sl: float, tp1: float, tp2: float, tp3: float) -> None:
        t2 = t + 30.0 * self.tf_sec
        ys: list[float] = [ent, sl, tp1, tp2, tp3]
        for q in range(5):
            col = self.c_htf if q == 0 else (self.c_bear if q == 1 else self.c_bull)
            sty = line_style.SOLID if q == 0 else (line_style.DASHED if q < 4 else line_style.DOTTED)
            ln = LineSegment(AbsolutePosition(t, ys[q]), AbsolutePosition(t2, ys[q]), color=ca(col, 20), line_style=sty, line_width=1)
            if self.live and self.ok_d():
                self.chart.draw(ln)
            self.trade_lns.append(ln)
        while len(self.trade_lns) > 25:
            if self.live and self.ok_e():
                self.chart.erase(self.trade_lns[0])
            self.trade_lns.pop(0)

    def ut_txt(self, prec: int) -> str:
        if self.ut_side == 0:
            return '—'
        return ('BUY' if self.ut_side == 1 else 'SELL') + ' @ ' + px(self.ut_e, prec) + ' · SL ' + px(self.ut_sl, prec) + ' · TP ' + px(self.ut_tp1, prec) + ' / ' + px(self.ut_tp2, prec) + ' / ' + px(self.ut_tp3, prec) + ' · ' + self.ut_state + ' · ' + str(self.eng_bi - self.ut_bar) + 'b ago'

    def uni_txt(self, prec: int) -> str:
''')
rep("            self.prow('Unicorn', self.uni_txt(prec), self.c_uni)\n",
    "            self.prow('Unicorn', self.uni_txt(prec), self.c_uni)\n"
    "        if self.uni_sig_on:\n            self.prow('Unicorn trade', self.ut_txt(prec), self.c_uni)\n")
s = re.sub(r"(# BUILD SMC-v8\.5\.4-EXNESS-\w+-)(\d+)", lambda m: m.group(1) + str(int(m.group(2)) + 1), s, count=1)
ast.parse(s)
open(p, 'w', encoding='utf-8', newline='\n').write(s)
print(p, s.split('\n')[1][:45], len(s.encode('utf-8')), 'bytes')
