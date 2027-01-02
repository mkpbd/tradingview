"""v8.5.12 / CORE-17, from v8.5.11 CORE-16: Rejection Block rule + inducement (IDM).
1 RJB: new default rule, ported from SMC_v8.5.9_MT5.mq5 (RjNew / RjStep). Candidate = wick at a 5-bar extreme, >= rjb_min ATR,
  that ran an older 5/5 swing in the last 4 bars, in the right half of the leg. Invisible until a CHoCH / BOS within
  rjb_shift bars; then drawn, live for 200 bars. 'Old' = the v8.5.11 rule, unchanged.
2 IDM✓: also set when one candle takes the inducement AND reaches the zone (it was missed); the swing must be younger than the zone.
3 IDM line: the untaken inducement of the nearest zone below / above price (2 reused objects per side) + 'IDM✕' where it is taken;
  Watch row shows it. idm_line = off removes all of it.
usage: python -X utf8 mk_rjb_idm.py SMC_v8.5.11_EXNESS_CORE.py SMC_v8.5.12_EXNESS_CORE.py"""
import ast
import sys

s = open(sys.argv[1], encoding='utf-8').read()


def rep(o, n, c=1):
    global s
    k = s.count(o)
    assert k == c, (o[:90], k)
    s = s.replace(o, n)


# ---- version
rep("# BUILD SMC-v8.5.11-EXNESS-CORE-16 (", "# BUILD SMC-v8.5.12-EXNESS-CORE-17 (")
rep("PD draw retry, panel rows; unused setup-engine code removed)\n",
    "PD draw retry, panel rows; unused setup-engine code removed;\n"
    "#  v8.5.12 = Rejection Block: swing raid + CHoCH / BOS rule; IDM: line, taken mark, same-candle fix)\n")
rep("@indicator('SMC v8.5.11 CORE EXNESS', overlay_main_pane=True)", "@indicator('SMC v8.5.12 CORE EXNESS', overlay_main_pane=True)")

# ---- params (appended last = calc order)
i = s.index("@param.bool('pd_lbl'")
j = s.index('\n', i) + 1
s = s[:j] + (
    "@param.str('rjb_rule', default='Raid + CHoCH / BOS', options=['Raid + CHoCH / BOS', 'Old (wick + FVG)'], title='[RJB] Rejection Block rule')\n"
    "@param.float('rjb_min', default=0.30, min=0.0, max=3.0, step=0.05, title='[RJB] Min wick height x ATR (new rule)')\n"
    "@param.int('rjb_shift', default=30, min=3, max=200, title='[RJB] CHoCH / BOS within N bars of the wick (new rule)')\n"
    "@param.bool('rjb_raid', default=True, title='[RJB] Wick must run an older swing high / low (new rule)')\n"
    "@param.bool('idm_line', default=True, title='[IDM] Inducement line of the nearest zone + IDM✕ where it is taken')\n") + s[j:]
rep("pd_draw, pd_matrix, pd_sig, pd_lbl):", "pd_draw, pd_matrix, pd_sig, pd_lbl, rjb_rule, rjb_min, rjb_shift, rjb_raid, idm_line):")

# ---- records / state
rep("    dep_strong: bool\n    prop: bool\n    has_bx: bool\n", "    dep_strong: bool\n    prop: bool\n    has_bx: bool\n    idm_idx: int\n    cf_at: int\n")
rep("math.nan, False, math.nan, False, '', False, False, False)\n", "math.nan, False, math.nan, False, '', False, False, False, 0, 0)\n")
rep("        t = z.kind + ('▲' if z.bull else '▼')\n",
    "        t = z.kind + ('▲' if z.bull else '▼') + ((' ' + z.ob_type) if (z.kind == 'RJB' and z.ob_type != '') else '')\n")
rep("        self.hpd_ok = False\n", '''        # ---- Rejection Block rule + inducement line (v8.5.12)
        self.rj_on = True
        self.rj_min = 0.3
        self.rj_shift = 30
        self.rj_raid = True
        self.rj_lo: list[float] = []      # untaken 5/5 swing lows / highs
        self.rj_hi: list[float] = []
        self.rj_rl = NA_I                 # bar of the last raid
        self.rj_rh = NA_I
        self.rj_pd = 0.5                  # leg PD % and ATR of the previous bar (= the wick candle)
        self.rj_a = math.nan
        self.idm_on = True
        self.idm_ln: list[LineSegment] = []        # [0] buy side, [1] sell side
        self.idm_tx: list[LabelAbs] = []
        for q in range(2):
            self.idm_ln.append(LineSegment(AbsolutePosition(0.0, 0.0), AbsolutePosition(0.0, 0.0)))
            self.idm_tx.append(LabelAbs('', AbsolutePosition(0.0, 0.0)))
        self.idm_px: list[float] = [0.0, 0.0]      # drawn level, 0 = nothing drawn
        self.idm_nm: list[str] = ['', '']
        self.idm_mk: list[LabelAbs] = []
        self.idm_mp: list[float] = []
        self.hpd_ok = False
''')
rep("        self.pd_lbl_on = pd_lbl\n",
    "        self.pd_lbl_on = pd_lbl\n"
    "        self.rj_on = rjb_rule == 'Raid + CHoCH / BOS'\n"
    "        self.rj_min = rjb_min\n"
    "        self.rj_shift = rjb_shift\n"
    "        self.rj_raid = rjb_raid\n"
    "        self.idm_on = idm_line\n")
rep("        self.pd_atr = atr\n", "        self.pd_atr = atr\n        self.rj_pd = self.ft_pd_pct\n")
rep("        # PD array draw (last engine step:", "        if idm_line:\n            self.idm_paint()\n        # PD array draw (last engine step:")

# ---- 1 · rejection block
rep("        # rejection block\n        if bi > 2:\n", "        # rejection block\n        if self.rj_on:\n            self.rj_new(aV, sw_h, sw_l, zone_max_h)\n        elif bi > 2:\n")
rep("            if z.kind == 'RJB' and not z.confirmed:\n                if z.pend_fvg > 0:\n",
    "            if self.rj_on and z.kind == 'RJB':\n"
    "                if not z.confirmed:\n"
    "                    self.rj_step(i, bull_choch if z.bull else bear_choch, bull_bos if z.bull else bear_bos, on_rjb)\n"
    "                    continue\n"
    "                if bi - z.cf_at > 200:\n"
    "                    self.z_del(i)\n"
    "                    continue\n"
    "            elif z.kind == 'RJB' and not z.confirmed:\n                if z.pend_fvg > 0:\n")
rep("            if z.idx < idx and z.idx >= idx - kl_left and", "            if (z.confirmed or not self.rj_on) and z.idx < idx and z.idx >= idx - kl_left and")
rep("        while len(self.zones) > max_zones * 2:\n            self.z_del(0)\n",
    "        while len(self.zones) > max_zones * 2:\n"
    "            d = 0      # oldest zone; a waiting rejection block goes before a live zone\n"
    "            if self.rj_on:\n"
    "                for i in range(len(self.zones)):\n"
    "                    if self.zones[i].kind == 'RJB' and not self.zones[i].confirmed:\n"
    "                        d = i\n"
    "                        break\n"
    "            self.z_del(d)\n")

# caption at the wick tip, outside the box: RCB / KL boxes of the same candle put theirs inside the top edge
rep("        cp.font_size = self.zf\n        cp.callout_position = self.cap_cp\n",
    "        cp.font_size = self.zf\n        cp.callout_position = self.cap_cp\n"
    "        if self.rj_on and z.kind == 'RJB':\n"
    "            cp.position = AbsolutePosition(self.bt(z.idx), z.bottom if z.bull else z.top)\n"
    "            cp.callout_position = callout_position.BOTTOM_RIGHT if z.bull else callout_position.TOP_RIGHT\n")

# ---- 2 · inducement
rep("        z.idm_lvl = math.nan\n        z.idm_swept = False\n", "        z.idm_lvl = math.nan\n        z.idm_swept = False\n        z.idm_idx = 0\n")
rep("                if (not isnan(sw_l)) and sw_l > z.top and (isnan(z.idm_lvl) or sw_l < z.idm_lvl):\n                    z.idm_lvl = sw_l\n"
    "                if (not isnan(z.idm_lvl)) and (not z.idm_swept) and l < z.idm_lvl and l > z.top:\n                    z.idm_swept = True\n",
    "                if (not isnan(sw_l)) and sw_l > z.top and p_idx > z.idx and (isnan(z.idm_lvl) or sw_l < z.idm_lvl):\n                    z.idm_lvl = sw_l\n                    z.idm_idx = p_idx\n"
    "                if (not isnan(z.idm_lvl)) and (not z.idm_swept) and l < z.idm_lvl and c >= z.bottom:\n                    z.idm_swept = True\n                    self.idm_hit(z)\n")
rep("                if (not isnan(sw_h)) and sw_h < z.bottom and (isnan(z.idm_lvl) or sw_h > z.idm_lvl):\n                    z.idm_lvl = sw_h\n"
    "                if (not isnan(z.idm_lvl)) and (not z.idm_swept) and h > z.idm_lvl and h < z.bottom:\n                    z.idm_swept = True\n",
    "                if (not isnan(sw_h)) and sw_h < z.bottom and p_idx > z.idx and (isnan(z.idm_lvl) or sw_h > z.idm_lvl):\n                    z.idm_lvl = sw_h\n                    z.idm_idx = p_idx\n"
    "                if (not isnan(z.idm_lvl)) and (not z.idm_swept) and h > z.idm_lvl and c <= z.top:\n                    z.idm_swept = True\n                    self.idm_hit(z)\n")
rep("                w_txt = ('LONG · ' if w_l", "                idm_t = ''\n                if self.idm_on and not isnan(wz.idm_lvl):\n                    idm_t = ' · IDM✓' if wz.idm_swept else ' · IDM ' + px(wz.idm_lvl, prec)\n                w_txt = ('LONG · ' if w_l")
rep("' first') if lq_in else '') + ' · ' + entry_confirm", "' first') if lq_in else '') + idm_t + ' · ' + entry_confirm")

MOD = '''    # ---- Rejection Block (v8.5.12): swing raid -> wick at the extreme -> CHoCH / BOS
    def rj_new(self, aV: float, sw_h: float, sw_l: float, zone_max_h: float) -> None:
        bi = self.bar_index
        rl = self.rj_rl
        rh = self.rj_rh
        a1 = self.rj_a
        self.rj_a = aV
        for k in range(len(self.rj_lo) - 1, -1, -1):
            if self.low[0] < self.rj_lo[k]:
                self.rj_rl = bi
                self.rj_lo.pop(k)
        for k2 in range(len(self.rj_hi) - 1, -1, -1):
            if self.high[0] > self.rj_hi[k2]:
                self.rj_rh = bi
                self.rj_hi.pop(k2)
        if not isnan(sw_l):
            self.rj_lo.append(sw_l)
            if len(self.rj_lo) > 20:
                self.rj_lo.pop(0)
        if not isnan(sw_h):
            self.rj_hi.append(sw_h)
            if len(self.rj_hi) > 20:
                self.rj_hi.pop(0)
        if bi < 8 or isnan(a1):
            return
        # candidate = previous bar: 5-bar extreme, not exceeded by this bar, raid in its last 4 bars, right half of the leg
        bt_ = min(self.open[1], self.close[1])
        tb_ = max(self.open[1], self.close[1])
        bh = bt_ - self.low[1]
        th = self.high[1] - tb_
        if (rl >= bi - 4 or not self.rj_raid) and self.low[0] >= self.low[1] and self.low[1] <= self.ll_n(5, 2) and bh >= self.rj_min * a1 and bh > 0 and bh <= zone_max_h * a1 and self.rj_pd <= 0.5:
            k3 = self.z_add(aV, 'RJB', True, bt_, self.low[1], bi - 1, False, zone_max_h)
            self.zones[k3].confirmed = False
        if (rh >= bi - 4 or not self.rj_raid) and self.high[0] <= self.high[1] and self.high[1] >= self.hh_n(5, 2) and th >= self.rj_min * a1 and th > 0 and th <= zone_max_h * a1 and self.rj_pd >= 0.5:
            k4 = self.z_add(aV, 'RJB', False, self.high[1], tb_, bi - 1, False, zone_max_h)
            self.zones[k4].confirmed = False

    def rj_step(self, i: int, ch: bool, bos: bool, on: bool) -> None:
        # waiting block: gone when the wick is exceeded or time is up; a CHoCH / BOS confirms and draws it
        bi = self.bar_index
        z = self.zones[i]
        c = self.close[0]
        gone = (self.low[0] < z.bottom) if z.bull else (self.high[0] > z.top)
        if gone or bi - z.idx > self.rj_shift:
            self.z_del(i)
            return
        if not (ch or bos):
            return
        if (z.bull and c <= z.top) or ((not z.bull) and c >= z.bottom):
            self.z_del(i)
            return
        z.confirmed = True
        z.cf_at = bi
        z.last_touch = bi
        z.ob_type = ('raid · ' if self.rj_raid else '') + ('CHoCH' if ch else 'BOS')
        z.dep_strong = self.choch_real if ch else self.mv_strong
        if on:
            self.z_show(i)

    # ---- inducement (IDM): the swing in front of a zone that price takes before it reaches the zone
    def idm_hit(self, z: Zone) -> None:
        if (not self.idm_on) or (not z.has_bx) or (z.kind == 'SR' and z.kl < 3):
            return
        for m in self.idm_mp:      # several zones can share one inducement swing: one mark
            if m == z.idm_lvl:
                return
        lb = LabelAbs('IDM✕', AbsolutePosition(self.t_now, z.idm_lvl), font_size=self.zf, text_color=self.c_bull if z.bull else self.c_bear, bg_color=color.TRANSPARENT, callout_position=callout_position.BOTTOM_RIGHT if z.bull else callout_position.TOP_RIGHT)
        if not self.ok_d():
            return
        self.chart.draw(lb)
        self.idm_mk.append(lb)
        self.idm_mp.append(z.idm_lvl)
        while len(self.idm_mk) > 20:
            if self.ok_e():
                self.chart.erase(self.idm_mk[0])
            self.idm_mk.pop(0)
            self.idm_mp.pop(0)

    def idm_paint(self) -> None:
        # side 0 = nearest zone below price (buy), 1 = above price (sell); at most 4 changes, all or nothing
        if self.n_dr > 80:
            return
        c = self.close[0]
        for q in range(2):
            bull = q == 0
            best = -1
            for i in range(len(self.zones)):
                z = self.zones[i]
                if z.bull != bull or z.broken or (not z.confirmed) or (not z.has_bx) or z.idm_swept or isnan(z.idm_lvl) or (z.kind == 'SR' and z.kl < 3):
                    continue
                if (bull and z.idm_lvl < c and (best < 0 or z.top > self.zones[best].top)) or ((not bull) and z.idm_lvl > c and (best < 0 or z.bottom < self.zones[best].bottom)):
                    best = i
            lv = 0.0
            nm = ''
            if best >= 0:
                lv = self.zones[best].idm_lvl
                nm = 'IDM · ' + ('KL' if self.zones[best].kind == 'SR' else self.zones[best].kind) + ('▲' if bull else '▼')
            if lv == self.idm_px[q] and nm == self.idm_nm[q]:
                continue
            ln = self.idm_ln[q]
            tx = self.idm_tx[q]
            if best < 0:
                if self.ok_e():
                    self.chart.erase(ln)
                if self.ok_e():
                    self.chart.erase(tx)
            else:
                t0 = self.bt(self.zones[best].idm_idx)
                col = self.c_bull if bull else self.c_bear
                ln.point_a = AbsolutePosition(t0, lv)
                ln.point_b = AbsolutePosition(self.t_far, lv)
                ln.color = ca(col, 10)
                ln.line_style = line_style.DASHED
                ln.line_width = 1
                tx.text = nm
                tx.position = AbsolutePosition(t0, lv)
                tx.text_color = col
                tx.bg_color = color.TRANSPARENT
                tx.font_size = self.zf
                tx.callout_position = callout_position.BOTTOM_RIGHT if bull else callout_position.TOP_RIGHT
                if self.ok_d():
                    self.chart.draw(ln)
                if self.ok_d():
                    self.chart.draw(tx)
            self.idm_px[q] = lv
            self.idm_nm[q] = nm

'''
rep("    def hidden_interest(self,", MOD + "    def hidden_interest(self,")
ast.parse(s)
open(sys.argv[2], 'w', encoding='utf-8', newline='\n').write(s)
print('ok', len(s.encode('utf-8')))
