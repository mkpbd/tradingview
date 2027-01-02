"""v8.5.13 / CORE-18, from v8.5.12 CORE-17: CISD on the higher timeframe (1m > 15m, 3m > 30m, 5m > 1h, 15m > 4h = the HTF pairing).
ix_cd_tf = 'HTF' (default): CISD is searched on CLOSED HTF candles (same rule as MT5 v8.5.8: open of the first candle of the
  delivery leg, close beyond it, inside the HTF trend, leg >= ix_cd_imp x HTF ATR); line + label carry the TF; the entry
  (retest of the level -> confirmation candle) stays on the chart TF. Chart-TF CISD labels / lines are hidden in this mode.
  Life = ix_win HTF candles, invalidation 'Close' = HTF close beyond the leg extreme. Auto pairing D / W (1h+ charts) has too few
  candles for it: those charts keep the chart-TF CISD unless Manual HTF is chosen.
ix_cd_tf = 'Chart': v8.5.12 behaviour.
Also: AbsolutePosition(...) calls go through the helper ap(...) (shorter paste file, same program).
usage: python -X utf8 mk_cisd_htf.py SMC_v8.5.12_EXNESS_CORE.py SMC_v8.5.13_EXNESS_CORE.py"""
import ast
import sys

s = open(sys.argv[1], encoding='utf-8').read()


def rep(o, n, c=1):
    global s
    k = s.count(o)
    assert k == c, (o[:90], k)
    s = s.replace(o, n)


# ---- version
rep("# BUILD SMC-v8.5.12-EXNESS-CORE-17 (", "# BUILD SMC-v8.5.13-EXNESS-CORE-18 (")
rep("IDM: line, taken mark, same-candle fix)\n", "IDM: line, taken mark, same-candle fix;\n#  v8.5.13 = ICT+ CISD on the higher timeframe (1m > 15m, 5m > 1h, 15m > 4h), entry on the chart timeframe)\n")
rep("@indicator('SMC v8.5.12 CORE EXNESS', overlay_main_pane=True)", "@indicator('SMC v8.5.13 CORE EXNESS', overlay_main_pane=True)")

# ---- param (appended last = calc order)
i = s.index("@param.bool('idm_line'")
j = s.index('\n', i) + 1
s = s[:j] + "@param.str('ix_cd_tf', default='HTF', options=['HTF', 'Chart'], title='[ICT+] CISD timeframe (HTF = HTF pairing: 1m>15m 5m>1h 15m>4h, or Manual; 1h and higher charts: chart TF)')\n" + s[j:]
rep("rjb_rule, rjb_min, rjb_shift, rjb_raid, idm_line):", "rjb_rule, rjb_min, rjb_shift, rjb_raid, idm_line, ix_cd_tf):")

# ---- state
rep("        # ---- Rejection Block rule + inducement line (v8.5.12)\n", '''        # ---- CISD on HTF candles (v8.5.13)
        self.cd_h = False          # HTF mode active
        self.cd_new = False        # an HTF candle closed on this bar
        self.cd_k = 1              # chart bars per HTF candle
        self.cd_tx = 0.0           # line start time for ix_new (0 = bar index)
        self.htf_tag = ''
        self.hc_t = 0.0            # open time: running / last closed HTF candle
        self.hh_t = 0.0
        self.h_pre = 'NEUTRAL'     # HTF trend before the last closed candle
        self.h_ev = 0              # break event of the last closed candle: 1 up, -1 down
        self.cd_uo = math.nan      # first candle of the current up / down series: open, time, extreme since then
        self.cd_ut = 0.0
        self.cd_ux = math.nan
        self.cd_do = math.nan
        self.cd_dt = 0.0
        self.cd_dx = math.nan
        self.cd_mh = math.nan      # leg extreme
        self.cd_ml = math.nan
        self.cd_ur = math.nan      # CISD reference (open of the delivery leg): level, time, last used
        self.cd_urt = 0.0
        self.cd_uu = -1.0
        self.cd_dr = math.nan
        self.cd_drt = 0.0
        self.cd_du = -1.0
        # ---- Rejection Block rule + inducement line (v8.5.12)
''')

# ---- HTF candle clock
i = s.index("        self.htf_lbl = 'D' if hm == 1440")
j = s.index('\n', i) + 1
s = s[:j] + ("        self.htf_tag = ' ' + (str(hm) + 'm' if hm < 60 else (str(int(hm / 60)) + 'h' if hm < 1440 else self.htf_lbl))\n"
             "        self.cd_h = ix_cd and ix_cd_tf == 'HTF' and float(hm) * 60.0 > tf_sec and (hm < 1440 or htf_mode == 'Manual')\n"
             "        self.cd_k = max(int(float(hm) * 60.0 / tf_sec), 1)\n") + s[j:]
rep("            self.uni_tfl = ' ' + (str(hm) + 'm' if hm < 60 else (str(int(hm / 60)) + 'h' if hm < 1440 else self.htf_lbl))\n", "            self.uni_tfl = self.htf_tag\n")
rep("                self.hh_c.append(self.hc_c)\n", "                self.hh_c.append(self.hc_c)\n                self.hh_t = self.hc_t\n")
rep("            self.hb_cur = hb\n", "            self.hb_cur = hb\n            self.hc_t = t\n")
rep("            self.h_bar_count += 1\n            if (not isnan(h3))", "            self.h_bar_count += 1\n            self.h_pre = self.h_trend\n            self.h_ev = 0\n            if (not isnan(h3))")
rep("                if ch_up_h:\n                    self.h_trend = 'BULL'\n", "                if ch_up_h:\n                    self.h_ev = 1\n                    self.h_trend = 'BULL'\n")
rep("                elif ch_dn_h:\n                    self.h_trend = 'BEAR'\n", "                elif ch_dn_h:\n                    self.h_ev = -1\n                    self.h_trend = 'BEAR'\n")
rep("                elif b_brk and self.h_trend != 'BEAR':\n                    self.h_trend = 'BULL'\n", "                elif b_brk and self.h_trend != 'BEAR':\n                    self.h_ev = 1\n                    self.h_trend = 'BULL'\n")
rep("                elif s_brk and self.h_trend != 'BULL':\n                    self.h_trend = 'BEAR'\n", "                elif s_brk and self.h_trend != 'BULL':\n                    self.h_ev = -1\n                    self.h_trend = 'BEAR'\n")

# ---- call + chart-TF CISD hidden in HTF mode
rep("            self.f_ix(atr, cf_b, cf_s, pre_trend, ix_rb, ix_hc, ix_cd, ",
    "            self.cd_new = self.cd_h and new_htf\n"
    "            if self.cd_new:\n"
    "                self.f_cdh(atr, ix_cd_lvl, ix_cd_close, ix_cd_imp, ix_ev, lbl_off)\n"
    "            self.f_ix(atr, cf_b, cf_s, pre_trend, ix_rb, ix_hc, ix_cd and not self.cd_h, ")
rep("        elif self.st_cisd_bull or self.st_cisd_bear:\n            self.last_evt", "        elif (self.st_cisd_bull or self.st_cisd_bear) and not self.cd_h:\n            self.last_evt")
rep("(tier_all or (tier_key and cisd_hp)) and self.st_cisd_bull", "(tier_all or (tier_key and cisd_hp)) and self.st_cisd_bull and (not self.cd_h)")
rep("(tier_all or (tier_key and cisd_hp)) and self.st_cisd_bear", "(tier_all or (tier_key and cisd_hp)) and self.st_cisd_bear and (not self.cd_h)")
rep("            if self.st_cisd_bear and not isnan(self.cisd_up_ref):", "            if self.st_cisd_bear and (not self.cd_h) and not isnan(self.cisd_up_ref):")
rep("            if self.st_cisd_bull and not isnan(self.cisd_dn_ref):", "            if self.st_cisd_bull and (not self.cd_h) and not isnan(self.cisd_dn_ref):")

# ---- setup machine: HTF CISD keeps its own life, retest and invalidation
rep("        col = self.c_bull if bull else self.c_bear\n        t0 = self.bt(idx)\n        y = lvl if", "        col = self.c_bull if bull else self.c_bear\n        t0 = self.cd_tx if self.cd_tx > 0.0 else self.bt(idx)\n        y = lvl if")
rep("        while len(self.ix_s) > 16:\n            self.ix_del(0)\n",
    "        while len(self.ix_s) > 16:\n"
    "            d = 0\n"
    "            if self.cd_h:      # a live HTF CISD lasts long: short chart setups go first\n"
    "                for i in range(len(self.ix_s)):\n"
    "                    if self.ix_s[i].kind != 2 or self.ix_s[i].st >= 3:\n"
    "                        d = i\n"
    "                        break\n"
    "            self.ix_del(d)\n")
rep("            if bi - s.at > win:\n", "            hk = self.cd_h and s.kind == 2\n            if bi - s.at > (win * self.cd_k if hk else win):\n")
rep("            inv = False\n            if s.bull:\n                inv = (c < s.ext) if inv_close else (l < s.ext)\n",
    "            inv = False\n            if hk and inv_close:\n                if self.cd_new:\n                    hc = self.hh_c[len(self.hh_c) - 1]\n                    inv = (hc < s.ext) if s.bull else (hc > s.ext)\n"
    "            elif s.bull:\n                inv = (c < s.ext) if inv_close else (l < s.ext)\n")
rep("touch = l <= s.lvl or self.ft_at_bull_fvg or self.ft_at_demand or self.ft_at_support", "touch = l <= s.lvl or ((not hk) and (self.ft_at_bull_fvg or self.ft_at_demand or self.ft_at_support))")
rep("touch = h >= s.lvl or self.ft_at_bear_fvg or self.ft_at_supply or self.ft_at_resist", "touch = h >= s.lvl or ((not hk) and (self.ft_at_bear_fvg or self.ft_at_supply or self.ft_at_resist))")
rep("('CISD' if h2 else '')", "(('CISD' + (self.htf_tag if self.cd_h else '')) if h2 else '')")

# an old HTF CISD is no confluence point for other signals: only while it is as young as a chart setup, or being retested
rep("            self.ix_k[s.kind + (0 if s.bull else 3)] = True\n", "            if (not hk) or s.st == 2 or bi - s.at <= win:\n                self.ix_k[s.kind + (0 if s.bull else 3)] = True\n")
# price can sit beyond the leg extreme until the HTF close: no confirmation there (it would spend the setup without a signal)
rep("                elif (s.bull and cf_b) or ((not s.bull) and cf_s):\n", "                elif ((s.bull and cf_b) or ((not s.bull) and cf_s)) and ((not hk) or ((c > s.ext) if s.bull else (c < s.ext))):\n")
# the clean-up counts 200 bars from the end of a long HTF setup, not from its birth (its line vanished on the signal bar)
rep("        s.st = 4 if dead else 3\n", "        s.st = 4 if dead else 3\n        if self.cd_h and s.kind == 2:\n            s.at = self.bar_index\n")
rep("dashed grey = sweep · dotted = CISD'", "dashed grey = sweep · dotted, or dashed + TF = CISD'")

MOD = '''    def f_cdh(self, aV: float, lvl_on: bool, by_close: bool, imp: float, ev_on: bool, lbl_off: float) -> None:
        # CISD on the HTF candle that just closed (runs once per HTF candle, on the first chart bar after it)
        k = len(self.hh_c) - 1
        if k < 1:
            return
        o = self.hh_o[k]
        h = self.hh_h[k]
        l = self.hh_l[k]
        c = self.hh_c[k]
        if c > o and not (self.hh_c[k - 1] > self.hh_o[k - 1]):
            self.cd_uo = o
            self.cd_ut = self.hh_t
            self.cd_ux = h
        if c < o and not (self.hh_c[k - 1] < self.hh_o[k - 1]):
            self.cd_do = o
            self.cd_dt = self.hh_t
            self.cd_dx = l
        self.cd_ux = max(nz(self.cd_ux, h), h)
        self.cd_dx = min(nz(self.cd_dx, l), l)
        if (isnan(self.cd_mh) or h >= self.cd_mh or self.h_ev == 1) and not isnan(self.cd_uo):
            self.cd_mh = self.cd_ux
            self.cd_ur = self.cd_uo
            self.cd_urt = self.cd_ut
        if (isnan(self.cd_ml) or l <= self.cd_ml or self.h_ev == -1) and not isnan(self.cd_do):
            self.cd_ml = self.cd_dx
            self.cd_dr = self.cd_do
            self.cd_drt = self.cd_dt
        n = min(k + 1, 14)
        a = 0.0
        for q in range(k + 1 - n, k + 1):
            a += self.hh_h[q] - self.hh_l[q]
        a = imp * a / float(n)
        # a level counts once: closed through outside the trend = spent, no late CISD
        if (not isnan(self.cd_ur)) and self.cd_urt != self.cd_uu and ((c < self.cd_ur) if by_close else (l < self.cd_ur)):
            self.cd_uu = self.cd_urt
            if self.h_pre == 'BULL' and self.cd_mh - self.cd_ur >= a:
                self.cd_add(False, self.cd_mh, self.cd_ur, self.cd_urt, lvl_on, ev_on, self.high[0] + aV * lbl_off * 2.0)
        if (not isnan(self.cd_dr)) and self.cd_drt != self.cd_du and ((c > self.cd_dr) if by_close else (h > self.cd_dr)):
            self.cd_du = self.cd_drt
            if self.h_pre == 'BEAR' and self.cd_dr - self.cd_ml >= a:
                self.cd_add(True, self.cd_ml, self.cd_dr, self.cd_drt, lvl_on, ev_on, self.low[0] - aV * lbl_off * 2.0)

    def cd_add(self, bull: bool, ext: float, lvl: float, t0: float, lvl_on: bool, ev_on: bool, y: float) -> None:
        self.cd_tx = t0
        self.ix_new(2, bull, lvl if bull else ext, ext if bull else lvl, lvl, self.bar_index, 1, ext, lvl_on)
        self.cd_tx = 0.0
        self.ix_mk[4 if bull else 5] = self.close[0]
        tx = ('CISD▲' if bull else 'CISD▼') + self.htf_tag
        self.ix_note(tx + ' ' + px(lvl, self.prec))
        if ev_on:
            self.ix_mark(bull, y, tx, self.c_bull if bull else self.c_bear)

'''
rep("    def ix_fire(self,", MOD + "    def ix_fire(self,")
s = s.replace('AbsolutePosition(', 'ap(')
rep("def ca(c: Color, t: int) -> Color:\n", "def ap(t: float, p: float) -> AbsolutePosition:\n    return AbsolutePosition(t, p)\n\n\ndef ca(c: Color, t: int) -> Color:\n")
ast.parse(s)
open(sys.argv[2], 'w', encoding='utf-8', newline='\n').write(s)
print('ok', len(s.encode('utf-8')))
