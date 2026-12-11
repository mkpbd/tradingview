# indie:lang_version = 5
# =============================================================================
# TEMA Trendline EMA Strategy PRO v1.00  —  Exness Terminal (Indie) port
# Source: TEMA_Trendline_EMA_Pro.mq5 (native MT5 build, same engine, same defaults)
#
# EMA 9/13/21 + automatic swing-high / swing-low trendlines. BUY = bearish trendline
# close-breakout + EMA fast/mid cross up + alignment + close above EMAs + bullish candle
# (per trading mode); SELL = mirror. Entry / SL / TP with RR, dashboard, alert markers.
#
# EMA zone fill not included: Indie @plot.fill needs its own return value (type undocumented).
# Non-repainting: engine runs on CLOSED bars only; pivots confirmed after piv_r bars;
# trendline anchors never move; signals are stamped on the bar that decided them.
# Exness/Indie rules honoured: drawings are created on closed bars (intrabar rollback
# safe), live lines get a far right end instead of extend, <= ~60 drawing changes per
# update, dashboard Table pinned by its TOP-LEFT corner.
# Alerts: Indie has no alert() API -> 8 marker outputs (style NONE) carry the events
# (BUY, SELL, EMA cross up/down, trendline breakout/breakdown, SL hit, TP hit) so the
# Exness "indicator value" alert can be set on them.
# =============================================================================
import math
from math import isnan
from dataclasses import dataclass
from indie import indicator, param, plot, color, line_style, MainContext, Color
from indie.algorithms import Atr
from indie.drawings import LabelAbs, AbsolutePosition, RelativePosition, LineSegment, Table, TableRow, TableCell, callout_position
from indie.drawings import vertical_anchor as va, horizontal_anchor as ha

NA = -1000000


def px(x: float, prec: int) -> str:
    if isnan(x):
        return '-'
    if prec <= 0:
        return f'{x:.0f}'
    if prec == 1:
        return f'{x:.1f}'
    if prec == 2:
        return f'{x:.2f}'
    if prec == 3:
        return f'{x:.3f}'
    if prec == 4:
        return f'{x:.4f}'
    return f'{x:.5f}'


def parse_ymd(s: str) -> float:
    # 'YYYY-MM-DD' -> unix seconds (no datetime.strptime in Indie); -1.0 if not a date
    if len(s) < 10:
        return -1.0
    for k in [0, 1, 2, 3, 5, 6, 8, 9]:
        ch = s[k:k + 1]
        if ch < '0' or ch > '9':
            return -1.0
    y = int(s[0:4])
    m = int(s[5:7])
    d = int(s[8:10])
    if m < 1 or m > 12 or d < 1 or d > 31:
        return -1.0
    # days since 1970-01-01 (civil -> days algorithm)
    yy = y - 1 if m <= 2 else y
    era = yy // 400
    yoe = yy - era * 400
    mp = (m + 9) % 12
    doy = (153 * mp + 2) // 5 + d - 1
    doe = yoe * 365 + yoe // 4 - yoe // 100 + doy
    days = era * 146097 + doe - 719468
    return float(days) * 86400.0


@dataclass
class Pivot:
    bar: int
    t: float
    price: float


@dataclass
class TLine:
    exists: bool
    active: bool
    b1: int
    b2: int
    t1: float
    t2: float
    p1: float
    p2: float
    npts: int
    end_bar: int
    state: str
    drawn: bool


@dataclass
class Pend:
    on: bool
    d: int
    brk_bar: int
    ref_lo: float
    ref_hi: float
    stage: int
    stage_bar: int
    touched: bool
    ret_lo: float
    ret_hi: float


@dataclass
class Sig:
    bar: int
    t: float
    d: int
    entry: float
    sl: float
    tp: float
    status: int
    drawn: bool


def tl_value(tl: TLine, x: int) -> float:
    if tl.b2 == tl.b1:
        return tl.p2
    return tl.p2 + (tl.p2 - tl.p1) / float(tl.b2 - tl.b1) * float(x - tl.b2)


def line_at(a: Pivot, b: Pivot, x: int) -> float:
    if b.bar == a.bar:
        return b.price
    return b.price + (b.price - a.price) / float(b.bar - a.bar) * float(x - b.bar)


@indicator('TEMA Trendline EMA PRO v1.00', overlay_main_pane=True)
# --- 1 General
@param.str('mode', default='Standard', options=['Aggressive', 'Standard', 'Conservative'], title='[1 General] Trading mode')
@param.str('start_date', default='', title='[1 General] Calculate from date YYYY-MM-DD (empty = all history; set later if timed out)')
@param.bool('req_prev', default=True, title='[1 General] Require previous trend (bear before BUY / bull before SELL)')
@param.int('trend_look', default=30, min=1, title='[1 General] Previous-trend lookback (bars)')
# --- 2 EMA
@param.int('ema_f', default=9, min=1, title='[2 EMA] Fast period')
@param.int('ema_m', default=13, min=1, title='[2 EMA] Mid period')
@param.int('ema_s', default=21, min=1, title='[2 EMA] Slow period')
@param.bool('show_f', default=True, title='[2 EMA] Show EMA Fast')
@param.bool('show_m', default=True, title='[2 EMA] Show EMA Mid')
@param.bool('show_s', default=True, title='[2 EMA] Show EMA Slow')
# --- 3 Trendline
@param.int('piv_l', default=3, min=1, title='[3 Trendline] Pivot left bars')
@param.int('piv_r', default=3, min=1, title='[3 Trendline] Pivot right bars (confirmation delay)')
@param.bool('show_tl', default=True, title='[3 Trendline] Show trendlines')
@param.int('tl_span', default=300, min=5, title='[3 Trendline] Max bars between the two anchors')
@param.int('tl_age', default=500, min=10, title='[3 Trendline] Expires after N bars without break')
@param.int('tl_buf', default=0, min=0, title='[3 Trendline] Breakout buffer (ticks beyond the line)')
@param.bool('keep_broken', default=True, title='[3 Trendline] Keep broken trendlines')
@param.bool('keep_replaced', default=False, title='[3 Trendline] Keep replaced trendlines')
@param.int('max_tl', default=10, min=1, title='[3 Trendline] Max historical trendlines kept')
@param.int('tl_width', default=1, min=1, max=4, title='[3 Trendline] Line width')
@param.int('ext_bars', default=500, min=10, title='[3 Trendline] Live line extension (bars to the right)')
# --- 4 Signal
@param.bool('req_cross', default=True, title='[4 Signal] Require EMA fast/mid cross near the breakout')
@param.int('brk_win', default=10, min=1, title='[4 Signal] Bars allowed between breakout and confirmation')
@param.bool('latest_only', default=False, title='[4 Signal] Show latest signal only')
@param.int('max_sig', default=30, min=1, title='[4 Signal] Max historical signals kept')
@param.bool('show_lbl', default=True, title='[4 Signal] Show BUY / SELL labels')
@param.bool('show_info', default=True, title='[4 Signal] Show Entry / SL / TP / RR text')
@param.int('lbl_font', default=10, min=6, max=20, title='[4 Signal] Label font size')
# --- 5 Entry
@param.str('entry_mode', default='Close', options=['Close', 'EMA retrace'], title='[5 Entry] Entry mode')
@param.str('ret_ema', default='EMA Fast', options=['EMA Fast', 'EMA Mid'], title='[5 Entry] Retracement EMA')
@param.int('ret_win', default=10, min=1, title='[5 Entry] Bars allowed for the retracement')
@param.bool('show_ent', default=True, title='[5 Entry] Show Entry line')
@param.bool('show_sl', default=True, title='[5 Entry] Show Stop Loss line')
@param.bool('show_tp', default=True, title='[5 Entry] Show Take Profit line')
@param.int('lvl_len', default=20, min=2, title='[5 Entry] Level line length (bars)')
# --- 6 Risk
@param.float('rr', default=1.5, min=0.1, step=0.1, title='[6 Risk] Risk : Reward')
@param.str('sl_mode', default='Breakout candle', options=['Breakout candle', 'ATR', 'Fixed ticks'], title='[6 Risk] Stop Loss mode')
@param.int('sl_buf', default=0, min=0, title='[6 Risk] Stop Loss buffer (ticks)')
@param.int('atr_len', default=14, min=1, title='[6 Risk] ATR period (ATR mode)')
@param.float('atr_mult', default=1.5, min=0.1, step=0.1, title='[6 Risk] ATR multiplier (ATR mode)')
@param.int('fixed_sl', default=500, min=1, title='[6 Risk] Fixed Stop Loss (ticks, Fixed mode)')
@param.int('min_sl', default=20, min=0, title='[6 Risk] Minimum Stop Loss distance (ticks)')
# --- 7 Colors (EMA line colours: change in the plot style settings)
@param.color('c_tl_bull', default=color.LIME, title='[7 Colors] Bullish trendline')
@param.color('c_tl_bear', default=color.RED, title='[7 Colors] Bearish trendline')
@param.color('c_buy', default=color.rgba(0, 200, 83, 1.0), title='[7 Colors] BUY label')
@param.color('c_sell', default=color.rgba(242, 54, 69, 1.0), title='[7 Colors] SELL label')
@param.color('c_ent', default=color.YELLOW, title='[7 Colors] Entry line')
@param.color('c_sl', default=color.RED, title='[7 Colors] Stop Loss line')
@param.color('c_tp', default=color.LIME, title='[7 Colors] Take Profit line')
# --- 8 Dashboard
@param.bool('show_dash', default=True, title='[8 Dashboard] Show dashboard')
@param.str('dash_pos', default='Top left', options=['Top left', 'Top right', 'Bottom left', 'Bottom right'], title='[8 Dashboard] Position')
@param.float('dash_w', default=0.20, min=0.05, max=0.6, step=0.01, title='[8 Dashboard] Width (fraction of chart)')
@param.float('dash_h', default=0.45, min=0.1, max=0.9, step=0.01, title='[8 Dashboard] Height (fraction, bottom positions)')
@param.int('dash_font', default=11, min=7, max=20, title='[8 Dashboard] Font size')
@param.color('c_dash_bg', default=color.rgba(40, 40, 40, 0.92), title='[8 Dashboard] Background')
@param.color('c_dash_txt', default=color.WHITE, title='[8 Dashboard] Text')
@param.color('c_dash_bull', default=color.LIME, title='[8 Dashboard] Bullish')
@param.color('c_dash_bear', default=color.RED, title='[8 Dashboard] Bearish')
# --- plots (order = return order)
@plot.line('ema_f', title='EMA Fast', color=color.rgba(30, 144, 255, 1.0))
@plot.line('ema_m', title='EMA Mid', color=color.RED)
@plot.line('ema_s', title='EMA Slow', color=color.WHITE)
@plot.marker(title='BUY signal', color=color.LIME, style=plot.marker_style.CIRCLE, position=plot.marker_position.BELOW, size=3)
@plot.marker(title='SELL signal', color=color.RED, style=plot.marker_style.CIRCLE, position=plot.marker_position.ABOVE, size=3)
@plot.marker(title='Alert: bullish EMA crossover', color=color.LIME, style=plot.marker_style.NONE, position=plot.marker_position.BELOW, size=1)
@plot.marker(title='Alert: bearish EMA crossover', color=color.RED, style=plot.marker_style.NONE, position=plot.marker_position.ABOVE, size=1)
@plot.marker(title='Alert: trendline breakout (bull)', color=color.LIME, style=plot.marker_style.NONE, position=plot.marker_position.BELOW, size=1)
@plot.marker(title='Alert: trendline breakdown (bear)', color=color.RED, style=plot.marker_style.NONE, position=plot.marker_position.ABOVE, size=1)
@plot.marker(title='Alert: Stop Loss hit', color=color.RED, style=plot.marker_style.NONE, position=plot.marker_position.ABOVE, size=1)
@plot.marker(title='Alert: Take Profit hit', color=color.LIME, style=plot.marker_style.NONE, position=plot.marker_position.BELOW, size=1)
class Main(MainContext):
    def __init__(self):
        self.high.request_size(120)
        self.low.request_size(120)
        self.close.request_size(120)
        self.open.request_size(120)
        self.time.request_size(120)
        self.prec = -1
        self.tf = 60.0
        self.tick = 0.01
        self.start_str = '?'
        self.start_ts = -1.0
        # EMA state (committed on closed bars)
        self.ef = math.nan
        self.em = math.nan
        self.es = math.nan
        self.ef1 = math.nan
        self.em1 = math.nan
        # pivots
        self.sh: list[Pivot] = []
        self.sl_: list[Pivot] = []
        # trendlines
        self.bear = TLine(False, False, 0, 0, 0.0, 0.0, 0.0, 0.0, 0, NA, 'none', False)
        self.bull = TLine(False, False, 0, 0, 0.0, 0.0, 0.0, 0.0, 0, NA, 'none', False)
        self.bear_ln = LineSegment(AbsolutePosition(0.0, 0.0), AbsolutePosition(0.0, 0.0))
        self.bull_ln = LineSegment(AbsolutePosition(0.0, 0.0), AbsolutePosition(0.0, 0.0))
        self.tl_hist: list[LineSegment] = []
        # setup / signals
        self.pend = Pend(False, 0, NA, math.nan, math.nan, 0, NA, False, math.nan, math.nan)
        self.sigs: list[Sig] = []
        self.sig_lb: list[LabelAbs] = []
        self.sig_inf: list[LabelAbs] = []
        self.sig_ln: list[LineSegment] = []      # 3 per signal (entry, sl, tp)
        self.sig_ln_on: list[bool] = []          # 3 per signal
        self.last_xup = NA
        self.last_xdn = NA
        self.last_bull_al = NA
        self.last_bear_al = NA
        self.skip = ''
        self.n_piv = 0
        self.dash = Table(position=RelativePosition(va.TOP, ha.LEFT, 0.03, 0.01), bg_color=color.rgba(40, 40, 40, 0.92), text_color=color.WHITE, frame_color=color.rgba(105, 105, 105, 1.0), grid_color=color.rgba(70, 70, 70, 1.0))
        self.dash_drawn = False

    # ------------------------------------------------------------------ helpers
    def ema_next(self, prev: float, c: float, n: int) -> float:
        if isnan(prev):
            return c
        k = 2.0 / (float(n) + 1.0)
        return prev + k * (c - prev)

    def mode_name(self, mode: str) -> str:
        return mode

    # ------------------------------------------------------------------ pivots
    def is_swing_high(self, pr: int, pl: int) -> bool:
        h = self.high[pr]
        for k in range(1, pl + 1):
            if self.high[pr + k] >= h:
                return False
        for k in range(1, pr + 1):
            if self.high[pr - k] >= h:
                return False
        return True

    def is_swing_low(self, pr: int, pl: int) -> bool:
        l = self.low[pr]
        for k in range(1, pl + 1):
            if self.low[pr + k] <= l:
                return False
        for k in range(1, pr + 1):
            if self.low[pr - k] <= l:
                return False
        return True

    def push_pivot(self, arr: list[Pivot], bar: int, t: float, price: float) -> None:
        if len(arr) >= 64:
            arr.pop(0)
        arr.append(Pivot(bar, t, price))
        self.n_piv += 1

    def on_swing_high(self, p: int, t_p: float, h_p: float, tl_span: int, tl_buf: int, show_tl: bool, keep_rep: bool, max_tl: int, ext_bars: int, c_bear: Color, c_bull: Color, width: int) -> None:
        self.push_pivot(self.sh, p, t_p, h_p)
        n = len(self.sh)
        if n < 2:
            return
        b = self.sh[n - 1]
        prev = self.sh[n - 2]
        # pivot above the active bearish line = wick break -> line invalid, no signal
        if self.bear.active and b.price > tl_value(self.bear, p) + float(tl_buf) * self.tick:
            self.tl_retire(self.bear, self.bear_ln, p, t_p, 'invalidated (wick)', keep_rep, show_tl, max_tl)
        if b.price >= prev.price:
            return
        a = n - 2
        while a - 1 >= 0 and self.sh[a - 1].price > self.sh[a].price and b.bar - self.sh[a - 1].bar <= tl_span:
            a -= 1
        clean = True
        for k in range(a + 1, n - 1):
            if clean and self.sh[k].price > line_at(self.sh[a], b, self.sh[k].bar) + self.tick:
                clean = False
        if (not clean) or b.bar - self.sh[a].bar > tl_span:
            a = n - 2
        if b.bar - self.sh[a].bar > tl_span:
            return
        if self.bear.active:
            self.tl_retire(self.bear, self.bear_ln, p, t_p, 'replaced', keep_rep, show_tl, max_tl)
        self.bear_ln = self.tl_create(self.bear, self.sh[a], b, n - a, False, show_tl, ext_bars, c_bear, width)

    def on_swing_low(self, p: int, t_p: float, l_p: float, tl_span: int, tl_buf: int, show_tl: bool, keep_rep: bool, max_tl: int, ext_bars: int, c_bear: Color, c_bull: Color, width: int) -> None:
        self.push_pivot(self.sl_, p, t_p, l_p)
        n = len(self.sl_)
        if n < 2:
            return
        b = self.sl_[n - 1]
        prev = self.sl_[n - 2]
        if self.bull.active and b.price < tl_value(self.bull, p) - float(tl_buf) * self.tick:
            self.tl_retire(self.bull, self.bull_ln, p, t_p, 'invalidated (wick)', keep_rep, show_tl, max_tl)
        if b.price <= prev.price:
            return
        a = n - 2
        while a - 1 >= 0 and self.sl_[a - 1].price < self.sl_[a].price and b.bar - self.sl_[a - 1].bar <= tl_span:
            a -= 1
        clean = True
        for k in range(a + 1, n - 1):
            if clean and self.sl_[k].price < line_at(self.sl_[a], b, self.sl_[k].bar) - self.tick:
                clean = False
        if (not clean) or b.bar - self.sl_[a].bar > tl_span:
            a = n - 2
        if b.bar - self.sl_[a].bar > tl_span:
            return
        if self.bull.active:
            self.tl_retire(self.bull, self.bull_ln, p, t_p, 'replaced', keep_rep, show_tl, max_tl)
        self.bull_ln = self.tl_create(self.bull, self.sl_[a], b, n - a, True, show_tl, ext_bars, c_bull, width)

    # ------------------------------------------------------------------ trendlines
    def tl_create(self, tl: TLine, a: Pivot, b: Pivot, npts: int, is_bull: bool, show: bool, ext_bars: int, col: Color, width: int) -> LineSegment:
        tl.exists = True
        tl.active = True
        tl.b1 = a.bar
        tl.b2 = b.bar
        tl.t1 = a.t
        tl.t2 = b.t
        tl.p1 = a.price
        tl.p2 = b.price
        tl.npts = npts
        tl.end_bar = NA
        tl.state = f'ACTIVE ({npts} pts)'
        tl.drawn = False
        t_far = b.t + float(ext_bars) * self.tf
        p_far = tl_value(tl, b.bar + ext_bars)
        ln = LineSegment(AbsolutePosition(a.t, a.price), AbsolutePosition(t_far, p_far), color=col, line_style=line_style.SOLID, line_width=width)
        if show:
            self.chart.draw(ln)
            tl.drawn = True
        return ln

    def tl_retire(self, tl: TLine, ln: LineSegment, end_bar: int, t_end: float, why: str, keep: bool, show: bool, max_tl: int) -> None:
        tl.active = False
        tl.end_bar = end_bar
        tl.state = why
        if not tl.drawn:
            return
        if not keep:
            self.chart.erase(ln)
            tl.drawn = False
            return
        ln.point_b = AbsolutePosition(t_end, tl_value(tl, end_bar))
        ln.line_style = line_style.DASHED
        self.chart.draw(ln)
        self.tl_hist.append(ln)
        while len(self.tl_hist) > max_tl:
            self.chart.erase(self.tl_hist[0])
            self.tl_hist.pop(0)

    # ------------------------------------------------------------------ signals
    def erase_sig(self, k: int) -> None:
        s = self.sigs[k]
        if not s.drawn:
            return
        self.chart.erase(self.sig_lb[k])
        self.chart.erase(self.sig_inf[k])
        for j in range(3):
            if self.sig_ln_on[3 * k + j]:
                self.chart.erase(self.sig_ln[3 * k + j])
                self.sig_ln_on[3 * k + j] = False
        s.drawn = False

    def trim_sigs(self, max_sig: int) -> None:
        while len(self.sigs) > max_sig:
            self.erase_sig(0)
            self.sigs.pop(0)
            self.sig_lb.pop(0)
            self.sig_inf.pop(0)
            for j in range(3):
                self.sig_ln.pop(0)
                self.sig_ln_on.pop(0)

    def draw_sig(self, k: int, atr: float, prec: int, show_lbl: bool, show_info: bool, lbl_font: int, show_ent: bool, show_sl: bool, show_tp: bool, lvl_len: int, rr: float, c_buy: Color, c_sell: Color, c_ent: Color, c_sl: Color, c_tp: Color) -> None:
        s = self.sigs[k]
        s.drawn = True
        a = atr if (not isnan(atr)) and atr > 0.0 else 20.0 * self.tick
        is_buy = s.d > 0
        base = self.low[0] if is_buy else self.high[0]
        col = c_buy if is_buy else c_sell
        lb = self.sig_lb[k]
        inf = self.sig_inf[k]
        if show_lbl:
            lb.text = 'BUY' if is_buy else 'SELL'
            lb.position = AbsolutePosition(s.t, base - 0.8 * a if is_buy else base + 0.8 * a)
            lb.font_size = lbl_font + 1
            lb.text_color = color.WHITE
            lb.bg_color = col
            lb.callout_position = callout_position.TOP_RIGHT if is_buy else callout_position.BOTTOM_RIGHT
            self.chart.draw(lb)
            if show_info:
                inf.text = f'E {px(s.entry, prec)}  SL {px(s.sl, prec)}  TP {px(s.tp, prec)}  RR 1:{rr:.2f}'
                inf.position = AbsolutePosition(s.t, base - 1.9 * a if is_buy else base + 1.9 * a)
                inf.font_size = lbl_font
                inf.text_color = col
                inf.bg_color = color.rgba(20, 20, 20, 0.75)
                inf.callout_position = callout_position.TOP_RIGHT if is_buy else callout_position.BOTTOM_RIGHT
                self.chart.draw(inf)
        t2 = s.t + float(lvl_len) * self.tf
        flags = [show_ent, show_sl, show_tp]
        prices = [s.entry, s.sl, s.tp]
        cols = [c_ent, c_sl, c_tp]
        for j in range(3):
            if flags[j]:
                ln = self.sig_ln[3 * k + j]
                ln.point_a = AbsolutePosition(s.t, prices[j])
                ln.point_b = AbsolutePosition(t2, prices[j])
                ln.color = cols[j]
                ln.line_style = line_style.DOTTED
                ln.line_width = 1
                self.chart.draw(ln)
                self.sig_ln_on[3 * k + j] = True

    def fire_signal(self, d: int, bi: int, t: float, atr: float, prec: int, sl_mode: str, sl_buf: int, atr_mult: float, fixed_sl: int, min_sl: int, rr: float, latest_only: bool, max_sig: int, show_lbl: bool, show_info: bool, lbl_font: int, show_ent: bool, show_sl: bool, show_tp: bool, lvl_len: int, c_buy: Color, c_sell: Color, c_ent: Color, c_sl: Color, c_tp: Color) -> bool:
        entry = self.close[0]
        bufp = float(sl_buf) * self.tick
        sl = 0.0
        ref = 0.0
        if sl_mode == 'Breakout candle':
            if d > 0:
                ref = min(self.pend.ref_lo, self.low[0])
                if self.pend.stage == 1:
                    ref = min(ref, self.pend.ret_lo)
                sl = ref - bufp
            else:
                ref = max(self.pend.ref_hi, self.high[0])
                if self.pend.stage == 1:
                    ref = max(ref, self.pend.ret_hi)
                sl = ref + bufp
        elif sl_mode == 'ATR':
            if isnan(atr) or atr <= 0.0:
                self.skip = 'Signal skipped: ATR not ready'
                return False
            sl = entry - atr * atr_mult - bufp if d > 0 else entry + atr * atr_mult + bufp
        else:
            sl = entry - float(fixed_sl) * self.tick - bufp if d > 0 else entry + float(fixed_sl) * self.tick + bufp
        dist = entry - sl if d > 0 else sl - entry
        if dist <= 0.0 or dist < float(min_sl) * self.tick:
            self.skip = ('BUY' if d > 0 else 'SELL') + ' skipped: SL distance ' + px(dist, prec) + ' < minimum'
            return False
        tp = entry + dist * rr if d > 0 else entry - dist * rr
        n = len(self.sigs)
        self.sigs.append(Sig(bi, t, d, entry, sl, tp, 0, False))
        self.sig_lb.append(LabelAbs('', AbsolutePosition(t, entry)))
        self.sig_inf.append(LabelAbs('', AbsolutePosition(t, entry)))
        for j in range(3):
            self.sig_ln.append(LineSegment(AbsolutePosition(t, entry), AbsolutePosition(t, entry)))
            self.sig_ln_on.append(False)
        if latest_only:
            for k in range(n):
                self.erase_sig(k)
        self.draw_sig(n, atr, prec, show_lbl, show_info, lbl_font, show_ent, show_sl, show_tp, lvl_len, rr, c_buy, c_sell, c_ent, c_sl, c_tp)
        self.trim_sigs(max_sig)
        self.skip = ''
        return True

    def track_trades(self, bi: int) -> int:
        # returns +1 TP hit, -1 SL hit (last resolved this bar), 0 none
        res = 0
        for k in range(len(self.sigs)):
            s = self.sigs[k]
            if s.status != 0 or s.bar >= bi:
                continue
            sl_hit = self.low[0] <= s.sl if s.d > 0 else self.high[0] >= s.sl
            tp_hit = self.high[0] >= s.tp if s.d > 0 else self.low[0] <= s.tp
            if (not sl_hit) and (not tp_hit):
                continue
            s.status = 2 if sl_hit else 1
            res = -1 if sl_hit else 1
            if s.drawn:
                lb = self.sig_lb[k]
                lb.text = ('BUY ' if s.d > 0 else 'SELL ') + ('[SL]' if sl_hit else '[TP]')
                self.chart.draw(lb)
        return res

    # ------------------------------------------------------------------ dashboard
    def drow(self, k: str, v: str, col: Color) -> None:
        self.dash.append(TableRow([TableCell(k), TableCell(v, text_color=col)]))

    def draw_dash(self, c: float, prec: int, mode: str, ema_f: int, ema_m: int, ema_s: int, f: float, m: float, s: float, rr: float, dash_pos: str, dash_w: float, dash_h: float, font: int, c_bg: Color, c_txt: Color, c_bull: Color, c_bear: Color) -> None:
        tb = self.dash
        tb.clear()
        tb.font_size = font
        tb.bg_color = c_bg
        tb.text_color = c_txt
        is_right = dash_pos == 'Top right' or dash_pos == 'Bottom right'
        is_bottom = dash_pos == 'Bottom left' or dash_pos == 'Bottom right'
        x = max(0.0, 0.995 - dash_w) if is_right else 0.01
        y = max(0.0, 0.99 - dash_h) if is_bottom else 0.03
        tb.position = RelativePosition(va.TOP, ha.LEFT, y, x)
        # closed-bar alignment (engine EMAs) -> trend; live alignment -> row
        alc = 1 if (self.ef > self.em and self.em > self.es) else (-1 if (self.ef < self.em and self.em < self.es) else 0)
        al = 1 if (f > m and m > s) else (-1 if (f < m and m < s) else 0)
        trend = 'RANGING'
        c_tr = c_txt
        if alc > 0:
            trend = 'BULLISH'
            c_tr = c_bull
        elif alc < 0:
            trend = 'BEARISH'
            c_tr = c_bear
        elif c > self.es:
            trend = f'RANGING (above EMA {ema_s})'
        else:
            trend = f'RANGING (below EMA {ema_s})'
        al_txt = 'Mixed'
        c_al = c_txt
        if al > 0:
            al_txt = f'{ema_f} > {ema_m} > {ema_s}'
            c_al = c_bull
        elif al < 0:
            al_txt = f'{ema_f} < {ema_m} < {ema_s}'
            c_al = c_bear
        self.drow('TEMA TL-EMA PRO', 'v1.00  ' + mode, c_txt)
        self.drow('Symbol', self.info.ticker, c_txt)
        self.drow('Timeframe', f'{int(self.tf // 60)} min', c_txt)
        self.drow('Market Trend', trend, c_tr)
        self.drow(f'EMA {ema_f}', px(f, prec), c_txt)
        self.drow(f'EMA {ema_m}', px(m, prec), c_txt)
        self.drow(f'EMA {ema_s}', px(s, prec), c_txt)
        self.drow('EMA Alignment', al_txt, c_al)
        self.drow('Bear Trendline', self.bear.state if self.bear.exists else 'none', c_bear if self.bear.active else c_txt)
        self.drow('Bull Trendline', self.bull.state if self.bull.exists else 'none', c_bull if self.bull.active else c_txt)
        pend = '-'
        c_pe = c_txt
        if self.pend.on:
            pend = ('BUY setup: ' if self.pend.d > 0 else 'SELL setup: ') + ('await EMA confirm' if self.pend.stage == 0 else 'await retrace entry')
            c_pe = c_bull if self.pend.d > 0 else c_bear
        elif self.skip != '':
            pend = self.skip
        self.drow('Setup', pend, c_pe)
        n = len(self.sigs)
        if n > 0:
            sg = self.sigs[n - 1]
            c_s = c_bull if sg.d > 0 else c_bear
            st = 'OPEN' if sg.status == 0 else ('TP HIT' if sg.status == 1 else 'SL HIT')
            self.drow('Latest Signal', ('BUY  ' if sg.d > 0 else 'SELL ') + f'bar {sg.bar}', c_s)
            self.drow('Entry Price', px(sg.entry, prec), c_txt)
            self.drow('Stop Loss', px(sg.sl, prec) + f'  ({abs(sg.entry - sg.sl) / self.tick:.0f} ticks)', c_bear)
            self.drow('Take Profit', px(sg.tp, prec) + f'  ({abs(sg.tp - sg.entry) / self.tick:.0f} ticks)', c_bull)
            self.drow('Risk Reward', f'1 : {rr:.2f}', c_txt)
            self.drow('Signal Status', st, c_bull if sg.status == 1 else (c_bear if sg.status == 2 else c_txt))
        else:
            self.drow('Latest Signal', 'none yet', c_txt)
            self.drow('Entry Price', '-', c_txt)
            self.drow('Stop Loss', '-', c_txt)
            self.drow('Take Profit', '-', c_txt)
            self.drow('Risk Reward', f'1 : {rr:.2f}', c_txt)
            self.drow('Signal Status', '-', c_txt)
        self.drow('Signals / Pivots', f'{n} / {self.n_piv}', c_txt)
        self.chart.draw(tb)
        self.dash_drawn = True

    # ------------------------------------------------------------------ main
    def calc(self, mode, start_date, req_prev, trend_look, ema_f, ema_m, ema_s, show_f, show_m, show_s, piv_l, piv_r, show_tl, tl_span, tl_age, tl_buf, keep_broken, keep_replaced, max_tl, tl_width, ext_bars, req_cross, brk_win, latest_only, max_sig, show_lbl, show_info, lbl_font, entry_mode, ret_ema, ret_win, show_ent, show_sl, show_tp, lvl_len, rr, sl_mode, sl_buf, atr_len, atr_mult, fixed_sl, min_sl, c_tl_bull, c_tl_bear, c_buy, c_sell, c_ent, c_sl, c_tp, show_dash, dash_pos, dash_w, dash_h, dash_font, c_dash_bg, c_dash_txt, c_dash_bull, c_dash_bear):
        atr_s = Atr.new(atr_len)
        if self.prec < 0:
            self.prec = self.info.price_precision
            self.tf = float(self.time_frame.to_seconds())
            tk = self.info.tick_size
            self.tick = tk if tk > 0.0 else math.pow(10.0, -float(self.prec))
        prec = self.prec
        c = self.close[0]
        # provisional EMA values for this bar (committed only when the bar closes)
        f = self.ema_next(self.ef, c, ema_f)
        m = self.ema_next(self.em, c, ema_m)
        s = self.ema_next(self.es, c, ema_s)
        of = f if show_f else math.nan
        om = m if show_m else math.nan
        os_ = s if show_s else math.nan
        nanm = plot.Marker(math.nan)
        if not self.is_closed_bar:
            return of, om, os_, nanm, nanm, nanm, nanm, nanm, nanm, nanm, nanm
        # ---- closed bar: commit EMAs
        fp = self.ef
        mp = self.em
        self.ef = f
        self.em = m
        self.es = s
        bi = self.bar_index
        t = self.time[0]
        mk: list[float] = [math.nan, math.nan, math.nan, math.nan, math.nan, math.nan, math.nan, math.nan]
        if start_date != self.start_str:
            self.start_str = start_date
            self.start_ts = parse_ymd(start_date)
        warm = max(max(ema_s, max(ema_m, ema_f)) * 3, max(piv_l + piv_r + 2, max(atr_len + 2, trend_look + 2)))
        if bi < warm or t < self.start_ts or isnan(fp) or isnan(mp):
            return of, om, os_, nanm, nanm, nanm, nanm, nanm, nanm, nanm, nanm
        atr = atr_s[0]
        h = self.high[0]
        l = self.low[0]
        o = self.open[0]
        # 1. alignment memory
        if f > m and m > s:
            self.last_bull_al = bi
        if f < m and m < s:
            self.last_bear_al = bi
        # 2. EMA fast/mid cross
        if f > m and fp <= mp:
            self.last_xup = bi
            mk[2] = l
        if f < m and fp >= mp:
            self.last_xdn = bi
            mk[3] = h
        # 3. confirmed pivots (bar P = bi - piv_r)
        p = bi - piv_r
        if p - piv_l >= 0 and bi >= piv_l + piv_r:
            t_p = self.time[piv_r]
            if self.is_swing_high(piv_r, piv_l):
                self.on_swing_high(p, t_p, self.high[piv_r], tl_span, tl_buf, show_tl, keep_replaced, max_tl, ext_bars, c_tl_bear, c_tl_bull, tl_width)
            if self.is_swing_low(piv_r, piv_l):
                self.on_swing_low(p, t_p, self.low[piv_r], tl_span, tl_buf, show_tl, keep_replaced, max_tl, ext_bars, c_tl_bear, c_tl_bull, tl_width)
        # 4. expiry
        if self.bear.active and bi - self.bear.b2 > tl_age:
            self.tl_retire(self.bear, self.bear_ln, bi, t, 'expired', keep_replaced, show_tl, max_tl)
        if self.bull.active and bi - self.bull.b2 > tl_age:
            self.tl_retire(self.bull, self.bull_ln, bi, t, 'expired', keep_replaced, show_tl, max_tl)
        # 5. break by CLOSE
        buf = float(tl_buf) * self.tick
        if self.bear.active:
            v = tl_value(self.bear, bi)
            if c > v + buf:
                self.tl_retire(self.bear, self.bear_ln, bi, t, 'BROKEN (bull breakout)', keep_broken, show_tl, max_tl)
                prev_ok = (not req_prev) or (self.last_bear_al != NA and bi - self.last_bear_al <= trend_look)
                if prev_ok:
                    self.pend = Pend(True, 1, bi, l, h, 0, bi, False, l, h)
                else:
                    self.skip = 'Bull breakout ignored: no prior bearish trend'
                mk[4] = l
        if self.bull.active:
            v = tl_value(self.bull, bi)
            if c < v - buf:
                self.tl_retire(self.bull, self.bull_ln, bi, t, 'BROKEN (bear breakdown)', keep_broken, show_tl, max_tl)
                prev_ok = (not req_prev) or (self.last_bull_al != NA and bi - self.last_bull_al <= trend_look)
                if prev_ok:
                    self.pend = Pend(True, -1, bi, l, h, 0, bi, False, l, h)
                else:
                    self.skip = 'Bear breakdown ignored: no prior bullish trend'
                mk[5] = h
        # 6. pending setup -> signal
        fired = 0
        if self.pend.on:
            fired = self.eval_pending(bi, t, c, o, h, l, f, m, s, atr, prec, mode, req_cross, brk_win, entry_mode, ret_ema, ret_win, sl_mode, sl_buf, atr_mult, fixed_sl, min_sl, rr, latest_only, max_sig, show_lbl, show_info, lbl_font, show_ent, show_sl, show_tp, lvl_len, c_buy, c_sell, c_ent, c_sl, c_tp)
        if fired > 0:
            mk[0] = l
        elif fired < 0:
            mk[1] = h
        # 7. SL / TP tracking
        res = self.track_trades(bi)
        if res < 0:
            mk[6] = h
        elif res > 0:
            mk[7] = l
        # dashboard (last bar only; a closed-bar drawing survives intrabar rollback)
        if show_dash and self.is_last_bar:
            self.draw_dash(c, prec, mode, ema_f, ema_m, ema_s, f, m, s, rr, dash_pos, dash_w, dash_h, dash_font, c_dash_bg, c_dash_txt, c_dash_bull, c_dash_bear)
        return of, om, os_, plot.Marker(mk[0]), plot.Marker(mk[1]), plot.Marker(mk[2]), plot.Marker(mk[3]), plot.Marker(mk[4]), plot.Marker(mk[5]), plot.Marker(mk[6]), plot.Marker(mk[7])

    def eval_pending(self, bi: int, t: float, c: float, o: float, h: float, l: float, f: float, m: float, s: float, atr: float, prec: int, mode: str, req_cross: bool, brk_win: int, entry_mode: str, ret_ema: str, ret_win: int, sl_mode: str, sl_buf: int, atr_mult: float, fixed_sl: int, min_sl: int, rr: float, latest_only: bool, max_sig: int, show_lbl: bool, show_info: bool, lbl_font: int, show_ent: bool, show_sl: bool, show_tp: bool, lvl_len: int, c_buy: Color, c_sell: Color, c_ent: Color, c_sl: Color, c_tp: Color) -> int:
        pd = self.pend
        d = pd.d
        aligned = (f > m and m > s) if d > 0 else (f < m and m < s)
        ema_conf = f > m if d > 0 else f < m
        cross_ok = True
        if req_cross:
            cross_ok = (self.last_xup != NA and self.last_xup >= pd.brk_bar - brk_win) if d > 0 else (self.last_xdn != NA and self.last_xdn >= pd.brk_bar - brk_win)
        above = (c > f and c > m and c > s) if d > 0 else (c < f and c < m and c < s)
        candle = c > o if d > 0 else c < o
        need_ret = mode == 'Conservative' or entry_mode == 'EMA retrace'
        if pd.stage == 0:
            if bi - pd.brk_bar > brk_win:
                pd.on = False
                self.skip = 'Setup expired (no EMA confirmation)'
                return 0
            ok = False
            if mode == 'Aggressive':
                ok = cross_ok and ema_conf
            elif mode == 'Conservative':
                ok = cross_ok and aligned and above
            else:
                ok = cross_ok and aligned and above and (need_ret or candle)
            if not ok:
                return 0
            if need_ret:
                pd.stage = 1
                pd.stage_bar = bi
                pd.touched = False
                pd.ret_lo = l
                pd.ret_hi = h
                return 0
            pd.on = False
            if self.fire_signal(d, bi, t, atr, prec, sl_mode, sl_buf, atr_mult, fixed_sl, min_sl, rr, latest_only, max_sig, show_lbl, show_info, lbl_font, show_ent, show_sl, show_tp, lvl_len, c_buy, c_sell, c_ent, c_sl, c_tp):
                return d
            return 0
        # stage 1: EMA retracement entry
        if bi - pd.stage_bar > ret_win:
            pd.on = False
            self.skip = 'Setup expired (no retracement entry)'
            return 0
        if (d > 0 and c < s) or (d < 0 and c > s):
            pd.on = False
            self.skip = 'Setup invalidated (close beyond slow EMA)'
            return 0
        r = f if ret_ema == 'EMA Fast' else m
        if (d > 0 and l <= r) or (d < 0 and h >= r):
            pd.touched = True
        pd.ret_lo = min(pd.ret_lo, l)
        pd.ret_hi = max(pd.ret_hi, h)
        reclaim = c > f if d > 0 else c < f
        if pd.touched and candle and reclaim and ema_conf:
            pd.on = False
            if self.fire_signal(d, bi, t, atr, prec, sl_mode, sl_buf, atr_mult, fixed_sl, min_sl, rr, latest_only, max_sig, show_lbl, show_info, lbl_font, show_ent, show_sl, show_tp, lvl_len, c_buy, c_sell, c_ent, c_sl, c_tp):
                return d
        return 0
