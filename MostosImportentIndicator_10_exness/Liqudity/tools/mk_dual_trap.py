# Build liqudity_trap_trading.v3.8.8.py = v3.8.7 + Dual Trap module (candlestick + market-structure).
# v3.8.7 is read only; every edit is an exact, unique-anchor replacement (script fails loudly otherwise).
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
SRC = HERE / 'liqudity_trap_trading.v3.8.7.py'
DST = HERE / 'liqudity_trap_trading.v3.8.8.py'

s = SRC.read_bytes().decode('utf-8')
s = s.replace('\r\n', '\n')


def rep(old: str, new: str, count: int = 1) -> None:
    global s
    n = s.count(old)
    if n != count:
        sys.exit(f'anchor found {n}x (want {count}): {old[:90]!r}')
    s = s.replace(old, new)


# ---------------------------------------------------------------- header / title / stamp
rep("# Liquidity + S/D + Price Action v3.8.7  —  Exness Terminal (Indie) port, PHASE 1\n",
    "# Liquidity + S/D + Price Action v3.8.8  —  Exness Terminal (Indie) port, PHASE 1\n"
    "# v3.8.8 (2026-12-03): + Dual Trap module (candlestick + market-structure), optional, own state;\n"
    "#                      reads existing engine values only, never changes existing signals/trades\n")
rep("@indicator('LQ-SD-PA v3.8.7 EXNESS P1', overlay_main_pane=True)",
    "@indicator('LQ-SD-PA v3.8.8 EXNESS P1', overlay_main_pane=True)")
rep("TableCell('LQ-SD-PA v3.8.7', text_color", "TableCell('LQ-SD-PA v3.8.8', text_color")

# ---------------------------------------------------------------- params (appended after Unicorn)
rep("@param.int('uni_max', default=3, min=1, max=10, title='ICT Unicorn: max zones kept on chart')\n",
    "@param.int('uni_max', default=3, min=1, max=10, title='ICT Unicorn: max zones kept on chart')\n"
    "@param.bool('dt_on', default=True, title='[Dual Trap] Enable Dual Trap')\n"
    "@param.bool('dt_candle', default=True, title='[Dual Trap] Candlestick Dual Trap')\n"
    "@param.bool('dt_ms', default=True, title='[Dual Trap] Market-structure Dual Trap')\n"
    "@param.time_frame('dt_tf', default='1h', title='[Dual Trap] HTF for direction (LTF = chart timeframe)')\n"
    "@param.bool('dt_htf_on', default=True, title='[Dual Trap] HTF filter: block counter-HTF signals')\n"
    "@param.int('dt_swing', default=5, min=2, max=30, title='[Dual Trap] Swing length (pivot bars)')\n"
    "@param.float('dt_sens', default=0.20, min=0.0, step=0.05, title='[Dual Trap] Liquidity sweep sensitivity: min poke past level (ATR x)')\n"
    "@param.int('dt_win', default=3, min=1, max=10, title='[Dual Trap] Candle trap: max bars sweep -> confirmation')\n"
    "@param.int('dt_ms_win', default=40, min=5, max=200, title='[Dual Trap] Structure trap: max bars false break -> confirmation')\n"
    "@param.bool('dt_eng', default=True, title='[Dual Trap] Engulfing confirmation')\n"
    "@param.bool('dt_wick', default=True, title='[Dual Trap] Wick rejection confirmation')\n"
    "@param.bool('dt_choch', default=True, title='[Dual Trap] Structure trap needs CHoCH (off = reclaim close)')\n"
    "@param.bool('dt_fvg', default=False, title='[Dual Trap] Require FVG confirmation')\n"
    "@param.bool('dt_ob', default=False, title='[Dual Trap] Require order block / demand-supply zone confirmation')\n"
    "@param.int('dt_cd', default=15, min=0, max=200, title='[Dual Trap] Same-side cooldown (bars)')\n"
    "@param.bool('dt_zones', default=True, title='[Dual Trap] Show trap zones')\n"
    "@param.bool('dt_labels', default=True, title='[Dual Trap] Show BUY/SELL labels + sweep marks')\n"
    "@param.bool('dt_lvls', default=True, title='[Dual Trap] Show Entry / SL / TP of last Dual Trap')\n"
    "@param.int('dt_max', default=6, min=1, max=20, title='[Dual Trap] Max zones / labels kept on chart')\n"
    "@param.str('dt_col', default='Cyan / Orange', options=['Cyan / Orange', 'Green / Red', 'Blue / Magenta'], title='[Dual Trap] Colours (bull / bear)')\n")

# ---------------------------------------------------------------- plot outputs (appended last = alert sources)
rep("@plot.background(title='Volatility window', color=color.TRANSPARENT)\n",
    "@plot.background(title='Volatility window', color=color.TRANSPARENT)\n"
    "@plot.marker(title='Dual Trap BUY (candle)', color=color.rgba(0, 188, 212, 1.0), style=plot.marker_style.CIRCLE, position=plot.marker_position.BELOW, size=1)\n"
    "@plot.marker(title='Dual Trap SELL (candle)', color=color.rgba(255, 152, 0, 1.0), style=plot.marker_style.CIRCLE, position=plot.marker_position.ABOVE, size=1)\n"
    "@plot.marker(title='Dual Trap BUY (structure)', color=color.rgba(0, 188, 212, 1.0), style=plot.marker_style.CROSS, position=plot.marker_position.BELOW, size=2)\n"
    "@plot.marker(title='Dual Trap SELL (structure)', color=color.rgba(255, 152, 0, 1.0), style=plot.marker_style.CROSS, position=plot.marker_position.ABOVE, size=2)\n")

# ---------------------------------------------------------------- __init__: second HTF context + state
rep("    def __init__(self, bias_tf):\n",
    "    def __init__(self, bias_tf, dt_tf):\n")
rep("        self._hb, self._hd, self._hplo, self._hphi = self.calc_on(HtfSec, time_frame=bias_tf, lookahead=True)\n",
    "        self._hb, self._hd, self._hplo, self._hphi = self.calc_on(HtfSec, time_frame=bias_tf, lookahead=True)\n"
    "        self._dhb, self._dhd, self._dhlo, self._dhhi = self.calc_on(HtfSec, time_frame=dt_tf, lookahead=True)\n")
rep("        self.nb_top_prev = math.nan\n",
    "        self.nb_top_prev = math.nan\n"
    "        # Dual Trap (own state; closed bars only)  c* = candle trap · m* = structure trap · b bull / s bear\n"
    "        self.dt_cb = color.rgba(0, 188, 212, 1.0)\n"
    "        self.dt_cs = color.rgba(255, 152, 0, 1.0)\n"
    "        self.dt_sh = math.nan\n"
    "        self.dt_sl = math.nan\n"
    "        self.dt_sh_x = False\n"
    "        self.dt_sl_x = False\n"
    "        self.dcb_bar = NA\n"
    "        self.dcb_ref = math.nan\n"
    "        self.dcb_lvl = math.nan\n"
    "        self.dcb_ext = math.nan\n"
    "        self.dcb_hi = math.nan\n"
    "        self.dcb_rej = False\n"
    "        self.dcb_t = 0.0\n"
    "        self.dcs_bar = NA\n"
    "        self.dcs_ref = math.nan\n"
    "        self.dcs_lvl = math.nan\n"
    "        self.dcs_ext = math.nan\n"
    "        self.dcs_lo = math.nan\n"
    "        self.dcs_rej = False\n"
    "        self.dcs_t = 0.0\n"
    "        self.dmb_st = 0\n"
    "        self.dmb_bar = NA\n"
    "        self.dmb_hi = math.nan\n"
    "        self.dmb_lo = math.nan\n"
    "        self.dmb_ext = math.nan\n"
    "        self.dmb_t = 0.0\n"
    "        self.dmb_ch = False\n"
    "        self.dms_st = 0\n"
    "        self.dms_bar = NA\n"
    "        self.dms_hi = math.nan\n"
    "        self.dms_lo = math.nan\n"
    "        self.dms_ext = math.nan\n"
    "        self.dms_t = 0.0\n"
    "        self.dms_ch = False\n"
    "        self.dt_last_l = NA\n"
    "        self.dt_last_s = NA\n"
    "        self.dt_mk: list[float] = [math.nan, math.nan, math.nan, math.nan]\n"
    "        self.dt_n: list[int] = [0, 0, 0, 0]\n"
    "        self.dt_bx: list[Rectangle] = []\n"
    "        self.dt_lb: list[LabelAbs] = []\n"
    "        self.dt_lad: list[LineSegment] = []\n"
    "        for _d in range(5):\n"
    "            self.dt_lad.append(LineSegment(AbsolutePosition(0.0, 0.0), AbsolutePosition(0.0, 0.0), line_width=1))\n"
    "        self.dt_fired = False\n"
    "        self.d_dt = ''\n")

# ---------------------------------------------------------------- calc signature + early returns
rep("next_back, hpoi_next_max, show_uni, uni_win, uni_max):\n",
    "next_back, hpoi_next_max, show_uni, uni_win, uni_max, dt_on, dt_candle, dt_ms, dt_tf, dt_htf_on, dt_swing, dt_sens, dt_win, dt_ms_win, dt_eng, dt_wick, dt_choch, dt_fvg, dt_ob, dt_cd, dt_zones, dt_labels, dt_lvls, dt_max, dt_col):\n")
NAN4 = ", plot.Marker(math.nan), plot.Marker(math.nan), plot.Marker(math.nan), plot.Marker(math.nan)"
rep("plot.Marker(math.nan), plot.Marker(math.nan), plot.Background(color.TRANSPARENT), plot.Background(color.TRANSPARENT)\n",
    "plot.Marker(math.nan), plot.Marker(math.nan), plot.Background(color.TRANSPARENT), plot.Background(color.TRANSPARENT)" + NAN4 + "\n", 2)

# ---------------------------------------------------------------- hook: right after the Unicorn step
rep("        if show_uni:\n            self.uni_step(bi, t, h, l, c, uni_win, uni_max)\n",
    "        if show_uni:\n            self.uni_step(bi, t, h, l, c, uni_win, uni_max)\n"
    "        for k in range(4):\n"
    "            self.dt_mk[k] = math.nan\n"
    "        if dt_on:\n"
    "            self.dt_step(bi, t, o, h, l, c, atr, tf_sec, prec, bull_eng, bear_eng, bull_pin, bear_pin, ch_up or ech_up, ch_dn or ech_dn, sl_pad, rr_mult, dt_candle, dt_ms, dt_htf_on, dt_swing, dt_sens, dt_win, dt_ms_win, dt_eng, dt_wick, dt_choch, dt_fvg, dt_ob, dt_cd, dt_zones, dt_labels, dt_lvls, dt_max, dt_col)\n")

# ---------------------------------------------------------------- final return: 4 alert markers
rep("plot.Marker(mk_lo_v, text=mk_lo_t), plot.Marker(mk_hi_v, text=mk_hi_t), bg_sb, bg_nw\n",
    "plot.Marker(mk_lo_v, text=mk_lo_t), plot.Marker(mk_hi_v, text=mk_hi_t), bg_sb, bg_nw, "
    "plot.Marker(self.dt_mk[0]), plot.Marker(self.dt_mk[1]), plot.Marker(self.dt_mk[2]), plot.Marker(self.dt_mk[3])\n")

# ---------------------------------------------------------------- dashboard row
rep("        self.drow('Verdict', self.d_verdict, vd_bg)\n",
    "        self.drow('Verdict', self.d_verdict, vd_bg)\n"
    "        if self.d_dt != '':\n"
    "            self.drow('Dual Trap', self.d_dt, n)\n")

# ---------------------------------------------------------------- methods (inserted before zone_add)
DT_METHODS = '''    # ---- Dual Trap: candlestick + market-structure traps (closed bars, read-only on the engine)
    def dt_step(self, bi: int, t: float, o: float, h: float, l: float, c: float, atr: float, tf_sec: float, prec: int, b_eng: bool, s_eng: bool, b_pin: bool, s_pin: bool, ch_u: bool, ch_d: bool, sl_pad: float, rr: float, on_c: bool, on_m: bool, htf_on: bool, sw: int, sens: float, win: int, mwin: int, use_eng: bool, use_wick: bool, use_ch: bool, use_fvg: bool, use_ob: bool, cd: int, show_z: bool, show_l: bool, show_lv: bool, mx: int, col: str) -> None:
        if col == 'Green / Red':
            self.dt_cb = color.rgba(76, 175, 80, 1.0)
            self.dt_cs = color.rgba(244, 67, 54, 1.0)
        elif col == 'Blue / Magenta':
            self.dt_cb = color.rgba(41, 98, 255, 1.0)
            self.dt_cs = color.rgba(224, 64, 251, 1.0)
        else:
            self.dt_cb = color.rgba(0, 188, 212, 1.0)
            self.dt_cs = color.rgba(255, 152, 0, 1.0)
        self.dt_fired = False
        hd = 0
        if not isnan(self._dhd[0]):
            hd = int(self._dhd[0])
        if hd == 0 and not isnan(self._dhb[0]):
            hd = int(self._dhb[0])
        ok_l = ((not htf_on) or hd >= 0) and not self.recent(self.dt_last_l, cd)
        ok_s = ((not htf_on) or hd <= 0) and not self.recent(self.dt_last_s, cd)
        rng = h - l
        poke = sens * atr
        bull = c > o
        bear = c < o
        tgt_b = math.nan
        tgt_s = math.nan
        # ---- A. candlestick trap: sweep of the previous candle's low (high), then close beyond its high (low)
        if on_c:
            h1 = self.high[1]
            l1 = self.low[1]
            if self.dcb_bar != NA and (c < self.dcb_ext or bi - self.dcb_bar > win):
                self.dcb_bar = NA
            if self.dcs_bar != NA and (c > self.dcs_ext or bi - self.dcs_bar > win):
                self.dcs_bar = NA
            if l < l1 - poke and c > l1 and l <= self.ll(sw + 1):
                self.dcb_bar = bi
                self.dcb_ref = h1
                self.dcb_lvl = l1
                self.dcb_ext = l
                self.dcb_hi = h
                self.dcb_rej = rng > 0 and min(o, c) - l >= 0.5 * rng
                self.dcb_t = t
            if h > h1 + poke and c < h1 and h >= self.hh(sw + 1):
                self.dcs_bar = bi
                self.dcs_ref = l1
                self.dcs_lvl = h1
                self.dcs_ext = h
                self.dcs_lo = l
                self.dcs_rej = rng > 0 and h - max(o, c) >= 0.5 * rng
                self.dcs_t = t
            if self.dcb_bar != NA and bull and c > self.dcb_ref:
                cf = ((not use_eng) and (not use_wick)) or (use_eng and (b_eng or c > self.dcb_hi)) or (use_wick and (self.dcb_rej or b_pin))
                if cf and ok_l and self.dt_extra_ok(True, self.dcb_bar, self.dcb_lvl, self.dcb_ext, use_fvg, use_ob):
                    self.dt_fire(0, True, self.dcb_t, self.dcb_lvl, self.dcb_ext, t, l, c, atr, tf_sec, prec, sl_pad, rr, math.nan, show_z, show_l, show_lv, mx)
                    self.dcb_bar = NA
                    ok_l = False
            if self.dcs_bar != NA and bear and c < self.dcs_ref:
                cf2 = ((not use_eng) and (not use_wick)) or (use_eng and (s_eng or c < self.dcs_lo)) or (use_wick and (self.dcs_rej or s_pin))
                if cf2 and ok_s and self.dt_extra_ok(False, self.dcs_bar, self.dcs_lvl, self.dcs_ext, use_fvg, use_ob):
                    self.dt_fire(1, False, self.dcs_t, self.dcs_lvl, self.dcs_ext, t, h, c, atr, tf_sec, prec, sl_pad, rr, math.nan, show_z, show_l, show_lv, mx)
                    self.dcs_bar = NA
                    ok_s = False
        # ---- B. structure trap (own pivots, confirmed sw bars late = no repaint)
        if on_m:
            ph = piv_hi(self.high, sw, bi + 1)
            pl = piv_lo(self.low, sw, bi + 1)
            if not isnan(ph):
                self.dt_sh = ph
                self.dt_sh_x = False
            if not isnan(pl):
                self.dt_sl = pl
                self.dt_sl_x = False
            # BUY: false breakout above swing high -> breakdown below swing low -> bearish move fails
            if self.dmb_st != 0 and bi - self.dmb_bar > mwin:
                self.dmb_st = 0
            if self.dmb_st == 1 and c > self.dmb_hi:
                self.dmb_st = 0
            if self.dmb_st == 1 and l < self.dmb_lo - poke:
                self.dmb_st = 2
                self.dmb_ext = l
                self.dmb_t = t
                self.dmb_ch = False
            elif self.dmb_st == 2:
                self.dmb_ext = min(self.dmb_ext, l)
            if self.dmb_st == 2 and ch_u:
                self.dmb_ch = True
            if self.dmb_st == 2 and c > self.dmb_lo and ((not use_ch) or self.dmb_ch) and ok_l and self.dt_extra_ok(True, self.dmb_bar, self.dmb_lo, self.dmb_ext, use_fvg, use_ob):
                tgt_b = self.dmb_hi
                self.dt_fire(2, True, self.dmb_t, self.dmb_lo, self.dmb_ext, t, l, c, atr, tf_sec, prec, sl_pad, rr, tgt_b, show_z, show_l, show_lv, mx)
                self.dmb_st = 0
            if self.dmb_st == 0 and (not isnan(self.dt_sh)) and (not isnan(self.dt_sl)) and (not self.dt_sh_x) and h > self.dt_sh + poke and c < self.dt_sh:
                self.dt_sh_x = True
                self.dmb_st = 1
                self.dmb_bar = bi
                self.dmb_hi = self.dt_sh
                self.dmb_lo = self.dt_sl
            # SELL: false breakdown below swing low -> breakout above swing high -> bullish move fails
            if self.dms_st != 0 and bi - self.dms_bar > mwin:
                self.dms_st = 0
            if self.dms_st == 1 and c < self.dms_lo:
                self.dms_st = 0
            if self.dms_st == 1 and h > self.dms_hi + poke:
                self.dms_st = 2
                self.dms_ext = h
                self.dms_t = t
                self.dms_ch = False
            elif self.dms_st == 2:
                self.dms_ext = max(self.dms_ext, h)
            if self.dms_st == 2 and ch_d:
                self.dms_ch = True
            if self.dms_st == 2 and c < self.dms_hi and ((not use_ch) or self.dms_ch) and ok_s and self.dt_extra_ok(False, self.dms_bar, self.dms_hi, self.dms_ext, use_fvg, use_ob):
                tgt_s = self.dms_lo
                self.dt_fire(3, False, self.dms_t, self.dms_hi, self.dms_ext, t, h, c, atr, tf_sec, prec, sl_pad, rr, tgt_s, show_z, show_l, show_lv, mx)
                self.dms_st = 0
            if self.dms_st == 0 and (not isnan(self.dt_sh)) and (not isnan(self.dt_sl)) and (not self.dt_sl_x) and l < self.dt_sl - poke and c > self.dt_sl:
                self.dt_sl_x = True
                self.dms_st = 1
                self.dms_bar = bi
                self.dms_hi = self.dt_sh
                self.dms_lo = self.dt_sl
        # ---- dashboard text: developing (armed) vs confirmed counts
        dev = ''
        if self.dcb_bar != NA:
            dev = dev + ' C▲'
        if self.dcs_bar != NA:
            dev = dev + ' C▼'
        if self.dmb_st != 0:
            dev = dev + f' MS▲{self.dmb_st}/3'
        if self.dms_st != 0:
            dev = dev + f' MS▼{self.dms_st}/3'
        self.d_dt = arrow(hd) + ' · dev' + (dev if dev != '' else ' —') + f' · C {self.dt_n[0]}/{self.dt_n[1]} MS {self.dt_n[2]}/{self.dt_n[3]}'

    def dt_extra_ok(self, bull: bool, since: int, lvl: float, ext: float, use_fvg: bool, use_ob: bool) -> bool:
        if use_fvg:
            hit = False
            fl = self.bfv if bull else self.sfv
            for f in fl:
                if (not f.inverted) and f.bar_created >= since:
                    hit = True
            if not hit:
                return False
        if use_ob:
            top = max(max(lvl, ext), self.close[0])
            bot = min(min(lvl, ext), self.close[0])
            hit2 = False
            for z in self.zones:
                if z.is_supply != bull and (z.kind == 'OB' or z.kind == 'SD') and z.bot <= top and z.top >= bot:
                    hit2 = True
            if not hit2:
                return False
        return True

    def dt_fire(self, kind: int, bull: bool, t0: float, lvl: float, ext: float, t: float, mkp: float, c: float, atr: float, tf_sec: float, prec: int, sl_pad: float, rr: float, tgt: float, show_z: bool, show_l: bool, show_lv: bool, mx: int) -> None:
        d = 1.0 if bull else -1.0
        sl = ext - d * sl_pad * atr
        risk = abs(c - sl)
        if risk <= 0:
            return
        tp1 = c + d * risk
        tp2 = c + d * rr * risk
        tp3 = c + d * max(3.0, rr + 1.0) * risk
        if (not isnan(tgt)) and (tgt - c) * d >= rr * risk:
            tp3 = tgt
        self.dt_mk[kind] = mkp
        self.dt_n[kind] = self.dt_n[kind] + 1
        if bull:
            self.dt_last_l = self.bar_index
        else:
            self.dt_last_s = self.bar_index
        col = self.dt_cb if bull else self.dt_cs
        nm = ('DT' if kind < 2 else 'MS-DT') + (' ▲ BUY' if bull else ' ▼ SELL')
        if show_z:
            rx = Rectangle(AbsolutePosition(t0, max(lvl, ext)), AbsolutePosition(t + 20 * tf_sec, min(lvl, ext)), line_color=col(0.85), bg_color=col(0.14), line_style=line_style.SOLID if kind < 2 else line_style.DASHED)
            self.chart.draw(rx)
            self.dt_bx.append(rx)
            while len(self.dt_bx) > mx:
                self.chart.erase(self.dt_bx[0])
                self.dt_bx.pop(0)
        if show_l:
            lb = LabelAbs(nm + '\\nE ' + px(c, prec) + '  SL ' + px(sl, prec) + f'\\nTP2 {rr:.1f}R', AbsolutePosition(t, sl - d * 0.3 * atr), font_size=self.lf, text_color=color.WHITE, bg_color=col(0.9), callout_position=callout_position.TOP_RIGHT if bull else callout_position.BOTTOM_RIGHT)
            sw = LabelAbs('✕', AbsolutePosition(t0, ext), font_size=self.lf, text_color=col(1.0), bg_color=color.TRANSPARENT)
            self.chart.draw(lb)
            self.chart.draw(sw)
            self.dt_lb.append(lb)
            self.dt_lb.append(sw)
            while len(self.dt_lb) > 2 * mx:
                self.chart.erase(self.dt_lb[0])
                self.dt_lb.pop(0)
        if show_lv and not self.dt_fired:
            # fixed pool of 5 lines, moved + redrawn (no erase) -> 5 draw changes per signal
            t2 = t + 15 * tf_sec
            pr: list[float] = [c, sl, tp1, tp2, tp3]
            for k in range(5):
                ln2 = self.dt_lad[k]
                ln2.point_a = AbsolutePosition(t, pr[k])
                ln2.point_b = AbsolutePosition(t2, pr[k])
                ln2.color = col(0.9) if k == 0 else (self.c_bear(0.9) if k == 1 else self.c_bull(0.5 + 0.2 * (k - 2)))
                ln2.line_style = line_style.SOLID if k < 2 else line_style.DASHED
                self.chart.draw(ln2)
        self.dt_fired = True

'''
rep("    def zone_add(self, is_supply: bool, top: float, bot: float, star: bool, kind: str, txt: str, left_t: float, t: float) -> None:\n",
    DT_METHODS + "    def zone_add(self, is_supply: bool, top: float, bot: float, star: bool, kind: str, txt: str, left_t: float, t: float) -> None:\n")

DST.write_bytes(s.encode('utf-8'))
print(f'wrote {DST.name}: {len(s.encode("utf-8"))} bytes, {s.count(chr(10))} lines')
