"""v3.8.10 = v3.8.9 + clearer Range pos row + better Dual Trap BUY / SELL.
- prices on labels / dashboard: decimals capped by price size (>=1000 -> 2, >=10 -> 3); display only
- Range pos: 5 bands (Deep Disc / Disc / EQ / Prem / Deep Prem) + edge vs HTF bias + OTE + range size in ATR
- Dual Trap: quality 0-5 (HTF / P-D / confirmation / killzone / displacement) -> grade A/B/C on the label,
  param dt_min_q (0 = all, same signals as v3.8.9), label shows TP1 / TP2 prices + risk in ATR,
  result tracker (TP1 -> SL to BE, TP2 = win, SL = loss, 100 bars = timeout) writes the result on the label,
  dashboard rows 'DT last' + 'DT win A/B/C'
usage: python mk_v3810.py   (reads liqudity_trap_trading.v3.8.9.py, writes liqudity_trap_trading.v3.8.10.py)
then:  python mk_compact.py ../liqudity_trap_trading.v3.8.10.py"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
SRC = HERE / 'liqudity_trap_trading.v3.8.9.py'
DST = HERE / 'liqudity_trap_trading.v3.8.10.py'
s = SRC.read_text(encoding='utf-8')


def rep(o, n, c=1):
    global s
    k = s.count(o)
    if k != c:
        sys.exit(f'anchor found {k}x (want {c}): {o[:90]!r}')
    s = s.replace(o, n)


rep("# Liquidity + S/D + Price Action v3.8.9  —  Exness Terminal (Indie) port, PHASE 1\n",
    "# Liquidity + S/D + Price Action v3.8.10  —  Exness Terminal (Indie) port, PHASE 1\n"
    "# v3.8.10 (2026-12-11): Range pos row = zone band + edge vs bias + OTE + range ATR; Dual Trap grade A/B/C,\n"
    "#                       min-quality filter, TP1/TP2 on label, result tracker (TP/SL/BE) + win stats\n")
rep("@indicator('LQ-SD-PA v3.8.9 EXNESS P1', overlay_main_pane=True)", "@indicator('LQ-SD-PA v3.8.10 EXNESS P1', overlay_main_pane=True)")
rep("TableCell('LQ-SD-PA v3.8.9', text_color", "TableCell('LQ-SD-PA v3.8.10', text_color")

# ---------------------------------------------------------------- dataclass: open Dual Trap result tracker
rep("@dataclass\nclass HPoi:\n",
    "@dataclass\nclass DtTr:\n"
    "    d: int\n    e: float\n    sl: float\n    tp1: float\n    tp2: float\n    hit1: bool\n    bar: int\n    sn: int\n    g: int\n    h1: str\n    txt: str\n    nm: str\n\n\n"
    "@dataclass\nclass HPoi:\n")

# ---------------------------------------------------------------- param (appended LAST = last calc argument)
rep("title='Supply / demand zones: clear fill (off = faint, as in the Pine file)')\n",
    "title='Supply / demand zones: clear fill (off = faint, as in the Pine file)')\n"
    "@param.int('dt_min_q', default=0, min=0, max=5, title='[Dual Trap] Min quality 0-5 (HTF, P/D, confirm, killzone, displacement); 0 = all, 3 = B+, 4 = A only')\n")
rep("hs_mid, hs_lvls, hs_box, zone_clear):\n", "hs_mid, hs_lvls, hs_box, zone_clear, dt_min_q):\n")

# ---------------------------------------------------------------- price decimals (display only)
rep("        prec = self.info.price_precision\n",
    "        prec = min(self.info.price_precision, 2 if c >= 1000.0 else (3 if c >= 10.0 else 8))\n")

# ---------------------------------------------------------------- state
rep("        self.d_pd = math.nan\n",
    "        self.d_pd = math.nan\n        self.d_ote = 0\n        self.d_rng_a = 0.0\n")
rep("        self.dt_fired = False\n        self.d_dt = ''\n",
    "        self.dt_fired = False\n        self.d_dt = ''\n"
    "        self.dt_tr: list[DtTr] = []\n"
    "        self.dt_sn = 0\n"
    "        self.dt_gw: list[int] = [0, 0, 0]\n"
    "        self.dt_gl: list[int] = [0, 0, 0]\n"
    "        self.dt_w = 0\n        self.dt_p = 0\n        self.dt_ls = 0\n"
    "        self.dt_last = ''\n        self.dt_res = 0\n        self.d_dt2 = ''\n        self.d_dt3 = ''\n")
rep("        self.d_pd = pd_pos if range_ok else math.nan\n",
    "        self.d_pd = pd_pos if range_ok else math.nan\n"
    "        self.d_ote = 1 if in_ote_buy else (-1 if in_ote_sell else 0)\n"
    "        self.d_rng_a = rng_w / atr if range_ok else 0.0\n")

# ---------------------------------------------------------------- Range pos row
rep("""        if not isnan(self.d_pd):
            pdt = ('Prem ' if self.d_pd >= 0.5 else 'Disc ') + f'{self.d_pd * 100:.0f}%' + (' ·tight' if self.d_tight else '')
            pd_bg = r if self.d_pd >= 0.5 else g
""", """        if not isnan(self.d_pd):
            p = self.d_pd
            zn = 'Deep Disc' if p < 0.25 else ('Disc' if p < 0.45 else ('EQ' if p <= 0.55 else ('Prem' if p <= 0.75 else 'Deep Prem')))
            hb = self.d_htfb
            ed = 'no edge (mid-range)'
            if self.d_tight:
                ed = 'tight <2A - P/D weak'
            elif p > 0.55:
                ed = 'SELL zone ✓' if hb < 0 else ('bias ▲ - wait Disc' if hb > 0 else 'sells favoured')
            elif p < 0.45:
                ed = 'BUY zone ✓' if hb > 0 else ('bias ▼ - wait Prem' if hb < 0 else 'buys favoured')
            ot = ' · OTE▲' if self.d_ote > 0 else (' · OTE▼' if self.d_ote < 0 else '')
            pdt = zn + f' {p * 100:.0f}% · ' + ed + ot + f' · {self.d_rng_a:.1f}A'
            a = 0.6 if (p < 0.25 or p > 0.75) else 0.35
            pd_bg = n if (self.d_tight or (p >= 0.45 and p <= 0.55)) else (color.rgba(242, 54, 69, a) if p > 0.55 else color.rgba(8, 153, 129, a))
""")

# ---------------------------------------------------------------- dashboard DT rows
rep("""        if self.d_dt != '':
            self.drow('Dual Trap', self.d_dt, n)
""", """        if self.d_dt != '':
            self.drow('Dual Trap', self.d_dt, n)
            self.drow('DT last', self.d_dt2, g if self.dt_res > 0 else (r if self.dt_res < 0 else n))
            self.drow('DT win A/B/C', self.d_dt3, n)
""")

# ---------------------------------------------------------------- dt_step: new args + quality + result tracker
rep("dt_fvg, dt_ob, dt_cd, dt_zones, dt_labels, dt_lvls, dt_max, dt_col)\n",
    "dt_fvg, dt_ob, dt_cd, dt_zones, dt_labels, dt_lvls, dt_max, dt_col, pd_pos if range_ok else math.nan, in_lon or in_ny, dt_min_q)\n")
rep("show_z: bool, show_l: bool, show_lv: bool, mx: int, col: str) -> None:\n",
    "show_z: bool, show_l: bool, show_lv: bool, mx: int, col: str, pd: float, kz: bool, mq: int) -> None:\n")
rep("""        ok_l = ((not htf_on) or hd >= 0) and not self.recent(self.dt_last_l, cd)
        ok_s = ((not htf_on) or hd <= 0) and not self.recent(self.dt_last_s, cd)
""", """        ok_l = ((not htf_on) or hd >= 0) and not self.recent(self.dt_last_l, cd)
        ok_s = ((not htf_on) or hd <= 0) and not self.recent(self.dt_last_s, cd)
        self.dt_track(bi, h, l, mx, show_l)
        q = 0
""")
# candle BUY / SELL
rep("""                if cf and ok_l and self.dt_extra_ok(True, self.dcb_bar, self.dcb_lvl, self.dcb_ext, use_fvg, use_ob):
                    self.dt_fire(0, True, self.dcb_t, self.dcb_lvl, self.dcb_ext, t, l, c, atr, tf_sec, prec, sl_pad, rr, math.nan, show_z, show_l, show_lv, mx)
""", """                q = self.dt_q(True, hd, pd, kz, b_eng, o, h, l, c, atr)
                if cf and ok_l and q >= mq and self.dt_extra_ok(True, self.dcb_bar, self.dcb_lvl, self.dcb_ext, use_fvg, use_ob):
                    self.dt_fire(0, True, self.dcb_t, self.dcb_lvl, self.dcb_ext, t, l, c, atr, tf_sec, prec, sl_pad, rr, math.nan, show_z, show_l, show_lv, mx, q)
""")
rep("""                if cf2 and ok_s and self.dt_extra_ok(False, self.dcs_bar, self.dcs_lvl, self.dcs_ext, use_fvg, use_ob):
                    self.dt_fire(1, False, self.dcs_t, self.dcs_lvl, self.dcs_ext, t, h, c, atr, tf_sec, prec, sl_pad, rr, math.nan, show_z, show_l, show_lv, mx)
""", """                q = self.dt_q(False, hd, pd, kz, s_eng, o, h, l, c, atr)
                if cf2 and ok_s and q >= mq and self.dt_extra_ok(False, self.dcs_bar, self.dcs_lvl, self.dcs_ext, use_fvg, use_ob):
                    self.dt_fire(1, False, self.dcs_t, self.dcs_lvl, self.dcs_ext, t, h, c, atr, tf_sec, prec, sl_pad, rr, math.nan, show_z, show_l, show_lv, mx, q)
""")
# structure BUY / SELL
rep("""            if self.dmb_st == 2 and c > self.dmb_lo and ((not use_ch) or self.dmb_ch) and ok_l and self.dt_extra_ok(True, self.dmb_bar, self.dmb_lo, self.dmb_ext, use_fvg, use_ob):
                tgt_b = self.dmb_hi
                self.dt_fire(2, True, self.dmb_t, self.dmb_lo, self.dmb_ext, t, l, c, atr, tf_sec, prec, sl_pad, rr, tgt_b, show_z, show_l, show_lv, mx)
""", """            q = self.dt_q(True, hd, pd, kz, self.dmb_ch, o, h, l, c, atr) if self.dmb_st == 2 else 0
            if self.dmb_st == 2 and c > self.dmb_lo and ((not use_ch) or self.dmb_ch) and ok_l and q >= mq and self.dt_extra_ok(True, self.dmb_bar, self.dmb_lo, self.dmb_ext, use_fvg, use_ob):
                tgt_b = self.dmb_hi
                self.dt_fire(2, True, self.dmb_t, self.dmb_lo, self.dmb_ext, t, l, c, atr, tf_sec, prec, sl_pad, rr, tgt_b, show_z, show_l, show_lv, mx, q)
""")
rep("""            if self.dms_st == 2 and c < self.dms_hi and ((not use_ch) or self.dms_ch) and ok_s and self.dt_extra_ok(False, self.dms_bar, self.dms_hi, self.dms_ext, use_fvg, use_ob):
                tgt_s = self.dms_lo
                self.dt_fire(3, False, self.dms_t, self.dms_hi, self.dms_ext, t, h, c, atr, tf_sec, prec, sl_pad, rr, tgt_s, show_z, show_l, show_lv, mx)
""", """            q = self.dt_q(False, hd, pd, kz, self.dms_ch, o, h, l, c, atr) if self.dms_st == 2 else 0
            if self.dms_st == 2 and c < self.dms_hi and ((not use_ch) or self.dms_ch) and ok_s and q >= mq and self.dt_extra_ok(False, self.dms_bar, self.dms_hi, self.dms_ext, use_fvg, use_ob):
                tgt_s = self.dms_lo
                self.dt_fire(3, False, self.dms_t, self.dms_hi, self.dms_ext, t, h, c, atr, tf_sec, prec, sl_pad, rr, tgt_s, show_z, show_l, show_lv, mx, q)
""")
# dashboard text
rep("""        self.d_dt = arrow(hd) + ' · dev' + (dev if dev != '' else ' —') + f' · C {self.dt_n[0]}/{self.dt_n[1]} MS {self.dt_n[2]}/{self.dt_n[3]}'
""", """        self.d_dt = 'HTF ' + arrow(hd) + ' · armed' + (dev if dev != '' else ' —') + f' · BUY {self.dt_n[0] + self.dt_n[2]} / SELL {self.dt_n[1] + self.dt_n[3]}'
        self.d_dt2 = (self.dt_last if self.dt_last != '' else '—') + f' · open {len(self.dt_tr)}'
        nd = self.dt_w + self.dt_p + self.dt_ls
        wr = f' · win {100.0 * (self.dt_w + self.dt_p) / nd:.0f}%' if nd > 0 else ''
        self.d_dt3 = f'A {self.dt_gw[0]}-{self.dt_gl[0]} · B {self.dt_gw[1]}-{self.dt_gl[1]} · C {self.dt_gw[2]}-{self.dt_gl[2]}' + f' · TP2 {self.dt_w} BE {self.dt_p} SL {self.dt_ls}' + wr

    def dt_q(self, bull: bool, hd: int, pd: float, kz: bool, conf: bool, o: float, h: float, l: float, c: float, atr: float) -> int:
        # quality 0-5: HTF agrees · P/D location (buy Disc / sell Prem) · strong confirmation · London/NY · displacement candle
        q = 0
        if (bull and hd > 0) or ((not bull) and hd < 0):
            q += 1
        if (not isnan(pd)) and ((bull and pd < 0.5) or ((not bull) and pd >= 0.5)):
            q += 1
        if conf:
            q += 1
        if kz:
            q += 1
        rg = h - l
        if rg >= atr and abs(c - o) >= 0.6 * rg:
            q += 1
        return q

    def dt_track(self, bi: int, h: float, l: float, mx: int, show_l: bool) -> None:
        # closed bars only; same bar SL + TP -> SL (conservative); after TP1 the stop moves to entry
        keep: list[DtTr] = []
        for tr in self.dt_tr:
            res = 0
            if tr.d > 0:
                if l <= tr.sl:
                    res = 2 if tr.hit1 else -1
                elif h >= tr.tp2:
                    res = 1
                elif h >= tr.tp1:
                    tr.hit1 = True
                    tr.sl = tr.e
            else:
                if h >= tr.sl:
                    res = 2 if tr.hit1 else -1
                elif l <= tr.tp2:
                    res = 1
                elif l <= tr.tp1:
                    tr.hit1 = True
                    tr.sl = tr.e
            if res == 0 and bi - tr.bar > 100:
                res = 3
            if res == 0:
                keep.append(tr)
            else:
                rs = '✓TP2' if res == 1 else ('✓TP1 → BE' if res == 2 else ('✗SL' if res == -1 else 'timeout'))
                if res == 1:
                    self.dt_w += 1
                elif res == 2:
                    self.dt_p += 1
                elif res == -1:
                    self.dt_ls += 1
                if res == 1 or res == 2:
                    self.dt_gw[tr.g] = self.dt_gw[tr.g] + 1
                elif res == -1:
                    self.dt_gl[tr.g] = self.dt_gl[tr.g] + 1
                self.dt_last = tr.nm + ' ' + rs
                self.dt_res = 1 if (res == 1 or res == 2) else (-1 if res == -1 else 0)
                # label still on chart = one of the last mx Dual Trap labels
                if show_l and tr.sn >= 0 and self.dt_sn - tr.sn < mx:
                    lb = self.dt_lb[len(self.dt_lb) - 2 - 2 * (self.dt_sn - tr.sn)]
                    lb.text = tr.h1 + '  ' + rs + '\\n' + tr.txt
                    self.chart.draw(lb)
        self.dt_tr = keep
""")

# dt_fire: grade, label text, tracker
rep("show_z: bool, show_l: bool, show_lv: bool, mx: int) -> None:\n        d = 1.0 if bull else -1.0\n",
    "show_z: bool, show_l: bool, show_lv: bool, mx: int, q: int) -> None:\n        d = 1.0 if bull else -1.0\n")
rep("""        col = self.dt_cb if bull else self.dt_cs
        nm = ('DT' if kind < 2 else 'MS-DT') + (' ▲ BUY' if bull else ' ▼ SELL')
""", """        col = self.dt_cb if bull else self.dt_cs
        gi = 0 if q >= 4 else (1 if q == 3 else 2)
        gd = 'A' if gi == 0 else ('B' if gi == 1 else 'C')
        nm = ('DT' if kind < 2 else 'MS-DT') + (' ▲ BUY ' if bull else ' ▼ SELL ') + gd + f' {q}/5'
        body = 'E ' + px(c, prec) + '  SL ' + px(sl, prec) + f' ({risk / atr:.1f}A)' + '\\nTP1 ' + px(tp1, prec) + '  TP2 ' + px(tp2, prec)
        txt = nm + '\\n' + body
        sn = -1
""")
rep("""            lb = LabelAbs(nm + '\\nE ' + px(c, prec) + '  SL ' + px(sl, prec) + f'\\nTP2 {rr:.1f}R', AbsolutePosition(t, sl - d * 0.3 * atr), font_size=self.lf, text_color=color.WHITE, bg_color=col(0.9), callout_position=callout_position.TOP_RIGHT if bull else callout_position.BOTTOM_RIGHT)
""", """            lb = LabelAbs(txt, AbsolutePosition(t, sl - d * 0.3 * atr), font_size=self.lf, text_color=color.WHITE, bg_color=col(0.92 if gi == 0 else (0.72 if gi == 1 else 0.45)), callout_position=callout_position.TOP_RIGHT if bull else callout_position.BOTTOM_RIGHT)
            self.dt_sn += 1
            sn = self.dt_sn
""")
rep("""                ln2.line_style = line_style.SOLID if k < 2 else line_style.DASHED
                self.chart.draw(ln2)
        self.dt_fired = True
""", """                ln2.line_style = line_style.SOLID if k < 2 else line_style.DASHED
                self.chart.draw(ln2)
        self.dt_fired = True
        self.dt_tr.append(DtTr(1 if bull else -1, c, sl, tp1, tp2, False, self.bar_index, sn, gi, nm, body, ('▲BUY ' if bull else '▼SELL ') + gd + f' {q}/5' + (' MS' if kind >= 2 else '')))
        if len(self.dt_tr) > 12:
            self.dt_tr.pop(0)
        self.dt_last = ('▲BUY ' if bull else '▼SELL ') + gd + f' {q}/5' + (' MS' if kind >= 2 else '') + ' open'
        self.dt_res = 0
""")

DST.write_text(s, encoding='utf-8', newline='\n')
print('wrote', DST.name, len(s.encode('utf-8')), 'bytes')
