# indie:lang_version = 5
# =============================================================================
# LQ ICT v1.1  —  Exness Terminal (Indie)  ·  ICT Unicorn + CRT on HTF candles, VWAP
# Marks only, no BUY / SELL. Companion of LQ-SD-PA v3.8.14 (same rules as LQ-SD-PA v3.8.13).
# HTF (Auto): 1m > 15m, 3m > 30m, 5m > 1h, 10m > 2h, 15m / 30m > 4h, else D. Closed bars only.
# Built by tools/mk_lq_ict.py
# =============================================================================
import math
from math import isnan
from dataclasses import dataclass
from indie import indicator, param, plot, color, line_style, MainContext
from indie.drawings import LabelAbs, AbsolutePosition, LineSegment, Rectangle, callout_position


@dataclass
class SwingPt:
    p: float
    i: int
    x: bool


@dataclass
class UniP:
    bull: bool
    brk_top: float
    brk_bot: float
    brk_time: float
    ts: float
    ext: float
    swing_i: int
    mss_i: int


@dataclass
class Uni:
    top: float
    bot: float
    bull: bool
    left_t: float
    ext: float
    born: int
    tapped: bool
    dead: bool


@dataclass
class CrtSet:
    bull: bool
    tgt: float
    ext: float
    t0: float
    born: int
    dead: bool


@indicator('LQ-ICT v1.1 EXNESS', overlay_main_pane=True)
@param.str('htf_sel', default='Auto', options=['Auto', '15', '30', '60', '240', 'D'], title='HTF for Unicorn and CRT (Auto: 1m > 15m, 3m > 30m, 5m > 1h, 15m > 4h)')
@param.bool('show_uni', default=True, title='[Unicorn] Show ICT Unicorn (sweep, MSS, breaker ∩ FVG)')
@param.bool('uni_full', default=True, title='[Unicorn] Also draw breaker, FVG and sweep')
@param.int('uni_win', default=30, min=1, max=60, title='[Unicorn] Max HTF candles sweep -> MSS')
@param.float('uni_sz', default=0.25, min=0.0, max=3.0, step=0.05, title='[Unicorn] Min zone height (HTF ATR x)')
@param.int('uni_max', default=3, min=1, max=10, title='[Unicorn] Max zones kept on chart')
@param.bool('crt_on', default=True, title='[CRT] Show HTF CRT (range, sweep, target)')
@param.float('crt_rng', default=1.2, min=0.0, max=5.0, step=0.1, title='[CRT] Min range of candle 1 (HTF ATR x)')
@param.int('crt_life', default=3, min=1, max=20, title='[CRT] Target valid for N HTF candles')
@param.int('crt_max', default=3, min=1, max=10, title='[CRT] Max models kept on chart')
@param.bool('vw_on', default=True, title='[VWAP] Show VWAP')
@param.str('vw_anchor', default='Day', options=['Day', 'Week'], title='[VWAP] Restart every')
@param.color('vw_color', default=color.rgba(255, 214, 0, 1.0), title='[VWAP] Line colour')
@param.int('vw_width', default=2, min=1, max=4, title='[VWAP] Line width (1-4)')
@param.int('lbl_font', default=12, min=8, max=20, title='Label text size')
@plot.line('vw1', title='VWAP (width 1)', color=color.rgba(255, 214, 0, 1.0), line_width=1)
@plot.line('vw2', title='VWAP (width 2)', color=color.rgba(255, 214, 0, 1.0), line_width=2)
@plot.line('vw3', title='VWAP (width 3)', color=color.rgba(255, 214, 0, 1.0), line_width=3)
@plot.line('vw4', title='VWAP (width 4)', color=color.rgba(255, 214, 0, 1.0), line_width=4)
class Main(MainContext):
    def __init__(self):
        self.c_bull = color.rgba(8, 153, 129, 1.0)
        self.c_bear = color.rgba(242, 54, 69, 1.0)
        self.c_uni = color.rgba(186, 104, 200, 1.0)
        self.c_crt = color.rgba(144, 202, 249, 1.0)
        self.lf = 12
        # HTF candle being built + closed HTF candles
        self.h_bucket = -1
        self.h_cur_o = math.nan
        self.h_cur_h = math.nan
        self.h_cur_l = math.nan
        self.h_cur_c = math.nan
        self.h_cur_t = 0.0
        self.hx_o: list[float] = []
        self.hx_h: list[float] = []
        self.hx_l: list[float] = []
        self.hx_c: list[float] = []
        self.hx_t: list[float] = []
        self.hx_n = 0
        self.hx_new = False
        self.hx_lb = ''
        # Unicorn
        self.hx_sh: list[SwingPt] = []
        self.hx_sl: list[SwingPt] = []
        self.uni_p: list[UniP] = []
        self.unis: list[Uni] = []
        self.uni_bx: list[Rectangle] = []
        self.uni_lb: list[LabelAbs] = []
        self.uni_kx: list[Rectangle] = []
        self.uni_fx: list[Rectangle] = []
        self.uni_sw: list[LabelAbs] = []
        # CRT
        self.crts: list[CrtSet] = []
        self.crt_bx: list[Rectangle] = []
        self.crt_ln: list[LineSegment] = []
        self.crt_lb: list[LabelAbs] = []
        # VWAP
        self.vw_id = -1
        self.vw_pv = 0.0
        self.vw_v = 0.0
        self.o_vw = math.nan
        self.vw_w = 0

    def calc(self, htf_sel, show_uni, uni_full, uni_win, uni_sz, uni_max, crt_on, crt_rng, crt_life, crt_max, vw_on, vw_anchor, vw_color, vw_width, lbl_font):
        self.lf = lbl_font
        self.vw_w = vw_width if vw_on else 0
        # everything below runs on CLOSED bars only
        if self.is_closed_bar and self.bar_index >= 25:
            o = self.open[0]
            h = self.high[0]
            l = self.low[0]
            c = self.close[0]
            t = self.time[0]
            day_id = int(t / 86400.0)
            week_id = (day_id + 3) // 7
            self.vwap_step(day_id if vw_anchor == 'Day' else week_id, (h + l + c) / 3.0, self.volume[0])
            ch_min = self.time_frame.to_minutes()
            p_min = 1440
            if htf_sel == 'Auto':
                if ch_min <= 1:
                    p_min = 15
                elif ch_min <= 3:
                    p_min = 30
                elif ch_min <= 5:
                    p_min = 60
                elif ch_min <= 10:
                    p_min = 120
                elif ch_min <= 30:
                    p_min = 240
            elif htf_sel != 'D':
                p_min = int(htf_sel)
            if p_min > ch_min:
                bucket = int(t / (p_min * 60.0))
                if bucket != self.h_bucket:
                    if self.h_bucket >= 0 and not isnan(self.h_cur_h):
                        self.hx_lb = ' D' if p_min >= 1440 else (f' {p_min // 60}h' if p_min >= 60 else f' {p_min}m')
                        self.hx_close(t, float(p_min) * 60.0, show_uni, uni_win, uni_sz, uni_max, uni_full, crt_on, crt_rng, crt_life, crt_max)
                    self.h_bucket = bucket
                    self.h_cur_o = o
                    self.h_cur_t = t
                    self.h_cur_h = h
                    self.h_cur_l = l
                else:
                    self.h_cur_h = max(self.h_cur_h, h)
                    self.h_cur_l = min(self.h_cur_l, l)
                self.h_cur_c = c
                self.hx_live(t, h, l, c, crt_life)
            # live Unicorn zones reach to the current bar
            if self.is_last_history_bar or self.is_realtime:
                for i in range(len(self.unis)):
                    if not self.unis[i].dead:
                        self.uni_bx[i].point_b = AbsolutePosition(t, self.unis[i].bot)
                        self.chart.draw(self.uni_bx[i])
        return plot.Line(self.vwap_w(1), color=vw_color), plot.Line(self.vwap_w(2), color=vw_color), plot.Line(self.vwap_w(3), color=vw_color), plot.Line(self.vwap_w(4), color=vw_color)

    def vwap_step(self, period: int, p: float, v: float) -> None:
        bar_vol = v
        if isnan(bar_vol) or bar_vol <= 0.0:
            bar_vol = 1.0
        first = period != self.vw_id
        if first:
            self.vw_id = period
            self.vw_pv = 0.0
            self.vw_v = 0.0
        self.vw_pv += p * bar_vol
        self.vw_v += bar_vol
        self.o_vw = math.nan if first else self.vw_pv / self.vw_v

    def vwap_w(self, w: int) -> float:
        if w == self.vw_w:
            return self.o_vw
        return math.nan

    def uni_cap(self, u: Uni) -> str:
        return ('UNICORN ▲' if u.bull else 'UNICORN ▼') + self.hx_lb + (' ✖' if u.dead else (' ·tapped' if u.tapped else ''))

    def hx_close(self, t: float, tf_secs: float, uni_do: bool, win: int, min_size: float, mx: int, full: bool, crt_do: bool, c_rng: float, c_life: int, c_max: int) -> None:
        self.hx_o.append(self.h_cur_o)
        self.hx_h.append(self.h_cur_h)
        self.hx_l.append(self.h_cur_l)
        self.hx_c.append(self.h_cur_c)
        self.hx_t.append(self.h_cur_t)
        self.hx_n += 1
        self.hx_new = True
        if len(self.hx_c) > 100:
            self.hx_o.pop(0)
            self.hx_h.pop(0)
            self.hx_l.pop(0)
            self.hx_c.pop(0)
            self.hx_t.pop(0)
        n = len(self.hx_c)
        k = n - 1
        # HTF ATR = mean range of the last 14 HTF candles
        n_avg = min(n, 14)
        atr_htf = 0.0
        for q in range(n - n_avg, n):
            atr_htf += self.hx_h[q] - self.hx_l[q]
        atr_htf = atr_htf / float(n_avg)
        if uni_do:
            self.hx_uni(t, tf_secs, atr_htf, win, min_size, mx, full)
        if crt_do and n >= 5:
            h1 = self.hx_h[k - 1]
            l1 = self.hx_l[k - 1]
            c1_big = h1 - l1 >= c_rng * atr_htf
            ins = self.hx_c[k] > l1 and self.hx_c[k] < h1
            took_lo = self.hx_l[k] < l1
            took_hi = self.hx_h[k] > h1
            if c1_big and ins and took_lo != took_hi:
                self.crt_add(CrtSet(took_lo, h1 if took_lo else l1, self.hx_l[k] if took_lo else self.hx_h[k], t, self.hx_n, False), h1, l1, self.hx_t[k - 1], tf_secs, c_life, c_max)

    def hx_uni(self, t: float, tf_secs: float, atr_h: float, win: int, min_size: float, mx: int, full: bool) -> None:
        n = len(self.hx_c)
        k = n - 1
        base = self.hx_n - n
        # confirmed swings (2 HTF candles each side)
        j = k - 2
        if j >= 2:
            ph = True
            pl = True
            for q in range(j - 2, j + 3):
                if q != j:
                    if self.hx_h[q] >= self.hx_h[j]:
                        ph = False
                    if self.hx_l[q] <= self.hx_l[j]:
                        pl = False
            if ph:
                self.hx_sh.append(SwingPt(self.hx_h[j], base + j, False))
                if len(self.hx_sh) > 12:
                    self.hx_sh.pop(0)
            if pl:
                self.hx_sl.append(SwingPt(self.hx_l[j], base + j, False))
                if len(self.hx_sl) > 12:
                    self.hx_sl.pop(0)
        # MSS: HTF close through the newest unbroken swing, body >= 50% of the candle
        cc = self.hx_c[k]
        body_h = cc - self.hx_o[k]
        strong = abs(body_h) >= 0.5 * (self.hx_h[k] - self.hx_l[k])
        for side in range(2):
            bull = side == 0
            sw = self.hx_sh if bull else self.hx_sl
            sel_i = -1
            for i in range(len(sw) - 1, -1, -1):
                z = sw[i]
                if (not z.x) and ((bull and cc > z.p) or ((not bull) and cc < z.p)):
                    z.x = True
                    if sel_i < 0:
                        sel_i = z.i
            if sel_i >= 0 and strong and ((bull and body_h > 0) or ((not bull) and body_h < 0)):
                self.hx_mss(bull, sel_i, base, k, win)
        # pending: FVG of the leg (first candle at / after the sweep) overlapping the breaker
        for pend_i in range(len(self.uni_p) - 1, -1, -1):
            p = self.uni_p[pend_i]
            best_ov = 0.0
            zone_top = math.nan
            zone_bot = math.nan
            fvg_top = math.nan
            fvg_bot = math.nan
            fvg_i = -1
            for gap_i in range(max(p.swing_i - base, 0) + 2, n):
                gap_top = self.hx_l[gap_i] if p.bull else self.hx_l[gap_i - 2]
                gap_bot = self.hx_h[gap_i - 2] if p.bull else self.hx_h[gap_i]
                ot = min(p.brk_top, gap_top)
                ob = max(p.brk_bot, gap_bot)
                if gap_top > gap_bot and ot - ob > best_ov:
                    best_ov = ot - ob
                    zone_top = ot
                    zone_bot = ob
                    fvg_top = gap_top
                    fvg_bot = gap_bot
                    fvg_i = gap_i
            if fvg_i >= 0 and best_ov >= min_size * atr_h:
                # not when an HTF candle after the FVG already closed through the zone
                ok = True
                for after_i in range(fvg_i + 1, n):
                    if (p.bull and self.hx_c[after_i] < zone_bot) or ((not p.bull) and self.hx_c[after_i] > zone_top):
                        ok = False
                if ok:
                    self.uni_add(Uni(zone_top, zone_bot, p.bull, self.hx_t[fvg_i - 1], p.ext, self.hx_n, False, False), p, fvg_top, fvg_bot, self.hx_t[fvg_i - 2], self.hx_t[fvg_i] + tf_secs, t, mx, full)
                self.uni_p.pop(pend_i)
            elif self.hx_n - 1 - p.mss_i >= 2:
                self.uni_p.pop(pend_i)

    def hx_mss(self, bull: bool, swing_i: int, base: int, k: int, win: int) -> None:
        a = swing_i - base
        if a < 0 or a >= k - 1:
            return
        # sweep extreme of the leg between the swing and the MSS candle
        b = a + 1
        for q in range(a + 1, k):
            if (bull and self.hx_l[q] < self.hx_l[b]) or ((not bull) and self.hx_h[q] > self.hx_h[b]):
                b = q
        ext = self.hx_l[b] if bull else self.hx_h[b]
        if k - b > win:
            return
        # the leg must run the newest opposite swing that formed before the swing
        pr = math.nan
        sw = self.hx_sl if bull else self.hx_sh
        for i in range(len(sw) - 1, -1, -1):
            if isnan(pr) and sw[i].i < swing_i:
                pr = sw[i].p
        if isnan(pr) or (bull and ext >= pr) or ((not bull) and ext <= pr):
            return
        # the MSS candle itself may have gone further: true extreme for the mark and the invalidation
        ts = self.hx_t[b]
        mss_ext = self.hx_l[k] if bull else self.hx_h[k]
        if (bull and mss_ext < ext) or ((not bull) and mss_ext > ext):
            ext = mss_ext
            ts = self.hx_t[k]
        # breaker = last up-close (bull) / down-close (bear) candle at or just before the swing
        brk_i = -1
        for look_i in range(a, max(a - 5, -1), -1):
            if brk_i < 0 and ((bull and self.hx_c[look_i] > self.hx_o[look_i]) or ((not bull) and self.hx_c[look_i] < self.hx_o[look_i])):
                brk_i = look_i
        if brk_i < 0:
            brk_i = a
        self.uni_p.append(UniP(bull, self.hx_h[brk_i], self.hx_l[brk_i], self.hx_t[brk_i], ts, ext, base + b, base + k))

    def uni_add(self, u: Uni, p: UniP, fvg_top: float, fvg_bot: float, fvg_t0: float, fvg_t1: float, t: float, mx: int, full: bool) -> None:
        col_uni = self.c_uni
        col_side = self.c_bull if u.bull else self.c_bear
        rx = Rectangle(AbsolutePosition(u.left_t, u.top), AbsolutePosition(t, u.bot), line_color=col_uni(0.9), bg_color=col_uni(0.22))
        lb = LabelAbs(self.uni_cap(u), AbsolutePosition(u.left_t, u.top if u.bull else u.bot), font_size=self.lf, text_color=color.WHITE, bg_color=col_uni(0.85), callout_position=callout_position.TOP_RIGHT if u.bull else callout_position.BOTTOM_RIGHT)
        brk_box = Rectangle(AbsolutePosition(p.brk_time, p.brk_top), AbsolutePosition(t, p.brk_bot), line_color=col_uni(0.6), bg_color=col_uni(0.05), line_style=line_style.DASHED)
        fvg_box = Rectangle(AbsolutePosition(fvg_t0, fvg_top), AbsolutePosition(fvg_t1, fvg_bot), line_color=col_side(0.6), bg_color=col_side(0.08), line_style=line_style.DOTTED)
        sw = LabelAbs('✕ SSL' if u.bull else '✕ BSL', AbsolutePosition(p.ts, p.ext), font_size=self.lf, text_color=col_uni(1.0), bg_color=color.TRANSPARENT)
        self.chart.draw(rx)
        self.chart.draw(lb)
        if full:
            self.chart.draw(brk_box)
            self.chart.draw(fvg_box)
            self.chart.draw(sw)
        self.unis.append(u)
        self.uni_bx.append(rx)
        self.uni_lb.append(lb)
        self.uni_kx.append(brk_box)
        self.uni_fx.append(fvg_box)
        self.uni_sw.append(sw)
        while len(self.unis) > mx:
            self.chart.erase(self.uni_bx[0])
            self.chart.erase(self.uni_lb[0])
            if full:
                self.chart.erase(self.uni_kx[0])
                self.chart.erase(self.uni_fx[0])
                self.chart.erase(self.uni_sw[0])
            self.unis.pop(0)
            self.uni_bx.pop(0)
            self.uni_lb.pop(0)
            self.uni_kx.pop(0)
            self.uni_fx.pop(0)
            self.uni_sw.pop(0)

    def crt_cap(self, x: CrtSet, st: str) -> str:
        return ('CRT ▲' if x.bull else 'CRT ▼') + self.hx_lb + st

    def crt_add(self, x: CrtSet, h1: float, l1: float, t1: float, tf_secs: float, life: int, mx: int) -> None:
        cc = self.c_crt
        bx = Rectangle(AbsolutePosition(t1, h1), AbsolutePosition(x.t0, l1), line_color=cc(0.8), bg_color=cc(0.08))
        ln = LineSegment(AbsolutePosition(x.t0, x.tgt), AbsolutePosition(x.t0 + float(life) * tf_secs, x.tgt), color=cc(0.9), line_style=line_style.DASHED, line_width=1)
        lb = LabelAbs(self.crt_cap(x, ''), AbsolutePosition(x.t0, x.ext), font_size=self.lf, text_color=color.rgba(19, 23, 34, 1.0), bg_color=cc(0.85), callout_position=callout_position.BOTTOM_RIGHT if x.bull else callout_position.TOP_RIGHT)
        self.chart.draw(bx)
        self.chart.draw(ln)
        self.chart.draw(lb)
        self.crts.append(x)
        self.crt_bx.append(bx)
        self.crt_ln.append(ln)
        self.crt_lb.append(lb)
        while len(self.crts) > mx:
            self.chart.erase(self.crt_bx[0])
            self.chart.erase(self.crt_ln[0])
            self.chart.erase(self.crt_lb[0])
            self.crts.pop(0)
            self.crt_bx.pop(0)
            self.crt_ln.pop(0)
            self.crt_lb.pop(0)

    def hx_live(self, t: float, h: float, l: float, c: float, life: int) -> None:
        # Unicorn: dies on an HTF close through the zone, a chart close beyond the sweep, or after 30 HTF candles
        for i in range(len(self.unis)):
            u = self.unis[i]
            if u.dead:
                continue
            thru = False
            if self.hx_new and self.hx_n > u.born:
                htf_cls = self.hx_c[len(self.hx_c) - 1]
                thru = (u.bull and htf_cls < u.bot) or ((not u.bull) and htf_cls > u.top)
            chg = False
            if thru or (u.bull and c < u.ext) or ((not u.bull) and c > u.ext) or self.hx_n - u.born > 30:
                u.dead = True
                chg = True
                rx = self.uni_bx[i]
                rx.point_b = AbsolutePosition(t, u.bot)
                rx.line_style = line_style.DOTTED
                rx.bg_color = self.c_uni(0.03)
                self.chart.draw(rx)
            elif (not u.tapped) and ((u.bull and l <= u.top) or ((not u.bull) and h >= u.bot)):
                u.tapped = True
                chg = True
            if chg:
                self.uni_lb[i].text = self.uni_cap(u)
                self.chart.draw(self.uni_lb[i])
        self.hx_new = False
        for crt_i in range(len(self.crts)):
            x = self.crts[crt_i]
            if x.dead:
                continue
            st = ''
            if (x.bull and c < x.ext) or ((not x.bull) and c > x.ext):
                st = ' ✖'
            elif (x.bull and h >= x.tgt) or ((not x.bull) and l <= x.tgt):
                st = ' ✓target'
            elif self.hx_n - x.born >= life:
                st = ' ·expired'
            if st != '':
                x.dead = True
                ln = self.crt_ln[crt_i]
                ln.point_b = AbsolutePosition(t, x.tgt)
                self.chart.draw(ln)
                self.crt_lb[crt_i].text = self.crt_cap(x, st)
                self.chart.draw(self.crt_lb[crt_i])
