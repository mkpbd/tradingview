# indie:lang_version = 5
# BUILD SMC-v8.5.4-EXNESS-SIGNALS-6 (setups M01..M74 + trade engine; structure/zones drawn by the CORE file) · 2026-11-30 · source = SMC_Pattern/SMC_v8.5.4.txt (Pine v6, 4250 lines)
# =============================================================================
#  SMC / ICT SUITE v8.5.4  —  Exness Terminal (Indie) port
#
#  Logic is ported 1:1 from the Pine file (same layer order, same defaults):
#   L0 candle anatomy · L1 structure (BOS / CHoCH / weak / internal / CISD / pullback)
#   L2 FVG engine + move strength · L3 liquidity (BSL/SSL/EQH/EQL/PDH/PDL/PWH/PWL/SESH/SESL,
#   sweep / run / pend, POOL) · L4 zones (SR/KL, OB T1/T1b/T2/G2, BRK, RCB, QM, RJB, PROP,
#   IDM✓, ★★, ⚠SWEEP REQ) · L5 HTF (own HTF candles from chart bars, bias, HTF FVG, HTF PD)
#   L6 setups M01 M02 M05 M08 M09 M10 M15 M33 M36 M37 M39 M40 M41 M42 M45 M46 M51 M54
#      M58 M62 M64 M68 M69 M70 M72 M73 M74 · POI tap → confirm machine · rank pick
#   L7 trade engine (f_stop / f_sig / f_conf / path check / R-14 LIQ TP / identity /
#      gap / RETRACE + M74 limits ⏳ / ✖ filled → SL) · labels · lines · panel · legend
#  THIS FILE = SIGNALS half: full engine L0-L7 runs (needed for scoring), but it draws ONLY
#  signal labels, ⏳ RETRACE / M74 limits, entry/SL/TP lines and a signal panel.
#  Put SMC_v8.5.4_EXNESS_CORE.py on the same chart for structure / FVG / liquidity / zones / HTF.
#  Use the SAME 'Calculate from date' + engine settings in both files so their engines match.
#  Not portable (Indie has no API for them): alerts / alertcondition, label tooltips,
#  data-window plots, volume key-level criterion (default OFF in Pine anyway).
#  Engine runs on CLOSED bars only (Pine barstate.isconfirmed).
# =============================================================================
import math
from math import isnan
from datetime import datetime
from dataclasses import dataclass
from indie import indicator, param, plot, color, line_style, MainContext, SeriesF, Color
from indie.algorithms import Atr
from indie.drawings import LabelAbs, AbsolutePosition, RelativePosition, LineSegment, Table, TableRow, TableCell, callout_position
from indie.drawings import vertical_anchor as va, horizontal_anchor as ha

NA_I = -999


def nz(x: float, d: float) -> float:
    if isnan(x):
        return d
    return x


def ca(c: Color, t: int) -> Color:
    a = float(100 - t) / 100.0
    if a < 0.0:
        a = 0.0
    return c(a)


def f1(x: float) -> str:
    r = math.floor(x * 10.0 + 0.5) / 10.0
    if abs(r - math.floor(r)) < 0.000001:
        return f'{r:.0f}'
    return f'{r:.1f}'


def f0(x: float) -> str:
    r = math.floor(x + 0.5)
    return f'{r:.0f}'


def px(x: float, prec: int) -> str:
    if isnan(x):
        return '—'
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


def piv_hi(src: SeriesF, p: int, avail: int) -> float:
    if avail < 2 * p + 1:
        return math.nan
    c = src[p]
    for k in range(1, p + 1):
        if src[p + k] > c or src[p - k] >= c:
            return math.nan
    return c


def piv_lo(src: SeriesF, p: int, avail: int) -> float:
    if avail < 2 * p + 1:
        return math.nan
    c = src[p]
    for k in range(1, p + 1):
        if src[p + k] < c or src[p - k] <= c:
            return math.nan
    return c


def lst_piv_hi(a: list[float], p: int) -> float:
    n = len(a)
    if n < 2 * p + 1:
        return math.nan
    ci = n - 1 - p
    c = a[ci]
    for k in range(1, p + 1):
        if a[ci - k] > c or a[ci + k] >= c:
            return math.nan
    return c


def lst_piv_lo(a: list[float], p: int) -> float:
    n = len(a)
    if n < 2 * p + 1:
        return math.nan
    ci = n - 1 - p
    c = a[ci]
    for k in range(1, p + 1):
        if a[ci - k] < c or a[ci + k] <= c:
            return math.nan
    return c


def parse_ymd(s: str) -> float:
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
    return datetime(y, m, d).timestamp()


def is_t3_kind(k: str) -> bool:
    return k == 'PDH' or k == 'PDL' or k == 'PWH' or k == 'PWL' or k == 'SESH' or k == 'SESL'


def is_pdpw(k: str) -> bool:
    return k == 'PDH' or k == 'PDL' or k == 'PWH' or k == 'PWL'


@dataclass
class Fvg:
    top: float
    bottom: float
    idx: int
    is_bull: bool
    mitigated: bool
    mit_idx: int
    has_bx: bool


@dataclass
class Liq:
    price: float
    idx: int
    is_high: bool
    kind: str
    ext: bool
    touches: int
    last_touch: int
    pend: int
    done: bool
    pooled: bool
    result: str
    wick_x: float
    has_ln: bool
    has_lb: bool


@dataclass
class Zone:
    kind: str
    bull: bool
    top: float
    bottom: float
    idx: int
    touches: int
    last_touch: int
    tapped: bool
    fifty_hit: bool
    broken: bool
    broken_at: int
    flipped: bool
    sweep_req: bool
    hp: bool
    weak: bool
    confirmed: bool
    pend_fvg: int
    kl: int
    idm_lvl: float
    idm_swept: bool
    near_miss: float
    near_swept: bool
    ob_type: str
    dep_strong: bool
    prop: bool
    has_bx: bool


@dataclass
class ZS:
    kind: str
    touches: int
    sweep_req: bool
    fifty: bool
    idm: bool
    hp: bool
    kl: int
    flipped: bool
    near_swept: bool
    dep_strong: bool
    top: float
    bottom: float
    prop: bool
    arr: int
    arr_mix: float
    pend: bool
    sw: int


@dataclass
class Sig:
    name: str
    side: int
    entry: float
    sl: float
    tp1: float
    tp2: float
    tp3: float
    rr: float
    score: int
    note: str
    tgt: str


def new_zs() -> ZS:
    return ZS('', 0, False, False, False, False, 0, False, False, False, math.nan, math.nan, False, 0, 0.0, False, 0)


def new_sig() -> Sig:
    return Sig('', 0, math.nan, math.nan, math.nan, math.nan, math.nan, 0.0, 0, '', '')


def new_zone(kind: str, bull: bool, top: float, bottom: float, idx: int, bi: int) -> Zone:
    return Zone(kind, bull, top, bottom, idx, 0, bi, False, False, False, 0, False, False, False, False, True, 0, 0, math.nan, False, math.nan, False, '', False, False, False)


def lvl_text(L: Liq) -> str:
    return ('POOL·' if L.pooled else '') + L.kind + ('·ext' if L.ext else '')


@indicator('SMC v8.5.4 SIGNALS EXNESS', overlay_main_pane=True)
@param.str('start_date', default='2026-10-15', title='Calculate from date YYYY-MM-DD (same as CORE; move later if Execution timed out)')
@param.int('atr_len', default=14, min=1, title='ATR length')
@param.int('swing_len', default=5, min=1, title='Swing length (each side)')
@param.int('max_labels', default=200, min=10, max=500, title='Max labels')
@param.int('min_gap', default=6, min=0, max=20, title='Min bars between labels (same side)')
@param.str('set_mode', default='Custom (toggles)', options=['Custom (toggles)', 'Core only', 'All on', 'All off'], title='Setup master mode')
@param.str('sym_kind', default='Forex / CFD (gold, indices, oil)', options=['Forex / CFD (gold, indices, oil)', 'Crypto / stocks'], title='Symbol type (killzone auto filter + day start)')
@param.str('disp_gate', default='Candle', options=['Candle', 'Off'], title='Structure needs displacement')
@param.bool('cisd_sweep', default=True, title='CISD only after a qualified liquidity sweep')
@param.str('fvg_mode', default='TOUCH', options=['TOUCH', '50%', 'FULL'], title='FVG mitigation mode')
@param.int('max_fvg', default=40, min=5, max=200, title='Max FVGs tracked')
@param.bool('show_pd', default=True, title='PDH/PDL (intraday)')
@param.bool('show_pw', default=True, title='PWH/PWL (<= daily)')
@param.str('sweep_qual', default='Major only', options=['Major only', 'Include external'], title='Sweep arms setups when the level is')
@param.bool('idm_sweep', default=True, title='Internal sweep qualifies at a confirmed zone in HTF-aligned discount / premium')
@param.int('max_levels', default=30, min=5, max=150, title='Max liquidity levels')
@param.int('max_zones', default=30, min=5, max=120, title='Max zones tracked')
@param.bool('sr_trade', default=False, title='Count UNSCORED pivot wick zones as tradable zones')
@param.bool('ob_hp_only', default=False, title='OB: high-probability (liquidity hunt) only')
@param.str('tl_anchor', default='Wick', options=['Wick', 'Body'], title='Trendline anchor')
@param.str('htf_mode', default='Conservative', options=['Conservative', 'Aggressive', 'Manual'], title='HTF pairing (5m->1h, 15m->4h / aggressive 5m->30m)')
@param.str('htf_manual', default='60', options=['15', '30', '60', '120', '240', 'D', 'W'], title='Manual HTF')
@param.str('gate', default='WARN', options=['OFF', 'WARN', 'STRICT'], title='HTF bias gate')
@param.str('gate_trend', default='Entering bar', options=['Entering bar', 'This bar'], title='Trend the gate reads')
@param.bool('ltf_pb', default=True, title='LTF-only trend flip = pullback (continuation modules not blocked)')
@param.int('arm_bars', default=30, min=5, max=200, title='Armed setup stays valid N bars')
@param.str('entry_confirm', default='CONFIRMED', options=['IMMEDIATE', 'CONFIRMED', 'MSS'], title='Zone entry trigger')
@param.str('m10_conf', default='Off', options=['Off', '1-bar close above sweep candle', 'CISD'], title='M10 confirm')
@param.str('z_close', default='50%', options=['Off', '50%', 'Top'], title='Zone reversal must close beyond')
@param.bool('pd_on', default=True, title='Score premium/discount position')
@param.bool('pd_gate', default=False, title='Block longs in premium / shorts in discount')
@param.bool('pd_cont', default=True, title='Block CONTINUATION modules in deep premium / discount')
@param.bool('hpd', default=True, title='HTF dealing range: discount / premium +1, deep = continuation block')
@param.bool('ssn_on', default=False, title='Only signal inside a killzone')
@param.bool('ssn_score', default=True, title='Score London / NY sessions')
@param.bool('ssn_fx', default=True, title='Killzone filter auto-on for forex / CFD symbols')
@param.bool('ssn_lvl', default=True, title='Asia session high / low as liquidity levels (SESH / SESL)')
@param.bool('ny_open_on', default=True, title='Score NY midnight open (buy below it / sell above it)')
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
@param.bool('d_sig', default=True, title='Setup signal labels')
@param.bool('trade_ln', default=True, title='Draw entry / SL / TP lines')
@param.int('fill_t', default=15, min=0, max=100, title='Label fill transparency')
@param.bool('filled', default=True, title='Filled label (off = text-only)')
@param.int('lbl_font', default=11, min=7, max=20, title='Label text size')
@param.float('lbl_off', default=0.30, min=0.0, step=0.05, title='Label offset x ATR')
@param.bool('d_panel', default=True, title='Signal panel')
@param.str('dash_pos', default='Top left', options=['Bottom right', 'Top right', 'Bottom left', 'Top left', 'Custom X / Y'], title='Panel position (Custom = use Panel X / Panel Y below)')
@param.float('dash_w', default=0.28, min=0.05, max=0.70, step=0.01, title='Panel width estimate (raise if cut off, lower to move right)')
@param.float('dash_h', default=0.32, min=0.05, max=0.95, step=0.01, title='Panel height estimate for Bottom positions (raise if the lower rows are cut off)')
@param.float('dash_x', default=0.70, min=0.0, max=0.98, step=0.01, title='Panel X for Custom: left edge (0 = chart left, 1 = chart right)')
@param.float('dash_y', default=0.45, min=0.0, max=0.98, step=0.01, title='Panel Y for Custom: top edge (0 = chart top, 1 = chart bottom)')
@param.int('dash_font', default=11, min=7, max=18, title='Panel font size')
@plot.background(title='(none)', color=color.TRANSPARENT)
class Main(MainContext):
    def __init__(self):
        self.open.request_size(520)
        self.high.request_size(520)
        self.low.request_size(520)
        self.close.request_size(520)
        self.time.request_size(520)
        self.c_bull = color.rgba(8, 153, 129, 1.0)
        self.c_bear = color.rgba(242, 54, 69, 1.0)
        self.c_neut = color.rgba(120, 123, 134, 1.0)
        self.c_rjb = color.rgba(255, 152, 0, 1.0)
        self.c_htf = color.rgba(41, 98, 255, 1.0)
        self.c_inv = color.rgba(120, 123, 134, 1.0)
        self.c_txt = color.WHITE
        self.lf = 11
        self.tf_sec = 300.0
        self.prec = 2
        self.fvgs: list[Fvg] = []
        self.lv: list[Liq] = []
        self.zones: list[Zone] = []
        self.cur_high = math.nan
        self.prev_high = math.nan
        self.cur_high_idx = 0
        self.prev_high_idx = 0
        self.hi_broken = False
        self.cur_low = math.nan
        self.prev_low = math.nan
        self.cur_low_idx = 0
        self.prev_low_idx = 0
        self.lo_broken = False
        self.major_high = math.nan
        self.major_high_idx = 0
        self.major_low = math.nan
        self.major_low_idx = 0
        self.trend = 'RANGE'
        self.bars_since_evt = 0
        self.hi_maker_high = math.nan
        self.hi_maker_low = math.nan
        self.pb_up_armed = False
        self.lo_maker_low = math.nan
        self.lo_maker_high = math.nan
        self.pb_dn_armed = False
        self.cisd_up_open = math.nan
        self.cisd_dn_open = math.nan
        self.swept_high_bar = NA_I
        self.swept_low_bar = NA_I
        self.qm_bull_pend = False
        self.qm_bull_ll = math.nan
        self.qm_bull_at = 0
        self.qm_bear_pend = False
        self.qm_bear_hh = math.nan
        self.qm_bear_at = 0
        self.h_cur_high = math.nan
        self.h_prev_high = math.nan
        self.h_hi_broken = False
        self.h_cur_low = math.nan
        self.h_prev_low = math.nan
        self.h_lo_broken = False
        self.h_major_high = math.nan
        self.h_major_low = math.nan
        self.h_trend = 'NEUTRAL'
        self.h_bar_count = 0
        self.sweep_up_at = NA_I
        self.sweep_dn_at = NA_I
        self.up_w1 = 0.0
        self.up_w2 = 0.0
        self.dn_w1 = 0.0
        self.dn_w2 = 0.0
        self.up_r1 = 0.0
        self.up_r2 = 0.0
        self.dn_r1 = 0.0
        self.dn_r2 = 0.0
        self.break_dir = 0
        self.break_lvl = math.nan
        self.break_bar = NA_I
        self.last_dep_strong = False
        self.last_bos_bar = NA_I
        self.last_bos_avg_body = 0.0
        self.choch_real = False
        self.arrival_strong = False
        self.arrival_bar = NA_I
        self.arrival_dir = 0
        self.arrival_avg_body = 0.0
        self.arrival_mixed = 0.0
        self.m41_dir = 0
        self.m41_bar = NA_I
        self.m45_dir = 0
        self.m45_bar = NA_I
        self.m46_dir = 0
        self.m46_bar = NA_I
        self.m54_stage = 0
        self.m54_bar = NA_I
        self.m54_stage_b = 0
        self.m54_bar_b = NA_I
        self.bull_fvg_bar = NA_I
        self.bear_fvg_bar = NA_I
        self.brk_touch = 0
        self.leg_idx = 0
        self.dt_dir = 0
        self.dt_bar = NA_I
        self.dt_neck = math.nan
        self.m62_dir = 0
        self.m62_bar = NA_I
        self.m62_lvl = math.nan
        self.tl_sx1 = 0
        self.tl_sy1 = math.nan
        self.tl_sx2 = 0
        self.tl_sy2 = math.nan
        self.tl_s_touch = 0
        self.tl_s_broken = False
        self.tl_rx1 = 0
        self.tl_ry1 = math.nan
        self.tl_rx2 = 0
        self.tl_ry2 = math.nan
        self.tl_r_touch = 0
        self.tl_r_broken = False
        self.m68_dir = 0
        self.m68_bar = NA_I
        self.ifc_dir = 0
        self.ifc_bar = NA_I
        self.ifc_hi = math.nan
        self.ifc_lo = math.nan
        self.m72_cnt = 0
        self.m72_wick = 0
        self.m72_dir = 0
        self.hi_type = ''
        self.lo_type = ''
        self.st_pend_dir = 0
        self.st_pend_kind = 0
        self.st_pend_bar = NA_I
        self.st_pend_lvl = math.nan
        self.st_pend_from = 0
        self.st_brk_dir = 0
        self.st_brk_lvl = math.nan
        self.st_brk_bar = NA_I
        self.st_fail = 0
        self.brk_internal = False
        self.cisd_up_ref = math.nan
        self.cisd_up_used = True
        self.cisd_dn_ref = math.nan
        self.cisd_dn_used = True
        self.poi_dir_l = 0
        self.poi_bar_l = NA_I
        self.poi_ref_l = math.nan
        self.poi_low_l = math.nan
        self.poi_fvg_l = False
        self.poi_zb = new_zs()
        self.poi_zb_ok = False
        self.poi_dir_s = 0
        self.poi_bar_s = NA_I
        self.poi_ref_s = math.nan
        self.poi_high_s = math.nan
        self.poi_fvg_s = False
        self.poi_zs = new_zs()
        self.poi_zs_ok = False
        self.poi_wick_l = 0.0
        self.poi_wick_s = 0.0
        self.poi_sw_l = 0
        self.poi_sw_s = 0
        self.h_fvg_bt = math.nan
        self.h_fvg_bb = math.nan
        self.h_fvg_st = math.nan
        self.h_fvg_sb = math.nan
        self.h_fvg_b_bar = 0
        self.h_fvg_s_bar = 0
        self.m54_zb = math.nan
        self.m54_zs = math.nan
        self.m10_dir = 0
        self.m10_bar = NA_I
        self.m10_ref = math.nan
        self.m10_ext = math.nan
        self.m10_lvl = math.nan
        self.m10_kind = ''
        self.m10_base = ''
        self.m10_t3 = False
        self.mv_strong = False
        self.mv_fvg = 0
        self.mv_avg_body = 0.0
        self.ms_strong = False
        self.ms_fvg = 0
        self.ms_body_eff = 0.0
        self.ms_mixed = 0.0
        self.ms_avg_body = 0.0
        self.lo_idx = 0
        self.lo_px = math.nan
        self.st_swing_high = False
        self.st_swing_low = False
        self.st_bull_bos = False
        self.st_bear_bos = False
        self.st_bull_choch = False
        self.st_bear_choch = False
        self.st_int_bull = False
        self.st_int_bear = False
        self.st_weak_bull = False
        self.st_weak_bear = False
        self.st_cisd_bull = False
        self.st_cisd_bear = False
        self.st_ch_lvl = math.nan
        self.st_ch_idx = 0
        self.st_trend = 'RANGE'
        self.ft_new_bull_fvg = False
        self.ft_new_bear_fvg = False
        self.ft_swept_high = False
        self.ft_swept_low = False
        self.ft_swept_high_q = False
        self.ft_swept_low_q = False
        self.ft_run_up = False
        self.ft_run_dn = False
        self.ft_swept_major = False
        self.ft_run_major = False
        self.ft_swept_kind_hi = ''
        self.ft_swept_kind_lo = ''
        self.ft_swept_base_hi = ''
        self.ft_swept_base_lo = ''
        self.ft_swept_t3_hi = False
        self.ft_swept_t3_lo = False
        self.ft_swept_price = math.nan
        self.ft_swept_price_hi = math.nan
        self.ft_swept_price_lo = math.nan
        self.ft_swept_ext_hi = math.nan
        self.ft_swept_ext_lo = math.nan
        self.ft_run_price = math.nan
        self.ft_bsl_above = 0
        self.ft_ssl_below = 0
        self.ft_at_demand = False
        self.ft_at_supply = False
        self.ft_zb = new_zs()
        self.ft_zs = new_zs()
        self.ft_evt_up = ''
        self.ft_evt_dn = ''
        self.ft_htf_bias = 'NEUTRAL'
        self.ft_gate_up = 2
        self.ft_gate_dn = 2
        self.ft_htf_sweep_up = False
        self.ft_htf_sweep_dn = False
        self.ft_htf_rej_bull = False
        self.ft_htf_rej_bear = False
        self.ft_at_bull_fvg = False
        self.ft_at_bear_fvg = False
        self.ft_in_htf_fvg_b = False
        self.ft_in_htf_fvg_s = False
        self.ft_htf_pd_pct = math.nan
        self.ft_pd_pct = 0.5
        self.ft_in_discount = False
        self.ft_in_premium = False
        self.ft_pd_beyond = False
        self.ft_sess_name = ''
        self.ft_sb_sess_ok = True
        self.ny_open = math.nan
        self.ny_mid_prev = False
        self.in_asia_prev = False
        self.asia_hi = math.nan
        self.asia_lo = math.nan
        self.pd_hi_b = math.nan
        self.pd_hi_at = -1
        self.pd_lo_s = math.nan
        self.pd_lo_at = -1
        self.h_run_hi = math.nan
        self.h_run_lo = math.nan
        self.h_anc_lo = math.nan
        self.h_anc_hi = math.nan
        self.sig_bar = NA_I
        self.sig_dir = 0
        self.sig_score = 0
        self.last_ident = ''
        self.last_ident_bar = NA_I
        self.no_sig = new_sig()
        self.sig_l = new_sig()
        self.sig_s = new_sig()
        self.ret_l = new_sig()
        self.ret_s = new_sig()
        self.ret_l_on = False
        self.ret_s_on = False
        self.ret_bar_l = NA_I
        self.ret_bar_s = NA_I
        self.ret_px_l = math.nan
        self.ret_px_s = math.nan
        self.ret_name_l = ''
        self.ret_name_s = ''
        self.ret_lb_l = -1
        self.ret_lb_s = -1
        self.ssn_filt = False
        self.labs: list[LabelAbs] = []
        self.lab_ids: list[int] = []
        self.lab_seq = 0
        self.last_up = -1
        self.last_dn = -1
        self.up_stack = 0
        self.dn_stack = 0
        self.trade_lns: list[LineSegment] = []
        self.hb_cur = -1
        self.hc_o = math.nan
        self.hc_h = math.nan
        self.hc_l = math.nan
        self.hc_c = math.nan
        self.hh_o: list[float] = []
        self.hh_h: list[float] = []
        self.hh_l: list[float] = []
        self.hh_c: list[float] = []
        self.htf_lbl = '60'
        self.d_cur = -1
        self.d_h = math.nan
        self.d_l = math.nan
        self.pdh = math.nan
        self.pdl = math.nan
        self.w_cur = -1
        self.w_h = math.nan
        self.w_l = math.nan
        self.pwh = math.nan
        self.pwl = math.nan
        self.dst_y0 = 0.0
        self.dst_y1 = -1.0
        self.dst_s = 0.0
        self.dst_e = 0.0
        self.dash = Table(position=RelativePosition(va.TOP, ha.LEFT, 0.03, 0.70), bg_color=color.rgba(19, 23, 34, 0.92), text_color=color.rgba(220, 224, 232, 1.0), frame_color=color.rgba(90, 96, 110, 1.0), grid_color=color.rgba(50, 55, 68, 1.0))
        self.eng_bi = 0
        self.eng_close = math.nan
        self.has_l = False
        self.has_s = False
        self.live = True     # draw on closed bars as objects change (realtime ticks are rolled back by Indie)
        self.n_dr = 0
        self.rp_i = -1
        self.dirty = False
        self.panel_bi = -9
        self.p_rows = 0
        self.first_paint = False
        self.start_ts = -1.0
        self.start_str = '#'
        self.n_done = 0
        self.bl_n = ''
        self.bl_s = 0
        self.bs_n = ''
        self.bs_s = 0

    def calc(self, start_date, atr_len, swing_len, max_labels, min_gap, set_mode, sym_kind, disp_gate, cisd_sweep, fvg_mode, max_fvg, show_pd, show_pw, sweep_qual, idm_sweep, max_levels, max_zones, sr_trade, ob_hp_only, tl_anchor, htf_mode, htf_manual, gate, gate_trend, ltf_pb, arm_bars, entry_confirm, m10_conf, z_close, pd_on, pd_gate, pd_cont, hpd, ssn_on, ssn_score, ssn_fx, ssn_lvl, ny_open_on, sl_buf, min_rr, max_rr, fixed_r, fixed_rm, rr_real, tp_path, min_score, grade_ap, grade_a, entry_mode, entry_px, d_sig, trade_ln, fill_t, filled, lbl_font, lbl_off, d_panel, dash_pos, dash_w, dash_h, dash_x, dash_y, dash_font):
        pin_mult = 2.0
        pin_ratio = 0.55
        harami_max = 0.60
        ifc_mult = 2.0
        ifc_any = False
        manip_wick = 0.30
        range_bars = 40
        disp_body = 0.5
        disp_rng = 0.6
        disp_dist = 0.3
        pend_bars = 3
        fail_max = 2
        fvg_min = 0.10
        fvg_age = 300
        min_fvg_str = 1
        body_eff = 0.55
        mix_max = 0.35
        speed_min = 0.35
        max_move = 150
        eq_tol = 0.10
        touch_tol = 0.15
        touch_cd = 3
        ext_lb = 50
        run_body = 0.60
        run_close = 0.25
        sweep_wick = 0.50
        fail_bars = 2
        zone_age = 500
        zone_max_h = 3.0
        sweep_win = 10
        rjb_wick = 0.50
        rjb_bars = 15
        qm_bars = 60
        kl_left = 50
        kl_min = 3
        rcb_fib = True
        rjb_pend = True
        tl_tol = 0.30
        prop_win = 10
        prop_imp = 0.8
        tl_confirm = False
        htf_swing = 3
        sweep_val = 3
        rej_w = 0.50
        retest_br = 0.7
        near_zone = 3.0
        poi_bars = 8
        conf_dist = 0.10
        conf_body = 0.40
        pd_deep = 0.75
        fl_m19 = True
        fl_m26 = True
        fl_m31 = False
        fl_swr = True
        fl_50 = True
        fl_m01t = True
        dt_tol = 0.15
        cons_min = 4
        cons_max = 1.5
        max_sl = 2.0
        sig_gap = 5
        id_bars = 50
        ret_bars = 12
        auto_ret = 1.5
        m74_bars = 20
        min_risk_t = 20
        min_risk_a = 0.3
        trade_bars = 20
        atr_s = Atr.new(atr_len)
        self.n_dr = 0
        self.lf = lbl_font
        self.prec = self.info.price_precision
        self.tf_sec = float(self.time_frame.to_seconds())
        if not self.is_closed_bar:
            if self.is_last_bar:
                self.live_draw(d_panel, dash_pos, dash_w, dash_h, dash_x, dash_y, dash_font, grade_ap, grade_a, entry_confirm, kl_min)
            return plot.Background(color.TRANSPARENT)
        bi = self.bar_index
        if start_date != self.start_str:
            self.start_str = start_date
            self.start_ts = parse_ymd(start_date)
        if self.time[0] < self.start_ts:
            return plot.Background(color.TRANSPARENT)
        self.n_done += 1
        if bi < 2 * swing_len + 4 or isnan(atr_s[0]) or atr_s[0] <= 0:
            return plot.Background(color.TRANSPARENT)
        atr = atr_s[0]
        tick = self.info.tick_size
        tf_sec = self.tf_sec
        intra = tf_sec < 86400.0
        o = self.open[0]
        h = self.high[0]
        l = self.low[0]
        c = self.close[0]
        t = self.time[0]
        o1 = self.open[1]
        h1 = self.high[1]
        l1 = self.low[1]
        c1 = self.close[1]
        crypto = sym_kind == 'Crypto / stocks'
        eon = set_mode != 'All off'     # every setup toggle defaults ON (Pine), so only 'All off' changes it
        sweep_ext_ok = sweep_qual == 'Include external'
        self.reset_bar()
        off = self.ny_off(t)
        ny_loc = t + float(off) * 3600.0
        ny_min = int((ny_loc - math.floor(ny_loc / 86400.0) * 86400.0) / 60.0)
        s_t = t if crypto else t + float(off + 7) * 3600.0     # forex day = 17:00 New York
        day_id = int(math.floor(s_t / 86400.0))
        week_id = int(math.floor((s_t / 86400.0 + 3.0) / 7.0))
        hm = 60
        if htf_mode == 'Manual':
            if htf_manual == 'D':
                hm = 1440
            elif htf_manual == 'W':
                hm = 10080
            else:
                hm = int(htf_manual)
        else:
            aggr = htf_mode == 'Aggressive'
            if tf_sec <= 60.0:
                hm = 15
            elif tf_sec <= 180.0:
                hm = 30
            elif tf_sec <= 300.0:
                hm = 30 if aggr else 60
            elif tf_sec <= 900.0:
                hm = 60 if aggr else 240
            elif tf_sec <= 1800.0:
                hm = 240
            elif tf_sec <= 14400.0:
                hm = 1440
            elif tf_sec <= 86400.0:
                hm = 10080
            else:
                hm = 43200
        self.htf_lbl = 'D' if hm == 1440 else ('W' if hm == 10080 else ('M' if hm == 43200 else str(hm)))
        hb = 0
        if hm < 1440:
            hb = int(math.floor(s_t / (float(hm) * 60.0)))
        elif hm == 1440:
            hb = day_id
        elif hm == 10080:
            hb = week_id
        else:
            dtm = datetime.utcfromtimestamp(s_t)
            hb = dtm.year * 12 + dtm.month
        new_htf = False
        if hb != self.hb_cur:
            if self.hb_cur >= 0:
                self.hh_o.append(self.hc_o)
                self.hh_h.append(self.hc_h)
                self.hh_l.append(self.hc_l)
                self.hh_c.append(self.hc_c)
                if len(self.hh_c) > 40:
                    self.hh_o.pop(0)
                    self.hh_h.pop(0)
                    self.hh_l.pop(0)
                    self.hh_c.pop(0)
                new_htf = True
            self.hb_cur = hb
            self.hc_o = o
            self.hc_h = h
            self.hc_l = l
            self.hc_c = c
        else:
            self.hc_h = max(self.hc_h, h)
            self.hc_l = min(self.hc_l, l)
            self.hc_c = c
        nh = len(self.hh_c)
        h_o1 = self.hh_o[nh - 1] if nh >= 1 else math.nan
        h_h1 = self.hh_h[nh - 1] if nh >= 1 else math.nan
        h_l1 = self.hh_l[nh - 1] if nh >= 1 else math.nan
        h_c1 = self.hh_c[nh - 1] if nh >= 1 else math.nan
        h_o2 = self.hh_o[nh - 2] if nh >= 2 else math.nan
        h_h2 = self.hh_h[nh - 2] if nh >= 2 else math.nan
        h_l2 = self.hh_l[nh - 2] if nh >= 2 else math.nan
        h_c2 = self.hh_c[nh - 2] if nh >= 2 else math.nan
        h_h3 = self.hh_h[nh - 3] if nh >= 3 else math.nan
        h_l3 = self.hh_l[nh - 3] if nh >= 3 else math.nan
        h_ph = lst_piv_hi(self.hh_h, htf_swing)
        h_pl = lst_piv_lo(self.hh_l, htf_swing)
        new_day = False
        if day_id != self.d_cur:
            if self.d_cur >= 0:
                self.pdh = self.d_h
                self.pdl = self.d_l
                new_day = True
            self.d_cur = day_id
            self.d_h = h
            self.d_l = l
        else:
            self.d_h = max(self.d_h, h)
            self.d_l = min(self.d_l, l)
        new_week = False
        if week_id != self.w_cur:
            if self.w_cur >= 0:
                self.pwh = self.w_h
                self.pwl = self.w_l
                new_week = True
            self.w_cur = week_id
            self.w_h = h
            self.w_l = l
        else:
            self.w_h = max(self.w_h, h)
            self.w_l = min(self.w_l, l)
        n_day = show_pd and intra and new_day
        n_week = show_pw and tf_sec <= 86400.0 and new_week
        in_asia = intra and ny_min >= 1200
        in_lon = intra and ny_min >= 120 and ny_min < 300
        in_ny = intra and ny_min >= 420 and ny_min < 600
        asia_end = intra and (not in_asia) and self.in_asia_prev
        ny_mid = intra and ny_min < 5
        if ny_mid and not self.ny_mid_prev:
            self.ny_open = o
        self.ny_mid_prev = ny_mid
        ref_lo = nz(self.cur_low, l1)
        ref_hi = nz(self.cur_high, h1)
        pre_high = self.cur_high
        pre_low = self.cur_low
        pre_trend = self.trend
        body = abs(c - o)
        rng = h - l
        up_wick = h - max(c, o)
        dn_wick = min(c, o) - l
        body_r = 0.0
        up_r = 0.0
        dn_r = 0.0
        if rng > 0:
            body_r = body / rng
            up_r = up_wick / rng
            dn_r = dn_wick / rng
        is_bull = c > o
        is_bear = c < o
        p_body = abs(c1 - o1)
        pin_bull = dn_wick >= pin_mult * body and dn_r >= pin_ratio and up_wick <= body
        pin_bear = up_wick >= pin_mult * body and up_r >= pin_ratio and dn_wick <= body
        engulf_bull = is_bull and c >= o1 and o <= c1 and c1 < o1
        engulf_bear = is_bear and c <= o1 and o >= c1 and c1 > o1
        harami = h < h1 and l > l1 and body < p_body * harami_max
        ok_bull = ifc_any or c > o
        ok_bear = ifc_any or c < o
        ifc_bull = l < ref_lo and ok_bull and dn_wick >= ifc_mult * body
        ifc_bear = h > ref_hi and ok_bear and up_wick >= ifc_mult * body
        manip_bull = l < l1 and c > h1 and c > o and dn_r >= manip_wick
        manip_bear = h > h1 and c < l1 and c < o and up_r >= manip_wick
        self.f_fvg(atr, fvg_min, fvg_mode, max_fvg, fvg_age)
        disp_ok = disp_gate == 'Off' or (body_r >= disp_body and rng >= atr * disp_rng)
        sw_h = piv_hi(self.high, swing_len, bi + 1)
        sw_l = piv_lo(self.low, swing_len, bi + 1)
        self.f_structure(sw_h, sw_l, disp_ok, atr * disp_dist, pend_bars, fail_max, swing_len, range_bars, fail_bars, cisd_sweep, arm_bars)
        bos_evt = self.st_bull_bos or self.st_bear_bos
        wk_evt = self.st_weak_bull or self.st_weak_bear or self.st_int_bull or self.st_int_bear
        if bos_evt or wk_evt:
            self.move_strength(self.leg_idx, bi, atr, self.st_bull_bos or self.st_weak_bull or self.st_int_bull, max_move, min_fvg_str, body_eff, mix_max, speed_min)
            self.mv_strong = self.ms_strong
            self.mv_fvg = self.ms_fvg
            self.mv_avg_body = self.ms_avg_body
            self.last_dep_strong = self.mv_strong
            self.last_bos_bar = bi
            self.last_bos_avg_body = self.mv_avg_body
        if self.st_bull_choch or self.st_bear_choch:
            self.move_strength(self.leg_idx, bi, atr, self.st_bull_choch, max_move, min_fvg_str, body_eff, mix_max, speed_min)
            self.choch_real = self.ms_fvg >= 1
        self.ft_sess_name = 'London' if in_lon else ('NY' if in_ny else ('Asia' if in_asia else ''))
        ssn_filt = ssn_on or (ssn_fx and not crypto)
        self.ssn_filt = ssn_filt
        self.ft_sb_sess_ok = (not ssn_filt) or (not intra) or self.ft_sess_name != ''
        if in_asia:
            if not self.in_asia_prev:
                self.asia_hi = h
                self.asia_lo = l
            else:
                self.asia_hi = max(nz(self.asia_hi, h), h)
                self.asia_lo = min(nz(self.asia_lo, l), l)
        if ssn_lvl and asia_end and not isnan(self.asia_hi) and not isnan(self.asia_lo):
            for i in range(len(self.lv) - 1, -1, -1):
                lx = self.lv[i]
                if not lx.done and (lx.kind == 'SESH' or lx.kind == 'SESL'):
                    self.lv_resolve(i, 'EXPIRED')
            self.add_level(atr, self.asia_hi, bi, True, 'SESH', True, eq_tol)
            self.add_level(atr, self.asia_lo, bi, False, 'SESL', True, eq_tol)
        self.in_asia_prev = in_asia
        ext_hi = self.hh_n(ext_lb, 0) if not isnan(sw_h) else math.nan
        ext_lo = self.ll_n(ext_lb, 0) if not isnan(sw_l) else math.nan
        self.f_liq(atr, sw_h, sw_l, ext_hi, ext_lo, n_day, n_week, swing_len, eq_tol, near_zone, touch_tol, run_close, run_body, fail_bars, touch_cd, ext_lb, sweep_ext_ok, max_levels)
        self.f_zones(atr, sw_h, sw_l, swing_len, zone_max_h, sweep_win, rjb_wick, rjb_bars, qm_bars, kl_left, kl_min, sr_trade, ob_hp_only, rcb_fib, rjb_pend, prop_win, prop_imp, touch_cd, max_zones, zone_age)
        self.f_htf(new_htf, h_o1, h_h1, h_l1, h_c1, h_o2, h_h2, h_l2, h_c2, h_ph, h_pl, h_h3, h_l3, sweep_val, manip_wick, rej_w)
        gate_tr = pre_trend if gate_trend == 'Entering bar' else self.st_trend
        self.ft_gate_up = self.f_gate(gate, self.ft_htf_bias, gate_tr, True)
        self.ft_gate_dn = self.f_gate(gate, self.ft_htf_bias, gate_tr, False)
        if self.major_low_idx != self.pd_hi_at:
            self.pd_hi_b = self.leg_ext(True, self.major_low_idx)
        else:
            self.pd_hi_b = max(nz(self.pd_hi_b, h), h)
        self.pd_hi_at = self.major_low_idx
        if self.major_high_idx != self.pd_lo_at:
            self.pd_lo_s = self.leg_ext(False, self.major_high_idx)
        else:
            self.pd_lo_s = min(nz(self.pd_lo_s, l), l)
        self.pd_lo_at = self.major_high_idx
        bull_pd = self.st_trend == 'BULLISH' and not isnan(self.major_low)
        bear_pd = self.st_trend == 'BEARISH' and not isnan(self.major_high)
        pd_hi = self.pd_hi_b if bull_pd else (self.major_high if bear_pd else self.cur_high)
        pd_lo = self.major_low if bull_pd else (self.pd_lo_s if bear_pd else self.cur_low)
        pd_in = (not isnan(pd_hi)) and (not isnan(pd_lo)) and pd_hi > pd_lo
        self.ft_pd_beyond = pd_in and (c > pd_hi or c < pd_lo)
        self.ft_pd_pct = max(0.0, min(1.0, (c - pd_lo) / (pd_hi - pd_lo))) if pd_in else 0.5
        self.ft_in_discount = pd_in and (not self.ft_pd_beyond) and self.ft_pd_pct <= 0.5
        self.ft_in_premium = pd_in and (not self.ft_pd_beyond) and self.ft_pd_pct >= 0.5
        if pd_gate and pd_in and not self.ft_pd_beyond:
            if not self.ft_in_discount:
                self.ft_gate_up = 0
            if not self.ft_in_premium:
                self.ft_gate_dn = 0
        if idm_sweep and self.ft_swept_low and (not self.ft_swept_low_q) and self.ft_zb.kind != '' and (not self.ft_zb.pend) and self.ft_htf_bias == 'BULL' and self.ft_in_discount:
            self.ft_swept_low_q = True
            self.ft_swept_kind_lo = 'IDM·' + self.ft_swept_kind_lo
            self.ft_swept_base_lo = 'IDM·' + self.ft_swept_base_lo
            self.swept_low_bar = bi
        if idm_sweep and self.ft_swept_high and (not self.ft_swept_high_q) and self.ft_zs.kind != '' and (not self.ft_zs.pend) and self.ft_htf_bias == 'BEAR' and self.ft_in_premium:
            self.ft_swept_high_q = True
            self.ft_swept_kind_hi = 'IDM·' + self.ft_swept_kind_hi
            self.ft_swept_base_hi = 'IDM·' + self.ft_swept_base_hi
            self.swept_high_bar = bi
        if nz(self.h_major_low, -1.0) != nz(self.h_anc_lo, -1.0) or isnan(self.h_run_hi):
            self.h_run_hi = h
        else:
            self.h_run_hi = max(self.h_run_hi, h)
        if nz(self.h_major_high, -1.0) != nz(self.h_anc_hi, -1.0) or isnan(self.h_run_lo):
            self.h_run_lo = l
        else:
            self.h_run_lo = min(self.h_run_lo, l)
        self.h_anc_lo = self.h_major_low
        self.h_anc_hi = self.h_major_high
        hb_bias = self.ft_htf_bias
        hpd_lo = self.h_major_low if hb_bias == 'BULL' else (min(nz(self.h_cur_low, self.h_run_lo), self.h_run_lo) if hb_bias == 'BEAR' else self.h_cur_low)
        hpd_hi = max(nz(self.h_cur_high, self.h_run_hi), self.h_run_hi) if hb_bias == 'BULL' else (self.h_major_high if hb_bias == 'BEAR' else self.h_cur_high)
        self.ft_htf_pd_pct = math.nan
        if hpd and hb_bias != 'NEUTRAL' and (not isnan(hpd_hi)) and (not isnan(hpd_lo)) and hpd_hi > hpd_lo:
            self.ft_htf_pd_pct = max(0.0, min(1.0, (c - hpd_lo) / (hpd_hi - hpd_lo)))
        zone_touch = self.ft_zb.kind != '' or self.ft_zs.kind != ''
        arr_dir_now = 1 if self.ft_zb.kind != '' else -1
        if zone_touch and (bi - self.arrival_bar > 5 or self.arrival_dir != arr_dir_now):
            from_idx = self.cur_high_idx if arr_dir_now == 1 else self.cur_low_idx
            self.move_strength(from_idx, bi, atr, arr_dir_now != 1, max_move, min_fvg_str, body_eff, mix_max, speed_min)
            self.arrival_strong = self.ms_strong
            self.arrival_bar = bi
            self.arrival_dir = arr_dir_now
            self.arrival_avg_body = self.ms_avg_body
            self.arrival_mixed = self.ms_mixed
        retest_valid = False
        if zone_touch and bi - self.arrival_bar <= 10:
            z_a = self.ft_zb if self.arrival_dir == 1 else self.ft_zs
            if z_a.kind != '':
                z_a.arr = -1 if self.arrival_strong else 1
                z_a.arr_mix = self.arrival_mixed
            retest_valid = self.last_bos_avg_body > 0 and self.arrival_avg_body < self.last_bos_avg_body * retest_br
        wk = 0.4
        up_wick_inc = up_r >= wk and self.up_r1 >= wk and self.up_r2 >= wk and up_wick > self.up_w1 and self.up_w1 > self.up_w2
        up_wick_dec = up_r >= 0.25 and self.up_w1 > up_wick and self.up_w2 > self.up_w1 and self.up_w2 > 0
        dn_wick_inc = dn_r >= wk and self.dn_r1 >= wk and self.dn_r2 >= wk and dn_wick > self.dn_w1 and self.dn_w1 > self.dn_w2
        dn_wick_dec = dn_r >= 0.25 and self.dn_w1 > dn_wick and self.dn_w2 > self.dn_w1 and self.dn_w2 > 0
        self.up_w2 = self.up_w1
        self.up_w1 = up_wick
        self.dn_w2 = self.dn_w1
        self.dn_w1 = dn_wick
        self.up_r2 = self.up_r1
        self.up_r1 = up_r
        self.dn_r2 = self.dn_r1
        self.dn_r1 = dn_r
        break_up = self.st_bull_bos or self.st_weak_bull or self.st_int_bull or self.st_bull_choch or self.ft_run_up
        break_dn = self.st_bear_bos or self.st_weak_bear or self.st_int_bear or self.st_bear_choch or self.ft_run_dn
        if break_up or break_dn:
            self.break_dir = 1 if break_up else -1
            self.brk_internal = self.st_int_bull or self.st_int_bear
            st_up = self.st_bull_bos or self.st_weak_bull or self.st_int_bull
            st_dn = self.st_bear_bos or self.st_weak_bear or self.st_int_bear
            if break_up:
                self.break_lvl = self.st_ch_lvl if self.st_bull_choch else (pre_high if st_up else nz(self.ft_run_price, self.ft_swept_price))
            else:
                self.break_lvl = self.st_ch_lvl if self.st_bear_choch else (pre_low if st_dn else nz(self.ft_run_price, self.ft_swept_price))
            if isnan(self.break_lvl):
                self.break_lvl = pre_high if break_up else pre_low
            self.break_bar = bi
        break_ago = bi - self.break_bar
        fake_break = break_ago == 1 and (not isnan(self.break_lvl)) and ((c < self.break_lvl) if self.break_dir == 1 else (c > self.break_lvl))
        break_pin_bull = break_up and (not self.brk_internal) and pin_bull and (not isnan(self.break_lvl)) and l < self.break_lvl
        break_pin_bear = break_dn and (not self.brk_internal) and pin_bear and (not isnan(self.break_lvl)) and h > self.break_lvl
        cont_brk = not self.brk_internal
        at_bull_fvg_f = False
        at_bear_fvg_f = False
        for g in self.fvgs:
            if ((not g.mitigated) or g.mit_idx == bi) and g.idx < bi - 1:
                if g.is_bull and l <= g.top and h >= g.bottom and c >= g.bottom:
                    self.ft_at_bull_fvg = True
                    if self.swept_low_bar >= 0 and g.idx >= self.swept_low_bar - fail_bars:
                        at_bull_fvg_f = True
                if (not g.is_bull) and h >= g.bottom and l <= g.top and c <= g.top:
                    self.ft_at_bear_fvg = True
                    if self.swept_high_bar >= 0 and g.idx >= self.swept_high_bar - fail_bars:
                        at_bear_fvg_f = True
        if self.ft_new_bull_fvg:
            self.bull_fvg_bar = bi
        if self.ft_new_bear_fvg:
            self.bear_fvg_bar = bi
        sweep_bos_bear = bi - self.swept_high_bar <= 10 and self.swept_high_bar >= 0 and self.st_bear_bos
        sweep_bos_bull = bi - self.swept_low_bar <= 10 and self.swept_low_bar >= 0 and self.st_bull_bos
        sweep_choch_bear = bi - self.swept_high_bar <= 10 and self.swept_high_bar >= 0 and self.st_bear_choch
        sweep_choch_bull = bi - self.swept_low_bar <= 10 and self.swept_low_bar >= 0 and self.st_bull_choch
        if sweep_bos_bear:
            self.m45_dir = -1
            self.m45_bar = bi
        if sweep_bos_bull:
            self.m45_dir = 1
            self.m45_bar = bi
        if sweep_choch_bear:
            self.m45_dir = -2
            self.m45_bar = bi
        if sweep_choch_bull:
            self.m45_dir = 2
            self.m45_bar = bi
        if self.st_bear_bos and bi - self.swept_high_bar <= 20 and self.swept_high_bar >= 0:
            self.m41_dir = -1 if self.mv_strong else -9
            self.m41_bar = bi
        if self.st_bull_bos and bi - self.swept_low_bar <= 20 and self.swept_low_bar >= 0:
            self.m41_dir = 1 if self.mv_strong else 9
            self.m41_bar = bi
        rel_cnt_bear = (1 if (self.ft_htf_rej_bear or self.ft_htf_sweep_up) else 0) + (1 if bi - self.bear_fvg_bar <= 3 else 0) + (1 if bi - self.swept_high_bar <= 5 else 0)
        rel_cnt_bull = (1 if (self.ft_htf_rej_bull or self.ft_htf_sweep_dn) else 0) + (1 if bi - self.bull_fvg_bar <= 3 else 0) + (1 if bi - self.swept_low_bar <= 5 else 0)
        if self.st_cisd_bear and rel_cnt_bear > 0:
            self.m46_dir = -1
            self.m46_bar = bi
        if self.st_cisd_bull and rel_cnt_bull > 0:
            self.m46_dir = 1
            self.m46_bar = bi
        if self.ft_at_demand and self.m54_stage == 0:
            self.m54_stage = 1
            self.m54_bar = bi
            self.m54_zb = self.ft_zb.bottom
        if self.m54_stage == 1 and bi > self.m54_bar and self.ft_swept_low_q and self.ft_swept_price_lo <= self.m54_zb and self.ft_swept_price_lo >= self.m54_zb - atr * 1.5:
            self.m54_stage = 2
            self.m54_bar = bi
        if self.m54_stage == 2 and bi > self.m54_bar and self.st_bull_bos and self.leg_idx >= self.swept_low_bar - fail_bars:
            self.m54_stage = 3
            self.m54_bar = bi
        if self.m54_stage > 0 and bi - self.m54_bar > arm_bars * 2:
            self.m54_stage = 0
        if self.ft_at_supply and self.m54_stage_b == 0:
            self.m54_stage_b = 1
            self.m54_bar_b = bi
            self.m54_zs = self.ft_zs.top
        if self.m54_stage_b == 1 and bi > self.m54_bar_b and self.ft_swept_high_q and self.ft_swept_price_hi >= self.m54_zs and self.ft_swept_price_hi <= self.m54_zs + atr * 1.5:
            self.m54_stage_b = 2
            self.m54_bar_b = bi
        if self.m54_stage_b == 2 and bi > self.m54_bar_b and self.st_bear_bos and self.leg_idx >= self.swept_high_bar - fail_bars:
            self.m54_stage_b = 3
            self.m54_bar_b = bi
        if self.m54_stage_b > 0 and bi - self.m54_bar_b > arm_bars * 2:
            self.m54_stage_b = 0
        if (break_up or break_dn) and not isnan(self.break_lvl):
            t_cnt = 0
            was_at = False
            kmax = min(30, bi)
            for k in range(1, kmax + 1):
                at_lvl = self.high[k] >= self.break_lvl - atr * touch_tol and self.low[k] <= self.break_lvl + atr * touch_tol
                if at_lvl and not was_at:
                    t_cnt += 1
                was_at = at_lvl
            self.brk_touch = t_cnt
        brk_touches = self.brk_touch
        tlz = atr * tl_tol
        if self.st_swing_low and (not isnan(self.prev_low)) and self.cur_low > self.prev_low:
            o1r = bi - self.prev_low_idx
            o2r = bi - self.cur_low_idx
            body_ok = tl_anchor == 'Body' and o1r >= 0 and o1r < 500 and o2r >= 0 and o2r < 500
            oo1 = min(max(o1r, 0), 499)
            oo2 = min(max(o2r, 0), 499)
            self.tl_sx1 = self.prev_low_idx
            self.tl_sy1 = min(self.open[oo1], self.close[oo1]) if body_ok else self.prev_low
            self.tl_sx2 = self.cur_low_idx
            self.tl_sy2 = min(self.open[oo2], self.close[oo2]) if body_ok else self.cur_low
            self.tl_s_touch = 2
            self.tl_s_broken = False
        if self.st_swing_high and (not isnan(self.prev_high)) and self.cur_high < self.prev_high:
            p1r = bi - self.prev_high_idx
            p2r = bi - self.cur_high_idx
            body_ok_r = tl_anchor == 'Body' and p1r >= 0 and p1r < 500 and p2r >= 0 and p2r < 500
            pp1 = min(max(p1r, 0), 499)
            pp2 = min(max(p2r, 0), 499)
            self.tl_rx1 = self.prev_high_idx
            self.tl_ry1 = max(self.open[pp1], self.close[pp1]) if body_ok_r else self.prev_high
            self.tl_rx2 = self.cur_high_idx
            self.tl_ry2 = max(self.open[pp2], self.close[pp2]) if body_ok_r else self.cur_high
            self.tl_r_touch = 2
            self.tl_r_broken = False
        slope_s = (self.tl_sy2 - self.tl_sy1) / float(self.tl_sx2 - self.tl_sx1) if self.tl_sx2 > self.tl_sx1 else 0.0
        slope_r = (self.tl_ry2 - self.tl_ry1) / float(self.tl_rx2 - self.tl_rx1) if self.tl_rx2 > self.tl_rx1 else 0.0
        tl_s_raw = self.tl_sy2 + slope_s * float(bi - self.tl_sx2) if ((not isnan(self.tl_sy2)) and self.tl_sx2 > self.tl_sx1) else math.nan
        tl_r_raw = self.tl_ry2 + slope_r * float(bi - self.tl_rx2) if ((not isnan(self.tl_ry2)) and self.tl_rx2 > self.tl_rx1) else math.nan
        tl_s_fresh = (not isnan(tl_s_raw)) and bi - self.tl_sx1 <= 250 and abs(c - tl_s_raw) <= atr * 10 and abs(slope_s) <= atr * 0.5
        tl_r_fresh = (not isnan(tl_r_raw)) and bi - self.tl_rx1 <= 250 and abs(c - tl_r_raw) <= atr * 10 and abs(slope_r) <= atr * 0.5
        tl_s = math.nan if (self.tl_s_broken or not tl_s_fresh) else tl_s_raw
        tl_r = math.nan if (self.tl_r_broken or not tl_r_fresh) else tl_r_raw
        if (not isnan(tl_s)) and bi > self.tl_sx2 + 1:
            if l <= tl_s + tlz and l >= tl_s - tlz and c > tl_s:
                self.tl_s_touch += 1
            if c < tl_s - tlz:
                self.tl_s_broken = True
        if (not isnan(tl_r)) and bi > self.tl_rx2 + 1:
            if h >= tl_r - tlz and h <= tl_r + tlz and c < tl_r:
                self.tl_r_touch += 1
            if c > tl_r + tlz:
                self.tl_r_broken = True
        tl_need = 3 if tl_confirm else 2
        tl_sup_valid = (not isnan(tl_s)) and self.tl_s_touch >= tl_need
        tl_res_valid = (not isnan(tl_r)) and self.tl_r_touch >= tl_need
        at_tl_sup = tl_sup_valid and l <= tl_s + tlz and c >= tl_s - tlz
        at_tl_res = tl_res_valid and h >= tl_r - tlz and c <= tl_r + tlz
        rev_bull = pin_bull or engulf_bull or ifc_bull or manip_bull
        rev_bear = pin_bear or engulf_bear or ifc_bear or manip_bear
        imm_mode = entry_confirm == 'IMMEDIATE'
        mss_mode = entry_confirm == 'MSS'
        if (not imm_mode) and self.poi_dir_l == 1 and self.ft_zb.kind == '' and self.poi_zb_ok:
            self.zs_copy(self.ft_zb, self.poi_zb)
            self.ft_at_demand = self.ft_zb.kind != 'SR'
        if (not imm_mode) and self.poi_dir_s == 1 and self.ft_zs.kind == '' and self.poi_zs_ok:
            self.zs_copy(self.ft_zs, self.poi_zs)
            self.ft_at_supply = self.ft_zs.kind != 'SR'
        zb = self.ft_zb
        zs = self.ft_zs
        at_bull_zone = zb.kind != ''
        at_bear_zone = zs.kind != ''
        bull_trend = self.st_trend == 'BULLISH'
        bear_trend = self.st_trend == 'BEARISH'
        z_mid_b = zb.kind == '' or z_close == 'Off' or c >= (zb.top if z_close == 'Top' else (zb.top + zb.bottom) * 0.5)
        z_mid_s = zs.kind == '' or z_close == 'Off' or c <= (zs.bottom if z_close == 'Top' else (zs.top + zs.bottom) * 0.5)
        poi_arm_l = (not imm_mode) and self.poi_dir_l == 1 and self.poi_zb_ok and zb.top == self.poi_zb.top and zb.bottom == self.poi_zb.bottom
        poi_arm_s = (not imm_mode) and self.poi_dir_s == 1 and self.poi_zs_ok and zs.top == self.poi_zs.top and zs.bottom == self.poi_zs.bottom
        if poi_arm_l:
            zb.sw = self.poi_sw_l
        if poi_arm_s:
            zs.sw = self.poi_sw_s
        zone_ok_bull = at_bull_zone and (not zb.pend) and z_mid_b and ((not fl_swr) or (not zb.sweep_req) or self.ft_swept_low or poi_arm_l) and ((not fl_50) or zb.kind == 'SR' or zb.fifty)
        zone_ok_bear = at_bear_zone and (not zs.pend) and z_mid_s and ((not fl_swr) or (not zs.sweep_req) or self.ft_swept_high or poi_arm_s) and ((not fl_50) or zs.kind == 'SR' or zs.fifty)
        arr_ok_bull = (not fl_m19) or zb.arr != -1
        arr_ok_bear = (not fl_m19) or zs.arr != -1
        pb_ok_l = (not fl_m26) or zb.arr != -1 or zb.arr_mix >= 0.35
        pb_ok_s = (not fl_m26) or zs.arr != -1 or zs.arr_mix >= 0.35
        rt_ok = (not fl_m31) or not (zone_touch and retest_valid == False and self.last_bos_avg_body > 0)
        brk_win = break_ago >= 1 and break_ago <= 8
        brk_touch_ok = (not fl_m01t) or brk_touches >= 2
        poi_conf_l = False
        poi_conf_s = False
        if not imm_mode:
            poi_buf = atr * 0.15
            if self.poi_dir_l == 1 and (bi - self.poi_bar_l > poi_bars or c < self.poi_low_l - poi_buf):
                self.poi_dir_l = 0
            if self.poi_dir_s == 1 and (bi - self.poi_bar_s > poi_bars or c > self.poi_high_s + poi_buf):
                self.poi_dir_s = 0
            cf_up = is_bull and c > self.poi_ref_l + atr * conf_dist and body_r >= conf_body
            cf_dn = is_bear and c < self.poi_ref_s - atr * conf_dist and body_r >= conf_body
            if self.poi_dir_l == 1 and bi - self.poi_bar_l >= 1 and (cf_up or self.ft_new_bull_fvg):
                poi_conf_l = True
                self.poi_dir_l = 0
            if self.poi_dir_s == 1 and bi - self.poi_bar_s >= 1 and (cf_dn or self.ft_new_bear_fvg):
                poi_conf_s = True
                self.poi_dir_s = 0
            if self.poi_dir_l == 0 and (not poi_conf_l) and (zone_ok_bull or self.ft_at_bull_fvg) and rev_bull:
                self.poi_dir_l = 1
                self.poi_bar_l = bi
                self.poi_ref_l = max(h, self.hh_n(5, 1)) if mss_mode else h
                self.poi_wick_l = dn_r
                self.poi_low_l = min(l, nz(zb.bottom, l))
                self.poi_fvg_l = self.ft_at_bull_fvg and zb.kind == ''
                self.zs_copy(self.poi_zb, zb)
                self.poi_zb_ok = True
                self.poi_sw_l = 2 if self.ft_swept_low_q else (1 if self.ft_swept_low else 0)
            if self.poi_dir_s == 0 and (not poi_conf_s) and (zone_ok_bear or self.ft_at_bear_fvg) and rev_bear:
                self.poi_dir_s = 1
                self.poi_bar_s = bi
                self.poi_ref_s = min(l, self.ll_n(5, 1)) if mss_mode else l
                self.poi_wick_s = up_r
                self.poi_high_s = max(h, nz(zs.top, h))
                self.poi_fvg_s = self.ft_at_bear_fvg and zs.kind == ''
                self.zs_copy(self.poi_zs, zs)
                self.poi_zs_ok = True
                self.poi_sw_s = 2 if self.ft_swept_high_q else (1 if self.ft_swept_high else 0)
        trig_bull = rev_bull if imm_mode else poi_conf_l
        trig_bear = rev_bear if imm_mode else poi_conf_s
        fresh_disp_up = self.break_dir == 1 and bi - self.break_bar <= 10 and self.last_dep_strong
        fresh_disp_dn = self.break_dir == -1 and bi - self.break_bar <= 10 and self.last_dep_strong
        s10raw = eon and (not fresh_disp_dn) and (self.ft_swept_low_q or (self.ft_swept_low and zb.kind != '' and ((not zb.pend) or (self.ft_htf_bias == 'BULL' and self.ft_in_discount)))) and dn_r >= sweep_wick and c > self.ft_swept_price_lo and c >= (h + l) * 0.5
        s10braw = eon and (not fresh_disp_up) and (self.ft_swept_high_q or (self.ft_swept_high and zs.kind != '' and ((not zs.pend) or (self.ft_htf_bias == 'BEAR' and self.ft_in_premium)))) and up_r >= sweep_wick and c < self.ft_swept_price_hi and c <= (h + l) * 0.5
        m10_imm = m10_conf == 'Off'
        m10_win = arm_bars if m10_conf == 'CISD' else 3
        m10_trg = (not m10_imm) and self.m10_dir == 1 and bi - self.m10_bar >= 1 and bi - self.m10_bar <= m10_win and (self.st_cisd_bull if m10_conf == 'CISD' else c > self.m10_ref)
        m10_trgb = (not m10_imm) and self.m10_dir == -1 and bi - self.m10_bar >= 1 and bi - self.m10_bar <= m10_win and (self.st_cisd_bear if m10_conf == 'CISD' else c < self.m10_ref)
        if self.m10_dir == 1 and (m10_trg or bi - self.m10_bar > m10_win or c < self.m10_ext):
            self.m10_dir = 0
        if self.m10_dir == -1 and (m10_trgb or bi - self.m10_bar > m10_win or c > self.m10_ext):
            self.m10_dir = 0
        if m10_trg:
            self.ft_swept_low = True
            self.ft_swept_price_lo = self.m10_lvl
            self.ft_swept_kind_lo = self.m10_kind
            self.ft_swept_base_lo = self.m10_base
            self.ft_swept_t3_lo = self.m10_t3
            self.ft_swept_ext_lo = self.m10_ext
        if m10_trgb:
            self.ft_swept_high = True
            self.ft_swept_price_hi = self.m10_lvl
            self.ft_swept_kind_hi = self.m10_kind
            self.ft_swept_base_hi = self.m10_base
            self.ft_swept_t3_hi = self.m10_t3
            self.ft_swept_ext_hi = self.m10_ext
        if (not m10_imm) and s10raw:
            self.m10_dir = 1
            self.m10_bar = bi
            self.m10_ref = h
            self.m10_ext = min(l, nz(self.ft_swept_ext_lo, l))
            self.m10_lvl = self.ft_swept_price_lo
            self.m10_kind = self.ft_swept_kind_lo
            self.m10_base = self.ft_swept_base_lo
            self.m10_t3 = self.ft_swept_t3_lo
        if (not m10_imm) and s10braw:
            self.m10_dir = -1
            self.m10_bar = bi
            self.m10_ref = l
            self.m10_ext = max(h, nz(self.ft_swept_ext_hi, h))
            self.m10_lvl = self.ft_swept_price_hi
            self.m10_kind = self.ft_swept_kind_hi
            self.m10_base = self.ft_swept_base_hi
            self.m10_t3 = self.ft_swept_t3_hi
        s10 = s10raw if m10_imm else m10_trg
        s10b = s10braw if m10_imm else m10_trgb
        poi_nl = min(max(bi - self.poi_bar_l, 0), poi_bars) + 1
        poi_ns = min(max(bi - self.poi_bar_s, 0), poi_bars) + 1
        set_lo_l = self.ll_n(poi_nl, 0) if poi_conf_l else l
        set_hi_s = self.hh_n(poi_ns, 0) if poi_conf_s else h
        m74_up = eon and self.ft_htf_bias != 'BEAR' and ((self.st_bull_choch and self.choch_real) or (self.st_bull_bos and self.mv_strong and self.mv_fvg >= 1))
        m74_dn = eon and self.ft_htf_bias != 'BULL' and ((self.st_bear_choch and self.choch_real) or (self.st_bear_bos and self.mv_strong and self.mv_fvg >= 1))
        m74_x = math.nan
        m74_f = math.nan
        if m74_up or m74_dn:
            m74_x = self.leg_ext(not m74_up, self.leg_idx)
            m74_f = self.leg_fvg(m74_up, self.leg_idx, c)
        m74_px = ((m74_x + h) * 0.5 if m74_up else (m74_x + l) * 0.5) if isnan(m74_f) else m74_f
        m74_sw = self.swept_low_bar if m74_up else self.swept_high_bar
        m74_t = 4 if (m74_sw >= 0 and self.leg_idx - m74_sw <= 10 and self.leg_idx - m74_sw >= -2) else 3
        s01 = eon and self.break_dir == 1 and brk_win and brk_touch_ok and up_wick_inc and is_bear and body_r >= 0.5 and c < self.break_lvl
        s02 = eon and cont_brk and self.break_dir == 1 and brk_win and brk_touch_ok and up_wick_dec and (pin_bull or engulf_bull)
        s01b = eon and self.break_dir == -1 and brk_win and brk_touch_ok and dn_wick_inc and is_bull and body_r >= 0.5 and c > self.break_lvl
        s02b = eon and cont_brk and self.break_dir == -1 and brk_win and brk_touch_ok and dn_wick_dec and (pin_bear or engulf_bear)
        s05 = eon and cont_brk and self.break_dir == 1 and break_ago == 1 and pin_bull
        s05b = eon and cont_brk and self.break_dir == -1 and break_ago == 1 and pin_bear
        wick_l = dn_r if imm_mode else self.poi_wick_l
        wick_s = up_r if imm_mode else self.poi_wick_s
        s08 = eon and bull_trend and zone_ok_bull and trig_bull
        s08b = eon and bear_trend and zone_ok_bear and trig_bear
        s09 = eon and zone_ok_bull and trig_bull and wick_l >= 0.65 and self.ft_bsl_above >= 2
        s09b = eon and zone_ok_bear and trig_bear and wick_s >= 0.65 and self.ft_ssl_below >= 2
        s15 = eon and break_pin_bull
        s15b = eon and break_pin_bear
        s33 = eon and zone_ok_bull and zb.flipped and zb.dep_strong and zb.arr == 1 and trig_bull and bull_trend and self.ft_htf_bias == 'BULL'
        s33b = eon and zone_ok_bear and zs.flipped and zs.dep_strong and zs.arr == 1 and trig_bear and bear_trend and self.ft_htf_bias == 'BEAR'
        ob_bull = zone_ok_bull and (zb.kind == 'OB' or zb.kind == 'BRK')
        ob_bear = zone_ok_bear and (zs.kind == 'OB' or zs.kind == 'BRK')
        s36 = eon and ob_bull and zb.arr == 1 and trig_bull
        s36b = eon and ob_bear and zs.arr == 1 and trig_bear
        s37 = eon and ob_bull and zb.idm and trig_bull
        s37b = eon and ob_bear and zs.idm and trig_bear
        self.bl_n = ''
        self.bl_s = 0
        self.bs_n = ''
        self.bs_s = 0
        if s02 and arr_ok_bull:
            self.bid(True, True, 'M02', 21)
        if s01b and arr_ok_bull:
            self.bid(True, True, 'M01', 21)
        if s05:
            self.bid(True, True, 'M05', 21)
        if s08 and arr_ok_bull and pb_ok_l and rt_ok:
            self.bid(True, True, 'M08', 21)
        if s09 and arr_ok_bull:
            self.bid(True, True, 'M09', 32)
        m10_tier_l = 3 if self.ft_swept_t3_lo else 2
        m10_tier_s = 3 if self.ft_swept_t3_hi else 2
        if s10:
            self.bid(True, s10, 'M10', m10_tier_l * 10 + 1)
        if s15:
            self.bid(True, True, 'M15', 21)
        if s33 and rt_ok:
            self.bid(True, True, 'M33', 32)
        if s36 and pb_ok_l:
            self.bid(True, True, 'M36', 32)
        if s37:
            self.bid(True, True, 'M37', 43)
        if s01 and arr_ok_bear:
            self.bid(False, True, 'M01', 21)
        if s02b and arr_ok_bear:
            self.bid(False, True, 'M02', 21)
        if s05b:
            self.bid(False, True, 'M05', 21)
        if s08b and arr_ok_bear and pb_ok_s and rt_ok:
            self.bid(False, True, 'M08', 21)
        if s09b and arr_ok_bear:
            self.bid(False, True, 'M09', 32)
        if s10b:
            self.bid(False, s10b, 'M10', m10_tier_s * 10 + 1)
        if s15b:
            self.bid(False, True, 'M15', 21)
        if s33b and rt_ok:
            self.bid(False, True, 'M33', 32)
        if s36b and pb_ok_s:
            self.bid(False, True, 'M36', 32)
        if s37b:
            self.bid(False, True, 'M37', 43)
        react_bull = zone_ok_bull or self.ft_at_bull_fvg or (poi_conf_l and self.poi_fvg_l)
        react_bear = zone_ok_bear or self.ft_at_bear_fvg or (poi_conf_s and self.poi_fvg_s)
        react_bull_f = zone_ok_bull or at_bull_fvg_f or (poi_conf_l and self.poi_fvg_l)
        react_bear_f = zone_ok_bear or at_bear_fvg_f or (poi_conf_s and self.poi_fvg_s)
        s39 = eon and zone_ok_bull and zb.kind == 'RCB' and trig_bull
        s39b = eon and zone_ok_bear and zs.kind == 'RCB' and trig_bear
        s40 = eon and zone_ok_bull and zb.kind == 'RJB' and trig_bull
        s40b = eon and zone_ok_bear and zs.kind == 'RJB' and trig_bear
        s41 = eon and self.armed(1, self.m41_dir, self.m41_bar, arm_bars) and react_bull_f and trig_bull
        s41b = eon and self.armed(-1, self.m41_dir, self.m41_bar, arm_bars) and react_bear_f and trig_bear
        s42 = eon and zone_ok_bull and zb.kind == 'OB' and zb.dep_strong and zb.fifty and zb.arr == 1 and trig_bull
        s42b = eon and zone_ok_bear and zs.kind == 'OB' and zs.dep_strong and zs.fifty and zs.arr == 1 and trig_bear
        s45 = eon and self.armed_sw(1, self.m45_dir, self.m45_bar, arm_bars) and zone_ok_bull and (zb.kind == 'BRK' or zb.kind == 'OB') and trig_bull
        s45b = eon and self.armed_sw(-1, self.m45_dir, self.m45_bar, arm_bars) and zone_ok_bear and (zs.kind == 'BRK' or zs.kind == 'OB') and trig_bear
        m45_strong = abs(self.m45_dir) == 2
        s46 = eon and self.armed(1, self.m46_dir, self.m46_bar, arm_bars) and react_bull and (trig_bull or (imm_mode and harami))
        s46b = eon and self.armed(-1, self.m46_dir, self.m46_bar, arm_bars) and react_bear and (trig_bear or (imm_mode and harami))
        s51 = eon and bull_trend and self.last_dep_strong and bi - self.last_bos_bar <= 40 and zone_ok_bull and trig_bull
        s51b = eon and bear_trend and self.last_dep_strong and bi - self.last_bos_bar <= 40 and zone_ok_bear and trig_bear
        s54 = eon and self.m54_stage == 3 and zone_ok_bull and trig_bull and (abs(zb.bottom - self.m54_zb) <= atr or zb.dep_strong)
        s54b = eon and self.m54_stage_b == 3 and zone_ok_bear and trig_bear and (abs(zs.top - self.m54_zs) <= atr or zs.dep_strong)
        if s54:
            self.m54_stage = 0
        if s54b:
            self.m54_stage_b = 0
        m39_rank_l = 43 if (self.choch_real and self.swept_low_bar >= 0 and self.qm_bull_at >= self.swept_low_bar and self.qm_bull_at - self.swept_low_bar <= 10) else 31
        m39_rank_s = 43 if (self.choch_real and self.swept_high_bar >= 0 and self.qm_bear_at >= self.swept_high_bar and self.qm_bear_at - self.swept_high_bar <= 10) else 31
        if s39:
            self.bid(True, s39 and arr_ok_bull, 'M39', m39_rank_l)
        if s40:
            self.bid(True, True, 'M40', 21)
        if s41:
            self.bid(True, True, 'M41', 43)
        if s42:
            self.bid(True, s42, 'M42', 43)
        if s45:
            self.bid(True, s45, 'M45', (4 if m45_strong else 3) * 10 + 3)
        if s46:
            self.bid(True, True, 'M46', 32)
        if s51 and pb_ok_l:
            self.bid(True, True, 'M51', 32)
        if s54:
            self.bid(True, True, 'M54', 43)
        if s39b:
            self.bid(False, s39b and arr_ok_bear, 'M39', m39_rank_s)
        if s40b:
            self.bid(False, True, 'M40', 21)
        if s41b:
            self.bid(False, True, 'M41', 43)
        if s42b:
            self.bid(False, s42b, 'M42', 43)
        if s45b:
            self.bid(False, s45b, 'M45', (4 if m45_strong else 3) * 10 + 3)
        if s46b:
            self.bid(False, True, 'M46', 32)
        if s51b and pb_ok_s:
            self.bid(False, True, 'M51', 32)
        if s54b:
            self.bid(False, True, 'M54', 43)
        if self.st_swing_high and (not isnan(self.prev_high)) and abs(self.cur_high - self.prev_high) <= atr * dt_tol and self.cur_low_idx > self.prev_high_idx:
            self.dt_dir = -1
            self.dt_bar = bi
            self.dt_neck = self.cur_low
        if self.st_swing_low and (not isnan(self.prev_low)) and abs(self.cur_low - self.prev_low) <= atr * dt_tol and self.cur_high_idx > self.prev_low_idx:
            self.dt_dir = 1
            self.dt_bar = bi
            self.dt_neck = self.cur_high
        if self.dt_dir != 0 and bi - self.dt_bar > arm_bars * 2:
            self.dt_dir = 0
        if fake_break or (break_ago == 2 and (not isnan(self.break_lvl)) and ((self.break_dir == 1 and c < self.break_lvl) or (self.break_dir == -1 and c > self.break_lvl))):
            self.m62_dir = -self.break_dir
            self.m62_bar = bi
            self.m62_lvl = self.break_lvl
        tap_m62 = self.m62_dir != 0 and bi - self.m62_bar >= 1 and bi - self.m62_bar <= arm_bars and abs(c - self.m62_lvl) <= tlz
        if self.ft_htf_sweep_dn and self.st_bull_choch:
            self.m68_dir = 1
            self.m68_bar = bi
        if self.ft_htf_sweep_up and self.st_bear_choch:
            self.m68_dir = -1
            self.m68_bar = bi
        if ifc_bull and (at_bull_zone or self.ft_swept_low):
            self.ifc_dir = 1
            self.ifc_bar = bi
            self.ifc_hi = h
            self.ifc_lo = l
        if ifc_bear and (at_bear_zone or self.ft_swept_high):
            self.ifc_dir = -1
            self.ifc_bar = bi
            self.ifc_hi = h
            self.ifc_lo = l
        if self.ifc_dir != 0 and (bi - self.ifc_bar > 10 or (self.ifc_dir == 1 and c < self.ifc_lo) or (self.ifc_dir == -1 and c > self.ifc_hi)):
            self.ifc_dir = 0
        if break_up or break_dn:
            self.m72_cnt = 0
            self.m72_wick = 0
            self.m72_dir = 1 if break_up else -1
        if self.m72_dir != 0 and break_ago >= 1 and not isnan(self.break_lvl):
            in_band = (c >= self.break_lvl and c <= self.break_lvl + atr * cons_max) if self.m72_dir == 1 else (c <= self.break_lvl and c >= self.break_lvl - atr * cons_max)
            if in_band:
                self.m72_cnt += 1
                self.m72_wick += 1 if ((self.m72_dir == 1 and up_r >= 0.4) or (self.m72_dir == -1 and dn_r >= 0.4)) else 0
            elif (self.m72_dir == 1 and c > self.break_lvl + atr * cons_max) or (self.m72_dir == -1 and c < self.break_lvl - atr * cons_max):
                self.m72_dir = 0
        consol_ok = self.m72_dir != 0 and self.m72_cnt >= cons_min and self.m72_wick * 2 >= self.m72_cnt
        s58b = eon and self.dt_dir == -1 and (not isnan(self.dt_neck)) and c < self.dt_neck and c1 >= self.dt_neck
        s58 = eon and self.dt_dir == 1 and (not isnan(self.dt_neck)) and c > self.dt_neck and c1 <= self.dt_neck
        s62 = eon and tap_m62 and self.m62_dir == 1 and rev_bull
        s62b = eon and tap_m62 and self.m62_dir == -1 and rev_bear
        s68 = eon and self.armed(1, self.m68_dir, self.m68_bar, arm_bars) and react_bull and trig_bull
        s68b = eon and self.armed(-1, self.m68_dir, self.m68_bar, arm_bars) and react_bear and trig_bear
        s69 = eon and self.ifc_dir == 1 and bi - self.ifc_bar >= 1 and c > self.ifc_hi
        s69b = eon and self.ifc_dir == -1 and bi - self.ifc_bar >= 1 and c < self.ifc_lo
        s70 = eon and zone_ok_bull and zb.kind == 'QM' and trig_bull
        s70b = eon and zone_ok_bear and zs.kind == 'QM' and trig_bear
        s72b = eon and consol_ok and self.m72_dir == 1 and c < self.break_lvl and is_bear and body_r >= 0.6
        s72 = eon and consol_ok and self.m72_dir == -1 and c > self.break_lvl and is_bull and body_r >= 0.6
        if s69 or s69b:
            self.ifc_dir = 0
        if s72 or s72b:
            self.m72_dir = 0
        if s58 or s58b:
            self.dt_dir = 0
        if s62 or s62b:
            self.m62_dir = 0
        s73 = eon and zb.prop and self.ft_at_demand and zb.fifty and trig_bull
        s73b = eon and zs.prop and self.ft_at_supply and zs.fifty and trig_bear
        if s58:
            self.bid(True, True, 'M58', 21)
        if s62:
            self.bid(True, True, 'M62', 21)
        if s68:
            self.bid(True, True, 'M68', 43)
        if s69:
            self.bid(True, True, 'M69', 21)
        if s70:
            self.bid(True, True, 'M70', 22)
        if s72:
            self.bid(True, True, 'M72', 21)
        if s73:
            self.bid(True, True, 'M73', 33)
        if m74_up:
            self.bid(True, True, 'M74', m74_t * 10 + 2)
        if s58b:
            self.bid(False, True, 'M58', 21)
        if s62b:
            self.bid(False, True, 'M62', 21)
        if s68b:
            self.bid(False, True, 'M68', 43)
        if s69b:
            self.bid(False, True, 'M69', 21)
        if s70b:
            self.bid(False, True, 'M70', 22)
        if s72b:
            self.bid(False, True, 'M72', 21)
        if s73b:
            self.bid(False, True, 'M73', 33)
        if m74_dn:
            self.bid(False, True, 'M74', m74_t * 10 + 2)
        sig_l = self.no_sig
        sig_s = self.no_sig
        rej_l = 0
        rej_s = 0
        cont_l = self.is_cont(self.bl_n)
        cont_s = self.is_cont(self.bs_n)
        pd_blk_l = pd_cont and ((pd_in and (not self.ft_pd_beyond) and self.ft_pd_pct > pd_deep) or ((not isnan(self.ft_htf_pd_pct)) and self.ft_htf_pd_pct > pd_deep and self.ft_in_premium))
        pd_blk_s = pd_cont and ((pd_in and (not self.ft_pd_beyond) and self.ft_pd_pct < 1.0 - pd_deep) or ((not isnan(self.ft_htf_pd_pct)) and self.ft_htf_pd_pct < 1.0 - pd_deep and self.ft_in_discount))
        htf_ctr_l = self.ft_htf_bias == 'BEAR'
        htf_ctr_s = self.ft_htf_bias == 'BULL'
        g_blk_l = self.ft_gate_up == 1 and cont_l and (htf_ctr_l or not ltf_pb)
        g_blk_s = self.ft_gate_dn == 1 and cont_s and (htf_ctr_s or not ltf_pb)
        if self.bl_n == '':
            rej_l = 1
        elif self.ft_gate_up == 0 or g_blk_l or (pd_blk_l and cont_l):
            rej_l = 2
        elif not self.ft_sb_sess_ok:
            rej_l = 3
        if rej_l == 0:
            is_m74_l = self.bl_n == 'M74'
            sig_l = self.f_sig(self.st_trend if is_m74_l else gate_tr, self.bl_n, int(self.bl_s / 10), True, atr, entry_mode, sl_buf, max_sl, fixed_r, fixed_rm, min_rr, max_rr, rr_real, tp_path, entry_px, min_risk_t, min_risk_a, m74_x if is_m74_l else set_lo_l, m74_px if is_m74_l else math.nan, kl_min, sweep_ext_ok, ltf_pb, pd_on, pd_deep, ny_open_on, ssn_score, tick)
            if sig_l.name == '':
                rej_l = 4
            if self.ft_gate_up == 1:
                sig_l.score -= 1
            if is_m74_l:
                sig_l.score += (2 if self.ft_pd_pct > pd_deep else (1 if self.ft_pd_pct >= 0.5 else 0)) + (1 if (self.ft_gate_up == 1 and not htf_ctr_l) else 0) + (0 if isnan(m74_f) else 1)
            if not (zb.kind != '' or self.ft_at_bull_fvg or at_tl_sup):
                sig_l.score -= 1
            if sig_l.score < min_score:
                if rej_l == 0:
                    rej_l = 5
                sig_l = self.no_sig
        if self.bs_n == '':
            rej_s = 1
        elif self.ft_gate_dn == 0 or g_blk_s or (pd_blk_s and cont_s):
            rej_s = 2
        elif not self.ft_sb_sess_ok:
            rej_s = 3
        if rej_s == 0:
            is_m74_s = self.bs_n == 'M74'
            sig_s = self.f_sig(self.st_trend if is_m74_s else gate_tr, self.bs_n, int(self.bs_s / 10), False, atr, entry_mode, sl_buf, max_sl, fixed_r, fixed_rm, min_rr, max_rr, rr_real, tp_path, entry_px, min_risk_t, min_risk_a, m74_x if is_m74_s else set_hi_s, m74_px if is_m74_s else math.nan, kl_min, sweep_ext_ok, ltf_pb, pd_on, pd_deep, ny_open_on, ssn_score, tick)
            if sig_s.name == '':
                rej_s = 4
            if self.ft_gate_dn == 1:
                sig_s.score -= 1
            if is_m74_s:
                sig_s.score += (2 if self.ft_pd_pct < 1.0 - pd_deep else (1 if self.ft_pd_pct <= 0.5 else 0)) + (1 if (self.ft_gate_dn == 1 and not htf_ctr_s) else 0) + (0 if isnan(m74_f) else 1)
            if not (zs.kind != '' or self.ft_at_bear_fvg or at_tl_res):
                sig_s.score -= 1
            if sig_s.score < min_score:
                if rej_s == 0:
                    rej_s = 5
                sig_s = self.no_sig
        ok_l = sig_l.name != ''
        ok_s = sig_s.name != ''
        if ok_l and ok_s:
            if sig_l.score >= sig_s.score:
                sig_s = self.no_sig
                ok_s = False
                rej_s = 6
            else:
                sig_l = self.no_sig
                ok_l = False
                rej_l = 6
        gap_ok = bi - self.sig_bar >= sig_gap
        if ok_l and (not gap_ok) and not (self.sig_dir == -1 and sig_l.score >= self.sig_score + 2):
            sig_l = self.no_sig
            ok_l = False
            rej_l = 7
        if ok_s and (not gap_ok) and not (self.sig_dir == 1 and sig_s.score >= self.sig_score + 2):
            sig_s = self.no_sig
            ok_s = False
            rej_s = 7
        ident_l = self.f_ident(sig_l) if ok_l else ''
        ident_s = self.f_ident(sig_s) if ok_s else ''
        ident_expired = bi - self.last_ident_bar >= id_bars
        if ok_l and (not ident_expired) and ident_l == self.last_ident:
            sig_l = self.no_sig
            ok_l = False
            rej_l = 8
        if ok_s and (not ident_expired) and ident_s == self.last_ident:
            sig_s = self.no_sig
            ok_s = False
            rej_s = 8
        ret_mode = entry_px == 'RETRACE'
        ret_now = ret_mode or (auto_ret > 0 and rng >= atr * auto_ret)
        mn_r = max(tick * float(min_risk_t), atr * min_risk_a)
        fill_l = False
        fill_s = False
        stp_l = False
        stp_s = False
        if self.ret_l_on:
            if bi - self.ret_bar_l > (m74_bars if self.ret_name_l == 'M74' else ret_bars):
                self.ret_l_on = False
                self.ret_done(self.ret_lb_l, '⌛ ' + self.ret_name_l + ' LONG expired')
            elif l <= self.ret_l.sl:
                stp_l = True
                self.ret_l_on = False
                self.ret_done(self.ret_lb_l, '⏳ ' + self.ret_name_l + ' LONG → ✖ SL')
            elif l <= self.ret_l.entry and not ok_l:
                self.ret_done(self.ret_lb_l, '⏳ ' + self.ret_name_l + ' LONG → filled')
                sig_l = self.ret_l
                ok_l = True
                fill_l = True
                rej_l = 0
                ident_l = self.f_ident(sig_l)
                self.ret_l_on = False
        if self.ret_s_on:
            if bi - self.ret_bar_s > (m74_bars if self.ret_name_s == 'M74' else ret_bars):
                self.ret_s_on = False
                self.ret_done(self.ret_lb_s, '⌛ ' + self.ret_name_s + ' SHORT expired')
            elif h >= self.ret_s.sl:
                stp_s = True
                self.ret_s_on = False
                self.ret_done(self.ret_lb_s, '⏳ ' + self.ret_name_s + ' SHORT → ✖ SL')
            elif h >= self.ret_s.entry and not ok_s:
                self.ret_done(self.ret_lb_s, '⏳ ' + self.ret_name_s + ' SHORT → filled')
                sig_s = self.ret_s
                ok_s = True
                fill_s = True
                rej_s = 0
                ident_s = self.f_ident(sig_s)
                self.ret_s_on = False
        if (ret_now or sig_l.name == 'M74') and ok_l and not fill_l:
            px_l = sig_l.entry if sig_l.name == 'M74' else (l if self.ft_new_bull_fvg else (set_lo_l + h) * 0.5)
            rk_l = px_l - sig_l.sl
            if (px_l < sig_l.entry or sig_l.name == 'M74') and rk_l > 0:
                rk_l = max(rk_l, mn_r)
                sig_l.sl = px_l - rk_l
                sig_l.entry = px_l
                sig_l.rr = abs(sig_l.tp1 - px_l) / rk_l
                if self.ret_l_on:
                    self.ret_done(self.ret_lb_l, '⌛ ' + self.ret_name_l + ' LONG replaced')
                self.ret_l = sig_l
                self.ret_l_on = True
                self.ret_bar_l = bi
                self.ret_px_l = px_l
                self.ret_name_l = sig_l.name
                sig_l = self.no_sig
                ok_l = False
                rej_l = 9
        if (ret_now or sig_s.name == 'M74') and ok_s and not fill_s:
            px_s = sig_s.entry if sig_s.name == 'M74' else (h if self.ft_new_bear_fvg else (set_hi_s + l) * 0.5)
            rk_s = sig_s.sl - px_s
            if (px_s > sig_s.entry or sig_s.name == 'M74') and rk_s > 0:
                rk_s = max(rk_s, mn_r)
                sig_s.sl = px_s + rk_s
                sig_s.entry = px_s
                sig_s.rr = abs(sig_s.tp1 - px_s) / rk_s
                if self.ret_s_on:
                    self.ret_done(self.ret_lb_s, '⌛ ' + self.ret_name_s + ' SHORT replaced')
                self.ret_s = sig_s
                self.ret_s_on = True
                self.ret_bar_s = bi
                self.ret_px_s = px_s
                self.ret_name_s = sig_s.name
                sig_s = self.no_sig
                ok_s = False
                rej_s = 9
        arm_l = rej_l == 9
        arm_s = rej_s == 9
        if ok_l or ok_s:
            self.sig_bar = bi
            self.sig_dir = 1 if ok_l else -1
            self.sig_score = sig_l.score if ok_l else sig_s.score
            self.last_ident = ident_l if ok_l else ident_s
            self.last_ident_bar = bi
        if trade_ln:
            if sig_l.name != '':
                self.trade_lines(sig_l, trade_bars, t)
            if sig_s.name != '':
                self.trade_lines(sig_s, trade_bars, t)
        has_l = sig_l.name != '' and sig_l.side == 1
        has_s = sig_s.name != '' and sig_s.side == -1
        if d_sig and (has_l or arm_l or stp_l):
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
        self.sig_l = sig_l
        self.sig_s = sig_s
        self.has_l = has_l
        self.has_s = has_s
        self.eng_bi = bi
        self.eng_close = c
        if self.is_last_bar:
            self.live_draw(d_panel, dash_pos, dash_w, dash_h, dash_x, dash_y, dash_font, grade_ap, grade_a, entry_confirm, kl_min)
        return plot.Background(color.TRANSPARENT)

    def ny_off(self, ts: float) -> int:
        if ts < self.dst_y0 or ts >= self.dst_y1:
            y = datetime.utcfromtimestamp(ts).year
            self.dst_y0 = datetime(y, 1, 1).timestamp()
            self.dst_y1 = datetime(y + 1, 1, 1).timestamp()
            m1 = datetime(y, 3, 1)
            fs_m = 1 + (6 - m1.weekday()) % 7
            self.dst_s = datetime(y, 3, fs_m + 7, 7, 0, 0).timestamp()
            n1 = datetime(y, 11, 1)
            fs_n = 1 + (6 - n1.weekday()) % 7
            self.dst_e = datetime(y, 11, fs_n, 6, 0, 0).timestamp()
        if ts >= self.dst_s and ts < self.dst_e:
            return -4
        return -5

    def bt(self, idx: int) -> float:
        off = self.bar_index - idx
        if off < 0:
            off = 0
        if off <= 515:
            return self.time[off]
        return self.time[0] - float(off) * self.tf_sec

    def hh_n(self, n: int, start: int) -> float:
        v = self.high[start]
        nn = min(n, self.bar_index + 1 - start)
        for k in range(start + 1, start + nn):
            v = max(v, self.high[k])
        return v

    def ll_n(self, n: int, start: int) -> float:
        v = self.low[start]
        nn = min(n, self.bar_index + 1 - start)
        for k in range(start + 1, start + nn):
            v = min(v, self.low[k])
        return v

    def zs_clear(self, z: ZS) -> None:
        z.kind = ''
        z.touches = 0
        z.sweep_req = False
        z.fifty = False
        z.idm = False
        z.hp = False
        z.kl = 0
        z.flipped = False
        z.near_swept = False
        z.dep_strong = False
        z.top = math.nan
        z.bottom = math.nan
        z.prop = False
        z.arr = 0
        z.arr_mix = 0.0
        z.pend = False
        z.sw = 0

    def zs_copy(self, d: ZS, z: ZS) -> None:
        d.kind = z.kind
        d.touches = z.touches
        d.sweep_req = z.sweep_req
        d.fifty = z.fifty
        d.idm = z.idm
        d.hp = z.hp
        d.kl = z.kl
        d.flipped = z.flipped
        d.near_swept = z.near_swept
        d.dep_strong = z.dep_strong
        d.top = z.top
        d.bottom = z.bottom
        d.prop = z.prop
        d.arr = z.arr
        d.arr_mix = z.arr_mix
        d.pend = z.pend
        d.sw = z.sw

    def reset_bar(self) -> None:
        self.st_swing_high = False
        self.st_swing_low = False
        self.st_bull_bos = False
        self.st_bear_bos = False
        self.st_bull_choch = False
        self.st_bear_choch = False
        self.st_int_bull = False
        self.st_int_bear = False
        self.st_weak_bull = False
        self.st_weak_bear = False
        self.st_cisd_bull = False
        self.st_cisd_bear = False
        self.st_ch_lvl = math.nan
        self.st_ch_idx = 0
        self.ft_new_bull_fvg = False
        self.ft_new_bear_fvg = False
        self.ft_swept_high = False
        self.ft_swept_low = False
        self.ft_swept_high_q = False
        self.ft_swept_low_q = False
        self.ft_run_up = False
        self.ft_run_dn = False
        self.ft_swept_major = False
        self.ft_run_major = False
        self.ft_swept_kind_hi = ''
        self.ft_swept_kind_lo = ''
        self.ft_swept_base_hi = ''
        self.ft_swept_base_lo = ''
        self.ft_swept_t3_hi = False
        self.ft_swept_t3_lo = False
        self.ft_swept_price = math.nan
        self.ft_swept_price_hi = math.nan
        self.ft_swept_price_lo = math.nan
        self.ft_swept_ext_hi = math.nan
        self.ft_swept_ext_lo = math.nan
        self.ft_run_price = math.nan
        self.ft_bsl_above = 0
        self.ft_ssl_below = 0
        self.ft_at_demand = False
        self.ft_at_supply = False
        self.zs_clear(self.ft_zb)
        self.zs_clear(self.ft_zs)
        self.ft_evt_up = ''
        self.ft_evt_dn = ''
        self.ft_gate_up = 2
        self.ft_gate_dn = 2
        self.ft_htf_rej_bull = False
        self.ft_htf_rej_bear = False
        self.ft_at_bull_fvg = False
        self.ft_at_bear_fvg = False
        self.ft_pd_pct = 0.5
        self.ft_in_discount = False
        self.ft_in_premium = False
        self.ft_pd_beyond = False

    def f_fvg(self, aV: float, fvg_min: float, fvg_mode: str, max_fvg: int, fvg_age: int) -> None:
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
                hit = (l <= lvl) if g.is_bull else (h >= lvl)
                if hit:
                    g.mitigated = True
                    g.mit_idx = bi
            if g.mitigated and bi - g.mit_idx > fvg_age:
                self.fvgs.pop(i)
        while len(self.fvgs) > max_fvg:
            self.fvgs.pop(0)

    def fvg_push(self, g: Fvg) -> None:
        self.fvgs.append(g)

    def fvg_near(self, is_bull: bool, from_idx: int, to_idx: int) -> float:
        for g in self.fvgs:
            if g.is_bull == is_bull and g.idx >= from_idx and g.idx <= to_idx:
                return g.bottom if is_bull else g.top
        return math.nan

    def leg_fvg(self, is_long: bool, from_idx: int, pxv: float) -> float:
        best = math.nan
        for g in self.fvgs:
            if g.mitigated or g.is_bull != is_long or g.idx < from_idx:
                continue
            ce = (g.top + g.bottom) * 0.5
            if (is_long and ce < pxv and (isnan(best) or ce > best)) or ((not is_long) and ce > pxv and (isnan(best) or ce < best)):
                best = ce
        return best

    def leg_origin(self, is_bull: bool, from_idx: int) -> None:
        bi = self.bar_index
        span = min(max(bi - from_idx, 1), 490)
        span = min(span, bi)
        best_off = 1
        best_val = self.low[1] if is_bull else self.high[1]
        if span >= 2:
            for k in range(2, span + 1):
                v = self.low[k] if is_bull else self.high[k]
                if (is_bull and v < best_val) or ((not is_bull) and v > best_val):
                    best_val = v
                    best_off = k
        self.lo_idx = bi - best_off
        self.lo_px = best_val

    def leg_ext(self, is_hi: bool, from_idx: int) -> float:
        bi = self.bar_index
        span = min(max(bi - from_idx, 0), 490)
        span = min(span, bi)
        v = self.high[0] if is_hi else self.low[0]
        if span > 0:
            for k in range(1, span + 1):
                v = max(v, self.high[k]) if is_hi else min(v, self.low[k])
        return v

    def move_strength(self, from_bar: int, to_bar: int, aV: float, is_bull: bool, max_move: int, min_fvg_str: int, body_eff: float, mix_max: float, speed_min: float) -> None:
        bi = self.bar_index
        self.ms_strong = False
        self.ms_fvg = 0
        self.ms_body_eff = 0.0
        self.ms_mixed = 0.0
        self.ms_avg_body = 0.0
        fb = max(max(from_bar, to_bar - max_move + 1), 0)
        fb = max(fb, bi - 499)
        cnt = to_bar - fb + 1
        if cnt > 0 and aV > 0:
            body_sum = 0.0
            range_sum = 0.0
            flips = 0
            prev_bull = False
            for b in range(fb, to_bar + 1):
                off = bi - b
                if off >= 0 and off < 500:
                    body_sum += abs(self.close[off] - self.open[off])
                    range_sum += self.high[off] - self.low[off]
                    is_b = self.close[off] > self.open[off]
                    if b > fb and is_b != prev_bull:
                        flips += 1
                    prev_bull = is_b
            fc = 0
            for g in self.fvgs:
                if g.is_bull == is_bull and g.idx >= fb and g.idx <= to_bar and not g.mitigated:
                    fc += 1
            self.ms_fvg = fc
            self.ms_avg_body = body_sum / float(cnt)
            self.ms_body_eff = body_sum / range_sum if range_sum > 0 else 0.0
            self.ms_mixed = float(flips) / float(cnt - 1) if cnt > 1 else 0.0
            off_to = min(max(bi - to_bar, 0), 499)
            off_from = min(max(bi - fb, 0), 499)
            net_move = abs(self.close[off_to] - self.open[off_from])
            speed = net_move / float(cnt) / aV
            self.ms_strong = fc >= min_fvg_str and self.ms_body_eff >= body_eff and self.ms_mixed <= mix_max and speed >= speed_min

    def f_pend(self, d: int, kind: int, lvl: float, from_idx: int) -> None:
        self.st_pend_dir = d
        self.st_pend_kind = kind
        self.st_pend_bar = self.bar_index
        self.st_pend_lvl = lvl
        self.st_pend_from = from_idx

    def f_structure(self, sw_h: float, sw_l: float, disp_ok: bool, d_dist: float, pend_bars: int, fail_max: int, swing_len: int, range_bars: int, fail_bars: int, cisd_sweep: bool, arm_bars: int) -> None:
        bi = self.bar_index
        o = self.open[0]
        h = self.high[0]
        l = self.low[0]
        c = self.close[0]
        p_idx = bi - swing_len
        if not isnan(sw_h):
            self.st_swing_high = True
            self.hi_type = '' if isnan(self.cur_high) else ('HH' if sw_h > self.cur_high else 'LH')
        if not isnan(sw_l):
            self.st_swing_low = True
            self.lo_type = '' if isnan(self.cur_low) else ('LL' if sw_l < self.cur_low else 'HL')
        if self.st_brk_dir != 0 and bi - self.st_brk_bar >= 1:
            if bi - self.st_brk_bar <= fail_bars:
                if (self.st_brk_dir == 1 and c < self.st_brk_lvl) or (self.st_brk_dir == -1 and c > self.st_brk_lvl):
                    self.st_fail += 1
                    self.st_brk_dir = 0
                    if self.st_fail >= fail_max:
                        self.trend = 'RANGE'
            else:
                self.st_brk_dir = 0
                self.st_fail = 0
        brk_up = (not isnan(self.cur_high)) and (not self.hi_broken) and c > self.cur_high
        brk_dn = (not isnan(self.cur_low)) and (not self.lo_broken) and c < self.cur_low
        if brk_up and brk_dn:
            if (c - self.cur_high) >= (self.cur_low - c):
                brk_dn = False
            else:
                brk_up = False
        if brk_up:
            self.hi_broken = True
        if brk_dn:
            self.lo_broken = True
        prom_up = False
        prom_dn = False
        if self.st_pend_dir != 0:
            if bi - self.st_pend_bar > pend_bars:
                self.st_pend_dir = 0
            elif self.st_pend_dir == 1 and c > self.st_pend_lvl:
                prom_up = True
                if self.st_pend_kind == 2:
                    self.st_bull_choch = True
                    self.st_ch_lvl = self.st_pend_lvl
                    self.st_ch_idx = self.st_pend_from
                else:
                    self.st_bull_bos = True
                self.st_pend_dir = 0
            elif self.st_pend_dir == -1 and c < self.st_pend_lvl:
                prom_dn = True
                if self.st_pend_kind == 2:
                    self.st_bear_choch = True
                    self.st_ch_lvl = self.st_pend_lvl
                    self.st_ch_idx = self.st_pend_from
                else:
                    self.st_bear_bos = True
                self.st_pend_dir = 0
        ch_up_maj = self.trend == 'BEARISH' and (not isnan(self.major_high)) and c > self.major_high
        ch_dn_maj = self.trend == 'BULLISH' and (not isnan(self.major_low)) and c < self.major_low
        ch_up = ch_up_maj or (self.trend == 'BEARISH' and brk_up and self.lo_type == 'HL')
        ch_dn = ch_dn_maj or (self.trend == 'BULLISH' and brk_dn and self.hi_type == 'LH')
        ch_up_lvl = self.major_high if ch_up_maj else self.cur_high
        ch_up_idx = self.major_high_idx if ch_up_maj else self.cur_high_idx
        ch_dn_lvl = self.major_low if ch_dn_maj else self.cur_low
        ch_dn_idx = self.major_low_idx if ch_dn_maj else self.cur_low_idx
        d_brk_up = disp_ok or ((not isnan(self.cur_high)) and c - self.cur_high >= d_dist)
        d_ch_up = disp_ok or ((not isnan(self.major_high)) and c - self.major_high >= d_dist) or d_brk_up
        d_brk_dn = disp_ok or ((not isnan(self.cur_low)) and self.cur_low - c >= d_dist)
        d_ch_dn = disp_ok or ((not isnan(self.major_low)) and self.major_low - c >= d_dist) or d_brk_dn
        evt_any = self.st_bull_bos or self.st_bear_bos or self.st_bull_choch or self.st_bear_choch
        if (brk_up or ch_up) and not evt_any:
            if ch_up:
                if d_ch_up:
                    self.st_bull_choch = True
                    self.st_ch_lvl = ch_up_lvl
                    self.st_ch_idx = ch_up_idx
                else:
                    self.st_weak_bull = True
                    self.f_pend(1, 2, ch_up_lvl, ch_up_idx)
            elif self.trend == 'BEARISH':
                self.st_int_bull = True
            elif d_brk_up:
                self.st_bull_bos = True
            else:
                self.st_weak_bull = True
                self.f_pend(1, 1, self.cur_high, self.cur_high_idx)
        evt_any = self.st_bull_bos or self.st_bear_bos or self.st_bull_choch or self.st_bear_choch
        if (brk_dn or ch_dn) and (not evt_any) and (not self.st_weak_bull) and not self.st_int_bull:
            if ch_dn:
                if d_ch_dn:
                    self.st_bear_choch = True
                    self.st_ch_lvl = ch_dn_lvl
                    self.st_ch_idx = ch_dn_idx
                else:
                    self.st_weak_bear = True
                    self.f_pend(-1, 2, ch_dn_lvl, ch_dn_idx)
            elif self.trend == 'BULLISH':
                self.st_int_bear = True
            elif d_brk_dn:
                self.st_bear_bos = True
            else:
                self.st_weak_bear = True
                self.f_pend(-1, 1, self.cur_low, self.cur_low_idx)
        if self.st_bull_bos or self.st_bull_choch:
            from_i = self.st_pend_from if prom_up else (self.st_ch_idx if self.st_bull_choch else self.cur_high_idx)
            self.leg_origin(True, from_i)
            self.leg_idx = self.lo_idx
            self.major_low = self.lo_px
            self.major_low_idx = self.lo_idx
            self.trend = 'BULLISH'
            self.bars_since_evt = 0
            self.st_fail = 0
            self.st_brk_dir = 1
            self.st_brk_lvl = self.st_ch_lvl if self.st_bull_choch else self.cur_high
            self.st_brk_bar = bi
            if self.st_pend_dir == -1:
                self.st_pend_dir = 0
            if self.st_bull_choch:
                self.hi_broken = True
                self.lo_broken = False
        if self.st_bear_bos or self.st_bear_choch:
            from_j = self.st_pend_from if prom_dn else (self.st_ch_idx if self.st_bear_choch else self.cur_low_idx)
            self.leg_origin(False, from_j)
            self.leg_idx = self.lo_idx
            self.major_high = self.lo_px
            self.major_high_idx = self.lo_idx
            self.trend = 'BEARISH'
            self.bars_since_evt = 0
            self.st_fail = 0
            self.st_brk_dir = -1
            self.st_brk_lvl = self.st_ch_lvl if self.st_bear_choch else self.cur_low
            self.st_brk_bar = bi
            if self.st_pend_dir == 1:
                self.st_pend_dir = 0
            if self.st_bear_choch:
                self.lo_broken = True
                self.hi_broken = False
        if self.st_weak_bull or self.st_int_bull:
            self.leg_origin(True, self.cur_high_idx)
            self.leg_idx = self.lo_idx
            if self.st_weak_bull:
                self.st_brk_dir = 1
                self.st_brk_lvl = self.st_pend_lvl if self.st_pend_dir == 1 else self.cur_high
                self.st_brk_bar = bi
        if self.st_weak_bear or self.st_int_bear:
            self.leg_origin(False, self.cur_low_idx)
            self.leg_idx = self.lo_idx
            if self.st_weak_bear:
                self.st_brk_dir = -1
                self.st_brk_lvl = self.st_pend_lvl if self.st_pend_dir == -1 else self.cur_low
                self.st_brk_bar = bi
        if not (self.st_bull_bos or self.st_bear_bos or self.st_bull_choch or self.st_bear_choch):
            self.bars_since_evt += 1
            if self.bars_since_evt > range_bars:
                self.trend = 'RANGE'
        if not isnan(sw_h):
            self.prev_high = self.cur_high
            self.prev_high_idx = self.cur_high_idx
            self.cur_high = sw_h
            self.cur_high_idx = p_idx
            self.hi_broken = False
        if not isnan(sw_l):
            self.prev_low = self.cur_low
            self.prev_low_idx = self.cur_low_idx
            self.cur_low = sw_l
            self.cur_low_idx = p_idx
            self.lo_broken = False
        if isnan(self.hi_maker_high) or h >= self.hi_maker_high:
            self.hi_maker_high = h
            self.hi_maker_low = l
            self.pb_up_armed = True
        elif self.pb_up_armed and l < self.hi_maker_low:
            self.pb_up_armed = False
        if isnan(self.lo_maker_low) or l <= self.lo_maker_low:
            self.lo_maker_low = l
            self.lo_maker_high = h
            self.pb_dn_armed = True
        elif self.pb_dn_armed and h > self.lo_maker_high:
            self.pb_dn_armed = False
        if self.st_bull_bos or self.st_bear_bos or self.st_bull_choch or self.st_bear_choch:
            self.hi_maker_high = h
            self.hi_maker_low = l
            self.pb_up_armed = True
            self.lo_maker_low = l
            self.lo_maker_high = h
            self.pb_dn_armed = True
        if c > o and not (self.close[1] > self.open[1]):
            self.cisd_up_open = o
        if c < o and not (self.close[1] < self.open[1]):
            self.cisd_dn_open = o
        if h >= self.hi_maker_high and not isnan(self.cisd_up_open):
            self.cisd_up_ref = self.cisd_up_open
            self.cisd_up_used = False
        if l <= self.lo_maker_low and not isnan(self.cisd_dn_open):
            self.cisd_dn_ref = self.cisd_dn_open
            self.cisd_dn_used = False
        sw_ok_up = (not cisd_sweep) or (self.swept_high_bar >= 0 and bi - self.swept_high_bar <= arm_bars)
        sw_ok_dn = (not cisd_sweep) or (self.swept_low_bar >= 0 and bi - self.swept_low_bar <= arm_bars)
        self.st_cisd_bear = (not self.cisd_up_used) and (not isnan(self.cisd_up_ref)) and c < self.cisd_up_ref and sw_ok_up
        self.st_cisd_bull = (not self.cisd_dn_used) and (not isnan(self.cisd_dn_ref)) and c > self.cisd_dn_ref and sw_ok_dn
        if self.st_cisd_bear:
            self.cisd_up_used = True
        if self.st_cisd_bull:
            self.cisd_dn_used = True
        self.st_trend = self.trend

    def lv_resolve(self, i: int, res: str) -> None:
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

    def f_liq(self, aV: float, sw_h: float, sw_l: float, e_hi: float, e_lo: float, n_day: bool, n_week: bool, swing_len: int, eq_tol: float, near_zone: float, touch_tol: float, run_close: float, run_body: float, fail_bars: int, touch_cd: int, ext_lb: int, sweep_ext_ok: bool, max_levels: int) -> None:
        bi = self.bar_index
        h = self.high[0]
        l = self.low[0]
        c = self.close[0]
        o = self.open[0]
        p_idx = bi - swing_len
        rng = h - l
        body_rr = abs(c - o) / rng if rng > 0 else 0.0
        if not isnan(sw_h):
            self.add_level(aV, sw_h, p_idx, True, 'BSL', sw_h >= e_hi, eq_tol)
        if not isnan(sw_l):
            self.add_level(aV, sw_l, p_idx, False, 'SSL', sw_l <= e_lo, eq_tol)
        if n_day and not isnan(self.pdh):
            for i in range(len(self.lv) - 1, -1, -1):
                if (not self.lv[i].done) and (self.lv[i].kind == 'PDH' or self.lv[i].kind == 'PDL'):
                    self.lv_resolve(i, 'EXPIRED')
            self.add_level(aV, self.pdh, bi, True, 'PDH', False, eq_tol)
            self.add_level(aV, self.pdl, bi, False, 'PDL', False, eq_tol)
        if n_week and not isnan(self.pwh):
            for i in range(len(self.lv) - 1, -1, -1):
                if (not self.lv[i].done) and (self.lv[i].kind == 'PWH' or self.lv[i].kind == 'PWL'):
                    self.lv_resolve(i, 'EXPIRED')
            self.add_level(aV, self.pwh, bi, True, 'PWH', False, eq_tol)
            self.add_level(aV, self.pwl, bi, False, 'PWL', False, eq_tol)
        scan_d = aV * near_zone
        for i in range(len(self.lv) - 1, -1, -1):
            L = self.lv[i]
            if L.done:
                if bi - L.last_touch > ext_lb * 4:
                    self.lv_del(i)
                continue
            if L.idx >= bi:
                continue
            tol = aV * touch_tol
            min_go = aV * run_close
            if L.is_high:
                if L.pend > 0:
                    L.wick_x = max(L.wick_x, h)
                    if c < L.price:
                        self.lv_resolve(i, 'SWEEP')
                    else:
                        L.pend -= 1
                        if L.pend == 0:
                            self.lv_resolve(i, 'RUN')
                elif h > L.price:
                    if c <= L.price:
                        self.lv_resolve(i, 'SWEEP')
                    elif body_rr >= run_body and (c - L.price) >= min_go:
                        self.lv_resolve(i, 'RUN')
                    else:
                        L.pend = fail_bars
                        L.wick_x = h
                elif h >= L.price - tol and bi - L.last_touch > touch_cd:
                    L.touches += 1
                    L.last_touch = bi
            else:
                if L.pend > 0:
                    L.wick_x = min(L.wick_x, l)
                    if c > L.price:
                        self.lv_resolve(i, 'SWEEP')
                    else:
                        L.pend -= 1
                        if L.pend == 0:
                            self.lv_resolve(i, 'RUN')
                elif l < L.price:
                    if c >= L.price:
                        self.lv_resolve(i, 'SWEEP')
                    elif body_rr >= run_body and (L.price - c) >= min_go:
                        self.lv_resolve(i, 'RUN')
                    else:
                        L.pend = fail_bars
                        L.wick_x = l
                elif l <= L.price + tol and bi - L.last_touch > touch_cd:
                    L.touches += 1
                    L.last_touch = bi
            if L.touches >= 3 and not L.pooled:
                L.pooled = True
            if L.done:
                if L.result == 'SWEEP':
                    qual = L.pooled or is_t3_kind(L.kind) or (sweep_ext_ok and L.ext)
                    if L.is_high:
                        self.ft_swept_high = True
                        self.ft_swept_ext_hi = max(nz(L.wick_x, h), h)
                        if qual:
                            self.ft_swept_high_q = True
                            self.swept_high_bar = bi
                        self.ft_swept_kind_hi = lvl_text(L)
                        self.ft_swept_base_hi = L.kind
                        self.ft_swept_t3_hi = is_t3_kind(L.kind)
                        self.ft_swept_price_hi = L.price
                    else:
                        self.ft_swept_low = True
                        self.ft_swept_ext_lo = min(nz(L.wick_x, l), l)
                        if qual:
                            self.ft_swept_low_q = True
                            self.swept_low_bar = bi
                        self.ft_swept_kind_lo = lvl_text(L)
                        self.ft_swept_base_lo = L.kind
                        self.ft_swept_t3_lo = is_t3_kind(L.kind)
                        self.ft_swept_price_lo = L.price
                    self.ft_swept_price = L.price
                    self.ft_swept_major = self.ft_swept_major or L.pooled or is_pdpw(L.kind)
                if L.result == 'RUN':
                    if L.is_high:
                        self.ft_run_up = True
                    else:
                        self.ft_run_dn = True
                    self.ft_run_price = L.price
                    self.ft_run_major = self.ft_run_major or L.pooled or L.ext or is_pdpw(L.kind)
            else:
                if L.is_high and L.price > c and L.price - c <= scan_d:
                    self.ft_bsl_above += 1
                if (not L.is_high) and L.price < c and c - L.price <= scan_d:
                    self.ft_ssl_below += 1
        while len(self.lv) > max_levels:
            w_idx = 0
            for j in range(len(self.lv)):
                le = self.lv[j]
                if le.done or ((not le.pooled) and (le.kind == 'BSL' or le.kind == 'SSL')):
                    w_idx = j
                    break
            self.lv_del(w_idx)

    def z_del(self, i: int) -> None:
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

    def z_reset(self, z: Zone) -> None:
        z.idm_lvl = math.nan
        z.idm_swept = False
        z.near_miss = math.nan
        z.near_swept = False
        z.fifty_hit = False

    def hidden_interest(self, top: float, bottom: float, idx: int, kl_left: int) -> bool:
        for z in self.zones:
            if z.idx < idx and z.idx >= idx - kl_left and z.top >= bottom and z.bottom <= top:
                return False
        return True

    def f_zones(self, aV: float, sw_h: float, sw_l: float, swing_len: int, zone_max_h: float, sweep_win: int, rjb_wick: float, rjb_bars: int, qm_bars: int, kl_left: int, kl_min: int, sr_trade: bool, ob_hp_only: bool, rcb_fib: bool, rjb_pend: bool, prop_win: int, prop_imp: float, touch_cd: int, max_zones: int, zone_age: int) -> None:
        bi = self.bar_index
        h = self.high[0]
        l = self.low[0]
        c = self.close[0]
        p_idx = bi - swing_len
        bull_bos = self.st_bull_bos
        bear_bos = self.st_bear_bos
        bull_choch = self.st_bull_choch
        bear_choch = self.st_bear_choch
        mv_strong = self.mv_strong
        mv_fvg = self.mv_fvg
        o_idx_in = self.leg_idx
        sl_ = swing_len
        if not isnan(sw_h):
            self.z_add(aV, 'SR', False, self.high[sl_], max(self.open[sl_], self.close[sl_]), p_idx, zone_max_h)
        if not isnan(sw_l):
            self.z_add(aV, 'SR', True, min(self.open[sl_], self.close[sl_]), self.low[sl_], p_idx, zone_max_h)
        if bull_bos or bear_bos:
            is_bull = bull_bos
            o_idx = o_idx_in
            off = bi - o_idx
            if off >= 1 and off < 490:
                for i in range(len(self.zones)):
                    z = self.zones[i]
                    if z.kind == 'SR' and z.bull == is_bull and z.kl == 0 and z.idx >= o_idx - swing_len and z.idx <= o_idx + swing_len:
                        sc = 1
                        sc += 1 if mv_fvg >= 1 else 0
                        sc += 1 if mv_strong else 0
                        sc += 1 if self.hidden_interest(z.top, z.bottom, o_idx, kl_left) else 0
                        z.kl = sc
                        z.dep_strong = mv_strong
                        break
                if not mv_strong:
                    if is_bull:
                        self.ft_evt_up = 'T5 no-FVG'
                    else:
                        self.ft_evt_dn = 'T5 no-FVG'
                else:
                    ob_off = off
                    ob_t = 'T1'
                    disp_off = -1
                    if ob_off >= 2:
                        k_lo = max(ob_off - swing_len, 1)
                        for k in range(ob_off - 1, k_lo - 1, -1):
                            rk = self.high[k] - self.low[k]
                            body_k = abs(self.close[k] - self.open[k]) / rk if rk > 0 else 0.0
                            col_ok = (self.close[k] > self.open[k]) if is_bull else (self.close[k] < self.open[k])
                            if col_ok and body_k >= 0.5 and rk >= aV * 0.5:
                                disp_off = k
                                break
                    if disp_off > 0:
                        for k2 in range(disp_off + 1, ob_off + 1):
                            opp = (self.close[k2] < self.open[k2]) if is_bull else (self.close[k2] > self.open[k2])
                            if opp:
                                ob_off = k2
                                ob_t = 'T1' if k2 == off else 'T1b'
                                break
                    if self.high[ob_off] <= self.high[ob_off + 1] and self.low[ob_off] >= self.low[ob_off + 1]:
                        ob_off = ob_off + 1
                        ob_t = 'T2'
                    z_top = self.high[ob_off]
                    z_bot = self.low[ob_off]
                    if ob_off >= 1:
                        nb = ob_off - 1
                        small_body = abs(self.close[ob_off] - self.open[ob_off]) < 0.3 * (self.high[ob_off] - self.low[ob_off])
                        engulfs = self.low[nb] <= self.low[ob_off] and self.high[nb] >= self.high[ob_off]
                        if small_body and engulfs:
                            z_top = self.high[ob_off] if is_bull else self.high[nb]
                            z_bot = self.low[nb] if is_bull else self.low[ob_off]
                            ob_t = 'G2'
                    ob_idx = bi - ob_off
                    fvg_lvl = self.fvg_near(is_bull, ob_idx, ob_idx + 3)
                    if isnan(fvg_lvl):
                        if is_bull:
                            self.ft_evt_up = 'T5 no-FVG'
                        else:
                            self.ft_evt_dn = 'T5 no-FVG'
                    else:
                        self_mit = (self.high[ob_off] > fvg_lvl) if is_bull else (self.low[ob_off] < fvg_lvl)
                        if self_mit:
                            if is_bull:
                                self.ft_evt_up = 'T3 invalid'
                            else:
                                self.ft_evt_dn = 'T3 invalid'
                        else:
                            sw = self.swept_low_bar if is_bull else self.swept_high_bar
                            hp_now = sw >= ob_idx - sweep_win and sw <= ob_idx + 2
                            if hp_now or not ob_hp_only:
                                kz = self.z_add(aV, 'OB', is_bull, z_top, z_bot, ob_idx, zone_max_h)
                                zo = self.zones[kz]
                                zo.ob_type = ob_t
                                zo.dep_strong = mv_strong
                                zo.hp = hp_now
        if bull_choch:
            ll_idx = o_idx_in
            off2 = bi - ll_idx
            if off2 >= 1 and off2 < 490 and ll_idx > 0:
                leg_mid = (self.low[off2] + h) * 0.5
                if self.high[off2] <= leg_mid or not rcb_fib:
                    kr = self.z_add(aV, 'RCB', True, self.high[off2], self.low[off2], ll_idx, zone_max_h)
                    self.zones[kr].dep_strong = self.choch_real
            self.qm_bull_pend = True
            self.qm_bull_ll = self.cur_low
            self.qm_bull_at = bi
        if bear_choch:
            hh_idx = o_idx_in
            off3 = bi - hh_idx
            if off3 >= 1 and off3 < 490 and hh_idx > 0:
                leg_mid2 = (self.high[off3] + l) * 0.5
                if self.low[off3] >= leg_mid2 or not rcb_fib:
                    kr2 = self.z_add(aV, 'RCB', False, self.high[off3], self.low[off3], hh_idx, zone_max_h)
                    self.zones[kr2].dep_strong = self.choch_real
            self.qm_bear_pend = True
            self.qm_bear_hh = self.cur_high
            self.qm_bear_at = bi
        if self.qm_bull_pend:
            if bi - self.qm_bull_at > qm_bars or bear_choch:
                self.qm_bull_pend = False
            elif (not isnan(self.qm_bull_ll)) and l < self.qm_bull_ll:
                kq = self.z_add(aV, 'QM', True, self.qm_bull_ll, l, bi, zone_max_h)
                self.zones[kq].dep_strong = self.choch_real
                self.qm_bull_pend = False
        if self.qm_bear_pend:
            if bi - self.qm_bear_at > qm_bars or bull_choch:
                self.qm_bear_pend = False
            elif (not isnan(self.qm_bear_hh)) and h > self.qm_bear_hh:
                kq2 = self.z_add(aV, 'QM', False, h, self.qm_bear_hh, bi, zone_max_h)
                self.zones[kq2].dep_strong = self.choch_real
                self.qm_bear_pend = False
        if bi > 2:
            rr1 = self.high[1] - self.low[1]
            uw1 = (self.high[1] - max(self.open[1], self.close[1])) / rr1 if rr1 > 0 else 0.0
            dw1 = (min(self.open[1], self.close[1]) - self.low[1]) / rr1 if rr1 > 0 else 0.0
            if uw1 >= rjb_wick:
                zbx = max(self.open[1], self.close[1])
                if h < zbx:
                    kj = self.z_add(aV, 'RJB', False, self.high[1], zbx, bi - 1, zone_max_h)
                    self.zones[kj].confirmed = False
                    self.zones[kj].pend_fvg = 2
            if dw1 >= rjb_wick:
                ztx = min(self.open[1], self.close[1])
                if l > ztx:
                    kj2 = self.z_add(aV, 'RJB', True, ztx, self.low[1], bi - 1, zone_max_h)
                    self.zones[kj2].confirmed = False
                    self.zones[kj2].pend_fvg = 2
        best_pri = -1
        best_pri_s = -1
        sw_l_na = isnan(sw_l)
        sw_h_na = isnan(sw_h)
        half_a = 0.5 * aV
        for i in range(len(self.zones) - 1, -1, -1):
            z = self.zones[i]
            changed = False
            if z.broken:
                if bi - z.broken_at > 20:
                    self.z_del(i)
                continue
            if z.idx >= bi:
                continue
            if z.kind == 'RJB' and not z.confirmed:
                if z.pend_fvg > 0:
                    z.pend_fvg -= 1
                    if z.pend_fvg == 0 and isnan(self.fvg_near(z.bull, z.idx - 1, z.idx + 1)):
                        self.z_del(i)
                        continue
                if (z.bull and bull_bos) or ((not z.bull) and bear_bos):
                    z.confirmed = True
                    z.dep_strong = mv_strong
                    changed = True
                elif bi - z.idx > rjb_bars:
                    z.broken = True
                    z.broken_at = bi
                    changed = True
            if not changed:
                busy = True
                if z.bull:
                    busy =(not sw_l_na) or l <= z.top + half_a or ((not z.idm_swept) and l < z.idm_lvl) or ((not z.near_swept) and l < z.near_miss) or (self.ft_new_bull_fvg and z.fifty_hit)
                else:
                    busy = (not sw_h_na) or h >= z.bottom - half_a or ((not z.idm_swept) and h > z.idm_lvl) or ((not z.near_swept) and h > z.near_miss) or (self.ft_new_bear_fvg and z.fifty_hit)
                if not busy:
                    if (not z.tapped) and bi - z.idx > zone_age:
                        self.z_del(i)
                    continue
            mid = (z.top + z.bottom) * 0.5
            touched_now = False
            if z.bull:
                if (not isnan(sw_l)) and sw_l > z.top and (isnan(z.idm_lvl) or sw_l < z.idm_lvl):
                    z.idm_lvl = sw_l
                if (not isnan(z.idm_lvl)) and (not z.idm_swept) and l < z.idm_lvl and l > z.top:
                    z.idm_swept = True
                    changed = True
                if l > z.top and l <= z.top + 0.5 * aV and isnan(z.near_miss):
                    z.near_miss = l
                if (not isnan(z.near_miss)) and (not z.near_swept) and l < z.near_miss and c > z.near_miss:
                    z.near_swept = True
                    changed = True
                if c < z.bottom:
                    if z.kind == 'SR' and not z.flipped:
                        z.bull = False
                        z.flipped = True
                        z.touches = 0
                        z.sweep_req = False
                        self.z_reset(z)
                        changed = True
                        if z.kl >= 4:
                            self.ft_evt_dn = 'FLIP S→R'
                    elif z.kind == 'OB':
                        z.kind = 'BRK'
                        z.bull = False
                        z.touches = 0
                        z.tapped = False
                        z.sweep_req = False
                        self.z_reset(z)
                        changed = True
                        self.ft_evt_dn = 'BRK▼'
                    else:
                        z.broken = True
                        z.broken_at = bi
                        changed = True
                elif l <= z.top:
                    touched_now = True
                    if not z.tapped:
                        z.tapped = True
                        changed = True
                    if l <= mid and not z.fifty_hit:
                        z.fifty_hit = True
                    if bi - z.last_touch > touch_cd and self.low[1] > z.top:
                        z.touches += 1
                        z.last_touch = bi
                        if z.touches >= 2 and not z.sweep_req:
                            z.sweep_req = True
                            changed = True
                            if z.kind == 'OB' or z.kind == 'BRK':
                                self.ft_evt_up = '⚠SWEEP REQ'
                elif z.fifty_hit and z.touches >= 1 and (not z.prop) and self.ft_new_bull_fvg and bi - z.last_touch <= prop_win and l - z.top >= prop_imp * aV and l - z.top <= prop_imp * aV * 3:
                    z.prop = True
                    z.touches = 0
                    z.tapped = False
                    z.sweep_req = False
                    self.z_reset(z)
                    changed = True
                    self.ft_evt_up = 'PROP▲'
            else:
                if (not isnan(sw_h)) and sw_h < z.bottom and (isnan(z.idm_lvl) or sw_h > z.idm_lvl):
                    z.idm_lvl = sw_h
                if (not isnan(z.idm_lvl)) and (not z.idm_swept) and h > z.idm_lvl and h < z.bottom:
                    z.idm_swept = True
                    changed = True
                if h < z.bottom and h >= z.bottom - 0.5 * aV and isnan(z.near_miss):
                    z.near_miss = h
                if (not isnan(z.near_miss)) and (not z.near_swept) and h > z.near_miss and c < z.near_miss:
                    z.near_swept = True
                    changed = True
                if c > z.top:
                    if z.kind == 'SR' and not z.flipped:
                        z.bull = True
                        z.flipped = True
                        z.touches = 0
                        z.sweep_req = False
                        self.z_reset(z)
                        changed = True
                        if z.kl >= 4:
                            self.ft_evt_up = 'FLIP R→S'
                    elif z.kind == 'OB':
                        z.kind = 'BRK'
                        z.bull = True
                        z.touches = 0
                        z.tapped = False
                        z.sweep_req = False
                        self.z_reset(z)
                        changed = True
                        self.ft_evt_up = 'BRK▲'
                    else:
                        z.broken = True
                        z.broken_at = bi
                        changed = True
                elif h >= z.bottom:
                    touched_now = True
                    if not z.tapped:
                        z.tapped = True
                        changed = True
                    if h >= mid and not z.fifty_hit:
                        z.fifty_hit = True
                    if bi - z.last_touch > touch_cd and self.high[1] < z.bottom:
                        z.touches += 1
                        z.last_touch = bi
                        if z.touches >= 2 and not z.sweep_req:
                            z.sweep_req = True
                            changed = True
                            if z.kind == 'OB' or z.kind == 'BRK':
                                self.ft_evt_dn = '⚠SWEEP REQ'
                elif z.fifty_hit and z.touches >= 1 and (not z.prop) and self.ft_new_bear_fvg and bi - z.last_touch <= prop_win and z.bottom - h >= prop_imp * aV and z.bottom - h <= prop_imp * aV * 3:
                    z.prop = True
                    z.touches = 0
                    z.tapped = False
                    z.sweep_req = False
                    self.z_reset(z)
                    changed = True
                    self.ft_evt_dn = 'PROP▼'
            sr_ok = z.kind != 'SR' or z.kl >= kl_min or sr_trade
            if touched_now and (not z.broken) and sr_ok and (not z.weak) and (z.confirmed or (rjb_pend and z.kind == 'RJB')):
                pri_k = 6 if z.kind == 'OB' else (5 if z.kind == 'BRK' else (4 if (z.kind == 'RCB' or z.kind == 'QM') else (3 if z.kind == 'RJB' else (2 if z.kl >= 3 else 1))))
                pri = (pri_k if z.confirmed else 0) + (3 if z.prop else 0)
                if (z.bull and pri > best_pri) or ((not z.bull) and pri > best_pri_s):
                    zz = self.ft_zb if z.bull else self.ft_zs
                    if z.bull:
                        best_pri = pri
                    else:
                        best_pri_s = pri
                    zz.kind = z.kind
                    zz.touches = z.touches
                    zz.sweep_req = z.sweep_req
                    zz.fifty = z.fifty_hit
                    zz.idm = z.idm_swept
                    zz.hp = z.hp
                    zz.kl = z.kl
                    zz.flipped = z.flipped
                    zz.near_swept = z.near_swept
                    zz.dep_strong = z.dep_strong
                    zz.prop = z.prop
                    zz.top = z.top
                    zz.bottom = z.bottom
                    zz.pend = not z.confirmed
                    if z.bull:
                        self.ft_at_demand = z.kind != 'SR'
                    else:
                        self.ft_at_supply = z.kind != 'SR'
            if (not z.tapped) and bi - z.idx > zone_age:
                self.z_del(i)
                continue
        sr_cnt = 0
        for zc in self.zones:
            if zc.kind == 'SR':
                sr_cnt += 1
        if sr_cnt > max_zones:
            for i in range(len(self.zones)):
                if self.zones[i].kind == 'SR':
                    self.z_del(i)
                    break
        while len(self.zones) > max_zones * 2:
            self.z_del(0)

    def f_htf(self, is_new: bool, o1: float, h1: float, l1: float, c1: float, o2: float, h2: float, l2: float, c2: float, ph: float, pl: float, h3: float, l3: float, sweep_val: int, manip_wick: float, rej_w: float) -> None:
        h = self.high[0]
        l = self.low[0]
        c = self.close[0]
        if is_new and not isnan(c1):
            self.h_bar_count += 1
            if (not isnan(h3)) and l1 > h3:
                self.h_fvg_bt = l1
                self.h_fvg_bb = h3
                self.h_fvg_b_bar = self.h_bar_count
            if (not isnan(l3)) and h1 < l3:
                self.h_fvg_st = l3
                self.h_fvg_sb = h1
                self.h_fvg_s_bar = self.h_bar_count
            if (not isnan(self.h_fvg_bb)) and self.h_bar_count - self.h_fvg_b_bar > 50:
                self.h_fvg_bt = math.nan
                self.h_fvg_bb = math.nan
            if (not isnan(self.h_fvg_st)) and self.h_bar_count - self.h_fvg_s_bar > 50:
                self.h_fvg_st = math.nan
                self.h_fvg_sb = math.nan
            if (not isnan(self.h_cur_high)) and (not self.h_hi_broken) and h1 > self.h_cur_high and c1 <= self.h_cur_high:
                self.sweep_up_at = self.h_bar_count
            if (not isnan(self.h_cur_low)) and (not self.h_lo_broken) and l1 < self.h_cur_low and c1 >= self.h_cur_low:
                self.sweep_dn_at = self.h_bar_count
            disp_h = (h1 - l1) > 0 and abs(c1 - o1) / (h1 - l1) >= 0.5
            b_brk = (not isnan(self.h_cur_high)) and (not self.h_hi_broken) and c1 > self.h_cur_high
            s_brk = (not isnan(self.h_cur_low)) and (not self.h_lo_broken) and c1 < self.h_cur_low
            if b_brk and disp_h:
                self.h_hi_broken = True
            if s_brk and disp_h:
                self.h_lo_broken = True
            prot_h = nz(self.h_major_high, self.h_cur_high)
            prot_l = nz(self.h_major_low, self.h_cur_low)
            lh_h = (not isnan(self.h_prev_high)) and (not isnan(self.h_cur_high)) and self.h_cur_high < self.h_prev_high
            hl_h = (not isnan(self.h_prev_low)) and (not isnan(self.h_cur_low)) and self.h_cur_low > self.h_prev_low
            ch_up_h = self.h_trend == 'BEAR' and (((not isnan(prot_h)) and c1 > prot_h) or (b_brk and hl_h))
            ch_dn_h = self.h_trend == 'BULL' and (((not isnan(prot_l)) and c1 < prot_l) or (s_brk and lh_h))
            if disp_h:
                if ch_up_h:
                    self.h_trend = 'BULL'
                    self.h_major_low = self.h_cur_low
                elif ch_dn_h:
                    self.h_trend = 'BEAR'
                    self.h_major_high = self.h_cur_high
                elif b_brk and self.h_trend != 'BEAR':
                    self.h_trend = 'BULL'
                    self.h_major_low = self.h_cur_low
                elif s_brk and self.h_trend != 'BULL':
                    self.h_trend = 'BEAR'
                    self.h_major_high = self.h_cur_high
            if not isnan(ph):
                self.h_prev_high = self.h_cur_high
                self.h_cur_high = ph
                self.h_hi_broken = False
                if self.h_trend == 'BEAR' and isnan(self.h_major_high):
                    self.h_major_high = ph
            if not isnan(pl):
                self.h_prev_low = self.h_cur_low
                self.h_cur_low = pl
                self.h_lo_broken = False
                if self.h_trend == 'BULL' and isnan(self.h_major_low):
                    self.h_major_low = pl
        if (not isnan(self.h_fvg_bb)) and c < self.h_fvg_bb:
            self.h_fvg_bt = math.nan
            self.h_fvg_bb = math.nan
        if (not isnan(self.h_fvg_st)) and c > self.h_fvg_st:
            self.h_fvg_st = math.nan
            self.h_fvg_sb = math.nan
        self.ft_in_htf_fvg_b = (not isnan(self.h_fvg_bb)) and l <= self.h_fvg_bt and h >= self.h_fvg_bb
        self.ft_in_htf_fvg_s = (not isnan(self.h_fvg_st)) and h >= self.h_fvg_sb and l <= self.h_fvg_st
        self.ft_htf_bias = self.h_trend
        self.ft_htf_sweep_up = self.h_bar_count - self.sweep_up_at < sweep_val
        self.ft_htf_sweep_dn = self.h_bar_count - self.sweep_dn_at < sweep_val
        if (not isnan(c1)) and not isnan(c2):
            rr1 = h1 - l1
            up_w = (h1 - max(o1, c1)) / rr1 if rr1 > 0 else 0.0
            dn_w = (min(o1, c1) - l1) / rr1 if rr1 > 0 else 0.0
            self.ft_htf_rej_bear = up_w >= rej_w and c1 < o1
            self.ft_htf_rej_bull = dn_w >= rej_w and c1 > o1

    def f_gate(self, gate_mode: str, bias: str, trend: str, sig_bull: bool) -> int:
        htf_ok = bias == 'NEUTRAL' or (sig_bull and bias == 'BULL') or ((not sig_bull) and bias == 'BEAR')
        tr_ok = trend == 'RANGE' or (sig_bull and trend == 'BULLISH') or ((not sig_bull) and trend == 'BEARISH')
        if gate_mode == 'OFF' or (htf_ok and tr_ok):
            return 2
        if gate_mode == 'WARN':
            return 1
        return 0

    def bid(self, is_long: bool, cond: bool, name: str, sc: int) -> None:
        if is_long:
            if cond and sc > self.bl_s:
                self.bl_n = name
                self.bl_s = sc
        else:
            if cond and sc > self.bs_s:
                self.bs_n = name
                self.bs_s = sc

    def armed(self, dir_want: int, dir_have: int, at_bar: int, arm_bars: int) -> bool:
        return dir_have == dir_want and self.bar_index - at_bar >= 1 and self.bar_index - at_bar <= arm_bars

    def armed_sw(self, dir_want: int, dir_have: int, at_bar: int, arm_bars: int) -> bool:
        return (dir_have == dir_want or dir_have == dir_want * 2) and self.bar_index - at_bar >= 1 and self.bar_index - at_bar <= arm_bars

    def is_cont(self, n: str) -> bool:
        return n == 'M02' or n == 'M05' or n == 'M08' or n == 'M15' or n == 'M33' or n == 'M36' or n == 'M42' or n == 'M51' or n == 'M73'

    def grade_txt(self, sc: int, g_ap: int, g_a: int) -> str:
        if sc >= g_ap:
            return 'A+'
        if sc >= g_a:
            return 'A'
        return 'B'

    def nearest_opp(self, is_long: bool, pxv: float, min_dist: float, max_dist: float, kl_min: int, sweep_ext_ok: bool) -> float:
        best = math.nan
        for z in self.zones:
            if z.broken or z.bull == is_long:
                continue
            qual_z = (z.kl >= kl_min) if z.kind == 'SR' else (z.confirmed and not z.weak)
            if not qual_z:
                continue
            lvl = z.bottom if is_long else z.top
            dz = (lvl - pxv) if is_long else (pxv - lvl)
            closer = (lvl < best) if is_long else (lvl > best)
            if dz >= min_dist and dz <= max_dist and (isnan(best) or closer):
                best = lvl
        for g in self.fvgs:
            if g.mitigated or g.is_bull == is_long:
                continue
            lvl2 = g.bottom if is_long else g.top
            dg = (lvl2 - pxv) if is_long else (pxv - lvl2)
            closer2 = (lvl2 < best) if is_long else (lvl2 > best)
            if dg >= min_dist and dg <= max_dist and (isnan(best) or closer2):
                best = lvl2
        for L in self.lv:
            if L.done or L.is_high != is_long:
                continue
            qual_l = L.pooled or is_t3_kind(L.kind) or (sweep_ext_ok and L.ext)
            if not qual_l:
                continue
            dl = (L.price - pxv) if is_long else (pxv - L.price)
            closer3 = (L.price < best) if is_long else (L.price > best)
            if dl >= min_dist and dl <= max_dist and (isnan(best) or closer3):
                best = L.price
        return best

    def path_block(self, is_long: bool, pxv: float, tp: float, aV: float, kl_min: int) -> int:
        tol = aV * 0.10
        hit = 0
        for z in self.zones:
            if z.broken or z.bull == is_long:
                continue
            qual_z = (z.kl >= kl_min) if z.kind == 'SR' else (z.confirmed and not z.weak)
            lvl = z.bottom if is_long else z.top
            if qual_z and ((is_long and lvl > pxv + tol and lvl < tp - tol) or ((not is_long) and lvl < pxv - tol and lvl > tp + tol)):
                hit = 2
                break
        if hit == 0:
            for g in self.fvgs:
                if g.mitigated or g.is_bull == is_long:
                    continue
                lvl2 = g.bottom if is_long else g.top
                if (is_long and lvl2 > pxv + tol and lvl2 < tp - tol) or ((not is_long) and lvl2 < pxv - tol and lvl2 > tp + tol):
                    hit = 2
                    break
        if hit == 0:
            for L in self.lv:
                if L.done or L.is_high != is_long:
                    continue
                qual_l = L.pooled or is_t3_kind(L.kind)
                if qual_l and ((is_long and L.price > pxv + tol and L.price < tp - tol) or ((not is_long) and L.price < pxv - tol and L.price > tp + tol)):
                    hit = 1
                    break
        return hit

    def nearest_liq(self, is_long: bool, pxv: float) -> float:
        best = math.nan
        for L in self.lv:
            if L.done or L.is_high != is_long:
                continue
            if (is_long and L.price > pxv and (isnan(best) or L.price < best)) or ((not is_long) and L.price < pxv and (isnan(best) or L.price > best)):
                best = L.price
        return best

    def f_conf(self, trend_str: str, is_long: bool, ltf_pb: bool, pd_on: bool, pd_deep: float, ny_open_on: bool, ssn_score: bool) -> int:
        zz = self.ft_zb if is_long else self.ft_zs
        bias = self.ft_htf_bias
        c = self.close[0]
        sc = 1
        sc += 1 if ((is_long and bias == 'BULL') or ((not is_long) and bias == 'BEAR')) else 0
        sc += 1 if ((is_long and trend_str == 'BULLISH') or ((not is_long) and trend_str == 'BEARISH')) else 0
        pb_wv = ltf_pb and zz.kind != '' and ((is_long and bias == 'BULL' and self.ft_in_discount) or ((not is_long) and bias == 'BEAR' and self.ft_in_premium))
        sc -= 1 if ((not pb_wv) and ((is_long and trend_str == 'BEARISH') or ((not is_long) and trend_str == 'BULLISH'))) else 0
        poi_pts = (1 if (zz.dep_strong and zz.arr == 1) else 0) + (1 if (zz.kind != '' and zz.touches <= 1) else 0) + (1 if zz.kl >= 4 else 0) + (1 if (zz.kind != '' and ((is_long and self.ft_at_bull_fvg) or ((not is_long) and self.ft_at_bear_fvg))) else 0)
        sc += min(poi_pts, 2)
        sc += 1 if ((is_long and self.ft_bsl_above >= 2) or ((not is_long) and self.ft_ssl_below >= 2)) else 0
        sc += 1 if ((is_long and (self.ft_swept_low_q or zz.idm)) or ((not is_long) and (self.ft_swept_high_q or zz.idm)) or zz.sw == 2) else 0
        sc -= 2 if zz.arr == -1 else 0
        sc -= 2 if (zz.sweep_req and zz.sw == 0 and not ((is_long and self.ft_swept_low) or ((not is_long) and self.ft_swept_high))) else 0
        sc -= 1 if trend_str == 'RANGE' else 0
        sc += 1 if ((is_long and self.ft_in_htf_fvg_b) or ((not is_long) and self.ft_in_htf_fvg_s)) else 0
        hp = self.ft_htf_pd_pct
        sc += 1 if ((not isnan(hp)) and ((is_long and hp <= 0.5) or ((not is_long) and hp >= 0.5))) else 0
        loc_pts = 0
        if pd_on:
            pp = self.ft_pd_pct
            ote = (pp >= 0.21 and pp <= 0.38) if is_long else (pp >= 0.62 and pp <= 0.79)
            if ote and not self.ft_pd_beyond:
                loc_pts = 2
            elif (is_long and self.ft_in_discount) or ((not is_long) and self.ft_in_premium):
                loc_pts = 1
            elif (is_long and pp > pd_deep) or ((not is_long) and pp < 1.0 - pd_deep):
                loc_pts = -1
        if ny_open_on and (not isnan(self.ny_open)) and loc_pts == 0:
            loc_pts = 1 if ((is_long and c < self.ny_open) or ((not is_long) and c > self.ny_open)) else 0
        sc += loc_pts
        if ssn_score and not self.ssn_filt:
            sc += 1 if (self.ft_sess_name == 'London' or self.ft_sess_name == 'NY') else 0
        return sc

    def f_stop(self, is_long: bool, aV: float, buf_a: float, max_a: float, ep: float, x: float) -> float:
        buf = aV * buf_a
        xx = min(x, nz(self.ft_swept_ext_lo, x)) if is_long else max(x, nz(self.ft_swept_ext_hi, x))
        sl = math.nan
        zz = self.ft_zb if is_long else self.ft_zs
        if zz.kind != '':
            sl = (min(zz.bottom, xx) - buf) if is_long else (max(zz.top, xx) + buf)
        elif (is_long and self.ft_swept_low) or ((not is_long) and self.ft_swept_high):
            sl = (xx - buf) if is_long else (xx + buf)
        else:
            maj = self.major_low if is_long else self.major_high
            if (not isnan(maj)) and abs(ep - maj) <= aV * max_a:
                sl = (min(maj, xx) - buf) if is_long else (max(maj, xx) + buf)
            else:
                sl = (xx - buf) if is_long else (xx + buf)
        if (is_long and (sl >= ep or ep - sl > aV * max_a * 2)) or ((not is_long) and (sl <= ep or sl - ep > aV * max_a * 2)):
            sl = (min(xx, ep) - buf) if is_long else (max(xx, ep) + buf)
        return sl

    def f_sig(self, trend_str: str, name: str, tier: int, is_long: bool, aV: float, e_mode: str, sl_buf: float, max_sl: float, fixed_r: bool, fixed_rm: float, min_rr: float, max_rr: float, rr_real: bool, path_mode: str, e_px: str, min_risk_t: int, min_risk_a: float, x: float, lim: float, kl_min: int, sweep_ext_ok: bool, ltf_pb: bool, pd_on: bool, pd_deep: float, ny_open_on: bool, ssn_score: bool, tick: float) -> Sig:
        c = self.close[0]
        h = self.high[0]
        l = self.low[0]
        g = new_sig()
        g.name = name
        g.side = 1 if is_long else -1
        g.entry = c
        zz_e = self.ft_zb if is_long else self.ft_zs
        if e_px == 'ZONE EDGE' and zz_e.kind != '':
            g.entry = zz_e.top if is_long else zz_e.bottom
        elif e_px == 'CANDLE 50%' or e_px == 'ZONE EDGE':
            g.entry = (h + l) * 0.5
        m10px = self.ft_swept_price_lo if is_long else self.ft_swept_price_hi
        if name == 'M10' and e_mode != 'IMMEDIATE' and not isnan(m10px):
            g.entry = m10px
        if not isnan(lim):
            g.entry = lim
        g.sl = self.f_stop(is_long, aV, sl_buf, max_sl, g.entry, x)
        risk = abs(g.entry - g.sl)
        min_r = max(max(tick * float(min_risk_t), aV * min_risk_a), aV * 0.5 if risk <= 0 else 0.0)
        if risk < min_r:
            risk = min_r
            g.sl = (g.entry - risk) if is_long else (g.entry + risk)
        ok_rr = True
        if fixed_r:
            g.tp1 = (g.entry + fixed_rm * risk) if is_long else (g.entry - fixed_rm * risk)
            g.tp2 = (g.tp1 + risk) if is_long else (g.tp1 - risk)
            g.tp3 = (g.tp2 + risk) if is_long else (g.tp2 - risk)
            g.tgt = 'FIXED-R'
        else:
            need = risk * min_rr
            cap = risk * max_rr
            tp_a = self.nearest_opp(is_long, g.entry, need, 1.0e10, kl_min, sweep_ext_ok)
            if isnan(tp_a) and g.entry != c and name == 'M10':
                g.entry = c
                g.sl = self.f_stop(is_long, aV, sl_buf, max_sl, g.entry, x)
                risk = abs(g.entry - g.sl)
                if risk <= 0:
                    risk = aV * 0.5
                    g.sl = (g.entry - risk) if is_long else (g.entry + risk)
                need = risk * min_rr
                cap = risk * max_rr
                tp_a = self.nearest_opp(is_long, g.entry, need, 1.0e10, kl_min, sweep_ext_ok)
            if isnan(tp_a):
                if rr_real:
                    ok_rr = False
                else:
                    tp_a = (g.entry + need) if is_long else (g.entry - need)
                    g.tgt = 'SYNTH'
            else:
                g.tgt = 'FAR' if abs(tp_a - g.entry) > cap else 'REAL'
            tp_f = tp_a
            tp_x = math.nan
            if g.tgt == 'FAR':
                tp_x = self.nearest_liq(is_long, (g.entry + need) if is_long else (g.entry - need))
            if (not isnan(tp_x)) and abs(tp_x - g.entry) <= cap:
                tp_a = tp_x
                g.tgt = 'LIQ'
            g.tp1 = tp_a
            tp_b = self.nearest_liq(is_long, g.entry if isnan(g.tp1) else g.tp1)
            if g.tgt == 'LIQ':
                g.tp2 = tp_f
            elif (not isnan(tp_b)) and ((is_long and tp_b >= g.tp1 + risk) or ((not is_long) and tp_b <= g.tp1 - risk)):
                g.tp2 = tp_b
            else:
                g.tp2 = (g.tp1 + risk) if is_long else (g.tp1 - risk)
            tp_c = self.nearest_liq(is_long, g.entry if isnan(g.tp2) else g.tp2)
            if (not isnan(tp_c)) and ((is_long and tp_c >= g.tp2 + risk) or ((not is_long) and tp_c <= g.tp2 - risk)):
                g.tp3 = tp_c
            else:
                g.tp3 = (g.tp2 + risk) if is_long else (g.tp2 - risk)
        g.rr = abs(g.tp1 - g.entry) / risk if (risk > 0 and not isnan(g.tp1)) else 0.0
        blk_raw = self.path_block(is_long, g.entry, g.tp1, aV, kl_min)
        blk = blk_raw if (path_mode != 'OFF' and not isnan(g.tp1)) else 0
        path_pen = 0
        if blk > 0:
            if path_mode == 'STRICT' and blk == 2:
                ok_rr = False
            else:
                path_pen = 1
        if isnan(g.sl) or isnan(g.tp1) or (is_long and (g.sl >= g.entry or g.tp1 <= g.entry)) or ((not is_long) and (g.sl <= g.entry or g.tp1 >= g.entry)) or ((not fixed_r) and g.rr < min_rr - 0.01):
            ok_rr = False
        g.score = tier * 2 + self.f_conf(trend_str, is_long, ltf_pb, pd_on, pd_deep, ny_open_on, ssn_score) - path_pen - (1 if g.tgt == 'FAR' else 0)
        g.name = name if ok_rr else ''
        return g

    def f_ident(self, g: Sig) -> str:
        zz = self.ft_zb if g.side == 1 else self.ft_zs
        anc = (zz.top + zz.bottom) * 0.5 if zz.kind != '' else nz(self.ft_swept_price_lo if g.side == 1 else self.ft_swept_price_hi, 0.0)
        return g.name + ('L' if g.side == 1 else 'S') + zz.kind + px(anc, self.prec)

    def add_label(self, is_up: bool, y: float, txt: str, col: Color, filled: bool, fill_t: int, mx: int, t: float) -> int:
        bgc = ca(col, fill_t) if filled else color.TRANSPARENT
        tc = self.c_txt if filled else col
        lb = LabelAbs(txt, AbsolutePosition(t, y), font_size=self.lf, text_color=tc, bg_color=bgc, callout_position=callout_position.TOP_RIGHT if is_up else callout_position.BOTTOM_RIGHT)
        if self.live and self.ok_d():
            self.chart.draw(lb)
        self.lab_seq += 1
        self.labs.append(lb)
        self.lab_ids.append(self.lab_seq)
        while len(self.labs) > mx:
            if self.live and self.ok_e():
                self.chart.erase(self.labs[0])
            self.labs.pop(0)
            self.lab_ids.pop(0)
        return self.lab_seq

    def ret_done(self, lid: int, txt: str) -> None:
        for k in range(len(self.lab_ids)):
            if self.lab_ids[k] == lid:
                lb = self.labs[k]
                lb.text = txt
                lb.bg_color = ca(self.c_inv, 40)
                if self.live and self.ok_d():
                    self.chart.draw(lb)
                break

    def trade_lines(self, g: Sig, n_bars: int, t: float) -> None:
        t_end = t + float(n_bars) * self.tf_sec
        lns2: list[LineSegment] = []
        lns2.append(LineSegment(AbsolutePosition(t, g.entry), AbsolutePosition(t_end, g.entry), color=ca(self.c_htf, 10), line_style=line_style.SOLID, line_width=2))
        lns2.append(LineSegment(AbsolutePosition(t, g.sl), AbsolutePosition(t_end, g.sl), color=ca(self.c_bear, 20), line_style=line_style.DASHED, line_width=1))
        lns2.append(LineSegment(AbsolutePosition(t, g.tp1), AbsolutePosition(t_end, g.tp1), color=ca(self.c_bull, 30), line_style=line_style.DASHED, line_width=1))
        lns2.append(LineSegment(AbsolutePosition(t, g.tp2), AbsolutePosition(t_end, g.tp2), color=ca(self.c_bull, 55), line_style=line_style.DASHED, line_width=1))
        lns2.append(LineSegment(AbsolutePosition(t, g.tp3), AbsolutePosition(t_end, g.tp3), color=ca(self.c_bull, 75), line_style=line_style.DASHED, line_width=1))
        for ln in lns2:
            if self.live and self.ok_d():
                self.chart.draw(ln)
            self.trade_lns.append(ln)
        while len(self.trade_lns) > 50:
            if self.live and self.ok_e():
                self.chart.erase(self.trade_lns[0])
            self.trade_lns.pop(0)

    def ok_d(self) -> bool:
        # Exness allows 100 drawing changes per bar update (safety cap; normal closed bars change < 30)
        if self.n_dr >= 85:
            self.dirty = True
            return False
        self.n_dr += 1
        return True

    def ok_e(self) -> bool:
        if self.n_dr >= 95:
            return False
        self.n_dr += 1
        return True

    def live_draw(self, d_panel: bool, dash_pos: str, dash_w: float, dash_h: float, dash_x: float, dash_y: float, dash_font: int, grade_ap: int, grade_a: int, entry_confirm: str, kl_min: int) -> None:
        if d_panel:
            self.draw_panel(dash_pos, dash_w, dash_h, dash_x, dash_y, dash_font, grade_ap, grade_a, entry_confirm, kl_min)

    def prow(self, k: str, v: str, tc: Color) -> None:
        self.p_rows += 1
        self.dash.append(TableRow([TableCell(k, text_color=self.c_txt, bg_color=ca(self.c_neut, 60)), TableCell(v, text_color=tc)]))

    def prow_bg(self, k: str, v: str, tc: Color, bg: Color) -> None:
        self.p_rows += 1
        self.dash.append(TableRow([TableCell(k, text_color=self.c_txt, bg_color=ca(self.c_neut, 60)), TableCell(v, text_color=tc, bg_color=bg)]))

    def draw_panel(self, dash_pos: str, dash_w: float, dash_h: float, dash_x: float, dash_y: float, dash_font: int, grade_ap: int, grade_a: int, entry_confirm: str, kl_min: int) -> None:
        tb = self.dash
        tb.clear()
        self.p_rows = 0
        tb.font_size = dash_font
        is_right = dash_pos == 'Bottom right' or dash_pos == 'Top right'
        is_bottom = dash_pos == 'Bottom right' or dash_pos == 'Bottom left'
        xr = max(0.0, 0.995 - dash_w) if is_right else 0.06
        # Exness pins a table by its TOP-LEFT corner whatever the anchor says (va.BOTTOM / ha.RIGHT push it off-chart),
        # so every position is computed as a top-left point: bottom = 0.97 - height estimate, right = 0.995 - width estimate
        ytop = max(0.03, 0.97 - dash_h) if is_bottom else (0.03 if is_right else 0.08)
        if dash_pos == 'Custom X / Y':
            xr = dash_x
            ytop = dash_y
        tb.position = RelativePosition(va.TOP, ha.LEFT, ytop, xr)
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
        self.n_dr += 2 * self.p_rows + 1
        self.chart.draw(tb)
