"""Build SMC_v8.5.4_EXNESS_SIGNALS.py from P2: same engine (L0-L7), all zone/FVG/liquidity/structure drawing removed.
Every edit is an exact-match replace that must hit exactly once."""
import sys, re

src, dst = sys.argv[1], sys.argv[2]
s = open(src, encoding='utf-8').read()


def rep(old, new, count=1):
    global s
    n = s.count(old)
    if n != count:
        raise SystemExit(f'expected {count} hit(s), got {n}: {old[:90]!r}')
    s = s.replace(old, new)


def cut(start, end, new=''):
    """replace text from `start` (inclusive) up to `end` (exclusive) — both must be unique"""
    global s
    a = s.find(start)
    if a < 0 or s.count(start) != 1:
        raise SystemExit(f'cut start not unique: {start[:80]!r}')
    b = s.find(end, a)
    if b < 0:
        raise SystemExit(f'cut end not found: {end[:80]!r}')
    s = s[:a] + new + s[b:]


# ---------------------------------------------------------------- header
rep(s.split('\n', 2)[1], '# BUILD SMC-v8.5.4-EXNESS-SIGNALS-1 (setups M01..M74 + trade engine; structure/zones drawn by the CORE file) · 2026-11-30 · source = SMC_Pattern/SMC_v8.5.4.txt (Pine v6, 4250 lines)')
rep("#  Not portable (Indie has no API for them): alerts / alertcondition, label tooltips,",
    "#  THIS FILE = SIGNALS half: full engine L0-L7 runs (needed for scoring), but it draws ONLY\n"
    "#  signal labels, ⏳ RETRACE / M74 limits, entry/SL/TP lines and a signal panel.\n"
    "#  Put SMC_v8.5.4_EXNESS_CORE.py on the same chart for structure / FVG / liquidity / zones / HTF.\n"
    "#  Use the SAME 'Calculate from date' + engine settings in both files so their engines match.\n"
    "#  Not portable (Indie has no API for them): alerts / alertcondition, label tooltips,")
rep("from indie.drawings import LabelAbs, AbsolutePosition, RelativePosition, LineSegment, Rectangle, Table, TableRow, TableCell, callout_position",
    "from indie.drawings import LabelAbs, AbsolutePosition, RelativePosition, LineSegment, Table, TableRow, TableCell, callout_position")
# call_pos + z_text unused here
cut("def call_pos(s: str) -> callout_position:", "def is_t3_kind(k: str) -> bool:")
cut("def z_text(z: Zone) -> str:", "# =============================================================================\n# MAIN")

# ---------------------------------------------------------------- inputs
a = s.find("@indicator('SMC / ICT Suite v8.5.4 EXNESS'")
b = s.find("class Main(MainContext):")
s = s[:a] + '''@indicator('SMC v8.5.4 SIGNALS EXNESS', overlay_main_pane=True)
# --- 1 · General (keep engine inputs identical to the CORE file)
@param.str('start_date', default='2026-10-15', title='Calculate from date YYYY-MM-DD (same as CORE; move later if Execution timed out)')
@param.int('atr_len', default=14, min=1, title='ATR length')
@param.int('swing_len', default=5, min=1, title='Swing length (each side)')
@param.int('max_labels', default=200, min=10, max=500, title='Max labels')
@param.int('min_gap', default=6, min=0, max=20, title='Min bars between labels (same side)')
@param.str('set_mode', default='Custom (toggles)', options=['Custom (toggles)', 'Core only', 'All on', 'All off'], title='Setup master mode')
@param.str('sym_kind', default='Forex / CFD (gold, indices, oil)', options=['Forex / CFD (gold, indices, oil)', 'Crypto / stocks'], title='Symbol type (killzone auto filter + day start)')
# --- 3 · Structure (L1)
@param.str('disp_gate', default='Candle', options=['Candle', 'Off'], title='Structure needs displacement')
@param.bool('cisd_sweep', default=True, title='CISD only after a qualified liquidity sweep')
# --- 4 · FVG (L2)
@param.str('fvg_mode', default='TOUCH', options=['TOUCH', '50%', 'FULL'], title='FVG mitigation mode')
@param.int('max_fvg', default=40, min=5, max=200, title='Max FVGs tracked')
# --- 5 · Liquidity (L3)
@param.bool('show_pd', default=True, title='PDH/PDL (intraday)')
@param.bool('show_pw', default=True, title='PWH/PWL (<= daily)')
@param.str('sweep_qual', default='Major only', options=['Major only', 'Include external'], title='Sweep arms setups when the level is')
@param.bool('idm_sweep', default=True, title='Internal sweep qualifies at a confirmed zone in HTF-aligned discount / premium')
@param.int('max_levels', default=30, min=5, max=150, title='Max liquidity levels')
# --- 6 · Zones (L4)
@param.int('max_zones', default=30, min=5, max=120, title='Max zones tracked')
@param.bool('sr_trade', default=False, title='Count UNSCORED pivot wick zones as tradable zones')
@param.bool('ob_hp_only', default=False, title='OB: high-probability (liquidity hunt) only')
@param.str('tl_anchor', default='Wick', options=['Wick', 'Body'], title='Trendline anchor')
# --- 7 · HTF (L5)
@param.str('htf_mode', default='Conservative', options=['Conservative', 'Aggressive', 'Manual'], title='HTF pairing (5m->1h, 15m->4h / aggressive 5m->30m)')
@param.str('htf_manual', default='60', options=['15', '30', '60', '120', '240', 'D', 'W'], title='Manual HTF')
@param.str('gate', default='WARN', options=['OFF', 'WARN', 'STRICT'], title='HTF bias gate')
@param.str('gate_trend', default='Entering bar', options=['Entering bar', 'This bar'], title='Trend the gate reads')
@param.bool('ltf_pb', default=True, title='LTF-only trend flip = pullback (continuation modules not blocked)')
# --- 8 · Setup filters (L6)
@param.int('arm_bars', default=30, min=5, max=200, title='Armed setup stays valid N bars')
@param.str('entry_confirm', default='CONFIRMED', options=['IMMEDIATE', 'CONFIRMED', 'MSS'], title='Zone entry trigger')
@param.str('m10_conf', default='Off', options=['Off', '1-bar close above sweep candle', 'CISD'], title='M10 confirm')
@param.str('z_close', default='50%', options=['Off', '50%', 'Top'], title='Zone reversal must close beyond')
# --- 9 · Premium / Discount + Sessions
@param.bool('pd_on', default=True, title='Score premium/discount position')
@param.bool('pd_gate', default=False, title='Block longs in premium / shorts in discount')
@param.bool('pd_cont', default=True, title='Block CONTINUATION modules in deep premium / discount')
@param.bool('hpd', default=True, title='HTF dealing range: discount / premium +1, deep = continuation block')
@param.bool('ssn_on', default=False, title='Only signal inside a killzone')
@param.bool('ssn_score', default=True, title='Score London / NY sessions')
@param.bool('ssn_fx', default=True, title='Killzone filter auto-on for forex / CFD symbols')
@param.bool('ssn_lvl', default=True, title='Asia session high / low as liquidity levels (SESH / SESL)')
@param.bool('ny_open_on', default=True, title='Score NY midnight open (buy below it / sell above it)')
# --- 10 · Trade (L7)
@param.float('sl_buf', default=0.15, min=0.0, step=0.05, title='SL buffer x ATR')
@param.float('min_rr', default=2.0, min=1.0, step=0.5, title='Min R:R - signals below this are hidden')
@param.float('max_rr', default=6.0, min=2.0, step=0.5, title='Max R:R - a target further than this does not count')
@param.bool('fixed_r', default=False, title='Fixed-R mode')
@param.float('fixed_rm', default=2.0, min=0.5, step=0.5, title='Fixed R multiple (TP1; TP2 = +1R)')
@param.bool('rr_real', default=True, title='Require a REAL target (zone / FVG / liquidity) at Min R:R')
@param.str('tp_path', default='STRICT', options=['OFF', 'WARN', 'STRICT'], title='TP1 path check')
@param.int('min_score', default=8, min=0, max=20, title='Min score to show')
@param.int('grade_ap', default=11, min=1, max=20, title='A+ >=')
@param.int('grade_a', default=9, min=1, max=20, title='A >=')
@param.str('entry_mode', default='IMMEDIATE', options=['IMMEDIATE', 'RETEST', 'BOTH'], title='M10 entry mode')
@param.str('entry_px', default='CLOSE', options=['CLOSE', 'CANDLE 50%', 'ZONE EDGE', 'RETRACE'], title='Entry price')
# --- 11 · Visual
@param.bool('d_sig', default=True, title='Setup signal labels')
@param.bool('trade_ln', default=True, title='Draw entry / SL / TP lines')
@param.int('fill_t', default=15, min=0, max=100, title='Label fill transparency')
@param.bool('filled', default=True, title='Filled label (off = text-only)')
@param.int('lbl_font', default=11, min=7, max=20, title='Label text size')
@param.float('lbl_off', default=0.30, min=0.0, step=0.05, title='Label offset x ATR')
@param.bool('d_panel', default=True, title='Signal panel')
@param.str('dash_pos', default='Top right', options=['Bottom right', 'Top right', 'Bottom left', 'Top left'], title='Panel position (CORE panel = bottom right)')
@param.float('dash_w', default=0.28, min=0.05, max=0.70, step=0.01, title='Panel width estimate (raise if cut off, lower to move right)')
@param.int('dash_font', default=11, min=7, max=18, title='Panel font size')
''' + s[b:]

# ---------------------------------------------------------------- __init__ : drop drawing state
for ln in ["        self.box_t = 85\n", "        self.line_t = 30\n", "        self.zf = 10\n",
           "        self.cap_cp = callout_position.BOTTOM_RIGHT\n",
           "        self.fvg_bx: list[Rectangle] = []\n", "        self.lv_ln: list[LineSegment] = []\n",
           "        self.lv_lb: list[LabelAbs] = []\n", "        self.z_bx: list[Rectangle] = []\n",
           "        self.z_cap: list[LabelAbs] = []\n",
           "        self.c_pool = color.rgba(255, 152, 0, 1.0)\n", "        self.c_brk = color.rgba(156, 39, 176, 1.0)\n",
           "        self.c_rcb = color.rgba(0, 188, 212, 1.0)\n", "        self.c_qm = color.rgba(233, 30, 99, 1.0)\n"]:
    rep(ln, '')
cut("        self.lns: list[LineSegment] = []\n", "        self.last_up = -1\n")
cut("        self.tl_sup_ln = LineSegment(", "        # ---- own HTF / D / W candles")
rep("        self.lgd = Table(position=RelativePosition(va.TOP, ha.LEFT, 0.03, 0.55), bg_color=color.rgba(19, 23, 34, 0.92), text_color=color.rgba(220, 224, 232, 1.0), frame_color=color.rgba(90, 96, 110, 1.0), grid_color=color.rgba(50, 55, 68, 1.0))\n", '')
rep("        self.dash = Table(position=RelativePosition(va.BOTTOM, ha.LEFT, 0.97, 0.70),",
    "        self.dash = Table(position=RelativePosition(va.TOP, ha.LEFT, 0.03, 0.70),")
rep("        self.bg_col = color.TRANSPARENT\n        self.live = False", "        self.live = False")

# ---------------------------------------------------------------- calc signature + preamble
sig_old = re.search(r"    def calc\(self, [^\n]*\):\n", s).group(0)
rep(sig_old, "    def calc(self, start_date, atr_len, swing_len, max_labels, min_gap, set_mode, sym_kind, disp_gate, cisd_sweep, fvg_mode, max_fvg, show_pd, show_pw, sweep_qual, idm_sweep, max_levels, max_zones, sr_trade, ob_hp_only, tl_anchor, htf_mode, htf_manual, gate, gate_trend, ltf_pb, arm_bars, entry_confirm, m10_conf, z_close, pd_on, pd_gate, pd_cont, hpd, ssn_on, ssn_score, ssn_fx, ssn_lvl, ny_open_on, sl_buf, min_rr, max_rr, fixed_r, fixed_rm, rr_real, tp_path, min_score, grade_ap, grade_a, entry_mode, entry_px, d_sig, trade_ln, fill_t, filled, lbl_font, lbl_off, d_panel, dash_pos, dash_w, dash_font):\n")
LD_OLD = "self.live_draw(ext_bars, d_panel, d_legend, dash_pos, dash_w, dash_font, grade_ap, grade_a, pd_deep, entry_confirm, kl_min, ret_bars, m74_bars)"
LD_NEW = "self.live_draw(d_panel, dash_pos, dash_w, dash_font, grade_ap, grade_a, entry_confirm, kl_min)"
rep("        self.box_t = box_t\n        self.line_t = line_t\n        self.lf = lbl_font\n        self.zf = zone_font\n        self.cap_cp = call_pos(cap_call)\n",
    "        self.lf = lbl_font\n")
rep("            return plot.Background(self.bg_col)\n        bi = self.bar_index", "            return plot.Background(color.TRANSPARENT)\n        bi = self.bar_index")
# speed-test / dbg blocks
cut("        if dbg_stop[0:1] == '0':\n", "        if bi < 2 * swing_len + 4")
rep("        dbg = 9 if dbg_stop == 'All layers' else (1 if dbg_stop[0:1] == '1' else (2 if dbg_stop[0:1] == '2' else (3 if dbg_stop[0:1] == '3' else 4)))\n", '')
for tag in ["        if dbg <= 1:\n", "        if dbg <= 2:\n", "        if dbg <= 3:\n", "        if dbg <= 4:\n"]:
    cut(tag, "            return plot.Background(color.TRANSPARENT)\n")
s = s.replace("            return plot.Background(color.TRANSPARENT)\n        # L2 strength", "        # L2 strength")
s = s.replace("            return plot.Background(color.TRANSPARENT)\n        # L5 HTF", "        # L5 HTF")
s = s.replace("            return plot.Background(color.TRANSPARENT)\n        # arrival strength", "        # arrival strength")
s = s.replace("            return plot.Background(color.TRANSPARENT)\n        # ---------------------------------------------------- L7 TRADE ENGINE", "        # ---------------------------------------------------- L7 TRADE ENGINE")
rep("        tier_all = lbl_mode == 'All events'\n        tier_key = lbl_mode != 'Signals only'\n", '')
rep(LD_OLD, LD_NEW, count=s.count(LD_OLD))
# engine calls: no drawing
rep("self.f_fvg(atr, fvg_min, fvg_mode, max_fvg, fvg_age, d_fvg, d_fvg_mit)", "self.f_fvg(atr, fvg_min, fvg_mode, max_fvg, fvg_age)")
rep("self.add_level(atr, self.asia_hi, bi, True, 'SESH', True, d_liq, eq_tol)", "self.add_level(atr, self.asia_hi, bi, True, 'SESH', True, eq_tol)")
rep("self.add_level(atr, self.asia_lo, bi, False, 'SESL', True, d_liq, eq_tol)", "self.add_level(atr, self.asia_lo, bi, False, 'SESL', True, eq_tol)")
rep("n_day, n_week, d_liq, swing_len,", "n_day, n_week, swing_len,")
rep(", touch_cd, max_zones, zone_age, d_sr, d_kl, d_ob, d_brk, d_rcb, d_rjb, d_qm)", ", touch_cd, max_zones, zone_age)")
rep("        if e64:\n            self.draw_tl(tl_sup_valid, tl_res_valid, slope_s, slope_r, tl_s, tl_r, t)\n", '')
# warnings only fed structure labels
cut("        warn_up = 'RUN — avoid'", "        # ---------------------------------------------------- L6 SETUPS J–R\n")
cut("        if warn_up == '':\n", "        # ---------------------------------------------------- L6 SETUPS S–AB\n")
rep("        w41 = e41 and (self.m41_dir == 9 or self.m41_dir == -9) and bi == self.m41_bar\n", '')
rep("        w51 = e51 and (self.st_weak_bull or (self.st_bull_bos and not self.mv_strong))\n        w51b = e51 and (self.st_weak_bear or (self.st_bear_bos and not self.mv_strong))\n", '')
rep("        cisd_rel = rel_cnt_bear if self.st_cisd_bear else (rel_cnt_bull if self.st_cisd_bull else 0)\n", '')
rep("        star_bear = pin_bear and abs(h - ref_hi) <= atr * star_prox\n", '')
rep("        star_prox = 1.0\n", '')

# ---------------------------------------------------------------- labels: signals only
cut("        any_lab = (d_sig and", "        # bias tint + panel snapshot\n", '''        if d_sig and (has_l or arm_l or stp_l):
            xu_t = ''
            xu_c = self.c_bull
            if has_l:
                xu_t = ('▲▲ ' if sig_l.score >= grade_ap else ('▲ ' if sig_l.score >= grade_a else '· ')) + sig_l.name + ' ' + self.grade_txt(sig_l.score, grade_ap, grade_a) + str(sig_l.score) + ' · ' + f1(sig_l.rr) + 'R'
                xu_c = self.c_inv if self.ft_gate_up == 1 else self.c_bull
            elif arm_l:
                xu_t = '⏳▲ ' + self.ret_name_l + ' LONG @ ' + px(self.ret_px_l, self.prec)
                xu_c = self.c_htf
            else:
                xu_t = '✖ ' + self.ret_name_l + ' filled → SL'
                xu_c = self.c_inv
            # signal labels are rank 1 (Pine pri_up) -> never suppressed by min_gap; min_gap only drives stacking
            if self.last_up >= 0 and bi - self.last_up <= min_gap * 2:
                self.up_stack = min(self.up_stack + 1, 4)
            else:
                self.up_stack = max(self.up_stack - 1, 0)
            lid = self.add_label(True, l - atr * lbl_off - atr * lbl_off * 2.0 * float(self.up_stack), xu_t, xu_c, filled, fill_t, max_labels, t)
            self.last_up = bi
            if arm_l and not has_l:
                self.ret_lb_l = lid
        if d_sig and (has_s or arm_s or stp_s):
            xd_t = ''
            xd_c = self.c_bear
            if has_s:
                xd_t = ('▼▼ ' if sig_s.score >= grade_ap else ('▼ ' if sig_s.score >= grade_a else '· ')) + sig_s.name + ' ' + self.grade_txt(sig_s.score, grade_ap, grade_a) + str(sig_s.score) + ' · ' + f1(sig_s.rr) + 'R'
                xd_c = self.c_inv if self.ft_gate_dn == 1 else self.c_bear
            elif arm_s:
                xd_t = '⏳▼ ' + self.ret_name_s + ' SHORT @ ' + px(self.ret_px_s, self.prec)
                xd_c = self.c_htf
            else:
                xd_t = '✖ ' + self.ret_name_s + ' filled → SL'
                xd_c = self.c_inv
            if self.last_dn >= 0 and bi - self.last_dn <= min_gap * 2:
                self.dn_stack = min(self.dn_stack + 1, 4)
            else:
                self.dn_stack = max(self.dn_stack - 1, 0)
            lid2 = self.add_label(False, h + atr * lbl_off + atr * lbl_off * 2.0 * float(self.dn_stack), xd_t, xd_c, filled, fill_t, max_labels, t)
            self.last_dn = bi
            if arm_s and not has_s:
                self.ret_lb_s = lid2
        # panel snapshot
''')
rep('''        self.bg_col = color.TRANSPARENT
        if d_bg:
            if self.ft_htf_bias == 'BULL':
                self.bg_col = ca(self.c_bull, 94)
            elif self.ft_htf_bias == 'BEAR':
                self.bg_col = ca(self.c_bear, 94)
''', '')
rep("        return plot.Background(self.bg_col)\n", "        return plot.Background(color.TRANSPARENT)\n")
rep("    def en(self, b: bool, all_on: bool, all_off: bool) -> bool:\n        if all_off:\n            return False\n        if all_on:\n            return True\n        return b\n\n", '')

# ---------------------------------------------------------------- L2 FVG without boxes
cut("    def f_fvg(self, aV: float", "    def fvg_near(self, is_bull: bool", '''    def f_fvg(self, aV: float, fvg_min: float, fvg_mode: str, max_fvg: int, fvg_age: int) -> None:
        bi = self.bar_index
        l = self.low[0]
        h = self.high[0]
        min_h = aV * fvg_min
        if bi > 2:
            if l > self.high[2] and (l - self.high[2]) >= min_h:
                self.fvg_push(Fvg(l, self.high[2], bi - 1, True, False, 0, False))
                self.ft_new_bull_fvg = True
            if h < self.low[2] and (self.low[2] - h) >= min_h:
                self.fvg_push(Fvg(self.low[2], h, bi - 1, False, False, 0, False))
                self.ft_new_bear_fvg = True
        for i in range(len(self.fvgs) - 1, -1, -1):
            g = self.fvgs[i]
            if (not g.mitigated) and g.idx < bi - 1:
                lvl = (g.top + g.bottom) * 0.5
                if fvg_mode == 'TOUCH':
                    lvl = g.top if g.is_bull else g.bottom
                elif fvg_mode == 'FULL':
                    lvl = g.bottom if g.is_bull else g.top
                if (l <= lvl) if g.is_bull else (h >= lvl):
                    g.mitigated = True
                    g.mit_idx = bi
            if g.mitigated and bi - g.mit_idx > fvg_age:
                self.fvgs.pop(i)
        while len(self.fvgs) > max_fvg:
            self.fvgs.pop(0)

    def fvg_push(self, g: Fvg) -> None:
        self.fvgs.append(g)

''')

# ---------------------------------------------------------------- L3 liquidity without lines
cut("    def lvl_color(self, L: Liq) -> Color:", "    def f_liq(self, aV: float", '''    def lv_resolve(self, i: int, res: str) -> None:
        L = self.lv[i]
        L.done = True
        L.result = res

    def lv_del(self, i: int) -> None:
        self.lv.pop(i)

    def add_level(self, aV: float, price: float, idx: int, is_high: bool, kind: str, ext: bool, eq_tol: float) -> bool:
        bi = self.bar_index
        if kind == 'BSL' or kind == 'SSL':
            for i in range(len(self.lv) - 1, -1, -1):
                L = self.lv[i]
                fam_ok = L.kind == 'BSL' or L.kind == 'SSL' or L.kind == 'EQH' or L.kind == 'EQL'
                if (not L.done) and fam_ok and L.is_high == is_high and abs(L.price - price) <= aV * eq_tol:
                    L.kind = 'EQH' if is_high else 'EQL'
                    L.touches += 1
                    L.last_touch = bi
                    L.price = (L.price + price) * 0.5
                    L.pooled = True
                    return True
        self.lv.append(Liq(price, idx, is_high, kind, ext, 1, bi, 0, False, False, '', math.nan, False, False))
        return False

''')
rep("e_lo: float, n_day: bool, n_week: bool, draw_on: bool, swing_len: int,", "e_lo: float, n_day: bool, n_week: bool, swing_len: int,")
rep("self.add_level(aV, sw_h, p_idx, True, 'BSL', sw_h >= e_hi, draw_on, eq_tol)", "self.add_level(aV, sw_h, p_idx, True, 'BSL', sw_h >= e_hi, eq_tol)")
rep("self.add_level(aV, sw_l, p_idx, False, 'SSL', sw_l <= e_lo, draw_on, eq_tol)", "self.add_level(aV, sw_l, p_idx, False, 'SSL', sw_l <= e_lo, eq_tol)")
for k in ['PDH', 'PDL', 'PWH', 'PWL']:
    rep(f"'{k}', False, draw_on, eq_tol)", f"'{k}', False, eq_tol)")
rep("                L.pooled = True\n                self.lv_pool_style(i, L.idx, draw_on)\n", "                L.pooled = True\n")

# ---------------------------------------------------------------- L4 zones without boxes
cut("    def z_color(self, z: Zone) -> Color:", "    def z_reset(self, z: Zone) -> None:", '''    def z_del(self, i: int) -> None:
        self.zones.pop(i)

    def z_add(self, aV: float, kind: str, bull: bool, top: float, bottom: float, idx: int, zone_max_h: float) -> int:
        zt = max(top, bottom)
        zbm = min(top, bottom)
        max_h = aV * zone_max_h
        if zt - zbm > max_h:
            if bull:
                zt = zbm + max_h
            else:
                zbm = zt - max_h
        if not (kind == 'SR' or kind == 'RJB'):
            for i in range(len(self.zones) - 1, -1, -1):
                zx = self.zones[i]
                if (not zx.broken) and zx.kind == kind and zx.bull == bull and zx.top >= zbm and zx.bottom <= zt:
                    return i
        self.zones.append(new_zone(kind, bull, zt, zbm, idx, self.bar_index))
        return len(self.zones) - 1

''')
rep(", touch_cd: int, max_zones: int, zone_age: int, on_sr: bool, on_kl: bool, on_ob: bool, on_brk: bool, on_rcb: bool, on_rjb: bool, on_qm: bool) -> None:",
    ", touch_cd: int, max_zones: int, zone_age: int) -> None:")
for k in ['on_sr', 'on_ob', 'on_rcb', 'on_qm', 'on_rjb']:
    s = s.replace(f", {k}, zone_max_h)", ", zone_max_h)")
rep('''                        if sc >= kl_min and (not z.has_bx) and on_kl:
                            self.z_show(i)
                        self.z_style(i)
''', '')
rep("                                self.ft_new_ob_hp = hp_now\n                                self.z_style(kz)\n", "                                self.ft_new_ob_hp = hp_now\n")
rep("                    self.zones[kj].pend_fvg = 2\n                    self.z_style(kj)\n", "                    self.zones[kj].pend_fvg = 2\n")
rep("                    self.zones[kj2].pend_fvg = 2\n                    self.z_style(kj2)\n", "                    self.zones[kj2].pend_fvg = 2\n")
rep("                        if (not on_brk) and z.has_bx:\n                            self.z_hide(i)\n", '', count=2)
rep('''            if z.broken and z.has_bx:
                self.z_bx[i].point_b = AbsolutePosition(self.t_now, z.bottom)
            if changed:
                self.z_style(i)
''', '')

# ---------------------------------------------------------------- drawing helpers: labels + trade lines only
cut("    def ev_line(self, xa: int", "    def trade_lines(self, g: Sig")
cut("    def htf_lines(self, o1: float", "    # =========================================================================\n    # last bar")
cut("    def render_all(self) -> None:", "    def prow(self, k: str", '''    def render_all(self) -> None:
        # history was computed without drawing (Indie execution-time budget); draw the surviving objects once
        for lb in self.labs:
            self.chart.draw(lb)
        for tl in self.trade_lns:
            self.chart.draw(tl)

    def live_draw(self, d_panel: bool, dash_pos: str, dash_w: float, dash_font: int, grade_ap: int, grade_a: int, entry_confirm: str, kl_min: int) -> None:
        if not self.live:
            self.live = True
            self.render_all()
        if d_panel:
            self.draw_panel(dash_pos, dash_w, dash_font, grade_ap, grade_a, entry_confirm, kl_min)

''')
# panel: signal-focused rows only
cut("    def draw_panel(self, dash_pos: str", "    def draw_legend(self, dash_font: int)", '''    def draw_panel(self, dash_pos: str, dash_w: float, dash_font: int, grade_ap: int, grade_a: int, entry_confirm: str, kl_min: int) -> None:
        tb = self.dash
        tb.clear()
        tb.font_size = dash_font
        is_right = dash_pos == 'Bottom right' or dash_pos == 'Top right'
        is_bottom = dash_pos == 'Bottom right' or dash_pos == 'Bottom left'
        xr = max(0.0, 0.995 - dash_w) if is_right else 0.06
        tb.position = RelativePosition(va.BOTTOM if is_bottom else va.TOP, ha.LEFT, 0.97 if is_bottom else 0.03, xr)
        fg = color.WHITE
        c = self.eng_close
        prec = self.prec
        trend = self.st_trend
        bias = self.ft_htf_bias
        sgl = self.sig_l
        sgs = self.sig_s
        best = sgl if (self.has_l and ((not self.has_s) or sgl.score >= sgs.score)) else sgs
        is_l = (best.side == 1) if best.name != '' else (bias != 'BEAR')
        f_a = (is_l and bias == 'BULL') or ((not is_l) and bias == 'BEAR')
        f_b = (is_l and trend == 'BULLISH') or ((not is_l) and trend == 'BEARISH')
        zz = self.ft_zb if is_l else self.ft_zs
        f_c = zz.dep_strong and zz.arr == 1
        f_d = (is_l and self.ft_bsl_above >= 1) or ((not is_l) and self.ft_ssl_below >= 1)
        chk = ('✅' if f_a else '❌') + ('✅' if f_b else '❌') + ('✅' if f_c else '❌') + ('✅' if f_d else '❌')
        tfm = int(self.tf_sec / 60.0)
        tf_txt = str(tfm) if tfm < 1440 else ('D' if tfm < 10080 else 'W')
        self.prow('SIGNALS', tf_txt + ' → ' + self.htf_lbl + '  · ' + str(self.n_done) + ' bars', fg)
        sig_t = '—' if best.name == '' else best.name + ' ' + str(best.score) + ' (' + self.grade_txt(best.score, grade_ap, grade_a) + ') · ' + f1(best.rr) + 'R'
        sig_bg = self.c_neut if best.name == '' else (self.c_bull if best.side == 1 else self.c_bear)
        self.prow_bg('Signal (this bar)', sig_t, self.c_txt, ca(sig_bg, 40))
        if self.sig_bar >= 0:
            self.prow('Last signal', ('LONG' if self.sig_dir == 1 else 'SHORT') + ' · ' + str(self.sig_score) + ' · ' + str(self.eng_bi - self.sig_bar) + 'b ago', self.c_bull if self.sig_dir == 1 else self.c_bear)
        if best.name != '':
            self.prow('Entry · SL', px(best.entry, prec) + ' · ' + px(best.sl, prec), fg)
            self.prow('TP1 · TP2 · TP3', px(best.tp1, prec) + ' · ' + px(best.tp2, prec) + ' · ' + px(best.tp3, prec), self.c_bull)
        self.prow('4-factor', ('watch ' if best.name == '' else '') + chk + '  (HTF·trend·dep/arr·liq)', fg)
        gate_n = self.ft_gate_up if is_l else self.ft_gate_dn
        g_txt = 'aligned' if gate_n == 2 else ('⚠ LTF counter (pullback)' if ((is_l and bias != 'BEAR') or ((not is_l) and bias != 'BULL')) else '⚠ counter')
        self.prow('TP1 / gate', '—' if best.name == '' else best.tgt + ' · HTF ' + g_txt, fg if (best.tgt == 'REAL' and gate_n == 2) else self.c_rjb)
        w_txt = '—'
        if self.ret_l_on:
            w_txt = '⏳ ' + self.ret_name_l + ' LONG limit @ ' + px(self.ret_px_l, prec)
        elif self.ret_s_on:
            w_txt = '⏳ ' + self.ret_name_s + ' SHORT limit @ ' + px(self.ret_px_s, prec)
        elif bias != 'NEUTRAL':
            w_l = bias == 'BULL'
            wk = -1
            for i in range(len(self.zones)):
                z = self.zones[i]
                if z.broken or z.weak or (not z.confirmed) or z.bull != w_l or (z.kind == 'SR' and z.kl < kl_min):
                    continue
                if wk < 0:
                    if (w_l and z.top <= c) or ((not w_l) and z.bottom >= c):
                        wk = i
                else:
                    wz0 = self.zones[wk]
                    if (w_l and z.top <= c and z.top > wz0.top) or ((not w_l) and z.bottom >= c and z.bottom < wz0.bottom):
                        wk = i
            if wk >= 0:
                wz = self.zones[wk]
                lq = self.nearest_liq(not w_l, c)
                lq_in = (not isnan(lq)) and ((lq > wz.top) if w_l else (lq < wz.bottom))
                w_txt = ('LONG · ' if w_l else 'SHORT · ') + wz.kind + ('▲ ' if w_l else '▼ ') + px(wz.bottom, prec) + '–' + px(wz.top, prec) + (((' · sweep SSL ' if w_l else ' · sweep BSL ') + px(lq, prec) + ' first') if lq_in else '') + ' · ' + entry_confirm
        self.prow('Watch', w_txt, fg)
        self.chart.draw(tb)

''')
a = s.find("    def draw_legend(self, dash_font: int)")
s = s[:a].rstrip('\n') + '\n'

open(dst, 'w', encoding='utf-8', newline='\n').write(s)
print('ok', s.count('\n'), 'lines', len(s.encode('utf-8')), 'bytes')
