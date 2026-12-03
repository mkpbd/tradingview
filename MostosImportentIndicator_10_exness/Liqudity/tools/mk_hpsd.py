"""v3.8.9 = v3.8.8 + High Probability Supply & Demand (optional module, own state, read-only on the engine).
Uses the zone engine's new OB (base candle before the displacement) or, if there is none, its SD zone
(displacement + FVG): quality score 0..6, 50% mitigation rule, near-miss + liquidity sweep ("strong"),
selectable reversal confirmation, BUY / SELL with entry / SL / TP. 8 invisible plot markers = alert sources.
usage: python mk_hpsd.py   (reads liqudity_trap_trading.v3.8.8.py, writes liqudity_trap_trading.v3.8.9.py)
then:  python mk_compact.py ../liqudity_trap_trading.v3.8.9.py"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
SRC = HERE / 'liqudity_trap_trading.v3.8.8.py'
DST = HERE / 'liqudity_trap_trading.v3.8.9.py'
s = SRC.read_text(encoding='utf-8')


def rep(o, n, c=1):
    global s
    k = s.count(o)
    if k != c:
        sys.exit(f'anchor found {k}x (want {c}): {o[:90]!r}')
    s = s.replace(o, n)


rep("# Liquidity + S/D + Price Action v3.8.8  —  Exness Terminal (Indie) port, PHASE 1\n",
    "# Liquidity + S/D + Price Action v3.8.9  —  Exness Terminal (Indie) port, PHASE 1\n"
    "# v3.8.9 (2026-12-03): + High Probability Supply & Demand (score, 50% rule, near-miss sweep, confirmation, signal)\n")
rep("@indicator('LQ-SD-PA v3.8.8 EXNESS P1', overlay_main_pane=True)", "@indicator('LQ-SD-PA v3.8.9 EXNESS P1', overlay_main_pane=True)")
rep("TableCell('LQ-SD-PA v3.8.8', text_color", "TableCell('LQ-SD-PA v3.8.9', text_color")

# ---------------------------------------------------------------- dataclass
rep("@dataclass\nclass HPoi:\n",
    "@dataclass\nclass Hsd:\n"
    "    bull: bool\n    kind: str\n    left_t: float\n    top: float\n    bot: float\n    reg: int\n    disp: bool\n    bos: bool\n    liq0: bool\n"
    "    score: int\n    shown: bool\n    mit: int\n    dead: bool\n    liq: float\n    liq_sw: bool\n    near: float\n    near_ok: bool\n    near_sw: bool\n"
    "    sw_t: float\n    sw_p: float\n    st: str\n\n\n"
    "@dataclass\nclass HPoi:\n")

# ---------------------------------------------------------------- params (after Dual Trap)
rep("title='[Dual Trap] Colours (bull / bear)')\n",
    "title='[Dual Trap] Colours (bull / bear)')\n"
    "@param.bool('hs_on', default=True, title='[HP S&D] High Probability Supply & Demand: enable (needs Supply / demand zones ON)')\n"
    "@param.bool('hs_sup', default=True, title='[HP S&D] Supply zones')\n"
    "@param.bool('hs_dem', default=True, title='[HP S&D] Demand zones')\n"
    "@param.bool('hs_fvg', default=True, title='[HP S&D] FVG / imbalance filter')\n"
    "@param.bool('hs_bos', default=True, title='[HP S&D] BOS confirmation filter (swing high / low broken by the displacement)')\n"
    "@param.bool('hs_50', default=True, title='[HP S&D] 50% mitigation rule (off = first touch)')\n"
    "@param.bool('hs_liq', default=False, title='[HP S&D] Liquidity sweep filter (sweep before the entry)')\n"
    "@param.bool('hs_conf', default=True, title='[HP S&D] Reversal confirmation required')\n"
    "@param.int('hs_swing', default=3, min=1, max=20, title='[HP S&D] Swing length for the liquidity in front of the zone')\n"
    "@param.float('hs_disp', default=1.5, min=0.3, step=0.1, title='[HP S&D] Displacement sensitivity: candle body >= ATR x')\n"
    "@param.int('hs_fresh', default=150, min=10, max=1000, title='[HP S&D] Freshness: max zone age for a signal (bars)')\n"
    "@param.int('hs_touch', default=2, min=1, max=6, title='[HP S&D] Max zone touches')\n"
    "@param.int('hs_min', default=4, min=1, max=6, title='[HP S&D] Min quality score (of 6)')\n"
    "@param.str('hs_c_mode', default='Any selected', options=['Any selected', 'All selected'], title='[HP S&D] Confirmation: any / all of the selected')\n"
    "@param.bool('hs_c_pin', default=True, title='[HP S&D] Confirm: pin bar')\n"
    "@param.bool('hs_c_eng', default=True, title='[HP S&D] Confirm: engulfing')\n"
    "@param.bool('hs_c_rej', default=True, title='[HP S&D] Confirm: rejection candle (wick >= 50%)')\n"
    "@param.bool('hs_c_st', default=False, title='[HP S&D] Confirm: BOS / CHoCH (internal or external)')\n"
    "@param.bool('hs_c_fvg', default=False, title='[HP S&D] Confirm: new FVG')\n"
    "@param.bool('hs_mid', default=True, title='[HP S&D] Show zone 50% midpoint + status')\n"
    "@param.bool('hs_lvls', default=True, title='[HP S&D] Show entry / SL / TP')\n"
    "@param.bool('hs_box', default=True, title='[HP S&D] Show HP zone box (filled area)')\n"
    "@param.bool('zone_clear', default=True, title='Supply / demand zones: clear fill (off = faint, as in the Pine file)')\n")
rep("dt_zones, dt_labels, dt_lvls, dt_max, dt_col):\n",
    "dt_zones, dt_labels, dt_lvls, dt_max, dt_col, hs_on, hs_sup, hs_dem, hs_fvg, hs_bos, hs_50, hs_liq, hs_conf, hs_swing, hs_disp, hs_fresh, hs_touch, hs_min, hs_c_mode, hs_c_pin, hs_c_eng, hs_c_rej, hs_c_st, hs_c_fvg, hs_mid, hs_lvls, hs_box, zone_clear):\n")

# ---------------------------------------------------------------- plot outputs (invisible alert sources, appended last)
MK = ''.join(f"@plot.marker(title='HP S&D: {tt}', color=color.rgba({cc}, 1.0), style=plot.marker_style.NONE, position=plot.marker_position.{pp}, size=1)\n"
             for tt, cc, pp in (('new supply zone', '242, 54, 69', 'ABOVE'), ('new demand zone', '8, 153, 129', 'BELOW'),
                                ('supply 50% mitigated', '242, 54, 69', 'ABOVE'), ('demand 50% mitigated', '8, 153, 129', 'BELOW'),
                                ('bearish sweep + supply confirmation', '242, 54, 69', 'ABOVE'), ('bullish sweep + demand confirmation', '8, 153, 129', 'BELOW'),
                                ('confirmed SELL', '242, 54, 69', 'ABOVE'), ('confirmed BUY', '8, 153, 129', 'BELOW')))
rep("class Main(MainContext):\n", MK + "class Main(MainContext):\n")
rep("plot.Marker(math.nan), plot.Marker(math.nan), plot.Marker(math.nan), plot.Marker(math.nan)\n",
    "plot.Marker(math.nan), plot.Marker(math.nan), plot.Marker(math.nan), plot.Marker(math.nan)" + ", plot.Marker(math.nan)" * 8 + "\n")
rep("plot.Marker(self.dt_mk[2]), plot.Marker(self.dt_mk[3])\n",
    "plot.Marker(self.dt_mk[2]), plot.Marker(self.dt_mk[3])" + ''.join(f", plot.Marker(self.hs_mk[{k}])" for k in range(8)) + "\n")

# ---------------------------------------------------------------- state
rep("        self.d_dt = ''\n",
    "        self.d_dt = ''\n"
    "        # High Probability Supply & Demand (own state)\n"
    "        self.hs_mk: list[float] = [math.nan, math.nan, math.nan, math.nan, math.nan, math.nan, math.nan, math.nan]\n"
    "        self.hss: list[Hsd] = []\n"
    "        self.hs_ln: list[LineSegment] = []\n"
    "        self.hs_lb: list[LabelAbs] = []\n"
    "        self.hs_lad: list[LineSegment] = []\n"
    "        for _h in range(5):\n"
    "            self.hs_lad.append(LineSegment(AbsolutePosition(0.0, 0.0), AbsolutePosition(0.0, 0.0), line_width=1))\n"
    "        self.hs_show = True\n"
    "        self.hs_bx: list[Rectangle] = []\n"
    "        self.hs_bx_on = True\n"
    "        self.z_clr = True\n"
    "        self.hs_last = ''\n"
    "        self.d_hs = ''\n")

# ---------------------------------------------------------------- hook: after the Dual Trap step
rep("dt_zones, dt_labels, dt_lvls, dt_max, dt_col)\n",
    "dt_zones, dt_labels, dt_lvls, dt_max, dt_col)\n"
    "        for k in range(8):\n"
    "            self.hs_mk[k] = math.nan\n"
    "        self.hs_bx_on = hs_box\n"
    "        if hs_on:\n"
    "            hs_cb: list[bool] = [bull_pin, bull_eng, bull and rng > 0 and dn_wick >= 0.5 * rng, ch_up or ech_up or bos_up or ebos_up, bull_fvg]\n"
    "            hs_cs: list[bool] = [bear_pin, bear_eng, bear and rng > 0 and up_wick >= 0.5 * rng, ch_dn or ech_dn or bos_dn or ebos_dn, bear_fvg]\n"
    "            hs_use: list[bool] = [hs_c_pin, hs_c_eng, hs_c_rej, hs_c_st, hs_c_fvg]\n"
    "            self.hs_step(bi, t, h, l, c, atr, tf_sec, prec, hs_cb, hs_cs, hs_use, hs_c_mode == 'All selected', bias_ok_l, bias_ok_s, sl_pad, rr_mult, sweep_look, hs_sup, hs_dem, hs_fvg, hs_bos, hs_50, hs_liq, hs_conf, hs_swing, hs_disp, hs_fresh, hs_touch, hs_min, hs_mid, hs_lvls)\n")

# ---------------------------------------------------------------- dashboard row
rep("            self.drow('Dual Trap', self.d_dt, n)\n",
    "            self.drow('Dual Trap', self.d_dt, n)\n"
    "        if self.d_hs != '':\n"
    "            self.drow('HP S&D', self.d_hs, n)\n")

# ---------------------------------------------------------------- methods (before zone_add)
HS = '''    # ---- High Probability Supply & Demand: qualifies new OB / SD zones · 50% rule · confirmation · signal
    def hs_cap(self, p: Hsd) -> str:
        return ('HP▲ DEMAND' if p.bull else 'HP▼ SUPPLY') + ' Q' + str(p.score) + ' · ' + p.st

    def hs_end(self, i: int, t: float, st: str) -> None:
        p = self.hss[i]
        p.dead = True
        p.st = st
        if p.shown and self.hs_show:
            mid = (p.top + p.bot) * 0.5
            self.hs_ln[i].point_b = AbsolutePosition(t, mid)
            self.chart.draw(self.hs_ln[i])
            self.hs_lb[i].text = self.hs_cap(p)
            self.chart.draw(self.hs_lb[i])
        if p.shown and self.hs_bx_on:
            bx = self.hs_bx[i]
            bx.point_b = AbsolutePosition(t, p.bot)
            colx = self.c_bull if p.bull else self.c_bear
            bx.bg_color = colx(0.07)
            self.chart.draw(bx)

    def hs_step(self, bi: int, t: float, h: float, l: float, c: float, atr: float, tf_sec: float, prec: int, cf_b: list[bool], cf_s: list[bool], use: list[bool], all_c: bool, ok_l: bool, ok_s: bool, sl_pad: float, rr: float, look: int, on_s: bool, on_d: bool, f_fvg: bool, f_bos: bool, r50: bool, f_liq: bool, f_conf: bool, sw_n: int, disp_k: float, fresh: int, max_t: int, min_q: int, show_mid: bool, show_lv: bool) -> None:
        self.hs_show = show_mid
        t2 = self.time[2]
        # 1 · register this bar's new zones: OB (base candle) preferred, else the SD (displacement + FVG) zone
        for z in self.zones:
            if z.left_t != t2 or z.flipped or not (z.kind == 'OB' or z.kind == 'SD') or (z.is_supply and not on_s) or ((not z.is_supply) and not on_d):
                continue
            skip = False
            for q in self.hss:
                if q.left_t == t2 and q.bull == (not z.is_supply):
                    skip = True
            if z.kind == 'SD':
                for z2 in self.zones:
                    if z2.kind == 'OB' and z2.left_t == t2 and z2.is_supply == z.is_supply:
                        skip = True
            if skip:
                continue
            bull = not z.is_supply
            bos = (self.res_brk_bar != NA and self.res_brk_bar >= bi - 1) if bull else (self.sup_brk_bar != NA and self.sup_brk_bar >= bi - 1)
            liq0 = self.recent(self.last_ssl_bar if bull else self.last_bsl_bar, look)
            disp = abs(self.close[1] - self.open[1]) >= disp_k * atr
            self.hss.append(Hsd(bull, z.kind, z.left_t, z.top, z.bot, bi, disp, bos, liq0, 0, False, NA, False, math.nan, False, math.nan, False, False, 0.0, math.nan, 'wait 50%' if r50 else 'wait touch'))
            self.hs_ln.append(LineSegment(AbsolutePosition(z.left_t, z.top), AbsolutePosition(t, z.top)))
            self.hs_lb.append(LabelAbs('', AbsolutePosition(z.left_t, z.top)))
            self.hs_bx.append(Rectangle(AbsolutePosition(z.left_t, z.top), AbsolutePosition(t, z.bot)))
            while len(self.hss) > 8:
                if self.hss[0].shown and self.hs_show:
                    self.chart.erase(self.hs_ln[0])
                    self.chart.erase(self.hs_lb[0])
                if self.hss[0].shown and self.hs_bx_on:
                    self.chart.erase(self.hs_bx[0])
                self.hss.pop(0)
                self.hs_ln.pop(0)
                self.hs_lb.pop(0)
                self.hs_bx.pop(0)
        s_lo = piv_lo(self.low, sw_n, bi + 1)
        s_hi = piv_hi(self.high, sw_n, bi + 1)
        txt_d = ''
        txt_s = ''
        for i in range(len(self.hss)):
            p = self.hss[i]
            if p.dead:
                continue
            zi = -1
            for j in range(len(self.zones)):
                zz = self.zones[j]
                if zz.left_t == p.left_t and zz.kind == p.kind and zz.is_supply == (not p.bull) and not zz.flipped:
                    zi = j
            if zi < 0 or (p.bull and c < p.bot) or ((not p.bull) and c > p.top):
                self.hs_end(i, t, '✖ invalid')
                continue
            z = self.zones[zi]
            mid = (p.top + p.bot) * 0.5
            if p.mit == NA and bi > p.reg:
                # liquidity in front of the zone: own pivot swept, or an engine sweep after the zone formed
                hit = False
                nsw = False
                if p.bull:
                    if (not isnan(s_lo)) and s_lo > p.top and bi - sw_n > p.reg and (isnan(p.liq) or s_lo < p.liq):
                        p.liq = s_lo
                    hit = ((not isnan(p.liq)) and l < p.liq) or self.last_ssl_bar == bi
                    # near miss: came within 0.5 ATR without touching, moved away >= 1 ATR, later swept below that low
                    if isnan(p.near) and l > p.top and l <= p.top + 0.5 * atr:
                        p.near = l
                    if (not isnan(p.near)) and (not p.near_ok) and h >= p.near + atr:
                        p.near_ok = True
                    nsw = p.near_ok and (not p.near_sw) and l < p.near
                else:
                    if (not isnan(s_hi)) and s_hi < p.bot and bi - sw_n > p.reg and (isnan(p.liq) or s_hi > p.liq):
                        p.liq = s_hi
                    hit = ((not isnan(p.liq)) and h > p.liq) or self.last_bsl_bar == bi
                    if isnan(p.near) and h < p.bot and h >= p.bot - 0.5 * atr:
                        p.near = h
                    if (not isnan(p.near)) and (not p.near_ok) and l <= p.near - atr:
                        p.near_ok = True
                    nsw = p.near_ok and (not p.near_sw) and h > p.near
                if nsw:
                    p.near_sw = True
                if (hit or nsw) and not p.liq_sw:
                    p.liq_sw = True
                    p.sw_t = t
                    p.sw_p = l if p.bull else h
            sc = (1 if p.disp else 0) + 1 + (1 if p.bos else 0) + (1 if z.tests == 0 else 0) + (1 if (p.liq0 or p.liq_sw) else 0) + (1 if p.near_sw else 0)
            chg = sc != p.score
            p.score = sc
            if not p.shown:
                if sc < min_q or (f_bos and not p.bos):
                    continue
                # f_fvg: every OB / SD zone of the engine is born from a displacement that left an FVG
                p.shown = True
                self.hs_mk[1 if p.bull else 0] = mid
                col = self.c_bull if p.bull else self.c_bear
                ln = self.hs_ln[i]
                ln.point_a = AbsolutePosition(p.left_t, mid)
                ln.point_b = AbsolutePosition(t + 500.0 * tf_sec, mid)
                ln.color = col(0.8)
                ln.line_style = line_style.DASHED
                lb = self.hs_lb[i]
                lb.position = AbsolutePosition(p.left_t, mid)
                lb.font_size = self.lf
                lb.text_color = color.WHITE
                lb.bg_color = col(0.7)
                lb.callout_position = callout_position.TOP_RIGHT if p.bull else callout_position.BOTTOM_RIGHT
                if show_mid:
                    self.chart.draw(ln)
                if self.hs_bx_on:
                    bx = self.hs_bx[i]
                    bx.point_a = AbsolutePosition(p.left_t, p.top)
                    bx.point_b = AbsolutePosition(t + 500.0 * tf_sec, p.bot)
                    bx.line_color = col(0.9)
                    bx.bg_color = col(0.2)
                    self.chart.draw(bx)
                chg = True
            lvl = mid if r50 else (p.top if p.bull else p.bot)
            if p.mit == NA and ((p.bull and l <= lvl) or ((not p.bull) and h >= lvl)):
                p.mit = bi
                p.st = ('50% ✓' if r50 else 'touched') + ' · wait confirm'
                self.hs_mk[3 if p.bull else 2] = mid
                chg = True
            if p.mit != NA:
                if bi - p.mit > 10 or bi - p.reg > fresh or z.tests > max_t:
                    self.hs_end(i, t, 'no confirm' if bi - p.mit > 10 else ('stale' if bi - p.reg > fresh else 'spent'))
                    continue
                at_z = (l <= p.top + 0.5 * atr) if p.bull else (h >= p.bot - 0.5 * atr)
                cf = cf_b if p.bull else cf_s
                n_use = 0
                n_ok = 0
                for k in range(5):
                    if use[k]:
                        n_use = n_use + 1
                        if cf[k]:
                            n_ok = n_ok + 1
                conf = (not f_conf) or n_use == 0 or (n_ok == n_use if all_c else n_ok > 0)
                if at_z and conf and ((not f_liq) or p.liq_sw) and (ok_l if p.bull else ok_s):
                    self.hs_fire(i, t, h, l, c, atr, tf_sec, prec, sl_pad, rr, p.liq_sw, show_lv)
                    continue
            if chg and show_mid:
                self.hs_lb[i].text = self.hs_cap(p)
                self.chart.draw(self.hs_lb[i])
            if p.bull:
                txt_d = 'D Q' + str(sc) + ' ' + p.st
            else:
                txt_s = 'S Q' + str(sc) + ' ' + p.st
        self.d_hs = (txt_d if txt_d != '' else 'D —') + ' · ' + (txt_s if txt_s != '' else 'S —') + (' · ' + self.hs_last if self.hs_last != '' else '')

    def hs_fire(self, i: int, t: float, h: float, l: float, c: float, atr: float, tf_sec: float, prec: int, sl_pad: float, rr: float, swept: bool, show_lv: bool) -> None:
        p = self.hss[i]
        d = 1.0 if p.bull else -1.0
        sl = (min(l, p.bot) - sl_pad * atr) if p.bull else (max(h, p.top) + sl_pad * atr)
        risk = (c - sl) * d
        if risk <= 0:
            self.hs_end(i, t, '✖ no risk')
            return
        tp3 = c + d * max(3.0, rr + 1.0) * risk
        tgt = self.last_res if p.bull else self.last_sup
        if (not isnan(tgt)) and (tgt - c) * d >= rr * risk:
            tp3 = tgt
        self.hs_mk[7 if p.bull else 6] = c
        if swept:
            self.hs_mk[5 if p.bull else 4] = c
        side = 'BUY' if p.bull else 'SELL'
        self.hs_last = 'last ' + side + ' @' + px(c, prec) + ' Q' + str(p.score)
        col = self.c_bull if p.bull else self.c_bear
        tag = ' STRONG' if p.near_sw else (' +SWEEP' if swept else '')
        self.mark(('▲ HP BUY' if p.bull else '▼ HP SELL') + tag + ' Q' + str(p.score) + '\\nE ' + px(c, prec) + '  SL ' + px(sl, prec) + f'\\nTP2 {rr:.1f}R', t, sl - d * 0.3 * atr, col(0.9), color.WHITE, self.lf)
        if swept and p.sw_t > 0:
            self.mark('✕', p.sw_t, p.sw_p, color.TRANSPARENT, col(1.0), self.lf)
        if show_lv:
            t2 = t + 15 * tf_sec
            pr: list[float] = [c, sl, c + d * risk, c + d * rr * risk, tp3]
            for k in range(5):
                ln = self.hs_lad[k]
                ln.point_a = AbsolutePosition(t, pr[k])
                ln.point_b = AbsolutePosition(t2, pr[k])
                ln.color = color.BLUE if k == 0 else (self.c_bear(0.9) if k == 1 else self.c_bull(0.5 + 0.2 * (k - 2)))
                ln.line_style = line_style.SOLID if k < 2 else line_style.DASHED
                self.chart.draw(ln)
        self.hs_end(i, t, side + ' ✓')

'''
rep("    def zone_add(self, is_supply: bool, top: float, bot: float, star: bool, kind: str, txt: str, left_t: float, t: float) -> None:\n",
    HS + "    def zone_add(self, is_supply: bool, top: float, bot: float, star: bool, kind: str, txt: str, left_t: float, t: float) -> None:\n")

rep("        self.uni_on = show_uni\n", "        self.uni_on = show_uni\n        self.z_clr = zone_clear\n")
rep("line_color=col(0.25 if thin else 0.45), bg_color=col(0.04 if thin else 0.07))",
    "line_color=col((0.6 if thin else 0.85) if self.z_clr else (0.25 if thin else 0.45)), bg_color=col((0.12 if thin else 0.18) if self.z_clr else (0.04 if thin else 0.07)))")
rep("""        rx.line_color = col(0.45)
        rx.bg_color = col(0.07)
        rx.line_style = line_style.DASHED
""", """        rx.line_color = col(0.85 if self.z_clr else 0.45)
        rx.bg_color = col(0.16 if self.z_clr else 0.07)
        rx.line_style = line_style.DASHED
""")

DST.write_text(s, encoding='utf-8', newline='\n')
print(f'{DST.name}: {len(s.encode())} bytes, {s.count(chr(10))} lines')
