"""PD array (v8.5.10 / CORE-15, from v8.5.9 CORE-14).
1 chart: LTF dealing range (premium / discount halves, EQ 50%, OTE 62-79% on trend legs) + HTF dealing range lines.
  One set of reused objects, redrawn only when the range changes (closed bars, same leg rules as the panel PD row).
2 panel: one 'PD arrays ▲ / ▼' row = 2 nearest arrays below / above price (Unicorn, OB / BRK / RCB / QM /
  RJB / KL, FVG, liquidity, OTE) with distance in ATR, ✓ = in discount (buy) / premium (sell) of the leg.
  PD array row + EQ price + 'in OTE'.
3 filter (default Off): Unicorn + ICT+ BUY only at / below EQ, SELL only at / above EQ (LTF leg / HTF range / both).
4 label: Unicorn / ICT+ signal labels end with the leg PD % (D32 / P68 / EQ50) - pd_lbl.
f_uni_sig now runs after the HTF dealing-range update (it reads the same bar's HTF PD %); nothing it reads changes in between.
usage: python -X utf8 mk_pd_array.py SMC_v8.5.9_EXNESS_CORE.py SMC_v8.5.10_EXNESS_CORE.py"""
import sys, ast

s = open(sys.argv[1], encoding='utf-8').read()


def rep(o, n, c=1):
    global s
    k = s.count(o)
    assert k == c, (o[:90], k)
    s = s.replace(o, n)


rep("# BUILD SMC-v8.5.9-EXNESS-CORE-14 (", "# BUILD SMC-v8.5.10-EXNESS-CORE-15 (")
rep("#  v8.5.9 = ICT Unicorn on a setup timeframe (HTF / Chart / Classic), entry on the chart timeframe)\n",
    "#  v8.5.9 = ICT Unicorn on a setup timeframe (HTF / Chart / Classic), entry on the chart timeframe;\n"
    "#  v8.5.10 = PD array: dealing range draw (premium / EQ / discount / OTE, LTF + HTF), panel matrix, signal filter)\n")
rep("@indicator('SMC v8.5.9 CORE EXNESS', overlay_main_pane=True)", "@indicator('SMC v8.5.10 CORE EXNESS', overlay_main_pane=True)")

# ---- params (appended last = calc order)
rep("title='ICT Unicorn: MSS candle must be a displacement (body >= 50% of its range)')\n",
    "title='ICT Unicorn: MSS candle must be a displacement (body >= 50% of its range)')\n"
    "@param.str('pd_draw', default='LTF + HTF', options=['LTF + HTF', 'LTF leg', 'HTF range', 'Off'], title='PD array: draw dealing range (premium / EQ 50% / discount / OTE 62-79%)')\n"
    "@param.bool('pd_matrix', default=True, title='PD array: panel matrix (nearest buy arrays below price / sell arrays above, ✓ = in discount / premium)')\n"
    "@param.str('pd_sig', default='Off', options=['Off', 'LTF leg', 'HTF range', 'Both'], title='PD array: Unicorn / ICT+ BUY only in discount, SELL only in premium')\n"
    "@param.bool('pd_lbl', default=True, title='PD array: leg PD % on Unicorn / ICT+ labels (D = discount, P = premium)')\n")
rep("uni_tf, uni_piv, uni_life, uni_minsz, uni_disp):", "uni_tf, uni_piv, uni_life, uni_minsz, uni_disp, pd_draw, pd_matrix, pd_sig, pd_lbl):")

# ---- state
rep("        self.ux_p: list[UxP] = []\n", '''        self.ux_p: list[UxP] = []
        # ---- PD array (v8.5.10)
        self.pd_sig_m = 0          # 0 Off · 1 LTF leg · 2 HTF range · 3 both
        self.pd_lbl_on = True
        self.pd_mx_on = True
        self.pd_atr = 0.0
        self.pd_ok_l = False
        self.pd_hv = math.nan
        self.pd_lv = math.nan
        self.pd_bull = 0
        self.pd_ix = 0
        self.pd_on_l = False
        self.pd_ote_on = False
        self.pd_dh = math.nan
        self.pd_dl = math.nan
        self.pd_dt = 0.0
        self.pd_db = 0
        self.pd_rp = Rectangle(AbsolutePosition(0.0, 0.0), AbsolutePosition(0.0, 0.0))
        self.pd_rd = Rectangle(AbsolutePosition(0.0, 0.0), AbsolutePosition(0.0, 0.0))
        self.pd_ro = Rectangle(AbsolutePosition(0.0, 0.0), AbsolutePosition(0.0, 0.0))
        self.pd_eq = LineSegment(AbsolutePosition(0.0, 0.0), AbsolutePosition(0.0, 0.0))
        self.pd_lp = LabelAbs('', AbsolutePosition(0.0, 0.0), font_size=10, text_color=color.WHITE, bg_color=color.TRANSPARENT, callout_position=callout_position.BOTTOM_RIGHT)
        self.pd_ld = LabelAbs('', AbsolutePosition(0.0, 0.0), font_size=10, text_color=color.WHITE, bg_color=color.TRANSPARENT, callout_position=callout_position.BOTTOM_RIGHT)
        self.pd_le = LabelAbs('', AbsolutePosition(0.0, 0.0), font_size=10, text_color=color.WHITE, bg_color=color.TRANSPARENT, callout_position=callout_position.BOTTOM_RIGHT)
        self.pd_lo_ = LabelAbs('', AbsolutePosition(0.0, 0.0), font_size=10, text_color=color.WHITE, bg_color=color.TRANSPARENT, callout_position=callout_position.BOTTOM_RIGHT)
        self.hpd_ok = False
        self.hpd_hv = math.nan
        self.hpd_lv = math.nan
        self.hpd_t0 = 0.0
        self.hpd_bias = ''
        self.hpd_anc = math.nan
        self.hpd_on = False
        self.hpd_dh = math.nan
        self.hpd_dl = math.nan
        self.hpd_dt = 0.0
        self.hpd_h = LineSegment(AbsolutePosition(0.0, 0.0), AbsolutePosition(0.0, 0.0))
        self.hpd_l = LineSegment(AbsolutePosition(0.0, 0.0), AbsolutePosition(0.0, 0.0))
        self.hpd_e = LineSegment(AbsolutePosition(0.0, 0.0), AbsolutePosition(0.0, 0.0))
        self.hpd_lb = LabelAbs('', AbsolutePosition(0.0, 0.0), font_size=10, text_color=color.WHITE, bg_color=color.TRANSPARENT, callout_position=callout_position.BOTTOM_RIGHT)
''')

# ---- calc
rep("        self.uni_mode = 0 if uni_tf == 'Classic' else (1 if uni_tf == 'HTF' else 2)\n",
    "        self.uni_mode = 0 if uni_tf == 'Classic' else (1 if uni_tf == 'HTF' else 2)\n"
    "        self.pd_sig_m = 0 if pd_sig == 'Off' else (1 if pd_sig == 'LTF leg' else (2 if pd_sig == 'HTF range' else 3))\n"
    "        self.pd_lbl_on = pd_lbl\n"
    "        self.pd_mx_on = pd_matrix\n")
rep("        self.ft_in_premium = pd_in and (not self.ft_pd_beyond) and self.ft_pd_pct >= 0.5\n",
    "        self.ft_in_premium = pd_in and (not self.ft_pd_beyond) and self.ft_pd_pct >= 0.5\n"
    "        self.pd_ok_l = pd_in\n"
    "        self.pd_hv = pd_hi\n"
    "        self.pd_lv = pd_lo\n"
    "        self.pd_bull = 1 if bull_pd else (-1 if bear_pd else 0)\n"
    "        self.pd_ix = self.major_low_idx if bull_pd else (self.major_high_idx if bear_pd else min(self.cur_high_idx, self.cur_low_idx))\n"
    "        self.pd_atr = atr\n")
rep("        if d_uni and uni_sig:\n            self.f_uni_sig(atr, uni_entry, filled, fill_t, max_labels, lbl_off, t)\n", "")
rep("            self.ft_htf_pd_pct = max(0.0, min(1.0, (c - hpd_lo) / (hpd_hi - hpd_lo)))\n",
    "            self.ft_htf_pd_pct = max(0.0, min(1.0, (c - hpd_lo) / (hpd_hi - hpd_lo)))\n"
    "        # PD array: HTF dealing range (start = bar its anchor / bias changed)\n"
    "        hpd_ok = hb_bias != 'NEUTRAL' and (not isnan(hpd_hi)) and (not isnan(hpd_lo)) and hpd_hi > hpd_lo\n"
    "        hpd_anc = hpd_lo if hb_bias == 'BULL' else hpd_hi\n"
    "        if hpd_ok and (hb_bias != self.hpd_bias or nz(hpd_anc, -1.0) != nz(self.hpd_anc, -1.0)):\n"
    "            self.hpd_t0 = t\n"
    "        self.hpd_bias = hb_bias\n"
    "        self.hpd_anc = hpd_anc\n"
    "        self.hpd_ok = hpd_ok\n"
    "        self.hpd_hv = hpd_hi\n"
    "        self.hpd_lv = hpd_lo\n"
    "        if d_uni and uni_sig:\n"
    "            self.f_uni_sig(atr, uni_entry, filled, fill_t, max_labels, lbl_off, t)\n")
rep("        # bias tint + panel snapshot\n",
    "        # PD array draw (last engine step: on a realtime bar it waits one bar when the update is already busy)\n"
    "        self.pd_paint(pd_draw == 'LTF + HTF' or pd_draw == 'LTF leg', pd_draw == 'LTF + HTF' or pd_draw == 'HTF range')\n"
    "        # bias tint + panel snapshot\n")

# ---- signal filter + label
rep("            if g == 0:\n                continue\n",
    "            if g == 0 or not self.pd_pass(u.bull):\n                continue\n")
rep("' · ' + f1(abs(tp3 - ent) / risk) + 'R'\n            y = l",
    "' · ' + f1(abs(tp3 - ent) / risk) + 'R' + self.pd_tag()\n            y = l")
rep("if g == 0 or (f_htf", "if g == 0 or (not self.pd_pass(bull)) or (f_htf")
rep("+ rr, col, filled", "+ rr + self.pd_tag(), col, filled", 2)

# ---- panel (Regime row = LTF structure + range flag -> merged into the LTF structure row; keeps the v8.5.9 row count with the matrix row)
rep("        self.prow_bg('LTF structure', trend, self.c_txt, ca(tcol, 40))\n",
    "        self.prow_bg('LTF structure', trend + (' · range' if self.ft_in_range else ''), self.c_txt, ca(tcol, 40))\n")
rep("        self.prow('Regime', trend + (' · range' if self.ft_in_range else ''), fg)\n", "")
rep("        hpp = self.ft_htf_pd_pct\n",
    "        if self.pd_ok_l and (self.ft_in_premium or self.ft_in_discount):\n"
    "            pd_t += ' · EQ ' + px((self.pd_hv + self.pd_lv) * 0.5, prec) + (' · in OTE' if self.pd_in_ote(c) else '')\n"
    "        hpp = self.ft_htf_pd_pct\n")
rep("        self.prow('PD array', pd_t, self.c_bear if pp > 0.5 else (self.c_bull if pp < 0.5 else fg))\n",
    "        self.prow('PD array', pd_t, self.c_bear if pp > 0.5 else (self.c_bull if pp < 0.5 else fg))\n"
    "        if self.pd_mx_on:\n"
    "            self.prow('PD arrays ▲ / ▼', '▲ ' + self.pd_mx(True, prec, kl_min) + '  ‖  ▼ ' + self.pd_mx(False, prec, kl_min), fg)\n")

MOD = '''
    # =========================================================================
    # PD array (v8.5.10): dealing range draw · buy / sell array matrix · discount / premium signal filter
    # =========================================================================
    def pd_pass(self, bull: bool) -> bool:
        # BUY needs price at / below EQ, SELL at / above EQ; no range known = pass
        m = self.pd_sig_m
        if m == 0:
            return True
        if (m == 1 or m == 3) and self.pd_ok_l:
            p = self.ft_pd_pct
            if (bull and p > 0.5) or ((not bull) and p < 0.5):
                return False
        if (m == 2 or m == 3) and not isnan(self.ft_htf_pd_pct):
            q = self.ft_htf_pd_pct
            if (bull and q > 0.5) or ((not bull) and q < 0.5):
                return False
        return True

    def pd_tag(self) -> str:
        if (not self.pd_lbl_on) or not self.pd_ok_l:
            return ''
        p = self.ft_pd_pct
        return ' · ' + ('D' if p < 0.5 else ('P' if p > 0.5 else 'EQ')) + f0(p * 100.0)

    def pd_in_ote(self, c: float) -> bool:
        if (not self.pd_ok_l) or self.pd_bull == 0:
            return False
        r = self.pd_hv - self.pd_lv
        if self.pd_bull == 1:
            return c <= self.pd_hv - 0.62 * r and c >= self.pd_hv - 0.79 * r
        return c >= self.pd_lv + 0.62 * r and c <= self.pd_lv + 0.79 * r

    def pd_add(self, ds: list[float], ts: list[str], bull: bool, top: float, bot: float, nm: str, c: float, a: float, eq: float, prec: int) -> None:
        # candidate array below price (buy) / above price (sell); keep the 2 nearest, ascending distance
        d = 0.0
        if bull:
            if bot > c:
                return
            d = c - top if top < c else 0.0
        else:
            if top < c:
                return
            d = bot - c if bot > c else 0.0
        mid = (top + bot) * 0.5
        ok = (not isnan(eq)) and ((bull and mid <= eq) or ((not bull) and mid >= eq))
        ds.append(d)
        ts.append(nm + ' ' + px(top if bull else bot, prec) + (' at' if d <= 0.0 else ' ' + f1(d / a) + 'A') + (' ✓' if ok else ''))
        k = len(ds) - 1
        while k > 0 and ds[k] < ds[k - 1]:
            dt = ds[k]
            ds[k] = ds[k - 1]
            ds[k - 1] = dt
            st = ts[k]
            ts[k] = ts[k - 1]
            ts[k - 1] = st
            k -= 1
        if len(ds) > 2:
            ds.pop(len(ds) - 1)
            ts.pop(len(ts) - 1)

    def pd_mx(self, bull: bool, prec: int, kl_min: int) -> str:
        c = self.eng_close
        a = self.pd_atr if self.pd_atr > 0 else 1.0
        eq = (self.pd_hv + self.pd_lv) * 0.5 if self.pd_ok_l else math.nan
        ds: list[float] = []
        ts: list[str] = []
        for u in self.unis:
            if (not u.dead) and u.bull == bull:
                self.pd_add(ds, ts, bull, u.top, u.bottom, 'UNI', c, a, eq, prec)
        for z in self.zones:
            if z.broken or z.weak or (not z.confirmed) or z.bull != bull or (z.kind == 'SR' and z.kl < kl_min):
                continue
            self.pd_add(ds, ts, bull, z.top, z.bottom, 'KL' if z.kind == 'SR' else z.kind, c, a, eq, prec)
        for g in self.fvgs:
            if (not g.mitigated) and g.is_bull == bull:
                self.pd_add(ds, ts, bull, g.top, g.bottom, 'FVG', c, a, eq, prec)
        for L in self.lv:
            if (not L.done) and L.is_high != bull:
                self.pd_add(ds, ts, bull, L.price, L.price, L.kind, c, a, eq, prec)
        if self.pd_ok_l and self.pd_bull == (1 if bull else -1):
            r = self.pd_hv - self.pd_lv
            if bull:
                self.pd_add(ds, ts, bull, self.pd_hv - 0.62 * r, self.pd_hv - 0.79 * r, 'OTE', c, a, eq, prec)
            else:
                self.pd_add(ds, ts, bull, self.pd_lv + 0.79 * r, self.pd_lv + 0.62 * r, 'OTE', c, a, eq, prec)
        if len(ts) == 0:
            return '—'
        out = ''
        for i in range(len(ts)):
            out += (' | ' if i > 0 else '') + ts[i]
        return out

    def pd_paint(self, on_l: bool, on_h: bool) -> None:
        # one reused set of objects per range; redrawn only when the range (high / low / start / leg side) changes
        # realtime bar with a busy engine update: wait one bar (Exness 100 drawing changes per update)
        if self.is_last_bar and self.n_dr > 8:
            return
        if on_l and self.pd_ok_l:
            hi = self.pd_hv
            lo = self.pd_lv
            t0 = self.bt(self.pd_ix)
            if (not self.pd_on_l) or hi != self.pd_dh or lo != self.pd_dl or t0 != self.pd_dt or self.pd_bull != self.pd_db:
                self.pd_dh = hi
                self.pd_dl = lo
                self.pd_dt = t0
                self.pd_db = self.pd_bull
                self.pd_on_l = True
                eq = (hi + lo) * 0.5
                r = hi - lo
                tf_ = self.t_far
                self.pd_rp.point_a = AbsolutePosition(t0, hi)
                self.pd_rp.point_b = AbsolutePosition(tf_, eq)
                self.pd_rp.bg_color = ca(self.c_bear, 93)
                self.pd_rp.line_color = color.TRANSPARENT
                self.pd_rd.point_a = AbsolutePosition(t0, eq)
                self.pd_rd.point_b = AbsolutePosition(tf_, lo)
                self.pd_rd.bg_color = ca(self.c_bull, 93)
                self.pd_rd.line_color = color.TRANSPARENT
                self.pd_eq.point_a = AbsolutePosition(t0, eq)
                self.pd_eq.point_b = AbsolutePosition(tf_, eq)
                self.pd_eq.color = ca(self.c_neut, 20)
                self.pd_eq.line_style = line_style.DASHED
                self.pd_eq.line_width = 1
                self.pd_lp.text = 'PREMIUM ' + px(hi, self.prec)
                self.pd_lp.position = AbsolutePosition(t0, hi)
                self.pd_lp.text_color = ca(self.c_bear, 20)
                self.pd_lp.font_size = self.zf
                self.pd_lp.callout_position = self.cap_cp
                self.pd_ld.text = 'DISCOUNT ' + px(lo, self.prec)
                self.pd_ld.position = AbsolutePosition(t0, lo)
                self.pd_ld.text_color = ca(self.c_bull, 20)
                self.pd_ld.font_size = self.zf
                self.pd_ld.callout_position = self.cap_cp
                self.pd_le.text = 'EQ 50% ' + px(eq, self.prec)
                self.pd_le.position = AbsolutePosition(t0, eq)
                self.pd_le.text_color = ca(self.c_neut, 10)
                self.pd_le.font_size = self.zf
                self.pd_le.callout_position = self.cap_cp
                if self.live and self.ok_d():
                    self.chart.draw(self.pd_rp)
                if self.live and self.ok_d():
                    self.chart.draw(self.pd_rd)
                if self.live and self.ok_d():
                    self.chart.draw(self.pd_eq)
                if self.live and self.ok_d():
                    self.chart.draw(self.pd_lp)
                if self.live and self.ok_d():
                    self.chart.draw(self.pd_ld)
                if self.live and self.ok_d():
                    self.chart.draw(self.pd_le)
                if self.pd_bull != 0:
                    ot = hi - 0.62 * r if self.pd_bull == 1 else lo + 0.79 * r
                    ob = hi - 0.79 * r if self.pd_bull == 1 else lo + 0.62 * r
                    self.pd_ro.point_a = AbsolutePosition(t0, ot)
                    self.pd_ro.point_b = AbsolutePosition(tf_, ob)
                    self.pd_ro.bg_color = ca(self.c_htf, 88)
                    self.pd_ro.line_color = ca(self.c_htf, 50)
                    self.pd_ro.line_style = line_style.DOTTED
                    self.pd_lo_.text = 'OTE 62–79%'
                    self.pd_lo_.position = AbsolutePosition(t0, ot)
                    self.pd_lo_.text_color = ca(self.c_htf, 10)
                    self.pd_lo_.font_size = self.zf
                    self.pd_lo_.callout_position = self.cap_cp
                    self.pd_ote_on = True
                    if self.live and self.ok_d():
                        self.chart.draw(self.pd_ro)
                    if self.live and self.ok_d():
                        self.chart.draw(self.pd_lo_)
                elif self.pd_ote_on:
                    self.pd_ote_on = False
                    if self.live and self.ok_e():
                        self.chart.erase(self.pd_ro)
                    if self.live and self.ok_e():
                        self.chart.erase(self.pd_lo_)
        elif self.pd_on_l:
            self.pd_on_l = False
            if self.live and self.ok_e():
                self.chart.erase(self.pd_rp)
            if self.live and self.ok_e():
                self.chart.erase(self.pd_rd)
            if self.live and self.ok_e():
                self.chart.erase(self.pd_eq)
            if self.live and self.ok_e():
                self.chart.erase(self.pd_lp)
            if self.live and self.ok_e():
                self.chart.erase(self.pd_ld)
            if self.live and self.ok_e():
                self.chart.erase(self.pd_le)
            if self.pd_ote_on:
                self.pd_ote_on = False
                if self.live and self.ok_e():
                    self.chart.erase(self.pd_ro)
                if self.live and self.ok_e():
                    self.chart.erase(self.pd_lo_)
        if on_h and self.hpd_ok:
            hh = self.hpd_hv
            hl = self.hpd_lv
            t1 = self.hpd_t0
            if (not self.hpd_on) or hh != self.hpd_dh or hl != self.hpd_dl or t1 != self.hpd_dt:
                self.hpd_dh = hh
                self.hpd_dl = hl
                self.hpd_dt = t1
                self.hpd_on = True
                he = (hh + hl) * 0.5
                tf2 = self.t_far
                self.hpd_h.point_a = AbsolutePosition(t1, hh)
                self.hpd_h.point_b = AbsolutePosition(tf2, hh)
                self.hpd_h.color = ca(self.c_htf, 35)
                self.hpd_h.line_style = line_style.SOLID
                self.hpd_h.line_width = 2
                self.hpd_l.point_a = AbsolutePosition(t1, hl)
                self.hpd_l.point_b = AbsolutePosition(tf2, hl)
                self.hpd_l.color = ca(self.c_htf, 35)
                self.hpd_l.line_style = line_style.SOLID
                self.hpd_l.line_width = 2
                self.hpd_e.point_a = AbsolutePosition(t1, he)
                self.hpd_e.point_b = AbsolutePosition(tf2, he)
                self.hpd_e.color = ca(self.c_htf, 25)
                self.hpd_e.line_style = line_style.DASHED
                self.hpd_e.line_width = 2
                self.hpd_lb.text = 'HTF ' + self.htf_lbl + ' range · EQ ' + px(he, self.prec)
                self.hpd_lb.position = AbsolutePosition(t1, he)
                self.hpd_lb.text_color = ca(self.c_htf, 10)
                self.hpd_lb.font_size = self.zf
                self.hpd_lb.callout_position = self.cap_cp
                if self.live and self.ok_d():
                    self.chart.draw(self.hpd_h)
                if self.live and self.ok_d():
                    self.chart.draw(self.hpd_l)
                if self.live and self.ok_d():
                    self.chart.draw(self.hpd_e)
                if self.live and self.ok_d():
                    self.chart.draw(self.hpd_lb)
        elif self.hpd_on:
            self.hpd_on = False
            if self.live and self.ok_e():
                self.chart.erase(self.hpd_h)
            if self.live and self.ok_e():
                self.chart.erase(self.hpd_l)
            if self.live and self.ok_e():
                self.chart.erase(self.hpd_e)
            if self.live and self.ok_e():
                self.chart.erase(self.hpd_lb)
'''
rep("\n    # =========================================================================\n    # L5 HTF\n",
    MOD + "\n    # =========================================================================\n    # L5 HTF\n")

ast.parse(s)
open(sys.argv[2], 'w', encoding='utf-8', newline='').write(s)
print('ok', len(s.encode('utf-8')))
