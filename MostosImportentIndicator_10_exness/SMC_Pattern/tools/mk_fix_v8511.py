"""v8.5.11 / CORE-16, from v8.5.10 CORE-15: fixes + dead code removed. No new param, no signal or drawing change on defaults.
1 pd_sig = 'HTF range' / 'Both' no longer depends on the panel setting `hpd` (hpd = off silently disabled the filter).
2 pd_paint waits for the next bar when the draw budget cannot take its whole object set (it used to mark the range as
  drawn even when the guard refused part of it, so the missing part never came back); the panel (35 changes) and the
  legend (17) skip an update that has no room for them (1m with every label switch + legend passed the 100 limit).
3 panel: `Regime` row is back and `LTF structure` / `PD array` read as in v8.5.9 when the PD matrix is off. The rows that
  could only ever show '—' in CORE are gone (Signal, TP1 / gate, Arrival: their setup engine lives in the SIGNALS file),
  and the 4-factor third mark shows the zone's departure strength instead of a constant cross.
4 size: setup-engine state that is never read, its 3 unused params (ltf_pb, grade_ap, grade_a) and the always-true
  `self.live` test removed.
5 titles of settings that only change panel text say so (ssn_on, ssn_fx, hpd, entry_confirm); legend row 1 describes the
  labels CORE really prints.
usage: python -X utf8 mk_fix_v8511.py SMC_v8.5.10_EXNESS_CORE.py SMC_v8.5.11_EXNESS_CORE.py"""
import ast
import re
import sys

s = open(sys.argv[1], encoding='utf-8').read()


def rep(o, n, c=1):
    global s
    k = s.count(o)
    assert k == c, (o[:90], k)
    s = s.replace(o, n)


def kill(names):
    # drop every one-line assignment to a write-only attribute; fail if anything else still mentions it
    global s
    for a in names.split():
        s, k = re.subn(r'(?m)^ +self\.%s(?:: [^=\n]+)? [-+]?= .*\n' % a, '', s)
        assert k >= 1, ('not found', a)
        assert not re.search(r'self\.%s\b' % a, s), ('still used', a)


# ---- version
rep("# BUILD SMC-v8.5.10-EXNESS-CORE-15 (", "# BUILD SMC-v8.5.11-EXNESS-CORE-16 (")
rep("#  SMC / ICT SUITE v8.5.7  —  Exness Terminal (Indie) port", "#  SMC / ICT SUITE CORE  —  Exness Terminal (Indie) port")
rep("(premium / EQ / discount / OTE, LTF + HTF), panel matrix, signal filter)\n",
    "(premium / EQ / discount / OTE, LTF + HTF), panel matrix, signal filter;\n"
    "#  v8.5.11 = fixes: PD filter independent of `hpd`, PD draw retry, panel rows; unused setup-engine code removed)\n")
rep("#   L6 setups M01", "#  Not in this file (see SMC_v8.5.4_EXNESS_SIGNALS.py):\n#   L6 setups M01")
rep("@indicator('SMC v8.5.10 CORE EXNESS', overlay_main_pane=True)", "@indicator('SMC v8.5.11 CORE EXNESS', overlay_main_pane=True)")

# ---- 1 · PD filter reads its own HTF %, the panel keeps the `hpd` switch
rep("        self.hpd_ok = False\n", "        self.hpd_ok = False\n        self.hpd_pct = math.nan\n")
rep("        self.ft_htf_pd_pct = math.nan\n        if hpd and hb_bias != 'NEUTRAL' and (not isnan(hpd_hi)) and (not isnan(hpd_lo)) and hpd_hi > hpd_lo:\n"
    "            self.ft_htf_pd_pct = max(0.0, min(1.0, (c - hpd_lo) / (hpd_hi - hpd_lo)))\n"
    "        # PD array: HTF dealing range (start = bar its anchor / bias changed)\n"
    "        hpd_ok = hb_bias != 'NEUTRAL' and (not isnan(hpd_hi)) and (not isnan(hpd_lo)) and hpd_hi > hpd_lo\n",
    "        # PD array: HTF dealing range (start = bar its anchor / bias changed); `hpd` only shows / hides the % in the panel\n"
    "        hpd_ok = hb_bias != 'NEUTRAL' and (not isnan(hpd_hi)) and (not isnan(hpd_lo)) and hpd_hi > hpd_lo\n"
    "        self.hpd_pct = max(0.0, min(1.0, (c - hpd_lo) / (hpd_hi - hpd_lo))) if hpd_ok else math.nan\n"
    "        self.ft_htf_pd_pct = self.hpd_pct if hpd else math.nan\n")
rep("        if (m == 2 or m == 3) and not isnan(self.ft_htf_pd_pct):\n            q = self.ft_htf_pd_pct\n",
    "        if (m == 2 or m == 3) and not isnan(self.hpd_pct):\n            q = self.hpd_pct\n")

# ---- 2 · PD draw: all or nothing (at most 12 changes: 8 LTF + 4 HTF; ok_d stops at 85)
rep("        # realtime bar with a busy engine update: wait one bar (Exness 100 drawing changes per update)\n"
    "        if self.is_last_bar and self.n_dr > 8:\n            return\n",
    "        # realtime bar with a busy engine update, or no room for the whole set (12 changes): wait one bar\n"
    "        if self.n_dr > 73 or (self.is_last_bar and self.n_dr > 8):\n            return\n")

rep("        if d_panel:\n            self.draw_panel(", "        # 97 = hard stop: panel 35 changes (17 rows), legend 17; skipped here = the last drawn one stays until the next tick\n"
    "        if d_panel and self.n_dr <= 62:\n            self.draw_panel(")
rep("        if d_legend:\n            self.draw_legend(", "        if d_legend and self.n_dr <= 80:\n            self.draw_legend(")

# ---- 3 · panel
rep("        self.prow_bg('LTF structure', trend + (' · range' if self.ft_in_range else ''), self.c_txt, ca(tcol, 40))\n",
    "        self.prow_bg('LTF structure', trend, self.c_txt, ca(tcol, 40))\n")
rep("        self.prow_bg('HTF bias', bias + (' ⚠' if mism else ''), self.c_txt, ca(hcol, 40))\n",
    "        self.prow_bg('HTF bias', bias + (' ⚠' if mism else ''), self.c_txt, ca(hcol, 40))\n"
    "        self.prow('Regime', trend + (' · range' if self.ft_in_range else ''), fg)\n")
rep("        if self.pd_ok_l and (self.ft_in_premium or self.ft_in_discount):\n            pd_t += ' · EQ '",
    "        if self.pd_mx_on and self.pd_ok_l and (self.ft_in_premium or self.ft_in_discount):\n            pd_t += ' · EQ '")
rep("        sgl = self.sig_l\n        sgs = self.sig_s\n"
    "        best = sgl if (self.has_l and ((not self.has_s) or sgl.score >= sgs.score)) else sgs\n"
    "        is_l = (best.side == 1) if best.name != '' else (bias != 'BEAR')\n",
    "        is_l = bias != 'BEAR'\n")
rep("        f_c = zz.dep_strong and zz.arr == 1\n", "        f_c = zz.dep_strong\n")
rep("        arr_v = zb.arr if zb.kind != '' else zs.arr\n        arr_t = '—'\n        if zb.kind != '' or zs.kind != '':\n"
    "            arr_t = 'WEAK ✅' if arr_v == 1 else ('STRONG ❌' if arr_v == -1 else '—')\n        self.prow('Arrival', arr_t, fg)\n", "")
rep("        self.prow('4-factor', ('watch ' if best.name == '' else '') + chk + '  (HTF·trend·dep/arr·liq)', fg)\n"
    "        sig_t = '—' if best.name == '' else best.name + ' ' + str(best.score) + ' (' + self.grade_txt(best.score, grade_ap, grade_a) + ')'\n"
    "        sig_bg = self.c_neut if best.name == '' else (self.c_bull if best.side == 1 else self.c_bear)\n"
    "        self.prow_bg('Signal', sig_t, self.c_txt, ca(sig_bg, 40))\n",
    "        self.prow('4-factor', 'watch ' + chk + '  (HTF·trend·dep·liq)', fg)\n")
rep("        gate_n = self.ft_gate_up if is_l else self.ft_gate_dn\n"
    "        g_txt = 'aligned' if gate_n == 2 else ('⚠ LTF counter (pullback)' if ((is_l and bias != 'BEAR') or ((not is_l) and bias != 'BULL')) else '⚠ counter')\n"
    "        self.prow('TP1 / gate', '—' if best.name == '' else best.tgt + ' · HTF ' + g_txt, fg if (best.tgt == 'REAL' and gate_n == 2) else self.c_rjb)\n", "")
rep("        if self.ret_l_on:\n            w_txt = '⏳ ' + self.ret_name_l + ' LONG limit @ ' + px(self.ret_px_l, prec)\n"
    "        elif self.ret_s_on:\n            w_txt = '⏳ ' + self.ret_name_s + ' SHORT limit @ ' + px(self.ret_px_s, prec)\n"
    "        elif bias != 'NEUTRAL':\n", "        if bias != 'NEUTRAL':\n")
rep("TableCell('▲▲ A+ · ▲ A · · B', text_color", "TableCell('▲ ▼ ★', text_color")
rep("TableCell('setup signal · grey = ⚠vs HTF/trend', text_color", "TableCell('UNICORN / ICT+ signal · ★ = confluence · grey ⚠ = against HTF bias / trend', text_color")

# ---- 5 · titles (panel-only settings)
rep("title='Zone entry trigger')", "title='Panel Watch row: entry trigger text (no effect on signals)')")
rep("title='HTF dealing range: discount / premium +1, deep = continuation block')", "title='Panel PD array row: show HTF range %')")
rep("title='Only signal inside a killzone')", "title='Panel Session row: mark bars outside killzones (no effect on signals)')")
rep("title='Killzone filter auto-on for forex / CFD symbols')", "title='Panel Session row: killzone mark auto-on for forex / CFD')")

# ---- 4 · unused params + their arguments
rep("@param.bool('ltf_pb', default=True, title='LTF-only trend flip = pullback (continuation modules not blocked)')\n", "")
rep("# --- 14 · Trade (L7)\n@param.int('grade_ap', default=11, min=1, max=20, title='A+ >=')\n@param.int('grade_a', default=9, min=1, max=20, title='A >=')\n", "")
rep("gate_trend, ltf_pb, c_look", "gate_trend, c_look")
i = s.index('    def calc(self')
j = s.index('\n', i)
sig = s[i:j]
assert sig.count('grade_ap, grade_a, ') == 1
s = s[:i] + sig.replace('grade_ap, grade_a, ', '') + s[j:]
rep("self.live_draw(ext_bars, d_panel,", "self.live_draw(d_panel,", 5)
rep("dash_font, grade_ap, grade_a, pd_deep, entry_confirm, kl_min, ret_bars, m74_bars)\n", "dash_font, pd_deep, entry_confirm, kl_min)\n", 5)
rep("def live_draw(self, ext_bars: int, d_panel", "def live_draw(self, d_panel")
rep("dash_font: int, grade_ap: int, grade_a: int, pd_deep: float, entry_confirm: str, kl_min: int, ret_bars: int, m74_bars: int)", "dash_font: int, pd_deep: float, entry_confirm: str, kl_min: int)")
rep("dash_font: int, grade_ap: int, grade_a: int, pd_deep", "dash_font: int, pd_deep")
rep("dash_font, grade_ap, grade_a, pd_deep, entry_confirm, kl_min)\n", "dash_font, pd_deep, entry_confirm, kl_min)\n")
rep("        ret_bars = 12\n        m74_bars = 20\n", "")
rep("h_c1, h_o2, h_h2", "h_c1, h_h2")
rep("c1: float, o2: float, h2: float", "c1: float, h2: float")
rep("        h_o2 = self.hh_o[nh - 2] if nh >= 2 else math.nan\n", "")

# ---- 4 · setup-engine leftovers
a = s.index("    # L6 pick helpers\n")
b = s.index("    # L7 trade engine\n")
s = s[:a] + "    # liquidity target\n" + s[b + len("    # L7 trade engine\n"):]
a = s.index("@dataclass\nclass Sig:\n")
b = s.index("@dataclass\nclass Uni:\n")
s = s[:a] + s[b:]
rep("def new_sig() -> Sig:\n    return Sig('', 0, math.nan, math.nan, math.nan, math.nan, math.nan, 0.0, 0, '', '')\n\n\n", "")
a = s.index("class ZS:\n")
b = s.index("\n\n@dataclass", a)
s = s[:a] + "class ZS:\n    kind: str\n    touches: int\n    sweep_req: bool\n    kl: int\n    dep_strong: bool\n    pend: bool\n" + s[b:]
rep("    return ZS('', 0, False, False, False, False, 0, False, False, False, math.nan, math.nan, False, 0, 0.0, False, 0)\n", "    return ZS('', 0, False, 0, False, False)\n")
for f in ('fifty = False', 'idm = False', 'hp = False', 'flipped = False', 'near_swept = False', 'top = math.nan', 'bottom = math.nan', 'prop = False', 'arr = 0', 'arr_mix = 0.0', 'sw = 0'):
    i = s.index('    def zs_clear(')
    j = s.index('    def reset_bar(')
    blk = s[i:j]
    assert blk.count('        z.' + f + '\n') == 1, f
    s = s[:i] + blk.replace('        z.' + f + '\n', '') + s[j:]
for f in ('fifty = z.fifty_hit', 'idm = z.idm_swept', 'hp = z.hp', 'flipped = z.flipped', 'near_swept = z.near_swept', 'prop = z.prop', 'top = z.top', 'bottom = z.bottom'):
    rep('                    zz.' + f + '\n', '')
rep("                if L.result == 'RUN':\n                    if L.is_high:\n                        self.ft_run_up = True\n                    else:\n                        self.ft_run_dn = True\n"
    "                    self.ft_run_price = L.price\n                    self.ft_run_major = self.ft_run_major or L.pooled or L.ext or is_pdpw(L.kind)\n", "")
kill('ft_run_up ft_run_dn ft_run_price ft_run_major ft_swept_t3_hi ft_swept_t3_lo ft_swept_price_hi ft_swept_price_lo ft_swept_price ft_swept_ext_hi ft_swept_ext_lo')
kill('ft_new_ob_hp ft_new_prop ft_choch_real last_dep_strong last_bos_bar last_bos_avg_body mv_body_eff mv_avg_body ms_avg_body')
kill('up_w1 up_w2 dn_w1 dn_w2 up_r1 up_r2 dn_r1 dn_r2 break_dir break_lvl break_bar break_lo break_hi fifty_prev brk_touch brk_internal leg_px')
kill('arrival_strong arrival_bar arrival_dir arrival_avg_body arrival_mixed')
kill('m10_dir m10_bar m10_ref m10_ext m10_lvl m10_kind m10_base m10_t3 m41_dir m41_bar m45_dir m45_bar m46_dir m46_bar m54_stage m54_bar m54_stage_b m54_bar_b m54_zb m54_zs')
kill('m62_dir m62_bar m62_lvl m68_dir m68_bar m72_cnt m72_wick m72_dir dt_dir dt_bar dt_neck ifc_dir ifc_bar ifc_hi ifc_lo')
kill('poi_dir_l poi_bar_l poi_ref_l poi_low_l poi_fvg_l poi_zb poi_zb_ok poi_dir_s poi_bar_s poi_ref_s poi_high_s poi_fvg_s poi_zs poi_zs_ok poi_wick_l poi_wick_s poi_sw_l poi_sw_s')
kill('sig_bar sig_dir sig_score last_ident last_ident_bar no_sig sig_l sig_s has_l has_s ret_l ret_s ret_l_on ret_s_on ret_bar_l ret_bar_s ret_px_l ret_px_s ret_name_l ret_name_s ret_lb_l ret_lb_s ssn_filt')
kill('hi_on lo_on tl_sup_k tl_res_k last_refresh rp_i rp_full dirty panel_bi first_paint bl_n bl_s bl_t bs_n bs_s bs_t')
rep("        self.lab_ids.append(self.lab_seq)\n", "")
rep("            self.lab_ids.pop(0)\n        return self.lab_seq\n", "")
rep("filled: bool, fill_t: int, mx: int, t: float) -> int:\n", "filled: bool, fill_t: int, mx: int, t: float) -> None:\n")
kill('lab_ids lab_seq')
rep("        if self.uni_full and self.live:\n", "        if self.uni_full:\n", 3)
s = s.replace('if self.uni_full and self.live and ', 'if self.uni_full and ').replace(' and self.live and self.ok_', ' and self.ok_').replace('if self.live and self.ok_', 'if self.ok_')
kill('live')

T = ast.parse(s)
open(sys.argv[2], 'w', encoding='utf-8', newline='\n').write(s)
print('ok', len(s.encode('utf-8')))
