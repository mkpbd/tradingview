"""ICT+ module (v8.5.7 / CORE-13): Reclaimed Block · Hidden CHoCH · CISD -> retest -> confirm -> BUY / SELL,
optional confluence filters (HTF rejection / displacement / FVG / liquidity sweep), 3 signal modes, 10 alert markers.
Read-only on the engine (RCB zones, CISD refs, pullback flags, FVG / zone touch flags, HTF flags, gate).
usage: python -X utf8 mk_ict_plus.py SMC_v8.5.5_EXNESS_CORE.py SMC_v8.5.7_EXNESS_CORE.py"""
import re, sys, ast

s = open(sys.argv[1], encoding='utf-8').read()


def rep(o, n, c=1):
    global s
    k = s.count(o)
    assert k == c, (o[:90], k)
    s = s.replace(o, n)


rep("# BUILD SMC-v8.5.5-EXNESS-CORE-11 (", "# BUILD SMC-v8.5.7-EXNESS-CORE-13 (")
rep("#  SMC / ICT SUITE v8.5.5  —  Exness Terminal (Indie) port  (v8.5.5 = v8.5.4 + ICT Unicorn full model draw)\n",
    "#  SMC / ICT SUITE v8.5.7  —  Exness Terminal (Indie) port  (v8.5.5 = v8.5.4 + ICT Unicorn full model draw;\n"
    "#  v8.5.7 = + ICT+ : Reclaimed Block / Hidden CHoCH / CISD setups, confluence filters, signal modes, alert markers)\n")
rep("@indicator('SMC v8.5.4 CORE EXNESS', overlay_main_pane=True)", "@indicator('SMC v8.5.7 CORE EXNESS', overlay_main_pane=True)")

# ---------------------------------------------------------------- setup record
rep("\n\ndef new_zs() -> ZS:", '''


@dataclass
class IxS:
    kind: int      # 0 Reclaimed Block · 1 Hidden CHoCH · 2 CISD
    bull: bool     # signal side (True = BUY)
    top: float     # zone (RB zone / HC candle / CISD leg)
    bottom: float
    lvl: float     # HC break level / CISD candle-open reference
    idx: int       # anchor bar (zone candle / reference candle)
    born: int
    st: int        # 0 HC zone waiting for the break · 1 waiting retest · 2 retested · 3 fired · 4 dead
    at: int        # bar it entered state 1 (life counts from here)
    rt: int        # last retest bar
    ext: float     # invalidation + stop reference (zone edge / leg extreme)
    dz: bool       # box drawn
    dl: bool       # line drawn


def new_zs() -> ZS:''')

# ---------------------------------------------------------------- params (appended LAST = calc signature order)
P = [
    "@param.bool('ix_rb', default=True, title='[ICT+] Reclaimed Block: BUY / SELL on RCB zone retest + confirmation')",
    "@param.bool('ix_hc', default=True, title='[ICT+] Hidden CHoCH: first FVG candle after a pullback, close through it before the regular CHoCH')",
    "@param.bool('ix_hc_zone', default=True, title='[ICT+] Hidden CHoCH: show detection zone')",
    "@param.bool('ix_cd', default=True, title='[ICT+] CISD in an established trend: level + signal')",
    "@param.bool('ix_cd_lvl', default=True, title='[ICT+] CISD: show candle-open reference level')",
    "@param.bool('ix_cd_close', default=True, title='[ICT+] CISD: require candle CLOSE beyond the open (off = wick)')",
    "@param.float('ix_cd_imp', default=1.5, min=0.0, max=10.0, step=0.1, title='[ICT+] CISD: impulsive delivery leg = at least N x ATR')",
    "@param.str('ix_inval', default='Close', options=['Close', 'Wick'], title='[ICT+] Invalidation: close or wick beyond zone / leg extreme')",
    "@param.str('ix_conf', default='Direction candle', options=['Direction candle', 'Strong candle'], title='[ICT+] Confirmation after retest (Strong = engulf / pin / close past previous bar)')",
    "@param.int('ix_win', default=40, min=5, max=300, title='[ICT+] Setup life in bars (and filter look-back)')",
    "@param.bool('ix_ev', default=True, title='[ICT+] Event labels (hCHoCH / CISD / ✖)')",
    "@param.bool('ix_retest', default=True, title='[ICT+] Show retest marks ↺')",
    "@param.bool('ix_f_htf', default=False, title='[ICT+] Filter: require HTF rejection (wick / sweep / manip / HTF FVG)')",
    "@param.bool('ix_f_disp', default=False, title='[ICT+] Filter: require displacement in the look-back')",
    "@param.bool('ix_f_fvg', default=False, title='[ICT+] Filter: require FVG confirmation (at FVG / FVG in last 3 bars)')",
    "@param.bool('ix_f_sw', default=False, title='[ICT+] Filter: require liquidity sweep (EQH/EQL/BSL/SSL/PDH...) in the look-back')",
    "@param.int('ix_fwin', default=15, min=1, max=200, title='[ICT+] Filter look-back in bars (displacement / sweep)')",
    "@param.int('ix_min', default=3, min=1, max=8, title='[ICT+] Minimum confluence for ★ ICT signal (concepts + conditions met)')",
    "@param.str('ix_mode', default='Combined', options=['Individual', 'Confluence', 'Combined'], title='[ICT+] Signal mode')",
    "@param.bool('ix_lbl', default=True, title='[ICT+] BUY / SELL labels')",
    "@param.bool('ix_lines', default=True, title='[ICT+] Entry / SL / TP lines')",
    "@param.bool('ix_alert', default=True, title='[ICT+] Alert outputs (10 hidden markers)')",
]
NAMES = [re.match(r"@param\.\w+\('(\w+)'", p).group(1) for p in P]
rep("@param.int('grade_a', default=9, min=1, max=20, title='A >=')\n",
    "@param.int('grade_a', default=9, min=1, max=20, title='A >=')\n" + '\n'.join(P) + '\n')
rep("dash_x, dash_y, dash_font, grade_ap, grade_a):", "dash_x, dash_y, dash_font, grade_ap, grade_a, " + ', '.join(NAMES) + "):")
# one more panel row -> bottom placement estimate +0.03 (documented)
rep("@param.float('dash_h', default=0.54,", "@param.float('dash_h', default=0.57,")

# ---------------------------------------------------------------- alert outputs (Indie has no alertcondition)
MK = ['Bullish Reclaimed Block', 'Bearish Reclaimed Block', 'Hidden Bullish CHoCH', 'Hidden Bearish CHoCH', 'Bullish CISD', 'Bearish CISD',
      'Confirmed BUY', 'Confirmed SELL', 'Combined Bullish Confluence', 'Combined Bearish Confluence']
dec = ''
for k, m in enumerate(MK):
    up = k % 2 == 0
    dec += "@plot.marker(title='ICT+ %s', color=color.rgba(%s, 1.0), style=plot.marker_style.NONE, position=plot.marker_position.%s, size=1)\n" % (
        m, '8, 153, 129' if up else '242, 54, 69', 'BELOW' if up else 'ABOVE')
rep("@plot.background(title='HTF bias tint', color=color.TRANSPARENT)\n",
    "@plot.background(title='HTF bias tint', color=color.TRANSPARENT)\n" + dec)
LIVE = ', '.join('plot.Marker(self.ix_mk[%d])' % k for k in range(10))
NAN = ', '.join(['plot.Marker(math.nan)'] * 10)
rep("        return plot.Background(self.bg_col)\n\n    # =========================================================================\n    # small helpers",
    "        return plot.Background(self.bg_col), " + LIVE + "\n\n    # =========================================================================\n    # small helpers")
n0 = len(re.findall(r"return plot\.Background\(([^()]*|[^()]*\([^()]*\))\)\n", s))
s = re.sub(r"(return plot\.Background\((?:[^()]*|[^()]*\([^()]*\))\))\n", r"\1, " + NAN + "\n", s)
assert n0 == 6, n0

# ---------------------------------------------------------------- state
rep("        self.uni_lb: list[LabelAbs] = []\n", '''        self.uni_lb: list[LabelAbs] = []
        # ---- ICT+ (Reclaimed Block / Hidden CHoCH / CISD)
        self.ix_s: list[IxS] = []
        self.ix_bx: list[Rectangle] = []
        self.ix_ln: list[LineSegment] = []
        self.ix_lb: list[LabelAbs] = []
        self.ix_seen: list[int] = []
        self.ix_k: list[bool] = [False, False, False, False, False, False]
        self.ix_mk: list[float] = [math.nan, math.nan, math.nan, math.nan, math.nan, math.nan, math.nan, math.nan, math.nan, math.nan]
        self.ix_pb_u = -1
        self.ix_pb_d = -1
        self.ix_cl_u = NA_I
        self.ix_cl_d = NA_I
        self.ix_disp_b = NA_I
        self.ix_disp_s = NA_I
        self.ix_dfvg_b = False
        self.ix_dfvg_s = False
        self.ix_on = False
        self.ix_side = 0
        self.ix_open = False
        self.ix_bar = NA_I
        self.ix_e = math.nan
        self.ix_sl = math.nan
        self.ix_tp: list[float] = [math.nan, math.nan, math.nan]
        self.ix_best = 0
        self.ix_state = ''
        self.ix_name = ''
        self.ix_ev_t = ''
        self.ix_ev_bar = NA_I
''')

# ---------------------------------------------------------------- call (after P7b features: FVG / zone touch flags, gate, HTF flags are final)
rep("        cisd_rel = rel_cnt_bear if self.st_cisd_bear else (rel_cnt_bull if self.st_cisd_bull else 0)\n", '''        cisd_rel = rel_cnt_bear if self.st_cisd_bear else (rel_cnt_bull if self.st_cisd_bull else 0)
        # ICT+ : Reclaimed Block / Hidden CHoCH / CISD -> retest -> confirm -> BUY / SELL
        for ixk in range(10):
            self.ix_mk[ixk] = math.nan
        self.ix_on = ix_rb or ix_hc or ix_cd
        if self.ix_on:
            strong = ix_conf == 'Strong candle'
            cf_b = is_bull and ((not strong) or engulf_bull or pin_bull or c > h1)
            cf_s = is_bear and ((not strong) or engulf_bear or pin_bear or c < l1)
            self.f_ix(atr, cf_b, cf_s, pre_trend, ix_rb, ix_hc, ix_cd, ix_hc_zone, ix_cd_lvl, ix_cd_close, ix_cd_imp, ix_inval == 'Close', ix_win, ix_fwin, ix_retest, ix_ev, ix_f_htf, ix_f_disp, ix_f_fvg, ix_f_sw, ix_min, ix_mode, ix_lbl, ix_lines, filled, fill_t, max_labels, lbl_off, t)
            if not ix_alert:
                for ixk2 in range(10):
                    self.ix_mk[ixk2] = math.nan
''')

# ---------------------------------------------------------------- panel row
rep("        self.prow('Watch', w_txt, fg)\n", "        if self.ix_on:\n            self.prow('ICT+', self.ix_txt(prec), self.c_uni)\n        self.prow('Watch', w_txt, fg)\n")

# ---------------------------------------------------------------- module
MOD = '''
    # =========================================================================
    # ICT+ (v8.5.7): Reclaimed Block · Hidden CHoCH · CISD
    #   detection -> (HC: break) -> retest of a reaction zone -> confirmation candle (closed bar) -> BUY / SELL
    #   one signal per structure; filters optional; existing HTF / PD gate applies (STRICT blocks, WARN = grey ⚠)
    # =========================================================================
    def ix_new(self, kind: int, bull: bool, top: float, bottom: float, lvl: float, idx: int, st: int, ext: float, show: bool) -> None:
        bi = self.bar_index
        col = self.c_bull if bull else self.c_bear
        t0 = self.bt(idx)
        y = lvl if not isnan(lvl) else (bottom if bull else top)
        rx = Rectangle(AbsolutePosition(t0, top), AbsolutePosition(self.t_far, bottom), line_color=ca(col, 30), bg_color=ca(col, 82))
        rx.line_style = line_style.DASHED
        ln = LineSegment(AbsolutePosition(t0, y), AbsolutePosition(self.t_far, y), color=ca(col, 15), line_style=line_style.DASHED, line_width=1)
        s = IxS(kind, bull, top, bottom, lvl, idx, bi, st, bi, NA_I, ext, False, False)
        if show and kind == 1 and self.live and self.ok_d():
            self.chart.draw(rx)
            s.dz = True
        if show and kind == 2 and self.live and self.ok_d():
            self.chart.draw(ln)
            s.dl = True
        self.ix_s.append(s)
        self.ix_bx.append(rx)
        self.ix_ln.append(ln)
        while len(self.ix_s) > 16:
            self.ix_del(0)

    def ix_del(self, i: int) -> None:
        s = self.ix_s[i]
        if s.dz and self.live and self.ok_e():
            self.chart.erase(self.ix_bx[i])
        if s.dl and self.live and self.ok_e():
            self.chart.erase(self.ix_ln[i])
        self.ix_s.pop(i)
        self.ix_bx.pop(i)
        self.ix_ln.pop(i)

    def ix_end(self, i: int, dead: bool) -> None:
        # fired (3) / dead (4): cut the box and the line at this bar, grey when dead
        s = self.ix_s[i]
        s.st = 4 if dead else 3
        y = s.lvl if not isnan(s.lvl) else (s.bottom if s.bull else s.top)
        if s.dz:
            rx = self.ix_bx[i]
            rx.point_b = AbsolutePosition(self.t_now, s.bottom)
            if dead:
                rx.bg_color = ca(self.c_inv, 90)
                rx.line_color = ca(self.c_inv, 60)
            if self.live and self.ok_d():
                self.chart.draw(rx)
        if s.dl:
            ln = self.ix_ln[i]
            ln.point_b = AbsolutePosition(self.t_now, y)
            if dead:
                ln.color = ca(self.c_inv, 40)
            if self.live and self.ok_d():
                self.chart.draw(ln)

    def ix_mark(self, up: bool, y: float, txt: str, col: Color) -> None:
        lb = LabelAbs(txt, AbsolutePosition(self.t_now, y), font_size=self.zf, text_color=col, bg_color=color.TRANSPARENT, callout_position=callout_position.TOP_RIGHT if up else callout_position.BOTTOM_RIGHT)
        if self.live and self.ok_d():
            self.chart.draw(lb)
        self.ix_lb.append(lb)
        while len(self.ix_lb) > 30:
            if self.live and self.ok_e():
                self.chart.erase(self.ix_lb[0])
            self.ix_lb.pop(0)

    def ix_note(self, txt: str) -> None:
        self.ix_ev_t = txt
        self.ix_ev_bar = self.bar_index

    def ix_flt(self, bull: bool, k: int, win: int) -> bool:
        # 0 HTF rejection · 1 displacement · 2 displacement candle left an FVG · 3 FVG confirmation · 4 liquidity sweep
        bi = self.bar_index
        if k == 0:
            return (self.ft_htf_rej_bull or self.ft_htf_sweep_dn or self.ft_in_htf_fvg_b or self.ft_htf_manip_bull) if bull else (self.ft_htf_rej_bear or self.ft_htf_sweep_up or self.ft_in_htf_fvg_s or self.ft_htf_manip_bear)
        if k == 1:
            return (self.ix_disp_b >= 0 and bi - self.ix_disp_b <= win) if bull else (self.ix_disp_s >= 0 and bi - self.ix_disp_s <= win)
        if k == 2:
            return (self.ix_dfvg_b and bi - self.ix_disp_b <= win) if bull else (self.ix_dfvg_s and bi - self.ix_disp_s <= win)
        if k == 3:
            return (self.ft_at_bull_fvg or (self.bull_fvg_bar >= 0 and bi - self.bull_fvg_bar <= 3)) if bull else (self.ft_at_bear_fvg or (self.bear_fvg_bar >= 0 and bi - self.bear_fvg_bar <= 3))
        return (self.swept_low_bar >= 0 and bi - self.swept_low_bar <= win) if bull else (self.swept_high_bar >= 0 and bi - self.swept_high_bar <= win)

    def ix_track(self) -> None:
        bi = self.bar_index
        h = self.high[0]
        l = self.low[0]
        if self.ix_open and bi > self.ix_bar:
            lg = self.ix_side == 1
            if (lg and l <= self.ix_sl) or ((not lg) and h >= self.ix_sl):
                self.ix_open = False
                self.ix_state = '✖ SL' if self.ix_best == 0 else ('TP' + str(self.ix_best) + ' ✔ then SL')
            else:
                while self.ix_best < 3 and ((lg and h >= self.ix_tp[self.ix_best]) or ((not lg) and l <= self.ix_tp[self.ix_best])):
                    self.ix_best += 1
                if self.ix_best == 3:
                    self.ix_open = False
                    self.ix_state = 'TP3 ✔'
                elif self.ix_best > 0:
                    self.ix_state = 'TP' + str(self.ix_best) + ' ✔ running'

    def f_ix(self, aV: float, cf_b: bool, cf_s: bool, pre_trend: str, rb_on: bool, hc_on: bool, cd_on: bool, hc_zone: bool, cd_lvl: bool, cd_close: bool, cd_imp: float, inv_close: bool, win: int, fwin: int, retest: bool, ev_on: bool, f_htf: bool, f_disp: bool, f_fvg: bool, f_sw: bool, min_conf: int, mode: str, lbl: bool, lines: bool, filled: bool, fill_t: int, mx: int, lbl_off: float, t: float) -> None:
        bi = self.bar_index
        h = self.high[0]
        l = self.low[0]
        c = self.close[0]
        self.ix_track()
        # displacement memory (filter B): strong BOS leg, or a wide-body candle (previous bar) that left an FVG now
        r1 = self.high[1] - self.low[1]
        big1 = r1 >= 1.2 * aV and abs(self.close[1] - self.open[1]) >= 0.6 * r1
        if self.ft_disp_bull or (big1 and self.ft_new_bull_fvg):
            self.ix_disp_b = bi
            self.ix_dfvg_b = big1 and self.ft_new_bull_fvg
        if self.ft_disp_bear or (big1 and self.ft_new_bear_fvg):
            self.ix_disp_s = bi
            self.ix_dfvg_s = big1 and self.ft_new_bear_fvg
        # ---- 1 · Reclaimed Block = the engine's RCB zone (CHoCH -> LL / HH candle, 50% discount / premium check)
        if rb_on and (self.st_bull_choch or self.st_bear_choch):
            for z in self.zones:
                if z.kind == 'RCB' and (not z.broken) and z.bull == self.st_bull_choch:
                    key = z.idx * 2 + (1 if z.bull else 0)
                    seen = False
                    for kq in self.ix_seen:
                        if kq == key:
                            seen = True
                    if not seen:
                        self.ix_seen.append(key)
                        if len(self.ix_seen) > 40:
                            self.ix_seen.pop(0)
                        self.ix_new(0, z.bull, z.top, z.bottom, math.nan, z.idx, 1, z.bottom if z.bull else z.top, False)
                        self.ix_mk[0 if z.bull else 1] = c
                        self.ix_note('RB' + ('▲ ' if z.bull else '▼ ') + px(z.bottom, self.prec) + '–' + px(z.top, self.prec))
        # ---- 2 · Hidden CHoCH: trend -> pullback -> first FVG of the next leg -> its first candle = detection zone
        if hc_on:
            if self.st_pb_up and self.st_trend == 'BULLISH':
                self.ix_pb_u = bi
            if self.st_pb_dn and self.st_trend == 'BEARISH':
                self.ix_pb_d = bi
            if self.ft_new_bull_fvg and self.ix_pb_u >= 0 and bi - 2 >= self.ix_pb_u and self.st_trend == 'BULLISH':
                for i in range(len(self.ix_s) - 1, -1, -1):
                    if self.ix_s[i].kind == 1 and self.ix_s[i].st == 0 and not self.ix_s[i].bull:
                        self.ix_del(i)
                self.ix_new(1, False, self.high[2], self.low[2], self.low[2], bi - 2, 0, math.nan, hc_zone)
                self.ix_pb_u = -1
            if self.ft_new_bear_fvg and self.ix_pb_d >= 0 and bi - 2 >= self.ix_pb_d and self.st_trend == 'BEARISH':
                for i2 in range(len(self.ix_s) - 1, -1, -1):
                    if self.ix_s[i2].kind == 1 and self.ix_s[i2].st == 0 and self.ix_s[i2].bull:
                        self.ix_del(i2)
                self.ix_new(1, True, self.high[2], self.low[2], self.high[2], bi - 2, 0, math.nan, hc_zone)
                self.ix_pb_d = -1
            for j in range(len(self.ix_s) - 1, -1, -1):
                q = self.ix_s[j]
                if q.kind != 1 or q.st != 0 or q.born >= bi:
                    continue
                n = min(bi - q.idx + 1, 490)
                if q.bull:
                    if pre_trend != 'BEARISH' or self.st_bull_choch or bi - q.born > win * 3:
                        self.ix_end(j, True)
                    elif c > q.lvl and (isnan(self.major_high) or c < self.major_high):
                        q.st = 1
                        q.at = bi
                        q.ext = self.ll_n(n, 0)
                        self.ix_mk[2] = c
                        self.ix_note('hCHoCH▲ ' + px(q.lvl, self.prec))
                else:
                    if pre_trend != 'BULLISH' or self.st_bear_choch or bi - q.born > win * 3:
                        self.ix_end(j, True)
                    elif c < q.lvl and (isnan(self.major_low) or c > self.major_low):
                        q.st = 1
                        q.at = bi
                        q.ext = self.hh_n(n, 0)
                        self.ix_mk[3] = c
                        self.ix_note('hCHoCH▼ ' + px(q.lvl, self.prec))
                if q.st == 1:
                    col = self.c_bull if q.bull else self.c_bear
                    lnh = self.ix_ln[j]
                    lnh.point_b = AbsolutePosition(self.t_now, q.lvl)
                    lnh.line_style = line_style.DASHED
                    if self.live and self.ok_d():
                        self.chart.draw(lnh)
                        q.dl = True
                    if ev_on:
                        self.ix_mark(q.bull, l - aV * lbl_off * 2.0 if q.bull else h + aV * lbl_off * 2.0, 'hCHoCH▲' if q.bull else 'hCHoCH▼', col)
        # ---- 3 · CISD inside an established trend (bearish CISD needs a bullish trend and vice versa); one per delivery leg
        if cd_on:
            if pre_trend == 'BULLISH' and (not isnan(self.cisd_up_ref)) and self.cisd_up_ref_bar != self.ix_cl_u and ((c < self.cisd_up_ref) if cd_close else (l < self.cisd_up_ref)):
                self.ix_cl_u = self.cisd_up_ref_bar
                ex = self.hh_n(min(bi - self.cisd_up_ref_bar + 1, 490), 0)
                if ex - self.cisd_up_ref >= cd_imp * aV:
                    self.ix_new(2, False, ex, self.cisd_up_ref, self.cisd_up_ref, self.cisd_up_ref_bar, 1, ex, cd_lvl)
                    self.ix_mk[5] = c
                    self.ix_note('CISD▼ ' + px(self.cisd_up_ref, self.prec))
                    if ev_on:
                        self.ix_mark(False, h + aV * lbl_off * 2.0, 'CISD▼', self.c_bear)
            if pre_trend == 'BEARISH' and (not isnan(self.cisd_dn_ref)) and self.cisd_dn_ref_bar != self.ix_cl_d and ((c > self.cisd_dn_ref) if cd_close else (h > self.cisd_dn_ref)):
                self.ix_cl_d = self.cisd_dn_ref_bar
                ex2 = self.ll_n(min(bi - self.cisd_dn_ref_bar + 1, 490), 0)
                if self.cisd_dn_ref - ex2 >= cd_imp * aV:
                    self.ix_new(2, True, self.cisd_dn_ref, ex2, self.cisd_dn_ref, self.cisd_dn_ref_bar, 1, ex2, cd_lvl)
                    self.ix_mk[4] = c
                    self.ix_note('CISD▲ ' + px(self.cisd_dn_ref, self.prec))
                    if ev_on:
                        self.ix_mark(True, l - aV * lbl_off * 2.0, 'CISD▲', self.c_bull)
        # ---- retest of a reaction zone -> confirmation candle
        for k in range(6):
            self.ix_k[k] = False
        cb: list[int] = []
        cs: list[int] = []
        for i3 in range(len(self.ix_s)):
            s = self.ix_s[i3]
            if s.st == 0 or s.st >= 3:
                continue
            if bi - s.at > win:
                self.ix_end(i3, True)
                continue
            inv = False
            if s.bull:
                inv = (c < s.ext) if inv_close else (l < s.ext)
            else:
                inv = (c > s.ext) if inv_close else (h > s.ext)
            if inv:
                self.ix_end(i3, True)
                if ev_on:
                    self.ix_mark(s.bull, l - aV * lbl_off * 2.0 if s.bull else h + aV * lbl_off * 2.0, '✖', self.c_inv)
                continue
            self.ix_k[s.kind + (0 if s.bull else 3)] = True
            touch = False
            if s.bull:
                if s.kind == 0:
                    touch = l <= s.top
                elif s.kind == 1:
                    touch = l <= s.top or self.ft_at_bull_fvg or self.ft_at_demand or self.ft_at_support
                else:
                    touch = l <= s.lvl or self.ft_at_bull_fvg or self.ft_at_demand or self.ft_at_support
            else:
                if s.kind == 0:
                    touch = h >= s.bottom
                elif s.kind == 1:
                    touch = h >= s.bottom or self.ft_at_bear_fvg or self.ft_at_supply or self.ft_at_resist
                else:
                    touch = h >= s.lvl or self.ft_at_bear_fvg or self.ft_at_supply or self.ft_at_resist
            if touch and bi > s.at:
                if s.st == 1 and retest:
                    self.ix_mark(s.bull, l - aV * lbl_off if s.bull else h + aV * lbl_off, '↺', ca(self.c_bull if s.bull else self.c_bear, 30))
                s.st = 2
                s.rt = bi
            if s.st == 2:
                if bi - s.rt > 3:
                    s.st = 1
                elif (s.bull and cf_b) or ((not s.bull) and cf_s):
                    if s.bull:
                        cb.append(i3)
                    else:
                        cs.append(i3)
        if len(cb) > 0:
            self.ix_fire(True, cb, aV, fwin, f_htf, f_disp, f_fvg, f_sw, min_conf, mode, lbl, lines, filled, fill_t, mx, lbl_off, t)
        if len(cs) > 0:
            self.ix_fire(False, cs, aV, fwin, f_htf, f_disp, f_fvg, f_sw, min_conf, mode, lbl, lines, filled, fill_t, mx, lbl_off, t)
        while len(self.ix_s) > 0 and self.ix_s[0].st >= 3 and bi - self.ix_s[0].at > 200:
            self.ix_del(0)

    def ix_fire(self, bull: bool, ids: list[int], aV: float, win: int, f_htf: bool, f_disp: bool, f_fvg: bool, f_sw: bool, min_conf: int, mode: str, lbl: bool, lines: bool, filled: bool, fill_t: int, mx: int, lbl_off: float, t: float) -> None:
        bi = self.bar_index
        h = self.high[0]
        l = self.low[0]
        c = self.close[0]
        fa = self.ix_flt(bull, 0, win)
        fb = self.ix_flt(bull, 1, win)
        fbf = self.ix_flt(bull, 2, win)
        ff = self.ix_flt(bull, 3, win)
        fs = self.ix_flt(bull, 4, win)
        g = self.ft_gate_up if bull else self.ft_gate_dn
        if g == 0 or (f_htf and not fa) or (f_disp and not fb) or (f_fvg and not ff) or (f_sw and not fs):
            return
        o3 = 0 if bull else 3
        nk = (1 if self.ix_k[o3] else 0) + (1 if self.ix_k[o3 + 1] else 0) + (1 if self.ix_k[o3 + 2] else 0)
        score = nk + (1 if fa else 0) + (1 if fb else 0) + (1 if fbf else 0) + (1 if ff else 0) + (1 if fs else 0)
        conf = score >= min_conf
        if mode == 'Confluence' and not conf:
            return
        h0 = False
        h1 = False
        h2 = False
        sl = math.nan
        for i in ids:
            s = self.ix_s[i]
            if s.kind == 0:
                h0 = True
            elif s.kind == 1:
                h1 = True
            else:
                h2 = True
            if isnan(sl) or (bull and s.ext < sl) or ((not bull) and s.ext > sl):
                sl = s.ext
            self.ix_end(i, False)
        names = ('RB' if h0 else '') + ('+' if h0 and h1 else '') + ('hCHoCH' if h1 else '') + ('+' if (h0 or h1) and h2 else '') + ('CISD' if h2 else '')
        sl = sl - aV * 0.1 if bull else sl + aV * 0.1
        ent = c
        risk = (ent - sl) if bull else (sl - ent)
        if risk <= 0:
            return
        dd = 1.0 if bull else -1.0
        tp3 = ent + dd * 3.0 * risk
        lq = self.nearest_liq(bull, ent)
        if (not isnan(lq)) and abs(lq - ent) > 2.0 * risk:
            tp3 = lq
        self.ix_side = 1 if bull else -1
        self.ix_open = True
        self.ix_bar = bi
        self.ix_e = ent
        self.ix_sl = sl
        self.ix_tp[0] = ent + dd * risk
        self.ix_tp[1] = ent + dd * 2.0 * risk
        self.ix_tp[2] = tp3
        self.ix_best = 0
        self.ix_state = 'open'
        self.ix_name = names
        self.ix_mk[6 if bull else 7] = c
        if conf:
            self.ix_mk[8 if bull else 9] = c
        col = (self.c_bull if bull else self.c_bear) if g == 2 else self.c_inv
        rr = ' · ' + f1(abs(tp3 - ent) / risk) + 'R'
        y0 = l - aV * lbl_off * 3.0 if bull else h + aV * lbl_off * 3.0
        # Individual = concept label · Confluence = ★ ICT label only when confluence is met · Combined = concept label, ★ when met
        if lbl and mode == 'Confluence':
            self.add_label(bull, y0, '★ ICT ' + ('BUY' if bull else 'SELL') + (' ⚠' if g == 1 else '') + ' · ' + names + ' · ' + str(score) + '✓' + rr, col, filled, fill_t, mx, t)
        elif lbl:
            self.add_label(bull, y0, ('★ ' if (conf and mode == 'Combined') else ('▲ ' if bull else '▼ ')) + names + (' BUY' if bull else ' SELL') + (' ⚠' if g == 1 else '') + ' · ' + str(score) + '✓' + rr, col, filled, fill_t, mx, t)
        if lines:
            self.uni_lines(t, ent, sl, self.ix_tp[0], self.ix_tp[1], tp3)

    def ix_txt(self, prec: int) -> str:
        if self.ix_side != 0 and self.ix_bar >= self.ix_ev_bar:
            return self.ix_name + (' BUY @ ' if self.ix_side == 1 else ' SELL @ ') + px(self.ix_e, prec) + ' · SL ' + px(self.ix_sl, prec) + ' · TP ' + px(self.ix_tp[0], prec) + ' / ' + px(self.ix_tp[1], prec) + ' / ' + px(self.ix_tp[2], prec) + ' · ' + self.ix_state + ' · ' + str(self.eng_bi - self.ix_bar) + 'b ago'
        if self.ix_ev_t != '':
            return self.ix_ev_t + ' · ' + str(self.eng_bi - self.ix_ev_bar) + 'b ago · waiting retest'
        return '—'
'''
rep("\n    # =========================================================================\n    # L5 HTF\n", MOD + "\n    # =========================================================================\n    # L5 HTF\n")

ast.parse(s)
open(sys.argv[2], 'w', encoding='utf-8', newline='').write(s)
print('ok', len(s.encode('utf-8')))
