# indie:lang_version = 5
# BUILD SMC-v8.5.13-EXNESS-CORE-18 (structure / FVG / liquidity / zones / HTF / panel; setups = SIGNALS file) · 2026-11-08 · source = SMC_Pattern/SMC_v8.5.4.txt (Pine v6, 4250 lines)
# =============================================================================
#  SMC / ICT SUITE CORE  —  Exness Terminal (Indie) port  (v8.5.5 = v8.5.4 + ICT Unicorn full model draw;
#  v8.5.7 = + ICT+ : Reclaimed Block / Hidden CHoCH / CISD setups, confluence filters, signal modes, alert markers;
#  v8.5.9 = ICT Unicorn on a setup timeframe (HTF / Chart / Classic), entry on the chart timeframe;
#  v8.5.10 = PD array: dealing range draw (premium / EQ / discount / OTE, LTF + HTF), panel matrix, signal filter;
#  v8.5.11 = fixes: PD filter independent of `hpd`, PD draw retry, panel rows; unused setup-engine code removed;
#  v8.5.12 = Rejection Block: swing raid + CHoCH / BOS rule; IDM: line, taken mark, same-candle fix;
#  v8.5.13 = ICT+ CISD on the higher timeframe (1m > 15m, 5m > 1h, 15m > 4h), entry on the chart timeframe)
#
#  Logic is ported 1:1 from the Pine file (same layer order, same defaults):
#   L0 candle anatomy · L1 structure (BOS / CHoCH / weak / internal / CISD / pullback)
#   L2 FVG engine + move strength · L3 liquidity (BSL/SSL/EQH/EQL/PDH/PDL/PWH/PWL/SESH/SESL,
#   sweep / run / pend, POOL) · L4 zones (SR/KL, OB T1/T1b/T2/G2, BRK, RCB, QM, RJB, PROP,
#   IDM✓, ★★, ⚠SWEEP REQ, ICT Unicorn = breaker ∩ FVG) · L5 HTF (own HTF candles from chart bars, bias, HTF FVG, HTF PD)
#  Not in this file (see SMC_v8.5.4_EXNESS_SIGNALS.py):
#   L6 setups M01 M02 M05 M08 M09 M10 M15 M33 M36 M37 M39 M40 M41 M42 M45 M46 M51 M54
#      M58 M62 M64 M68 M69 M70 M72 M73 M74 · POI tap → confirm machine · rank pick
#   L7 trade engine (f_stop / f_sig / f_conf / path check / R-14 LIQ TP / identity /
#      gap / RETRACE + M74 limits ⏳ / ✖ filled → SL) · labels · lines · panel · legend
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
from indie.drawings import LabelAbs, AbsolutePosition, RelativePosition, LineSegment, Rectangle, Table, TableRow, TableCell, callout_position
from indie.drawings import vertical_anchor as va, horizontal_anchor as ha

NA_I = -999


def nz(x: float, d: float) -> float:
    if isnan(x):
        return d
    return x


def ap(t: float, p: float) -> AbsolutePosition:
    return AbsolutePosition(t, p)


def ca(c: Color, t: int) -> Color:
    # Pine color.new(c, transparency 0..100) -> Indie alpha 0..1
    a = float(100 - t) / 100.0
    if a < 0.0:
        a = 0.0
    return c(a)


def f1(x: float) -> str:
    # Pine str.tostring(x, "#.#")
    r = math.floor(x * 10.0 + 0.5) / 10.0
    if abs(r - math.floor(r)) < 0.000001:
        return f'{r:.0f}'
    return f'{r:.1f}'


def f0(x: float) -> str:
    # Pine str.tostring(x, "#")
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
    # Pine ta.pivothigh(src, p, p): value of the bar p back when no left bar is higher and every right bar is lower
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
    # pivot high on a list of COMPLETED HTF candles, centre = the candle p before the last one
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
    # 'YYYY-MM-DD' -> unix seconds (Indie forbids datetime.strptime); -1.0 if not a valid date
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


def call_pos(s: str) -> callout_position:
    if s == 'TOP_LEFT':
        return callout_position.TOP_LEFT
    if s == 'BOTTOM_RIGHT':
        return callout_position.BOTTOM_RIGHT
    if s == 'BOTTOM_LEFT':
        return callout_position.BOTTOM_LEFT
    return callout_position.TOP_RIGHT


def is_t3_kind(k: str) -> bool:
    # Pine: str.contains(kind, "PD") or "PW" or "SES"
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
    idm_idx: int
    cf_at: int


@dataclass
class ZS:
    kind: str
    touches: int
    sweep_req: bool
    kl: int
    dep_strong: bool
    pend: bool


@dataclass
class Uni:
    top: float
    bottom: float
    bull: bool
    idx: int
    born: int
    tapped: bool
    dead: bool
    dead_at: int
    ext: float
    sig: bool
    sw: int
    brk: int
    kt: float
    kb: float
    ki: int
    ft: float
    fb: float


@dataclass
class UniP:
    top: float
    bottom: float
    bull: bool
    sw: int
    brk: int
    ext: float
    ki: int




@dataclass
class UxS:
    p: float       # swing price (setup TF)
    i: int         # setup-bar number
    broken: bool


@dataclass
class UxP:
    bull: bool     # pending Unicorn: MSS seen, waiting for the FVG of the leg (2 setup bars)
    kt: float      # breaker candle high / low
    kb: float
    tk: float      # breaker candle open time
    ts: float      # sweep candle open time
    tm: float      # MSS candle open time
    ext: float     # sweep extreme
    lvl: float     # swing level broken by the MSS close
    i_sw: int      # setup-bar number of the sweep extreme
    i_ms: int      # setup-bar number of the MSS close


@dataclass
class IxS:
    kind: int      # 0 Reclaimed Block · 1 Hidden CHoCH · 2 CISD
    bull: bool     # signal side (True = BUY)
    top: float     # zone (RB zone / HC candle / CISD leg)
    bottom: float
    lvl: float     # HC break level / CISD candle-open reference
    idx: int       # anchor bar (zone candle / reference candle)
    born: int
    st: int        # 0 HC zone waiting for the break · 1 waiting retest · 2 retested · 3 fired · 4 dead
    at: int        # bar it entered state 1 (life counts from here)
    rt: int        # last retest bar
    ext: float     # invalidation + stop reference (zone edge / leg extreme)
    dz: bool       # box drawn
    dl: bool       # line drawn


def new_zs() -> ZS:
    return ZS('', 0, False, 0, False, False)


def new_zone(kind: str, bull: bool, top: float, bottom: float, idx: int, bi: int) -> Zone:
    return Zone(kind, bull, top, bottom, idx, 0, bi, False, False, False, 0, False, False, False, False, True, 0, 0, math.nan, False, math.nan, False, '', False, False, False, 0, 0)


def lvl_text(L: Liq) -> str:
    return ('POOL·' if L.pooled else '') + L.kind + ('·ext' if L.ext else '')


def z_text(z: Zone) -> str:
    t = ''
    if z.kind == 'OB':
        t = ('OB▲' if z.bull else 'OB▼') + ('★' if z.hp else '') + ((' ' + z.ob_type) if z.ob_type != '' else '')
    elif z.kind == 'SR':
        t = 'KL★' if z.kl >= 4 else ('KL' if z.kl == 3 else ('S' if z.bull else 'R'))
    else:
        t = z.kind + ('▲' if z.bull else '▼') + ((' ' + z.ob_type) if (z.kind == 'RJB' and z.ob_type != '') else '')
    t += ' FLIP' if z.flipped else ''
    t += ' ⚠SWEEP REQ' if z.sweep_req else ''
    t += ' weak' if z.weak else ''
    t += ' ?' if not z.confirmed else ''
    t += ' IDM✓' if z.idm_swept else ''
    t += ' ⇈PROP' if z.prop else ''
    t += ' ★★' if z.near_swept else ''
    return t


# =============================================================================
# MAIN
# =============================================================================
@indicator('SMC v8.5.13 CORE EXNESS', overlay_main_pane=True)
# --- 1 · General
@param.str('start_date', default='2026-10-15', title='Calculate from date YYYY-MM-DD (empty = all history; move later if Execution timed out)')
@param.str('dbg_stop', default='All layers', options=['All layers', '0 Nothing (speed test)', '1 Structure only', '2 + FVG / liquidity / zones', '3 + HTF / PD', '4 + setups (no trade engine)'], title='DIAGNOSTIC: run engine up to (use if Execution timed out)')
@param.int('atr_len', default=14, min=1, title='ATR length')
@param.int('swing_len', default=5, min=1, title='Swing length (each side)')
@param.int('max_labels', default=200, min=10, max=500, title='Max labels')
@param.int('max_lines', default=100, min=10, max=500, title='Max lines')
@param.int('min_gap', default=6, min=0, max=20, title='Min bars between labels (same side)')
@param.str('lbl_mode', default='Signals only', options=['Signals only', 'Key events', 'All events'], title='Label density')
@param.str('sym_kind', default='Forex / CFD (gold, indices, oil)', options=['Forex / CFD (gold, indices, oil)', 'Crypto / stocks'], title='Symbol type (killzone auto filter + day start)')
# --- 2 · Candle (L0)
# --- 3 · Structure (L1)
@param.str('disp_gate', default='Candle', options=['Candle', 'Off'], title='Structure needs displacement')
@param.bool('cisd_sweep', default=True, title='CISD only after a qualified liquidity sweep')
# --- 4 · FVG / Strength (L2)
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
@param.int('uni_win', default=30, min=3, max=200, title='ICT Unicorn: liquidity sweep at most N bars before the breaker close')
@param.bool('uni_sig', default=True, title='ICT Unicorn: BUY / SELL signal on zone retest (entry / SL / TP lines)')
@param.str('uni_entry', default='Close confirm', options=['Close confirm', 'Limit @ CE (50%)'], title='ICT Unicorn entry')
@param.bool('uni_full', default=True, title='ICT Unicorn: full model draw (sweep ✕, breaker, FVG, leg, CE 50% line)')
# --- 7 · HTF (L5)
@param.str('htf_mode', default='Conservative', options=['Conservative', 'Aggressive', 'Manual'], title='HTF pairing (5m->1h, 15m->4h / aggressive 5m->30m)')
@param.str('htf_manual', default='60', options=['15', '30', '60', '120', '240', 'D', 'W'], title='Manual HTF')
@param.str('gate', default='WARN', options=['OFF', 'WARN', 'STRICT'], title='HTF bias gate')
@param.str('gate_trend', default='Entering bar', options=['Entering bar', 'This bar'], title='Trend the gate reads')
@param.int('c_look', default=3, min=1, max=10, title='HTF candle levels: candles shown')
# --- 8 · Setup filters (L6)
@param.int('arm_bars', default=30, min=5, max=200, title='Armed setup stays valid N bars')
@param.str('entry_confirm', default='CONFIRMED', options=['IMMEDIATE', 'CONFIRMED', 'MSS'], title='Panel Watch row: entry trigger text (no effect on signals)')
# --- 9a · Premium / Discount + Sessions
@param.bool('pd_gate', default=False, title='Block longs in premium / shorts in discount')
@param.bool('hpd', default=True, title='Panel PD array row: show HTF range %')
@param.bool('ssn_on', default=False, title='Panel Session row: mark bars outside killzones (no effect on signals)')
@param.bool('ssn_fx', default=True, title='Panel Session row: killzone mark auto-on for forex / CFD')
@param.bool('ssn_lvl', default=True, title='Asia session high / low as liquidity levels (SESH / SESL)')
# --- 9 · Visual
@param.int('fill_t', default=15, min=0, max=100, title='Label fill transparency')
@param.int('box_t', default=85, min=0, max=100, title='Zone/FVG box transparency')
@param.int('line_t', default=30, min=0, max=100, title='Line transparency')
@param.bool('filled', default=True, title='Filled label (off = text-only)')
@param.int('lbl_font', default=11, min=7, max=20, title='Label text size')
@param.int('zone_font', default=10, min=7, max=20, title='Zone / level text size')
@param.str('cap_call', default='BOTTOM_RIGHT', options=['BOTTOM_RIGHT', 'TOP_RIGHT', 'BOTTOM_LEFT', 'TOP_LEFT'], title='Zone / level caption anchor (flip if text sits outside the box)')
@param.float('lbl_off', default=0.30, min=0.0, step=0.05, title='Label offset x ATR')
@param.int('ext_bars', default=1000, min=10, max=5000, title='Live zones / levels / FVG reach N bars to the right (Indie has no extend.right)')
# --- 10 · Show
@param.bool('d_struct', default=True, title='Structure: BOS/CHoCH/CISD labels + major H/L')
@param.bool('d_pb', default=False, title='Structure: valid pullback PB✓')
@param.bool('d_weak_bos', default=False, title='Label weak BOS (line always drawn)')
@param.bool('d_cisd_all', default=False, title='Label every CISD (off = counter-trend only)')
@param.bool('d_fvg', default=True, title='FVG boxes')
@param.bool('d_fvg_mit', default=False, title='Keep mitigated FVG (faded)')
@param.bool('d_liq', default=True, title='Liquidity lines')
@param.bool('d_liq_evt', default=True, title='Sweep / run events')
@param.bool('d_liq_all', default=False, title='Label every BSL/SSL sweep/run (off = POOL / ext / PD / PW only)')
@param.bool('d_ob_diag', default=False, title='OB diagnostics labels (T5 no-FVG / T3 invalid)')
@param.bool('d_ob', default=True, title='OB / S&D')
@param.bool('d_brk', default=True, title='Breaker')
@param.bool('d_kl', default=True, title='Key levels')
@param.bool('d_sr', default=False, title='S/R wick zones')
@param.bool('d_rcb', default=True, title='Reclaimed')
@param.bool('d_rjb', default=True, title='Rejection')
@param.bool('d_qm', default=True, title='QM')
@param.bool('d_uni', default=True, title='ICT Unicorn zones (breaker ∩ FVG) + panel row')
@param.bool('d_htf', default=True, title='HTF candle levels')
@param.bool('d_htf_evt', default=True, title='HTF sweep / manip events')
@param.bool('d_bg', default=True, title='HTF bias tint')
@param.bool('d_candle', default=False, title='Candle pattern tags (L0 debug)')
@param.bool('d_panel', default=True, title='Info panel')
@param.bool('d_legend', default=False, title='Legend')
@param.str('dash_pos', default='Bottom right', options=['Bottom right', 'Top right', 'Bottom left', 'Top left', 'Custom X / Y'], title='Panel position (Custom = use Panel X / Panel Y below)')
@param.float('dash_w', default=0.25, min=0.05, max=0.70, step=0.01, title='Panel width estimate (raise if cut off, lower to move right)')
@param.float('dash_h', default=0.57, min=0.05, max=0.95, step=0.01, title='Panel height estimate for Bottom positions (raise if the lower rows are cut off)')
@param.float('dash_x', default=0.70, min=0.0, max=0.98, step=0.01, title='Panel X for Custom: left edge (0 = chart left, 1 = chart right)')
@param.float('dash_y', default=0.45, min=0.0, max=0.98, step=0.01, title='Panel Y for Custom: top edge (0 = chart top, 1 = chart bottom)')
@param.int('dash_font', default=11, min=7, max=18, title='Panel font size')
# --- 11/13/15 · Setups (toggle)
# --- 12 · Setup filters
# --- 16 · S-AB parameters
@param.bool('ix_rb', default=True, title='[ICT+] Reclaimed Block: BUY / SELL on RCB zone retest + confirmation')
@param.bool('ix_hc', default=True, title='[ICT+] Hidden CHoCH: first FVG candle after a pullback, close through it before the regular CHoCH')
@param.bool('ix_hc_zone', default=True, title='[ICT+] Hidden CHoCH: show detection zone')
@param.bool('ix_cd', default=True, title='[ICT+] CISD in an established trend: level + signal')
@param.bool('ix_cd_lvl', default=True, title='[ICT+] CISD: show candle-open reference level')
@param.bool('ix_cd_close', default=True, title='[ICT+] CISD: require candle CLOSE beyond the open (off = wick)')
@param.float('ix_cd_imp', default=1.5, min=0.0, max=10.0, step=0.1, title='[ICT+] CISD: impulsive delivery leg = at least N x ATR')
@param.str('ix_inval', default='Close', options=['Close', 'Wick'], title='[ICT+] Invalidation: close or wick beyond zone / leg extreme')
@param.str('ix_conf', default='Direction candle', options=['Direction candle', 'Strong candle'], title='[ICT+] Confirmation after retest (Strong = engulf / pin / close past previous bar)')
@param.int('ix_win', default=40, min=5, max=300, title='[ICT+] Setup life in bars (and filter look-back)')
@param.bool('ix_ev', default=True, title='[ICT+] Event labels (hCHoCH / CISD / ✖)')
@param.bool('ix_retest', default=True, title='[ICT+] Show retest marks ↺')
@param.bool('ix_f_htf', default=False, title='[ICT+] Filter: require HTF rejection (wick / sweep / manip / HTF FVG)')
@param.bool('ix_f_disp', default=False, title='[ICT+] Filter: require displacement in the look-back')
@param.bool('ix_f_fvg', default=False, title='[ICT+] Filter: require FVG confirmation (at FVG / FVG in last 3 bars)')
@param.bool('ix_f_sw', default=False, title='[ICT+] Filter: require liquidity sweep (EQH/EQL/BSL/SSL/PDH...) in the look-back')
@param.int('ix_fwin', default=15, min=1, max=200, title='[ICT+] Filter look-back in bars (displacement / sweep)')
@param.int('ix_min', default=3, min=1, max=8, title='[ICT+] Minimum confluence for ★ ICT signal (concepts + conditions met)')
@param.str('ix_mode', default='Combined', options=['Individual', 'Confluence', 'Combined'], title='[ICT+] Signal mode')
@param.bool('ix_lbl', default=True, title='[ICT+] BUY / SELL labels')
@param.bool('ix_lines', default=True, title='[ICT+] Entry / SL / TP lines')
@param.bool('ix_alert', default=True, title='[ICT+] Alert outputs (10 hidden markers)')
@param.str('uni_tf', default='HTF', options=['HTF', 'Chart', 'Classic'], title='ICT Unicorn: setup timeframe (HTF = suite HTF pairing 1m>15m 5m>1h 15m>4h or Manual · Chart · Classic = v8.5.7 rules)')
@param.int('uni_piv', default=2, min=1, max=10, title='ICT Unicorn: swing pivot = setup-TF bars each side')
@param.int('uni_life', default=30, min=3, max=300, title='ICT Unicorn: zone life in setup-TF bars (entry window too)')
@param.float('uni_minsz', default=0.25, min=0.0, max=3.0, step=0.05, title='ICT Unicorn: min overlap height x setup-TF ATR')
@param.bool('uni_disp', default=True, title='ICT Unicorn: MSS candle must be a displacement (body >= 50% of its range)')
@param.str('pd_draw', default='LTF + HTF', options=['LTF + HTF', 'LTF leg', 'HTF range', 'Off'], title='PD array: draw dealing range (premium / EQ 50% / discount / OTE 62-79%)')
@param.bool('pd_matrix', default=True, title='PD array: panel matrix (nearest buy arrays below price / sell arrays above, ✓ = in discount / premium)')
@param.str('pd_sig', default='Off', options=['Off', 'LTF leg', 'HTF range', 'Both'], title='PD array: Unicorn / ICT+ BUY only in discount, SELL only in premium')
@param.bool('pd_lbl', default=True, title='PD array: leg PD % on Unicorn / ICT+ labels (D = discount, P = premium)')
@param.str('rjb_rule', default='Raid + CHoCH / BOS', options=['Raid + CHoCH / BOS', 'Old (wick + FVG)'], title='[RJB] Rejection Block rule')
@param.float('rjb_min', default=0.30, min=0.0, max=3.0, step=0.05, title='[RJB] Min wick height x ATR (new rule)')
@param.int('rjb_shift', default=30, min=3, max=200, title='[RJB] CHoCH / BOS within N bars of the wick (new rule)')
@param.bool('rjb_raid', default=True, title='[RJB] Wick must run an older swing high / low (new rule)')
@param.bool('idm_line', default=True, title='[IDM] Inducement line of the nearest zone + IDM✕ where it is taken')
@param.str('ix_cd_tf', default='HTF', options=['HTF', 'Chart'], title='[ICT+] CISD timeframe (HTF = HTF pairing: 1m>15m 5m>1h 15m>4h, or Manual; 1h and higher charts: chart TF)')
@plot.background(title='HTF bias tint', color=color.TRANSPARENT)
@plot.marker(title='ICT+ Bullish Reclaimed Block', color=color.rgba(8, 153, 129, 1.0), style=plot.marker_style.NONE, position=plot.marker_position.BELOW, size=1)
@plot.marker(title='ICT+ Bearish Reclaimed Block', color=color.rgba(242, 54, 69, 1.0), style=plot.marker_style.NONE, position=plot.marker_position.ABOVE, size=1)
@plot.marker(title='ICT+ Hidden Bullish CHoCH', color=color.rgba(8, 153, 129, 1.0), style=plot.marker_style.NONE, position=plot.marker_position.BELOW, size=1)
@plot.marker(title='ICT+ Hidden Bearish CHoCH', color=color.rgba(242, 54, 69, 1.0), style=plot.marker_style.NONE, position=plot.marker_position.ABOVE, size=1)
@plot.marker(title='ICT+ Bullish CISD', color=color.rgba(8, 153, 129, 1.0), style=plot.marker_style.NONE, position=plot.marker_position.BELOW, size=1)
@plot.marker(title='ICT+ Bearish CISD', color=color.rgba(242, 54, 69, 1.0), style=plot.marker_style.NONE, position=plot.marker_position.ABOVE, size=1)
@plot.marker(title='ICT+ Confirmed BUY', color=color.rgba(8, 153, 129, 1.0), style=plot.marker_style.NONE, position=plot.marker_position.BELOW, size=1)
@plot.marker(title='ICT+ Confirmed SELL', color=color.rgba(242, 54, 69, 1.0), style=plot.marker_style.NONE, position=plot.marker_position.ABOVE, size=1)
@plot.marker(title='ICT+ Combined Bullish Confluence', color=color.rgba(8, 153, 129, 1.0), style=plot.marker_style.NONE, position=plot.marker_position.BELOW, size=1)
@plot.marker(title='ICT+ Combined Bearish Confluence', color=color.rgba(242, 54, 69, 1.0), style=plot.marker_style.NONE, position=plot.marker_position.ABOVE, size=1)
class Main(MainContext):
    def __init__(self):
        self.open.request_size(520)
        self.high.request_size(520)
        self.low.request_size(520)
        self.close.request_size(520)
        self.time.request_size(520)
        # Vis
        self.c_bull = color.rgba(8, 153, 129, 1.0)
        self.c_bear = color.rgba(242, 54, 69, 1.0)
        self.c_neut = color.rgba(120, 123, 134, 1.0)
        self.c_pool = color.rgba(255, 152, 0, 1.0)
        self.c_brk = color.rgba(156, 39, 176, 1.0)
        self.c_rcb = color.rgba(0, 188, 212, 1.0)
        self.c_rjb = color.rgba(255, 152, 0, 1.0)
        self.c_qm = color.rgba(233, 30, 99, 1.0)
        self.c_htf = color.rgba(41, 98, 255, 1.0)
        self.c_inv = color.rgba(120, 123, 134, 1.0)
        self.c_txt = color.WHITE
        self.box_t = 85
        self.line_t = 30
        self.lf = 11
        self.zf = 10
        self.cap_cp = callout_position.BOTTOM_RIGHT
        self.tf_sec = 300.0
        self.prec = 2
        self.t_now = 0.0
        self.t_far = 0.0
        self.hi_px = math.nan
        self.lo_px2 = math.nan
        # ---- Ctx
        self.fvgs: list[Fvg] = []
        self.fvg_bx: list[Rectangle] = []
        self.lv: list[Liq] = []
        self.lv_ln: list[LineSegment] = []
        self.lv_lb: list[LabelAbs] = []
        self.zones: list[Zone] = []
        self.z_bx: list[Rectangle] = []
        self.z_cap: list[LabelAbs] = []
        # ---- ICT Unicorn (breaker ∩ FVG)
        self.c_uni = color.rgba(255, 215, 0, 1.0)
        self.uni_on = True
        self.uni_win = 30
        self.uni_p: list[UniP] = []
        self.unis: list[Uni] = []
        self.uni_bx: list[Rectangle] = []
        self.uni_lb: list[LabelAbs] = []
        # ---- ICT Unicorn on a setup timeframe (v8.5.9)
        self.uni_mode = 0          # 0 Classic (v8.5.7) · 1 HTF · 2 Chart
        self.uni_tfl = ''
        self.uni_lf = 30
        self.uni_swin = 100
        self.ux_o: list[float] = []
        self.ux_h: list[float] = []
        self.ux_l: list[float] = []
        self.ux_c: list[float] = []
        self.ux_t: list[float] = []
        self.ux_n = 0
        self.ux_t_cur = 0.0
        self.ux_new = False
        self.ux_cl = math.nan
        self.ux_sh: list[UxS] = []
        self.ux_sl: list[UxS] = []
        self.ux_p: list[UxP] = []
        # ---- PD array (v8.5.10)
        self.pd_sig_m = 0          # 0 Off · 1 LTF leg · 2 HTF range · 3 both
        self.pd_lbl_on = True
        self.pd_mx_on = True
        self.pd_atr = 0.0
        self.pd_ok_l = False
        self.pd_hv = math.nan
        self.pd_lv = math.nan
        self.pd_bull = 0
        self.pd_ix = 0
        self.pd_on_l = False
        self.pd_ote_on = False
        self.pd_dh = math.nan
        self.pd_dl = math.nan
        self.pd_dt = 0.0
        self.pd_db = 0
        self.pd_rp = Rectangle(ap(0.0, 0.0), ap(0.0, 0.0))
        self.pd_rd = Rectangle(ap(0.0, 0.0), ap(0.0, 0.0))
        self.pd_ro = Rectangle(ap(0.0, 0.0), ap(0.0, 0.0))
        self.pd_eq = LineSegment(ap(0.0, 0.0), ap(0.0, 0.0))
        self.pd_lp = LabelAbs('', ap(0.0, 0.0), font_size=10, text_color=color.WHITE, bg_color=color.TRANSPARENT, callout_position=callout_position.BOTTOM_RIGHT)
        self.pd_ld = LabelAbs('', ap(0.0, 0.0), font_size=10, text_color=color.WHITE, bg_color=color.TRANSPARENT, callout_position=callout_position.BOTTOM_RIGHT)
        self.pd_le = LabelAbs('', ap(0.0, 0.0), font_size=10, text_color=color.WHITE, bg_color=color.TRANSPARENT, callout_position=callout_position.BOTTOM_RIGHT)
        self.pd_lo_ = LabelAbs('', ap(0.0, 0.0), font_size=10, text_color=color.WHITE, bg_color=color.TRANSPARENT, callout_position=callout_position.BOTTOM_RIGHT)
        # ---- CISD on HTF candles (v8.5.13)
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
            self.idm_ln.append(LineSegment(ap(0.0, 0.0), ap(0.0, 0.0)))
            self.idm_tx.append(LabelAbs('', ap(0.0, 0.0)))
        self.idm_px: list[float] = [0.0, 0.0]      # drawn level, 0 = nothing drawn
        self.idm_nm: list[str] = ['', '']
        self.idm_mk: list[LabelAbs] = []
        self.idm_mp: list[float] = []
        self.hpd_ok = False
        self.hpd_pct = math.nan
        self.hpd_hv = math.nan
        self.hpd_lv = math.nan
        self.hpd_t0 = 0.0
        self.hpd_bias = ''
        self.hpd_anc = math.nan
        self.hpd_on = False
        self.hpd_dh = math.nan
        self.hpd_dl = math.nan
        self.hpd_dt = 0.0
        self.hpd_h = LineSegment(ap(0.0, 0.0), ap(0.0, 0.0))
        self.hpd_l = LineSegment(ap(0.0, 0.0), ap(0.0, 0.0))
        self.hpd_e = LineSegment(ap(0.0, 0.0), ap(0.0, 0.0))
        self.hpd_lb = LabelAbs('', ap(0.0, 0.0), font_size=10, text_color=color.WHITE, bg_color=color.TRANSPARENT, callout_position=callout_position.BOTTOM_RIGHT)
        # ---- ICT+ (Reclaimed Block / Hidden CHoCH / CISD)
        self.ix_s: list[IxS] = []
        self.ix_bx: list[Rectangle] = []
        self.ix_ln: list[LineSegment] = []
        self.ix_lb: list[LabelAbs] = []
        self.ix_seen: list[int] = []
        self.ix_k: list[bool] = [False, False, False, False, False, False]
        self.ix_mk: list[float] = [math.nan, math.nan, math.nan, math.nan, math.nan, math.nan, math.nan, math.nan, math.nan, math.nan]
        self.ix_pb_u = -1
        self.ix_pb_d = -1
        self.ix_cl_u = NA_I
        self.ix_cl_d = NA_I
        self.ix_disp_b = NA_I
        self.ix_disp_s = NA_I
        self.ix_dfvg_b = False
        self.ix_dfvg_s = False
        self.ix_on = False
        self.ix_side = 0
        self.ix_open = False
        self.ix_bar = NA_I
        self.ix_e = math.nan
        self.ix_sl = math.nan
        self.ix_tp: list[float] = [math.nan, math.nan, math.nan]
        self.ix_best = 0
        self.ix_state = ''
        self.ix_name = ''
        self.ix_ev_t = ''
        self.ix_ev_bar = NA_I
        self.uni_full = True
        self.uni_kx: list[Rectangle] = []
        self.uni_fx: list[Rectangle] = []
        self.uni_sw: list[LabelAbs] = []
        self.uni_lg: list[LineSegment] = []
        self.uni_ce: list[LineSegment] = []
        self.uni_sig_on = True
        self.ut_side = 0
        self.ut_open = False
        self.ut_bar = NA_I
        self.ut_e = math.nan
        self.ut_sl = math.nan
        self.ut_tp1 = math.nan
        self.ut_tp2 = math.nan
        self.ut_tp3 = math.nan
        self.ut_best = 0
        self.ut_state = ''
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
        self.cisd_up_bar = 0
        self.cisd_dn_open = math.nan
        self.cisd_dn_bar = 0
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
        self.choch_real = False
        self.bull_fvg_bar = NA_I
        self.bear_fvg_bar = NA_I
        self.last_evt = '—'
        self.last_evt_bar = NA_I
        self.leg_idx = 0
        # ---- Sx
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
        self.cisd_up_ref = math.nan
        self.cisd_up_ref_bar = 0
        self.cisd_up_used = True
        self.cisd_dn_ref = math.nan
        self.cisd_dn_ref_bar = 0
        self.cisd_dn_used = True
        self.h_fvg_bt = math.nan
        self.h_fvg_bb = math.nan
        self.h_fvg_st = math.nan
        self.h_fvg_sb = math.nan
        self.h_fvg_b_bar = 0
        self.h_fvg_s_bar = 0
        # ---- Move (var mv) + scratch outputs
        self.mv_strong = False
        self.mv_fvg = 0
        self.ms_strong = False
        self.ms_fvg = 0
        self.ms_body_eff = 0.0
        self.ms_mixed = 0.0
        self.lo_idx = 0
        self.lo_px = math.nan
        # ---- per-bar Struct (st_*)
        self.st_swing_high = False
        self.st_swing_low = False
        self.st_bull_bos = False
        self.st_bear_bos = False
        self.st_bull_sweep = False
        self.st_bear_sweep = False
        self.st_bull_choch = False
        self.st_bear_choch = False
        self.st_int_bull = False
        self.st_int_bear = False
        self.st_weak_bull = False
        self.st_weak_bear = False
        self.st_pb_up = False
        self.st_pb_dn = False
        self.st_cisd_bull = False
        self.st_cisd_bear = False
        self.st_ch_lvl = math.nan
        self.st_ch_idx = 0
        self.st_trend = 'RANGE'
        self.st_move_phase = 'IMPULSIVE'
        # ---- per-bar Feat (ft_*)
        self.ft_new_bull_fvg = False
        self.ft_new_bear_fvg = False
        self.ft_disp_bull = False
        self.ft_disp_bear = False
        self.ft_swept_high = False
        self.ft_swept_low = False
        self.ft_swept_high_q = False
        self.ft_swept_low_q = False
        self.ft_swept_major = False
        self.ft_swept_kind = ''
        self.ft_swept_kind_hi = ''
        self.ft_swept_kind_lo = ''
        self.ft_swept_base_hi = ''
        self.ft_swept_base_lo = ''
        self.ft_bsl_above = 0
        self.ft_ssl_below = 0
        self.ft_at_demand = False
        self.ft_at_supply = False
        self.ft_at_support = False
        self.ft_at_resist = False
        self.ft_zb = new_zs()
        self.ft_zs = new_zs()
        self.ft_evt_up = ''
        self.ft_evt_dn = ''
        self.ft_htf_bias = 'NEUTRAL'
        self.ft_gate_up = 2
        self.ft_gate_dn = 2
        self.ft_htf_sweep_up = False
        self.ft_htf_sweep_dn = False
        self.ft_htf_manip_bull = False
        self.ft_htf_manip_bear = False
        self.ft_htf_rej_bull = False
        self.ft_htf_rej_bear = False
        self.ft_in_range = False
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
        # ---- globals (Pine var)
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
        # ---- drawings
        self.labs: list[LabelAbs] = []
        self.lns: list[LineSegment] = []
        self.h_lns: list[LineSegment] = []
        self.h_ext: list[bool] = []
        self.hi_line = LineSegment(ap(0.0, 0.0), ap(0.0, 0.0))
        self.lo_line = LineSegment(ap(0.0, 0.0), ap(0.0, 0.0))
        self.last_up = -1
        self.last_dn = -1
        self.up_stack = 0
        self.dn_stack = 0
        self.trade_lns: list[LineSegment] = []
        self.tl_sup_ln = LineSegment(ap(0.0, 0.0), ap(0.0, 0.0))
        self.tl_res_ln = LineSegment(ap(0.0, 0.0), ap(0.0, 0.0))
        self.tl_sup_on = False
        self.tl_res_on = False
        self.tl_sup_ext = False
        self.tl_res_ext = False
        self.tl_sup_t = 0.0
        self.tl_sup_p = 0.0
        self.tl_res_t = 0.0
        self.tl_res_p = 0.0
        # ---- own HTF / D / W candles (Pine request.security [1] + lookahead_on)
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
        # ---- panel
        self.dash = Table(position=RelativePosition(va.TOP, ha.LEFT, 0.03, 0.70), bg_color=color.rgba(19, 23, 34, 0.92), text_color=color.rgba(220, 224, 232, 1.0), frame_color=color.rgba(90, 96, 110, 1.0), grid_color=color.rgba(50, 55, 68, 1.0))
        self.lgd = Table(position=RelativePosition(va.TOP, ha.LEFT, 0.03, 0.55), bg_color=color.rgba(19, 23, 34, 0.92), text_color=color.rgba(220, 224, 232, 1.0), frame_color=color.rgba(90, 96, 110, 1.0), grid_color=color.rgba(50, 55, 68, 1.0))
        self.eng_bi = 0
        self.eng_close = math.nan
        self.bg_col = color.TRANSPARENT
        self.n_dr = 0
        self.p_rows = 0
        self.start_ts = -1.0
        self.start_str = '#'
        self.n_done = 0

    # =========================================================================
    def calc(self, start_date, dbg_stop, atr_len, swing_len, max_labels, max_lines, min_gap, lbl_mode, sym_kind, disp_gate, cisd_sweep, fvg_mode, max_fvg, show_pd, show_pw, sweep_qual, idm_sweep, max_levels, max_zones, sr_trade, ob_hp_only, tl_anchor, uni_win, uni_sig, uni_entry, uni_full, htf_mode, htf_manual, gate, gate_trend, c_look, arm_bars, entry_confirm, pd_gate, hpd, ssn_on, ssn_fx, ssn_lvl, fill_t, box_t, line_t, filled, lbl_font, zone_font, cap_call, lbl_off, ext_bars, d_struct, d_pb, d_weak_bos, d_cisd_all, d_fvg, d_fvg_mit, d_liq, d_liq_evt, d_liq_all, d_ob_diag, d_ob, d_brk, d_kl, d_sr, d_rcb, d_rjb, d_qm, d_uni, d_htf, d_htf_evt, d_bg, d_candle, d_panel, d_legend, dash_pos, dash_w, dash_h, dash_x, dash_y, dash_font, ix_rb, ix_hc, ix_hc_zone, ix_cd, ix_cd_lvl, ix_cd_close, ix_cd_imp, ix_inval, ix_conf, ix_win, ix_ev, ix_retest, ix_f_htf, ix_f_disp, ix_f_fvg, ix_f_sw, ix_fwin, ix_min, ix_mode, ix_lbl, ix_lines, ix_alert, uni_tf, uni_piv, uni_life, uni_minsz, uni_disp, pd_draw, pd_matrix, pd_sig, pd_lbl, rjb_rule, rjb_min, rjb_shift, rjb_raid, idm_line, ix_cd_tf):
        # fixed (former inputs, Pine defaults) — kept off the input list: Indie timed out with 192 inputs
        pin_mult = 2.0
        pin_ratio = 0.55
        star_prox = 1.0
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
        near_zone = 3.0
        range_len = 20
        range_max = 3.0
        pd_deep = 0.75
        atr_s = Atr.new(atr_len)
        self.n_dr = 0
        self.uni_on = d_uni
        self.uni_win = uni_win
        self.uni_sig_on = d_uni and uni_sig
        self.uni_full = d_uni and uni_full
        self.uni_mode = 0 if uni_tf == 'Classic' else (1 if uni_tf == 'HTF' else 2)
        self.pd_sig_m = 0 if pd_sig == 'Off' else (1 if pd_sig == 'LTF leg' else (2 if pd_sig == 'HTF range' else 3))
        self.pd_lbl_on = pd_lbl
        self.rj_on = rjb_rule == 'Raid + CHoCH / BOS'
        self.rj_min = rjb_min
        self.rj_shift = rjb_shift
        self.rj_raid = rjb_raid
        self.idm_on = idm_line
        self.pd_mx_on = pd_matrix
        self.box_t = box_t
        self.line_t = line_t
        self.lf = lbl_font
        self.zf = zone_font
        self.cap_cp = call_pos(cap_call)
        self.prec = self.info.price_precision
        self.tf_sec = float(self.time_frame.to_seconds())
        if not self.is_closed_bar:
            if self.is_last_bar:
                self.live_draw(d_panel, d_legend, dash_pos, dash_w, dash_h, dash_x, dash_y, dash_font, pd_deep, entry_confirm, kl_min)
            return plot.Background(self.bg_col), plot.Marker(math.nan), plot.Marker(math.nan), plot.Marker(math.nan), plot.Marker(math.nan), plot.Marker(math.nan), plot.Marker(math.nan), plot.Marker(math.nan), plot.Marker(math.nan), plot.Marker(math.nan), plot.Marker(math.nan)
        bi = self.bar_index
        if start_date != self.start_str:
            self.start_str = start_date
            self.start_ts = parse_ymd(start_date)
        if self.time[0] < self.start_ts:
            return plot.Background(color.TRANSPARENT), plot.Marker(math.nan), plot.Marker(math.nan), plot.Marker(math.nan), plot.Marker(math.nan), plot.Marker(math.nan), plot.Marker(math.nan), plot.Marker(math.nan), plot.Marker(math.nan), plot.Marker(math.nan), plot.Marker(math.nan)
        self.n_done += 1
        if dbg_stop[0:1] == '0':
            self.eng_bi = bi
            self.eng_close = self.close[0]
            if self.is_last_bar:
                self.live_draw(d_panel, d_legend, dash_pos, dash_w, dash_h, dash_x, dash_y, dash_font, pd_deep, entry_confirm, kl_min)
            return plot.Background(color.TRANSPARENT), plot.Marker(math.nan), plot.Marker(math.nan), plot.Marker(math.nan), plot.Marker(math.nan), plot.Marker(math.nan), plot.Marker(math.nan), plot.Marker(math.nan), plot.Marker(math.nan), plot.Marker(math.nan), plot.Marker(math.nan)
        if bi < 2 * swing_len + 4 or isnan(atr_s[0]) or atr_s[0] <= 0:
            return plot.Background(color.TRANSPARENT), plot.Marker(math.nan), plot.Marker(math.nan), plot.Marker(math.nan), plot.Marker(math.nan), plot.Marker(math.nan), plot.Marker(math.nan), plot.Marker(math.nan), plot.Marker(math.nan), plot.Marker(math.nan), plot.Marker(math.nan)
        atr = atr_s[0]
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
        self.t_now = t
        self.t_far = t + float(ext_bars) * self.tf_sec
        tier_all = lbl_mode == 'All events'
        tier_key = lbl_mode != 'Signals only'
        crypto = sym_kind == 'Crypto / stocks'
        sweep_ext_ok = sweep_qual == 'Include external'
        dbg = 9 if dbg_stop == 'All layers' else (1 if dbg_stop[0:1] == '1' else (2 if dbg_stop[0:1] == '2' else (3 if dbg_stop[0:1] == '3' else 4)))
        self.reset_bar()
        # ---------------------------------------------------------------- clocks
        off = self.ny_off(t)
        ny_loc = t + float(off) * 3600.0
        ny_min = int((ny_loc - math.floor(ny_loc / 86400.0) * 86400.0) / 60.0)
        s_t = t if crypto else t + float(off + 7) * 3600.0     # forex day = 17:00 New York
        day_id = int(math.floor(s_t / 86400.0))
        week_id = int(math.floor((s_t / 86400.0 + 3.0) / 7.0))
        # HTF pairing (f_htfAuto)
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
        self.htf_tag = ' ' + (str(hm) + 'm' if hm < 60 else (str(int(hm / 60)) + 'h' if hm < 1440 else self.htf_lbl))
        self.cd_h = ix_cd and ix_cd_tf == 'HTF' and float(hm) * 60.0 > tf_sec and (hm < 1440 or htf_mode == 'Manual')
        self.cd_k = max(int(float(hm) * 60.0 / tf_sec), 1)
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
                self.hh_t = self.hc_t
                if len(self.hh_c) > 40:
                    self.hh_o.pop(0)
                    self.hh_h.pop(0)
                    self.hh_l.pop(0)
                    self.hh_c.pop(0)
                new_htf = True
            self.hb_cur = hb
            self.hc_t = t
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
        h_h2 = self.hh_h[nh - 2] if nh >= 2 else math.nan
        h_l2 = self.hh_l[nh - 2] if nh >= 2 else math.nan
        h_c2 = self.hh_c[nh - 2] if nh >= 2 else math.nan
        h_h3 = self.hh_h[nh - 3] if nh >= 3 else math.nan
        h_l3 = self.hh_l[nh - 3] if nh >= 3 else math.nan
        h_ph = lst_piv_hi(self.hh_h, htf_swing)
        h_pl = lst_piv_lo(self.hh_l, htf_swing)
        # D / W (PDH/PDL · PWH/PWL)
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
        # sessions (New York killzones, DST-aware)
        in_asia = intra and ny_min >= 1200
        in_lon = intra and ny_min >= 120 and ny_min < 300
        in_ny = intra and ny_min >= 420 and ny_min < 600
        asia_end = intra and (not in_asia) and self.in_asia_prev
        ny_mid = intra and ny_min < 5
        if ny_mid and not self.ny_mid_prev:
            self.ny_open = o
        self.ny_mid_prev = ny_mid
        # ------------------------------------------------------- ORCHESTRATION
        ref_lo = nz(self.cur_low, l1)
        ref_hi = nz(self.cur_high, h1)
        pre_high = self.cur_high
        pre_low = self.cur_low
        pre_high_idx = self.cur_high_idx
        pre_low_idx = self.cur_low_idx
        pre_trend = self.trend
        # L0 candle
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
        pin_bull = dn_wick >= pin_mult * body and dn_r >= pin_ratio and up_wick <= body
        pin_bear = up_wick >= pin_mult * body and up_r >= pin_ratio and dn_wick <= body
        engulf_bull = is_bull and c >= o1 and o <= c1 and c1 < o1
        engulf_bear = is_bear and c <= o1 and o >= c1 and c1 > o1
        star_bear = pin_bear and abs(h - ref_hi) <= atr * star_prox
        ok_bull = ifc_any or c > o
        ok_bear = ifc_any or c < o
        ifc_bull = l < ref_lo and ok_bull and dn_wick >= ifc_mult * body
        ifc_bear = h > ref_hi and ok_bear and up_wick >= ifc_mult * body
        manip_bull = l < l1 and c > h1 and c > o and dn_r >= manip_wick
        manip_bear = h > h1 and c < l1 and c < o and up_r >= manip_wick
        # L2 FVG
        self.f_fvg(atr, fvg_min, fvg_mode, max_fvg, fvg_age, d_fvg, d_fvg_mit)
        # L1 structure
        disp_ok = disp_gate == 'Off' or (body_r >= disp_body and rng >= atr * disp_rng)
        sw_h = piv_hi(self.high, swing_len, bi + 1)
        sw_l = piv_lo(self.low, swing_len, bi + 1)
        self.f_structure(sw_h, sw_l, disp_ok, atr * disp_dist, pend_bars, fail_max, swing_len, range_bars, fail_bars, cisd_sweep, arm_bars)
        if dbg <= 1:
            self.eng_bi = bi
            self.eng_close = c
            if self.is_last_bar:
                self.live_draw(d_panel, d_legend, dash_pos, dash_w, dash_h, dash_x, dash_y, dash_font, pd_deep, entry_confirm, kl_min)
            return plot.Background(color.TRANSPARENT), plot.Marker(math.nan), plot.Marker(math.nan), plot.Marker(math.nan), plot.Marker(math.nan), plot.Marker(math.nan), plot.Marker(math.nan), plot.Marker(math.nan), plot.Marker(math.nan), plot.Marker(math.nan), plot.Marker(math.nan)
        # L2 strength (event-driven)
        bos_evt = self.st_bull_bos or self.st_bear_bos
        wk_evt = self.st_weak_bull or self.st_weak_bear or self.st_int_bull or self.st_int_bear
        if bos_evt or wk_evt:
            self.move_strength(self.leg_idx, bi, atr, self.st_bull_bos or self.st_weak_bull or self.st_int_bull, max_move, min_fvg_str, body_eff, mix_max, speed_min)
            self.mv_strong = self.ms_strong
            self.mv_fvg = self.ms_fvg
        if self.st_bull_choch or self.st_bear_choch:
            self.move_strength(self.leg_idx, bi, atr, self.st_bull_choch, max_move, min_fvg_str, body_eff, mix_max, speed_min)
            self.choch_real = self.ms_fvg >= 1
        self.ft_disp_bull = self.st_bull_bos and self.mv_strong
        self.ft_disp_bear = self.st_bear_bos and self.mv_strong
        # sessions feature + Asia range liquidity
        self.ft_sess_name = 'London' if in_lon else ('NY' if in_ny else ('Asia' if in_asia else ''))
        ssn_filt = ssn_on or (ssn_fx and not crypto)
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
            self.add_level(atr, self.asia_hi, bi, True, 'SESH', True, d_liq, eq_tol)
            self.add_level(atr, self.asia_lo, bi, False, 'SESL', True, d_liq, eq_tol)
        self.in_asia_prev = in_asia
        # L3 liquidity
        ext_hi = self.hh_n(ext_lb, 0) if not isnan(sw_h) else math.nan
        ext_lo = self.ll_n(ext_lb, 0) if not isnan(sw_l) else math.nan
        self.f_liq(atr, sw_h, sw_l, ext_hi, ext_lo, n_day, n_week, d_liq, swing_len, eq_tol, near_zone, touch_tol, run_close, run_body, fail_bars, touch_cd, ext_lb, sweep_ext_ok, max_levels)
        # L4 zones
        self.f_zones(atr, sw_h, sw_l, swing_len, zone_max_h, sweep_win, rjb_wick, rjb_bars, qm_bars, kl_left, kl_min, sr_trade, ob_hp_only, rcb_fib, rjb_pend, prop_win, prop_imp, touch_cd, max_zones, zone_age, d_sr, d_kl, d_ob, d_brk, d_rcb, d_rjb, d_qm)
        if d_uni and self.uni_mode != 0:
            self.f_ux(new_htf, hm, uni_piv, uni_life, uni_minsz, uni_disp, t)
        if d_uni:
            self.f_uni()
        if dbg <= 2:
            self.eng_bi = bi
            self.eng_close = c
            if self.is_last_bar:
                self.live_draw(d_panel, d_legend, dash_pos, dash_w, dash_h, dash_x, dash_y, dash_font, pd_deep, entry_confirm, kl_min)
            return plot.Background(color.TRANSPARENT), plot.Marker(math.nan), plot.Marker(math.nan), plot.Marker(math.nan), plot.Marker(math.nan), plot.Marker(math.nan), plot.Marker(math.nan), plot.Marker(math.nan), plot.Marker(math.nan), plot.Marker(math.nan), plot.Marker(math.nan)
        # L5 HTF
        self.f_htf(new_htf, h_o1, h_h1, h_l1, h_c1, h_h2, h_l2, h_c2, h_ph, h_pl, h_h3, h_l3, sweep_val, manip_wick, rej_w)
        gate_tr = pre_trend if gate_trend == 'Entering bar' else self.st_trend
        self.ft_gate_up = self.f_gate(gate, self.ft_htf_bias, gate_tr, True)
        self.ft_gate_dn = self.f_gate(gate, self.ft_htf_bias, gate_tr, False)
        # Premium / Discount (current leg)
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
        self.pd_ok_l = pd_in
        self.pd_hv = pd_hi
        self.pd_lv = pd_lo
        self.pd_bull = 1 if bull_pd else (-1 if bear_pd else 0)
        self.pd_ix = self.major_low_idx if bull_pd else (self.major_high_idx if bear_pd else min(self.cur_high_idx, self.cur_low_idx))
        self.pd_atr = atr
        self.rj_pd = self.ft_pd_pct
        if pd_gate and pd_in and not self.ft_pd_beyond:
            if not self.ft_in_discount:
                self.ft_gate_up = 0
            if not self.ft_in_premium:
                self.ft_gate_dn = 0
        # E-3 context-qualified internal sweep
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
        # E-7 HTF dealing range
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
        # PD array: HTF dealing range (start = bar its anchor / bias changed); `hpd` only shows / hides the % in the panel
        hpd_ok = hb_bias != 'NEUTRAL' and (not isnan(hpd_hi)) and (not isnan(hpd_lo)) and hpd_hi > hpd_lo
        self.hpd_pct = max(0.0, min(1.0, (c - hpd_lo) / (hpd_hi - hpd_lo))) if hpd_ok else math.nan
        self.ft_htf_pd_pct = self.hpd_pct if hpd else math.nan
        hpd_anc = hpd_lo if hb_bias == 'BULL' else hpd_hi
        if hpd_ok and (hb_bias != self.hpd_bias or nz(hpd_anc, -1.0) != nz(self.hpd_anc, -1.0)):
            self.hpd_t0 = t
        self.hpd_bias = hb_bias
        self.hpd_anc = hpd_anc
        self.hpd_ok = hpd_ok
        self.hpd_hv = hpd_hi
        self.hpd_lv = hpd_lo
        if d_uni and uni_sig:
            self.f_uni_sig(atr, uni_entry, filled, fill_t, max_labels, lbl_off, t)
        # panel: last structural event
        if self.st_bull_choch or self.st_bear_choch:
            self.last_evt = ('CHoCH▲' if self.st_bull_choch else 'CHoCH▼') + (' (real)' if self.choch_real else ' (fake)')
            self.last_evt_bar = bi
        elif bos_evt:
            self.last_evt = ('BOS▲' if self.st_bull_bos else 'BOS▼') + (' strong' if self.mv_strong else ' weak')
            self.last_evt_bar = bi
        elif (self.st_cisd_bull or self.st_cisd_bear) and not self.cd_h:
            self.last_evt = 'CISD▲' if self.st_cisd_bull else 'CISD▼'
            self.last_evt_bar = bi
        elif self.ft_swept_high or self.ft_swept_low:
            self.last_evt = 'SWEEP ' + self.ft_swept_kind
            self.last_evt_bar = bi
        # P7b features
        self.ft_in_range = False
        if self.is_last_bar and self.bars_since_evt >= range_len:
            self.ft_in_range = (self.hh_n(range_len, 0) - self.ll_n(range_len, 0)) <= atr * range_max
        for g in self.fvgs:
            if ((not g.mitigated) or g.mit_idx == bi) and g.idx < bi - 1:
                if g.is_bull and l <= g.top and h >= g.bottom and c >= g.bottom:
                    self.ft_at_bull_fvg = True
                if (not g.is_bull) and h >= g.bottom and l <= g.top and c <= g.top:
                    self.ft_at_bear_fvg = True
        if self.ft_new_bull_fvg:
            self.bull_fvg_bar = bi
        if self.ft_new_bear_fvg:
            self.bear_fvg_bar = bi
        rel_cnt_bear = (1 if (self.ft_htf_rej_bear or self.ft_htf_sweep_up) else 0) + (1 if bi - self.bear_fvg_bar <= 3 else 0) + (1 if bi - self.swept_high_bar <= 5 else 0)
        rel_cnt_bull = (1 if (self.ft_htf_rej_bull or self.ft_htf_sweep_dn) else 0) + (1 if bi - self.bull_fvg_bar <= 3 else 0) + (1 if bi - self.swept_low_bar <= 5 else 0)
        cisd_rel = rel_cnt_bear if self.st_cisd_bear else (rel_cnt_bull if self.st_cisd_bull else 0)
        # ICT+ : Reclaimed Block / Hidden CHoCH / CISD -> retest -> confirm -> BUY / SELL
        for ixk in range(10):
            self.ix_mk[ixk] = math.nan
        self.ix_on = ix_rb or ix_hc or ix_cd
        if self.ix_on:
            strong = ix_conf == 'Strong candle'
            cf_b = is_bull and ((not strong) or engulf_bull or pin_bull or c > h1)
            cf_s = is_bear and ((not strong) or engulf_bear or pin_bear or c < l1)
            self.cd_new = self.cd_h and new_htf
            if self.cd_new:
                self.f_cdh(atr, ix_cd_lvl, ix_cd_close, ix_cd_imp, ix_ev, lbl_off)
            self.f_ix(atr, cf_b, cf_s, pre_trend, ix_rb, ix_hc, ix_cd and not self.cd_h, ix_hc_zone, ix_cd_lvl, ix_cd_close, ix_cd_imp, ix_inval == 'Close', ix_win, ix_fwin, ix_retest, ix_ev, ix_f_htf, ix_f_disp, ix_f_fvg, ix_f_sw, ix_min, ix_mode, ix_lbl, ix_lines, filled, fill_t, max_labels, lbl_off, t)
            if not ix_alert:
                for ixk2 in range(10):
                    self.ix_mk[ixk2] = math.nan
        # M64 trendline engine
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
        draw_tl_on = True
        if draw_tl_on:
            self.draw_tl(tl_sup_valid, tl_res_valid, slope_s, slope_r, tl_s, tl_r, t)
        # ---------------------------------------------------- labels (structure / events; setup signals = SIGNALS indicator)
        if tier_key or d_pb or d_candle or self.ft_evt_up != '' or self.ft_evt_dn != '':
            choch_base = 'CHoCH' if self.choch_real else 'CHoCH?'
            cisd_hp = cisd_rel >= 2
            xu_t = ''
            xu_c = self.c_bull
            xu_r = 0
            ev_up = self.ft_evt_up
            ev_up_t = ev_up[0:1] == 'T'
            ev_up_b = ev_up[0:3] == 'BRK'
            if d_struct and tier_key and self.st_bull_choch and (tier_all or self.choch_real):
                xu_t = choch_base + ('✕' if (self.swept_low_bar >= 0 and bi - self.swept_low_bar <= 10) else '') + '▲'
                xu_c = self.c_bull if self.choch_real else self.c_inv
                xu_r = 2
            elif d_struct and tier_key and (self.st_bull_bos or (d_weak_bos and self.st_weak_bull)):
                xu_t = ('BOS▲ ·' + str(self.mv_fvg) + 'FVG') if self.ft_disp_bull else ('BOS▲ weak' if self.st_weak_bull else 'BOS▲')
                xu_c = self.c_bull if self.ft_disp_bull else self.c_inv
                xu_r = 3
            elif d_struct and tier_all and self.st_int_bull:
                xu_t = 'iBOS▲'
                xu_c = self.c_inv
                xu_r = 3
            elif d_struct and (tier_all or (tier_key and cisd_hp)) and self.st_cisd_bull and (not self.cd_h) and (d_cisd_all or pre_trend != 'BULLISH'):
                xu_t = 'CISD▲' + ('★' if cisd_hp else '')
                xu_r = 4
            elif d_liq_evt and tier_key and self.ft_swept_low and (d_liq_all or self.ft_swept_major):
                xu_t = 'SWEEP✕ ' + self.ft_swept_base_lo
                xu_r = 5
            elif ev_up != '' and (d_ob_diag or not ev_up_t) and (tier_all or ev_up_b):
                xu_t = ev_up
                xu_c = self.c_brk if ev_up_b else (self.c_inv if ev_up_t else self.c_bull)
                xu_r = 6
            elif d_htf_evt and tier_key and new_htf and self.ft_htf_sweep_dn and self.h_bar_count == self.sweep_dn_at:
                xu_t = 'HTF SWEEP↓'
                xu_r = 7
            elif d_htf_evt and tier_key and new_htf and self.ft_htf_manip_bull:
                xu_t = 'HTF MANIP▲'
                xu_r = 8
            elif d_pb and self.st_pb_up:
                xu_t = 'PB✓'
                xu_r = 11
            elif d_candle and (pin_bull or ifc_bull or manip_bull or engulf_bull):
                xu_t = 'IFC▲' if ifc_bull else ('MAN▲' if manip_bull else ('PIN▲' if pin_bull else 'ENG▲'))
                xu_r = 12
            xd_t = ''
            xd_c = self.c_bear
            xd_r = 0
            ev_dn = self.ft_evt_dn
            ev_dn_t = ev_dn[0:1] == 'T'
            ev_dn_b = ev_dn[0:3] == 'BRK'
            if d_struct and tier_key and self.st_bear_choch and (tier_all or self.choch_real):
                xd_t = choch_base + ('✕' if (self.swept_high_bar >= 0 and bi - self.swept_high_bar <= 10) else '') + '▼'
                xd_c = self.c_bear if self.choch_real else self.c_inv
                xd_r = 2
            elif d_struct and tier_key and (self.st_bear_bos or (d_weak_bos and self.st_weak_bear)):
                xd_t = ('BOS▼ ·' + str(self.mv_fvg) + 'FVG') if self.ft_disp_bear else ('BOS▼ weak' if self.st_weak_bear else 'BOS▼')
                xd_c = self.c_bear if self.ft_disp_bear else self.c_inv
                xd_r = 3
            elif d_struct and tier_all and self.st_int_bear:
                xd_t = 'iBOS▼'
                xd_c = self.c_inv
                xd_r = 3
            elif d_struct and (tier_all or (tier_key and cisd_hp)) and self.st_cisd_bear and (not self.cd_h) and (d_cisd_all or pre_trend != 'BEARISH'):
                xd_t = 'CISD▼' + ('★' if cisd_hp else '')
                xd_r = 4
            elif d_liq_evt and tier_key and self.ft_swept_high and (d_liq_all or self.ft_swept_major):
                xd_t = 'SWEEP✕ ' + self.ft_swept_base_hi
                xd_r = 5
            elif d_struct and tier_all and (self.st_bull_sweep or self.st_bear_sweep) and (not self.ft_swept_high) and not self.ft_swept_low:
                xd_t = '✖SWEEP'
                xd_c = self.c_inv
                xd_r = 6
            elif ev_dn != '' and (d_ob_diag or not ev_dn_t) and (tier_all or ev_dn_b):
                xd_t = ev_dn
                xd_c = self.c_brk if ev_dn_b else (self.c_inv if ev_dn_t else self.c_bear)
                xd_r = 7
            elif d_htf_evt and tier_key and new_htf and self.ft_htf_sweep_up and self.h_bar_count == self.sweep_up_at:
                xd_t = 'HTF SWEEP↑'
                xd_r = 8
            elif d_htf_evt and tier_key and new_htf and self.ft_htf_manip_bear:
                xd_t = 'HTF MANIP▼'
                xd_r = 9
            elif d_pb and self.st_pb_dn:
                xd_t = 'PB✓'
                xd_r = 12
            elif d_candle and (pin_bear or ifc_bear or manip_bear or engulf_bear or star_bear):
                xd_t = 'IFC▼' if ifc_bear else ('MAN▼' if manip_bear else ('SS' if star_bear else ('PIN▼' if pin_bear else 'ENG▼')))
                xd_r = 13
            stack_win = min_gap * 2
            if xu_t != '' and (self.last_up < 0 or bi - self.last_up >= min_gap or (xu_r >= 1 and xu_r <= 5)):
                if self.last_up >= 0 and bi - self.last_up <= stack_win:
                    self.up_stack = min(self.up_stack + 1, 4)
                else:
                    self.up_stack = max(self.up_stack - 1, 0)
                self.add_label(True, l - atr * lbl_off - atr * lbl_off * 2.0 * float(self.up_stack), xu_t, xu_c, filled, fill_t, max_labels, t)
                self.last_up = bi
            if xd_t != '' and (self.last_dn < 0 or bi - self.last_dn >= min_gap or (xd_r >= 1 and xd_r <= 5)):
                if self.last_dn >= 0 and bi - self.last_dn <= stack_win:
                    self.dn_stack = min(self.dn_stack + 1, 4)
                else:
                    self.dn_stack = max(self.dn_stack - 1, 0)
                self.add_label(False, h + atr * lbl_off + atr * lbl_off * 2.0 * float(self.dn_stack), xd_t, xd_c, filled, fill_t, max_labels, t)
                self.last_dn = bi
        # ---------------------------------------------------- structure lines
        if d_struct:
            if (self.st_bull_bos or self.st_weak_bull or self.st_int_bull) and not isnan(pre_high):
                self.ev_line(pre_high_idx, pre_high, ca(self.c_bull if self.st_bull_bos else self.c_inv, 20), line_style.SOLID if self.st_bull_bos else line_style.DOTTED, max_lines, t)
            if (self.st_bear_bos or self.st_weak_bear or self.st_int_bear) and not isnan(pre_low):
                self.ev_line(pre_low_idx, pre_low, ca(self.c_bear if self.st_bear_bos else self.c_inv, 20), line_style.SOLID if self.st_bear_bos else line_style.DOTTED, max_lines, t)
            if self.st_bull_sweep and not isnan(pre_high):
                self.ev_line(pre_high_idx, pre_high, ca(self.c_inv, 30), line_style.DASHED, max_lines, t)
            if self.st_bear_sweep and not isnan(pre_low):
                self.ev_line(pre_low_idx, pre_low, ca(self.c_inv, 30), line_style.DASHED, max_lines, t)
            if self.st_bull_choch and not isnan(self.st_ch_lvl):
                self.ev_line(self.st_ch_idx, self.st_ch_lvl, ca(self.c_bull if self.choch_real else self.c_inv, 10), line_style.SOLID if self.choch_real else line_style.DASHED, max_lines, t)
            if self.st_bear_choch and not isnan(self.st_ch_lvl):
                self.ev_line(self.st_ch_idx, self.st_ch_lvl, ca(self.c_bear if self.choch_real else self.c_inv, 10), line_style.SOLID if self.choch_real else line_style.DASHED, max_lines, t)
            if self.st_cisd_bear and (not self.cd_h) and not isnan(self.cisd_up_ref):
                self.ev_line(max(self.cisd_up_ref_bar, bi - 30), self.cisd_up_ref, ca(self.c_bear, 40), line_style.DOTTED, max_lines, t)
            if self.st_cisd_bull and (not self.cd_h) and not isnan(self.cisd_dn_ref):
                self.ev_line(max(self.cisd_dn_ref_bar, bi - 30), self.cisd_dn_ref, ca(self.c_bull, 40), line_style.DOTTED, max_lines, t)
            if (not isnan(self.major_high)) and self.major_high != self.hi_px:
                self.hi_px = self.major_high
                self.hi_line.point_a = ap(self.bt(self.major_high_idx), self.major_high)
                self.hi_line.point_b = ap(self.t_far, self.major_high)
                self.hi_line.color = ca(self.c_bear, 50)
                self.hi_line.line_style = line_style.DASHED
                if self.ok_d():
                    self.chart.draw(self.hi_line)
            if (not isnan(self.major_low)) and self.major_low != self.lo_px2:
                self.lo_px2 = self.major_low
                self.lo_line.point_a = ap(self.bt(self.major_low_idx), self.major_low)
                self.lo_line.point_b = ap(self.t_far, self.major_low)
                self.lo_line.color = ca(self.c_bull, 50)
                self.lo_line.line_style = line_style.DASHED
                if self.ok_d():
                    self.chart.draw(self.lo_line)
        # HTF candle O/H/L/C levels
        if d_htf and new_htf and not isnan(h_c1):
            self.htf_lines(h_o1, h_h1, h_l1, h_c1, c_look, t)
        if idm_line:
            self.idm_paint()
        # PD array draw (last engine step: on a realtime bar it waits one bar when the update is already busy)
        self.pd_paint(pd_draw == 'LTF + HTF' or pd_draw == 'LTF leg', pd_draw == 'LTF + HTF' or pd_draw == 'HTF range')
        # bias tint + panel snapshot
        self.bg_col = color.TRANSPARENT
        if d_bg:
            if self.ft_htf_bias == 'BULL':
                self.bg_col = ca(self.c_bull, 94)
            elif self.ft_htf_bias == 'BEAR':
                self.bg_col = ca(self.c_bear, 94)
        self.eng_bi = bi
        self.eng_close = c
        if self.is_last_bar:
            self.live_draw(d_panel, d_legend, dash_pos, dash_w, dash_h, dash_x, dash_y, dash_font, pd_deep, entry_confirm, kl_min)
        return plot.Background(self.bg_col), plot.Marker(self.ix_mk[0]), plot.Marker(self.ix_mk[1]), plot.Marker(self.ix_mk[2]), plot.Marker(self.ix_mk[3]), plot.Marker(self.ix_mk[4]), plot.Marker(self.ix_mk[5]), plot.Marker(self.ix_mk[6]), plot.Marker(self.ix_mk[7]), plot.Marker(self.ix_mk[8]), plot.Marker(self.ix_mk[9])

    # =========================================================================
    # small helpers
    # =========================================================================
    def ny_off(self, ts: float) -> int:
        # US DST: 2nd Sunday of March 07:00 UTC .. 1st Sunday of November 06:00 UTC (cached per year)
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
        # time of bar `idx` (Pine bar_index x-coordinate)
        off = self.bar_index - idx
        if off < 0:
            off = 0
        if off <= 515:
            return self.time[off]
        return self.time[0] - float(off) * self.tf_sec

    def hh_n(self, n: int, start: int) -> float:
        # highest high of n bars starting `start` bars back (Pine ta.highest(high, n)[start])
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
        z.kl = 0
        z.dep_strong = False
        z.pend = False

    def reset_bar(self) -> None:
        self.st_swing_high = False
        self.st_swing_low = False
        self.st_bull_bos = False
        self.st_bear_bos = False
        self.st_bull_sweep = False
        self.st_bear_sweep = False
        self.st_bull_choch = False
        self.st_bear_choch = False
        self.st_int_bull = False
        self.st_int_bear = False
        self.st_weak_bull = False
        self.st_weak_bear = False
        self.st_pb_up = False
        self.st_pb_dn = False
        self.st_cisd_bull = False
        self.st_cisd_bear = False
        self.st_ch_lvl = math.nan
        self.st_ch_idx = 0
        self.ft_new_bull_fvg = False
        self.ft_new_bear_fvg = False
        self.ft_disp_bull = False
        self.ft_disp_bear = False
        self.ft_swept_high = False
        self.ft_swept_low = False
        self.ft_swept_high_q = False
        self.ft_swept_low_q = False
        self.ft_swept_major = False
        self.ft_swept_kind = ''
        self.ft_swept_kind_hi = ''
        self.ft_swept_kind_lo = ''
        self.ft_swept_base_hi = ''
        self.ft_swept_base_lo = ''
        self.ft_bsl_above = 0
        self.ft_ssl_below = 0
        self.ft_at_demand = False
        self.ft_at_supply = False
        self.ft_at_support = False
        self.ft_at_resist = False
        self.zs_clear(self.ft_zb)
        self.zs_clear(self.ft_zs)
        self.ft_evt_up = ''
        self.ft_evt_dn = ''
        self.ft_gate_up = 2
        self.ft_gate_dn = 2
        self.ft_htf_manip_bull = False
        self.ft_htf_manip_bear = False
        self.ft_htf_rej_bull = False
        self.ft_htf_rej_bear = False
        self.ft_in_range = False
        self.ft_at_bull_fvg = False
        self.ft_at_bear_fvg = False
        self.ft_pd_pct = 0.5
        self.ft_in_discount = False
        self.ft_in_premium = False
        self.ft_pd_beyond = False

    # =========================================================================
    # L2 FVG engine
    # =========================================================================
    def f_fvg(self, aV: float, fvg_min: float, fvg_mode: str, max_fvg: int, fvg_age: int, draw_on: bool, keep_mit: bool) -> None:
        bi = self.bar_index
        l = self.low[0]
        h = self.high[0]
        min_h = aV * fvg_min
        if bi > 2:
            if l > self.high[2] and (l - self.high[2]) >= min_h:
                self.fvg_push(Fvg(l, self.high[2], bi - 1, True, False, 0, draw_on))
                self.ft_new_bull_fvg = True
            if h < self.low[2] and (self.low[2] - h) >= min_h:
                self.fvg_push(Fvg(self.low[2], h, bi - 1, False, False, 0, draw_on))
                self.ft_new_bear_fvg = True
        for i in range(len(self.fvgs) - 1, -1, -1):
            g = self.fvgs[i]
            if (not g.mitigated) and g.idx < bi - 1:
                mid = (g.top + g.bottom) * 0.5
                lvl = mid
                if fvg_mode == 'TOUCH':
                    lvl = g.top if g.is_bull else g.bottom
                elif fvg_mode == 'FULL':
                    lvl = g.bottom if g.is_bull else g.top
                hit = (l <= lvl) if g.is_bull else (h >= lvl)
                if hit:
                    g.mitigated = True
                    g.mit_idx = bi
                    if g.has_bx:
                        rx = self.fvg_bx[i]
                        if keep_mit:
                            rx.point_b = ap(self.t_now, g.bottom)
                            rx.bg_color = ca(self.c_inv, 92)
                            rx.line_color = color.TRANSPARENT
                            if self.ok_d():
                                self.chart.draw(rx)
                        else:
                            if self.ok_e():
                                self.chart.erase(rx)
                            g.has_bx = False
            if g.mitigated and bi - g.mit_idx > fvg_age:
                if g.has_bx:
                    if self.ok_e():
                        self.chart.erase(self.fvg_bx[i])
                self.fvgs.pop(i)
                self.fvg_bx.pop(i)
        while len(self.fvgs) > max_fvg:
            if self.fvgs[0].has_bx:
                if self.ok_e():
                    self.chart.erase(self.fvg_bx[0])
            self.fvgs.pop(0)
            self.fvg_bx.pop(0)

    def fvg_push(self, g: Fvg) -> None:
        col = self.c_bull if g.is_bull else self.c_bear
        rx = Rectangle(ap(self.bt(g.idx), g.top), ap(self.t_far, g.bottom), line_color=color.TRANSPARENT, bg_color=ca(col, self.box_t))
        if g.has_bx:
            if self.ok_d():
                self.chart.draw(rx)
        self.fvgs.append(g)
        self.fvg_bx.append(rx)

    def fvg_near(self, is_bull: bool, from_idx: int, to_idx: int) -> float:
        for g in self.fvgs:
            if g.is_bull == is_bull and g.idx >= from_idx and g.idx <= to_idx:
                return g.bottom if is_bull else g.top
        return math.nan

    # =========================================================================
    # legs / move strength
    # =========================================================================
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
            self.ms_body_eff = body_sum / range_sum if range_sum > 0 else 0.0
            self.ms_mixed = float(flips) / float(cnt - 1) if cnt > 1 else 0.0
            off_to = min(max(bi - to_bar, 0), 499)
            off_from = min(max(bi - fb, 0), 499)
            net_move = abs(self.close[off_to] - self.open[off_from])
            speed = net_move / float(cnt) / aV
            self.ms_strong = fc >= min_fvg_str and self.ms_body_eff >= body_eff and self.ms_mixed <= mix_max and speed >= speed_min

    # =========================================================================
    # L1 structure engine
    # =========================================================================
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
        self.st_bull_sweep = (not isnan(self.cur_high)) and (not self.hi_broken) and h > self.cur_high and c <= self.cur_high
        self.st_bear_sweep = (not isnan(self.cur_low)) and (not self.lo_broken) and l < self.cur_low and c >= self.cur_low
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
            self.st_pb_up = True
            self.pb_up_armed = False
        if isnan(self.lo_maker_low) or l <= self.lo_maker_low:
            self.lo_maker_low = l
            self.lo_maker_high = h
            self.pb_dn_armed = True
        elif self.pb_dn_armed and h > self.lo_maker_high:
            self.st_pb_dn = True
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
            self.cisd_up_bar = bi
        if c < o and not (self.close[1] < self.open[1]):
            self.cisd_dn_open = o
            self.cisd_dn_bar = bi
        if h >= self.hi_maker_high and not isnan(self.cisd_up_open):
            self.cisd_up_ref = self.cisd_up_open
            self.cisd_up_ref_bar = self.cisd_up_bar
            self.cisd_up_used = False
        if l <= self.lo_maker_low and not isnan(self.cisd_dn_open):
            self.cisd_dn_ref = self.cisd_dn_open
            self.cisd_dn_ref_bar = self.cisd_dn_bar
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
        if self.trend == 'RANGE':
            self.st_move_phase = 'RANGE'
        elif (self.trend == 'BULLISH' and (not isnan(self.cur_high)) and c >= self.cur_high) or (self.trend == 'BEARISH' and (not isnan(self.cur_low)) and c <= self.cur_low):
            self.st_move_phase = 'IMPULSIVE'
        else:
            self.st_move_phase = 'RETRACEMENT'

    # =========================================================================
    # L3 liquidity
    # =========================================================================
    def lvl_color(self, L: Liq) -> Color:
        if L.pooled:
            return self.c_pool
        if is_pdpw(L.kind):
            return self.c_neut
        return self.c_bear if L.is_high else self.c_bull

    def lv_resolve(self, i: int, res: str) -> None:
        L = self.lv[i]
        L.done = True
        L.result = res
        if L.has_ln:
            ln = self.lv_ln[i]
            ln.point_b = ap(self.t_now, L.price)
            ln.line_style = line_style.DOTTED if res == 'SWEEP' else line_style.SOLID
            ln.color = ca(self.lvl_color(L) if res == 'SWEEP' else self.c_neut, min(self.line_t + 30, 100))
            if self.ok_d():
                self.chart.draw(ln)

    def lv_del(self, i: int) -> None:
        if self.lv[i].has_ln:
            if self.ok_e():
                self.chart.erase(self.lv_ln[i])
        if self.lv[i].has_lb:
            if self.ok_e():
                self.chart.erase(self.lv_lb[i])
        self.lv.pop(i)
        self.lv_ln.pop(i)
        self.lv_lb.pop(i)

    def lv_pool_style(self, i: int, lbl_idx: int, draw_on: bool) -> None:
        L = self.lv[i]
        col = self.lvl_color(L)
        if L.has_ln:
            ln = self.lv_ln[i]
            ln.point_a = ap(ln.point_a.time, L.price)
            ln.point_b = ap(ln.point_b.time, L.price)
            ln.line_width = 2
            ln.line_style = line_style.DASHED
            ln.color = ca(col, self.line_t)
            if self.ok_d():
                self.chart.draw(ln)
        if L.has_lb:
            lb = self.lv_lb[i]
            lb.text = lvl_text(L)
            lb.text_color = col
            if self.ok_d():
                self.chart.draw(lb)
        elif draw_on:
            lb2 = LabelAbs(lvl_text(L), ap(self.bt(lbl_idx), L.price), font_size=self.zf, text_color=col, bg_color=color.TRANSPARENT, callout_position=self.cap_cp)
            self.lv_lb[i] = lb2
            L.has_lb = True
            if self.ok_d():
                self.chart.draw(lb2)

    def add_level(self, aV: float, price: float, idx: int, is_high: bool, kind: str, ext: bool, draw_on: bool, eq_tol: float) -> bool:
        bi = self.bar_index
        merged = False
        n = len(self.lv)
        if n > 0 and (kind == 'BSL' or kind == 'SSL'):
            for i in range(n - 1, -1, -1):
                L = self.lv[i]
                fam_ok = L.kind == 'BSL' or L.kind == 'SSL' or L.kind == 'EQH' or L.kind == 'EQL'
                if (not L.done) and fam_ok and L.is_high == is_high and abs(L.price - price) <= aV * eq_tol:
                    L.kind = 'EQH' if is_high else 'EQL'
                    L.touches += 1
                    L.last_touch = bi
                    L.price = (L.price + price) * 0.5
                    L.pooled = True
                    self.lv_pool_style(i, idx, draw_on)
                    merged = True
                    break
        if not merged:
            L2 = Liq(price, idx, is_high, kind, ext, 1, bi, 0, False, False, '', math.nan, draw_on, False)
            ln = LineSegment(ap(self.bt(idx), price), ap(self.t_far, price), color=ca(self.lvl_color(L2), self.line_t), line_style=line_style.DOTTED, line_width=1)
            if draw_on:
                if self.ok_d():
                    self.chart.draw(ln)
            self.lv.append(L2)
            self.lv_ln.append(ln)
            self.lv_lb.append(LabelAbs('', ap(0.0, 0.0)))
        return merged

    def f_liq(self, aV: float, sw_h: float, sw_l: float, e_hi: float, e_lo: float, n_day: bool, n_week: bool, draw_on: bool, swing_len: int, eq_tol: float, near_zone: float, touch_tol: float, run_close: float, run_body: float, fail_bars: int, touch_cd: int, ext_lb: int, sweep_ext_ok: bool, max_levels: int) -> None:
        bi = self.bar_index
        h = self.high[0]
        l = self.low[0]
        c = self.close[0]
        o = self.open[0]
        p_idx = bi - swing_len
        rng = h - l
        body_rr = abs(c - o) / rng if rng > 0 else 0.0
        if not isnan(sw_h):
            self.add_level(aV, sw_h, p_idx, True, 'BSL', sw_h >= e_hi, draw_on, eq_tol)
        if not isnan(sw_l):
            self.add_level(aV, sw_l, p_idx, False, 'SSL', sw_l <= e_lo, draw_on, eq_tol)
        if n_day and not isnan(self.pdh):
            for i in range(len(self.lv) - 1, -1, -1):
                if (not self.lv[i].done) and (self.lv[i].kind == 'PDH' or self.lv[i].kind == 'PDL'):
                    self.lv_resolve(i, 'EXPIRED')
            self.add_level(aV, self.pdh, bi, True, 'PDH', False, draw_on, eq_tol)
            self.add_level(aV, self.pdl, bi, False, 'PDL', False, draw_on, eq_tol)
        if n_week and not isnan(self.pwh):
            for i in range(len(self.lv) - 1, -1, -1):
                if (not self.lv[i].done) and (self.lv[i].kind == 'PWH' or self.lv[i].kind == 'PWL'):
                    self.lv_resolve(i, 'EXPIRED')
            self.add_level(aV, self.pwh, bi, True, 'PWH', False, draw_on, eq_tol)
            self.add_level(aV, self.pwl, bi, False, 'PWL', False, draw_on, eq_tol)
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
                self.lv_pool_style(i, L.idx, draw_on)
            if L.done:
                if L.result == 'SWEEP':
                    qual = L.pooled or is_t3_kind(L.kind) or (sweep_ext_ok and L.ext)
                    if L.is_high:
                        self.ft_swept_high = True
                        if qual:
                            self.ft_swept_high_q = True
                            self.swept_high_bar = bi
                        self.ft_swept_kind_hi = lvl_text(L)
                        self.ft_swept_base_hi = L.kind
                    else:
                        self.ft_swept_low = True
                        if qual:
                            self.ft_swept_low_q = True
                            self.swept_low_bar = bi
                        self.ft_swept_kind_lo = lvl_text(L)
                        self.ft_swept_base_lo = L.kind
                    self.ft_swept_kind = lvl_text(L)
                    self.ft_swept_major = self.ft_swept_major or L.pooled or is_pdpw(L.kind)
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

    # =========================================================================
    # L4 zones
    # =========================================================================
    def z_color(self, z: Zone) -> Color:
        if z.kind == 'OB':
            return self.c_bull if z.bull else self.c_bear
        if z.kind == 'BRK':
            return self.c_brk
        if z.kind == 'RCB':
            return self.c_rcb
        if z.kind == 'RJB':
            return self.c_rjb
        if z.kind == 'QM':
            return self.c_qm
        if z.kl >= 4:
            return self.c_bull if z.bull else self.c_bear
        return self.c_neut

    def z_style(self, i: int) -> None:
        z = self.zones[i]
        if not z.has_bx:
            return
        weak_z = z.broken or z.weak or (not z.confirmed) or (z.kind == 'OB' and (not z.hp) and z.ob_type != '')
        c = self.c_inv if (weak_z and (z.broken or z.weak)) else self.z_color(z)
        rx = self.z_bx[i]
        rx.point_a = ap(self.bt(z.idx), z.top)
        rx.point_b = ap(rx.point_b.time, z.bottom)
        bt_ = 90 if (z.broken or z.weak) else (min(self.box_t + 6, 100) if z.tapped else self.box_t)
        rx.bg_color = ca(c, bt_)
        rx.line_color = ca(self.c_inv if z.sweep_req else c, 80 if z.broken else 40)
        rx.line_width = 3 if z.kl >= 4 else (2 if z.kl == 3 else 1)
        rx.line_style = line_style.DASHED if (weak_z or z.kind == 'BRK' or z.flipped) else line_style.SOLID
        if self.ok_d():
            self.chart.draw(rx)
        cp = self.z_cap[i]
        cp.text = z_text(z)
        cp.position = ap(self.bt(z.idx), z.top)
        cp.text_color = color.WHITE
        cp.font_size = self.zf
        cp.callout_position = self.cap_cp
        if self.rj_on and z.kind == 'RJB':
            cp.position = ap(self.bt(z.idx), z.bottom if z.bull else z.top)
            cp.callout_position = callout_position.BOTTOM_RIGHT if z.bull else callout_position.TOP_RIGHT
        if self.ok_d():
            self.chart.draw(cp)

    def z_show(self, i: int) -> None:
        # create the box of an existing zone (Pine box.new on a zone that had none)
        z = self.zones[i]
        z.has_bx = True
        self.z_bx[i].point_a = ap(self.bt(z.idx), z.top)
        self.z_bx[i].point_b = ap(self.t_far, z.bottom)
        self.z_style(i)

    def z_hide(self, i: int) -> None:
        z = self.zones[i]
        if z.has_bx:
            if self.ok_e():
                self.chart.erase(self.z_bx[i])
            if self.ok_e():
                self.chart.erase(self.z_cap[i])
        z.has_bx = False

    def z_del(self, i: int) -> None:
        self.z_hide(i)
        self.zones.pop(i)
        self.z_bx.pop(i)
        self.z_cap.pop(i)

    def z_add(self, aV: float, kind: str, bull: bool, top: float, bottom: float, idx: int, draw_on: bool, zone_max_h: float) -> int:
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
        self.z_bx.append(Rectangle(ap(self.bt(idx), zt), ap(self.t_far, zbm)))
        self.z_cap.append(LabelAbs('', ap(self.bt(idx), zt), font_size=self.zf, text_color=color.WHITE, bg_color=color.TRANSPARENT, callout_position=self.cap_cp))
        k = len(self.zones) - 1
        if draw_on:
            self.z_show(k)
        return k

    def z_reset(self, z: Zone) -> None:
        z.idm_lvl = math.nan
        z.idm_swept = False
        z.idm_idx = 0
        z.near_miss = math.nan
        z.near_swept = False
        z.fifty_hit = False

    # ---- Rejection Block (v8.5.12): swing raid -> wick at the extreme -> CHoCH / BOS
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
        lb = LabelAbs('IDM✕', ap(self.t_now, z.idm_lvl), font_size=self.zf, text_color=self.c_bull if z.bull else self.c_bear, bg_color=color.TRANSPARENT, callout_position=callout_position.BOTTOM_RIGHT if z.bull else callout_position.TOP_RIGHT)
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
                ln.point_a = ap(t0, lv)
                ln.point_b = ap(self.t_far, lv)
                ln.color = ca(col, 10)
                ln.line_style = line_style.DASHED
                ln.line_width = 1
                tx.text = nm
                tx.position = ap(t0, lv)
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

    def hidden_interest(self, top: float, bottom: float, idx: int, kl_left: int) -> bool:
        for z in self.zones:
            if (z.confirmed or not self.rj_on) and z.idx < idx and z.idx >= idx - kl_left and z.top >= bottom and z.bottom <= top:
                return False
        return True

    def f_zones(self, aV: float, sw_h: float, sw_l: float, swing_len: int, zone_max_h: float, sweep_win: int, rjb_wick: float, rjb_bars: int, qm_bars: int, kl_left: int, kl_min: int, sr_trade: bool, ob_hp_only: bool, rcb_fib: bool, rjb_pend: bool, prop_win: int, prop_imp: float, touch_cd: int, max_zones: int, zone_age: int, on_sr: bool, on_kl: bool, on_ob: bool, on_brk: bool, on_rcb: bool, on_rjb: bool, on_qm: bool) -> None:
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
            self.z_add(aV, 'SR', False, self.high[sl_], max(self.open[sl_], self.close[sl_]), p_idx, on_sr, zone_max_h)
        if not isnan(sw_l):
            self.z_add(aV, 'SR', True, min(self.open[sl_], self.close[sl_]), self.low[sl_], p_idx, on_sr, zone_max_h)
        # BOS -> key level score on the origin SR + order block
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
                        if sc >= kl_min and (not z.has_bx) and on_kl:
                            self.z_show(i)
                        self.z_style(i)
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
                                kz = self.z_add(aV, 'OB', is_bull, z_top, z_bot, ob_idx, on_ob, zone_max_h)
                                zo = self.zones[kz]
                                zo.ob_type = ob_t
                                zo.dep_strong = mv_strong
                                zo.hp = hp_now
                                self.z_style(kz)
        # CHoCH -> reclaimed block + QM pending
        if bull_choch:
            ll_idx = o_idx_in
            off2 = bi - ll_idx
            if off2 >= 1 and off2 < 490 and ll_idx > 0:
                leg_mid = (self.low[off2] + h) * 0.5
                if self.high[off2] <= leg_mid or not rcb_fib:
                    kr = self.z_add(aV, 'RCB', True, self.high[off2], self.low[off2], ll_idx, on_rcb, zone_max_h)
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
                    kr2 = self.z_add(aV, 'RCB', False, self.high[off3], self.low[off3], hh_idx, on_rcb, zone_max_h)
                    self.zones[kr2].dep_strong = self.choch_real
            self.qm_bear_pend = True
            self.qm_bear_hh = self.cur_high
            self.qm_bear_at = bi
        if self.qm_bull_pend:
            if bi - self.qm_bull_at > qm_bars or bear_choch:
                self.qm_bull_pend = False
            elif (not isnan(self.qm_bull_ll)) and l < self.qm_bull_ll:
                kq = self.z_add(aV, 'QM', True, self.qm_bull_ll, l, bi, on_qm, zone_max_h)
                self.zones[kq].dep_strong = self.choch_real
                self.qm_bull_pend = False
        if self.qm_bear_pend:
            if bi - self.qm_bear_at > qm_bars or bull_choch:
                self.qm_bear_pend = False
            elif (not isnan(self.qm_bear_hh)) and h > self.qm_bear_hh:
                kq2 = self.z_add(aV, 'QM', False, h, self.qm_bear_hh, bi, on_qm, zone_max_h)
                self.zones[kq2].dep_strong = self.choch_real
                self.qm_bear_pend = False
        # rejection block
        if self.rj_on:
            self.rj_new(aV, sw_h, sw_l, zone_max_h)
        elif bi > 2:
            rr1 = self.high[1] - self.low[1]
            uw1 = (self.high[1] - max(self.open[1], self.close[1])) / rr1 if rr1 > 0 else 0.0
            dw1 = (min(self.open[1], self.close[1]) - self.low[1]) / rr1 if rr1 > 0 else 0.0
            if uw1 >= rjb_wick:
                zbx = max(self.open[1], self.close[1])
                if h < zbx:
                    kj = self.z_add(aV, 'RJB', False, self.high[1], zbx, bi - 1, on_rjb, zone_max_h)
                    self.zones[kj].confirmed = False
                    self.zones[kj].pend_fvg = 2
                    self.z_style(kj)
            if dw1 >= rjb_wick:
                ztx = min(self.open[1], self.close[1])
                if l > ztx:
                    kj2 = self.z_add(aV, 'RJB', True, ztx, self.low[1], bi - 1, on_rjb, zone_max_h)
                    self.zones[kj2].confirmed = False
                    self.zones[kj2].pend_fvg = 2
                    self.z_style(kj2)
        # per-bar maintenance + zone-at-price feature (one slot per side)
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
            if self.rj_on and z.kind == 'RJB':
                if not z.confirmed:
                    self.rj_step(i, bull_choch if z.bull else bear_choch, bull_bos if z.bull else bear_bos, on_rjb)
                    continue
                if bi - z.cf_at > 200:
                    self.z_del(i)
                    continue
            elif z.kind == 'RJB' and not z.confirmed:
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
                if (not isnan(sw_l)) and sw_l > z.top and p_idx > z.idx and (isnan(z.idm_lvl) or sw_l < z.idm_lvl):
                    z.idm_lvl = sw_l
                    z.idm_idx = p_idx
                if (not isnan(z.idm_lvl)) and (not z.idm_swept) and l < z.idm_lvl and c >= z.bottom:
                    z.idm_swept = True
                    self.idm_hit(z)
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
                        if self.uni_on:
                            self.uni_arm(z, False)
                        if (not on_brk) and z.has_bx:
                            self.z_hide(i)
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
                if (not isnan(sw_h)) and sw_h < z.bottom and p_idx > z.idx and (isnan(z.idm_lvl) or sw_h > z.idm_lvl):
                    z.idm_lvl = sw_h
                    z.idm_idx = p_idx
                if (not isnan(z.idm_lvl)) and (not z.idm_swept) and h > z.idm_lvl and c <= z.top:
                    z.idm_swept = True
                    self.idm_hit(z)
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
                        if self.uni_on:
                            self.uni_arm(z, True)
                        if (not on_brk) and z.has_bx:
                            self.z_hide(i)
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
                    zz.kl = z.kl
                    zz.dep_strong = z.dep_strong
                    zz.pend = not z.confirmed
                    if z.bull:
                        self.ft_at_support = z.kind == 'SR'
                        self.ft_at_demand = z.kind != 'SR'
                    else:
                        self.ft_at_resist = z.kind == 'SR'
                        self.ft_at_supply = z.kind != 'SR'
            if z.broken and z.has_bx:
                self.z_bx[i].point_b = ap(self.t_now, z.bottom)
            if changed:
                self.z_style(i)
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
            d = 0      # oldest zone; a waiting rejection block goes before a live zone
            if self.rj_on:
                for i in range(len(self.zones)):
                    if self.zones[i].kind == 'RJB' and not self.zones[i].confirmed:
                        d = i
                        break
            self.z_del(d)

    # =========================================================================
    # ICT Unicorn Model: breaker (OB broken by a close, after a qualified sweep) ∩ FVG of the displacement
    # =========================================================================
    def uni_arm(self, z: Zone, bull: bool) -> None:
        # bull: bearish OB closed above after a sell-side sweep · bear: bullish OB closed below after a buy-side sweep
        if self.uni_mode != 0:
            return
        bi = self.bar_index
        sw = self.swept_low_bar if bull else self.swept_high_bar
        if sw >= z.idx and bi - sw <= self.uni_win:
            n = min(bi - sw + 1, 500)
            self.uni_p.append(UniP(z.top, z.bottom, bull, sw, bi, self.ll_n(n, 0) if bull else self.hh_n(n, 0), z.idx))

    def uni_cap(self, u: Uni) -> str:
        return ('UNICORN▲' if u.bull else 'UNICORN▼') + self.uni_tfl + (' tapped' if u.tapped else '') + (' ✖' if u.dead else '')

    def uni_add(self, u: Uni) -> None:
        col = self.c_uni
        rx = Rectangle(ap(self.bt(u.idx), u.top), ap(self.t_far, u.bottom), line_color=ca(col, 20), bg_color=ca(col, max(self.box_t - 15, 0)))
        rx.line_width = 2
        lb = LabelAbs(self.uni_cap(u), ap(self.bt(u.idx), u.top), font_size=self.zf, text_color=col, bg_color=color.TRANSPARENT, callout_position=self.cap_cp)
        if self.ok_d():
            self.chart.draw(rx)
        if self.ok_d():
            self.chart.draw(lb)
        self.unis.append(u)
        self.uni_bx.append(rx)
        self.uni_lb.append(lb)
        # full model: breaker (OB -> break close), displacement FVG, sweep mark, leg, CE 50%
        t_b = self.bt(u.brk)
        kx = Rectangle(ap(self.bt(u.ki), u.kt), ap(t_b, u.kb), line_color=ca(col, 35), bg_color=ca(col, 92))
        kx.line_style = line_style.DASHED
        fc = self.c_bull if u.bull else self.c_bear
        fx = Rectangle(ap(self.bt(u.idx - 1), u.ft), ap(self.bt(u.born), u.fb), line_color=ca(fc, 40), bg_color=ca(fc, 85))
        fx.line_style = line_style.DOTTED
        t_s = self.bt(u.sw)
        sw = LabelAbs('✕ SSL' if u.bull else '✕ BSL', ap(t_s, u.ext), font_size=self.zf, text_color=col, bg_color=color.TRANSPARENT, callout_position=callout_position.BOTTOM_RIGHT if u.bull else callout_position.TOP_RIGHT)
        lg = LineSegment(ap(t_s, u.ext), ap(t_b, u.kt if u.bull else u.kb), color=ca(col, 30), line_style=line_style.DOTTED, line_width=1)
        ce = (u.top + u.bottom) * 0.5
        cl = LineSegment(ap(self.bt(u.idx), ce), ap(self.t_far, ce), color=ca(col, 25), line_style=line_style.DOTTED, line_width=1)
        if self.uni_full:
            if self.ok_d():
                self.chart.draw(kx)
            if self.ok_d():
                self.chart.draw(fx)
            if self.ok_d():
                self.chart.draw(sw)
            if self.ok_d():
                self.chart.draw(lg)
            if self.ok_d():
                self.chart.draw(cl)
        self.uni_kx.append(kx)
        self.uni_fx.append(fx)
        self.uni_sw.append(sw)
        self.uni_lg.append(lg)
        self.uni_ce.append(cl)

    # =========================================================================
    # ICT Unicorn on a setup timeframe (v8.5.9): HTF candles (suite pairing) or chart bars, closed candles only
    # =========================================================================
    def ux_push(self, o: float, h: float, l: float, c: float, t0: float) -> None:
        self.ux_o.append(o)
        self.ux_h.append(h)
        self.ux_l.append(l)
        self.ux_c.append(c)
        self.ux_t.append(t0)
        self.ux_n += 1
        if len(self.ux_c) > 150:
            self.ux_o.pop(0)
            self.ux_h.pop(0)
            self.ux_l.pop(0)
            self.ux_c.pop(0)
            self.ux_t.pop(0)

    def f_ux(self, new_htf: bool, hm: int, piv: int, life: int, minsz: float, disp: bool, t: float) -> None:
        sec = float(hm) * 60.0 if self.uni_mode == 1 else self.tf_sec
        self.uni_lf = life
        self.uni_swin = max(int(float(life) * sec / self.tf_sec), 20)
        self.uni_tfl = ''
        if self.uni_mode == 1:
            self.uni_tfl = self.htf_tag
        self.ux_new = False
        if self.ux_t_cur == 0.0:
            self.ux_t_cur = t
        if self.uni_mode == 1:
            nh = len(self.hh_c)
            if (not new_htf) or nh < 1:
                return
            self.ux_push(self.hh_o[nh - 1], self.hh_h[nh - 1], self.hh_l[nh - 1], self.hh_c[nh - 1], self.ux_t_cur)
            self.ux_t_cur = t
        else:
            self.ux_push(self.open[0], self.high[0], self.low[0], self.close[0], t)
        self.ux_new = True
        n = len(self.ux_c)
        k = n - 1
        base = self.ux_n - n
        self.ux_cl = self.ux_c[k]
        # setup-TF ATR (mean range of the last 14 setup candles)
        satr = 0.0
        na = min(n, 14)
        for q in range(n - na, n):
            satr += self.ux_h[q] - self.ux_l[q]
        satr = satr / float(na)
        # confirmed swings (pivot `piv` setup candles each side)
        j = k - piv
        if j >= piv:
            ph = True
            pl = True
            for q2 in range(j - piv, j + piv + 1):
                if q2 != j:
                    if self.ux_h[q2] >= self.ux_h[j]:
                        ph = False
                    if self.ux_l[q2] <= self.ux_l[j]:
                        pl = False
            if ph:
                self.ux_sh.append(UxS(self.ux_h[j], base + j, False))
                if len(self.ux_sh) > 12:
                    self.ux_sh.pop(0)
            if pl:
                self.ux_sl.append(UxS(self.ux_l[j], base + j, False))
                if len(self.ux_sl) > 12:
                    self.ux_sl.pop(0)
        # MSS: setup-TF CLOSE through the newest unbroken swing (older swings it also clears are spent)
        rg = self.ux_h[k] - self.ux_l[k]
        body_ok = (not disp) or (rg > 0 and abs(self.ux_c[k] - self.ux_o[k]) >= 0.5 * rg)
        sel = -1
        for i in range(len(self.ux_sh) - 1, -1, -1):
            if (not self.ux_sh[i].broken) and self.ux_c[k] > self.ux_sh[i].p:
                self.ux_sh[i].broken = True
                if sel < 0:
                    sel = i
        if sel >= 0 and body_ok and self.ux_c[k] > self.ux_o[k]:
            self.ux_mss(True, self.ux_sh[sel].p, self.ux_sh[sel].i, base, k)
        sel2 = -1
        for i2 in range(len(self.ux_sl) - 1, -1, -1):
            if (not self.ux_sl[i2].broken) and self.ux_c[k] < self.ux_sl[i2].p:
                self.ux_sl[i2].broken = True
                if sel2 < 0:
                    sel2 = i2
        if sel2 >= 0 and body_ok and self.ux_c[k] < self.ux_o[k]:
            self.ux_mss(False, self.ux_sl[sel2].p, self.ux_sl[sel2].i, base, k)
        # pending: FVG of the leg (first candle at / after the sweep) overlapping the breaker
        for pi in range(len(self.ux_p) - 1, -1, -1):
            p = self.ux_p[pi]
            a0 = max(p.i_sw - base, 0)
            best = 0.0
            b_t = math.nan
            b_b = math.nan
            g_t = math.nan
            g_b = math.nan
            jf = -1
            for j2 in range(a0 + 2, n):
                gt = math.nan
                gb = math.nan
                if p.bull and self.ux_l[j2] > self.ux_h[j2 - 2]:
                    gt = self.ux_l[j2]
                    gb = self.ux_h[j2 - 2]
                if (not p.bull) and self.ux_h[j2] < self.ux_l[j2 - 2]:
                    gt = self.ux_l[j2 - 2]
                    gb = self.ux_h[j2]
                if not isnan(gt):
                    ot = min(p.kt, gt)
                    ob = max(p.kb, gb)
                    if ot - ob > best:
                        best = ot - ob
                        b_t = ot
                        b_b = ob
                        g_t = gt
                        g_b = gb
                        jf = j2
            if jf >= 0 and best >= minsz * satr:
                bi = self.bar_index
                u = Uni(b_t, b_b, p.bull, bi, bi, False, False, 0, p.ext, False, bi, bi, p.kt, p.kb, self.ux_n, g_t, g_b)
                self.uni_add_t(u, p.tk, p.tm + sec, self.ux_t[jf - 2], self.ux_t[jf] + sec, self.ux_t[jf - 1], p.ts, p.tm + sec, p.lvl)
                self.ux_p.pop(pi)
            elif self.ux_n - 1 - p.i_ms >= 2:
                self.ux_p.pop(pi)

    def ux_mss(self, bull: bool, lvl: float, si: int, base: int, k: int) -> None:
        iH = si - base
        if iH < 0 or iH >= k - 1:
            return
        # sweep extreme of the leg between the swing and the MSS candle
        iL = iH + 1
        for q in range(iH + 1, k):
            if (bull and self.ux_l[q] < self.ux_l[iL]) or ((not bull) and self.ux_h[q] > self.ux_h[iL]):
                iL = q
        ext = self.ux_l[iL] if bull else self.ux_h[iL]
        if k - iL > self.uni_win:
            return
        # liquidity: the leg must run the newest opposite swing that formed before the swing
        pr = math.nan
        if bull:
            for i in range(len(self.ux_sl) - 1, -1, -1):
                if isnan(pr) and self.ux_sl[i].i < si:
                    pr = self.ux_sl[i].p
        else:
            for i2 in range(len(self.ux_sh) - 1, -1, -1):
                if isnan(pr) and self.ux_sh[i2].i < si:
                    pr = self.ux_sh[i2].p
        if isnan(pr) or (bull and ext >= pr) or ((not bull) and ext <= pr):
            return
        # breaker = last up-close (bull) / down-close (bear) candle at or just before the swing
        jb = -1
        for q2 in range(iH, max(iH - 5, -1), -1):
            if jb < 0 and ((bull and self.ux_c[q2] > self.ux_o[q2]) or ((not bull) and self.ux_c[q2] < self.ux_o[q2])):
                jb = q2
        if jb < 0:
            jb = iH
        self.ux_p.append(UxP(bull, self.ux_h[jb], self.ux_l[jb], self.ux_t[jb], self.ux_t[iL], self.ux_t[k], ext, lvl, base + iL, base + k))

    def uni_add_t(self, u: Uni, tk0: float, tk1: float, tf0: float, tf1: float, tz: float, ts: float, tm: float, lvl: float) -> None:
        # same objects as uni_add, positioned by setup-TF candle times
        col = self.c_uni
        rx = Rectangle(ap(tz, u.top), ap(self.t_far, u.bottom), line_color=ca(col, 20), bg_color=ca(col, max(self.box_t - 15, 0)))
        rx.line_width = 2
        lb = LabelAbs(self.uni_cap(u), ap(tz, u.top), font_size=self.zf, text_color=col, bg_color=color.TRANSPARENT, callout_position=self.cap_cp)
        if self.ok_d():
            self.chart.draw(rx)
        if self.ok_d():
            self.chart.draw(lb)
        self.unis.append(u)
        self.uni_bx.append(rx)
        self.uni_lb.append(lb)
        kx = Rectangle(ap(tk0, u.kt), ap(tk1, u.kb), line_color=ca(col, 35), bg_color=ca(col, 92))
        kx.line_style = line_style.DASHED
        fc = self.c_bull if u.bull else self.c_bear
        fx = Rectangle(ap(tf0, u.ft), ap(tf1, u.fb), line_color=ca(fc, 40), bg_color=ca(fc, 85))
        fx.line_style = line_style.DOTTED
        sw = LabelAbs('✕ SSL' if u.bull else '✕ BSL', ap(ts, u.ext), font_size=self.zf, text_color=col, bg_color=color.TRANSPARENT, callout_position=callout_position.BOTTOM_RIGHT if u.bull else callout_position.TOP_RIGHT)
        lg = LineSegment(ap(ts, u.ext), ap(tm, lvl), color=ca(col, 30), line_style=line_style.DOTTED, line_width=1)
        ce = (u.top + u.bottom) * 0.5
        cl = LineSegment(ap(tz, ce), ap(self.t_far, ce), color=ca(col, 25), line_style=line_style.DOTTED, line_width=1)
        if self.uni_full:
            if self.ok_d():
                self.chart.draw(kx)
            if self.ok_d():
                self.chart.draw(fx)
            if self.ok_d():
                self.chart.draw(sw)
            if self.ok_d():
                self.chart.draw(lg)
            if self.ok_d():
                self.chart.draw(cl)
        self.uni_kx.append(kx)
        self.uni_fx.append(fx)
        self.uni_sw.append(sw)
        self.uni_lg.append(lg)
        self.uni_ce.append(cl)

    def uni_del(self, i: int) -> None:
        if self.ok_e():
            self.chart.erase(self.uni_bx[i])
        if self.ok_e():
            self.chart.erase(self.uni_lb[i])
        if self.uni_full:
            if self.ok_e():
                self.chart.erase(self.uni_kx[i])
            if self.ok_e():
                self.chart.erase(self.uni_fx[i])
            if self.ok_e():
                self.chart.erase(self.uni_sw[i])
            if self.ok_e():
                self.chart.erase(self.uni_lg[i])
            if self.ok_e():
                self.chart.erase(self.uni_ce[i])
        self.unis.pop(i)
        self.uni_bx.pop(i)
        self.uni_lb.pop(i)
        self.uni_kx.pop(i)
        self.uni_fx.pop(i)
        self.uni_sw.pop(i)
        self.uni_lg.pop(i)
        self.uni_ce.pop(i)

    def f_uni(self) -> None:
        bi = self.bar_index
        h = self.high[0]
        l = self.low[0]
        c = self.close[0]
        # FVG of the displacement leg: middle candle from the sweep bar to the bar after the break
        # (the break candle's own FVG is known one bar later) -> keep the breaker armed 2 bars
        for k in range(len(self.uni_p) - 1, -1, -1):
            q = self.uni_p[k]
            b_h = 0.0
            b_t = math.nan
            b_b = math.nan
            b_i = 0
            g_t = math.nan
            g_b = math.nan
            for g in self.fvgs:
                if g.is_bull != q.bull or g.idx < q.sw or g.idx > q.brk + 1:
                    continue
                ot = min(q.top, g.top)
                ob = max(q.bottom, g.bottom)
                if ot - ob > b_h:
                    b_h = ot - ob
                    b_t = ot
                    b_b = ob
                    b_i = g.idx
                    g_t = g.top
                    g_b = g.bottom
            if b_h > 0.0:
                self.uni_add(Uni(b_t, b_b, q.bull, b_i, bi, False, False, 0, q.ext, False, q.sw, q.brk, q.top, q.bottom, q.ki, g_t, g_b))
                self.uni_p.pop(k)
            elif bi - q.brk >= 2:
                self.uni_p.pop(k)
        for i in range(len(self.unis) - 1, -1, -1):
            u = self.unis[i]
            if u.dead:
                if bi - u.dead_at > 50:
                    self.uni_del(i)
                continue
            if u.born >= bi:
                continue
            kill = (u.bull and c < u.bottom) or ((not u.bull) and c > u.top)
            if self.uni_mode != 0:
                # setup-TF rules: dies on a setup-TF CLOSE through the zone, a chart close beyond the sweep, or old age
                kill = (self.ux_new and ((u.bull and self.ux_cl < u.bottom) or ((not u.bull) and self.ux_cl > u.top))) or (u.bull and c < u.ext) or ((not u.bull) and c > u.ext) or self.ux_n - u.ki > self.uni_lf
            if kill:
                u.dead = True
                u.dead_at = bi
                rx = self.uni_bx[i]
                rx.point_b = ap(self.t_now, u.bottom)
                rx.bg_color = ca(self.c_inv, 90)
                rx.line_color = ca(self.c_inv, 60)
                rx.line_style = line_style.DASHED
                lb = self.uni_lb[i]
                lb.text = self.uni_cap(u)
                lb.text_color = self.c_inv
                cl = self.uni_ce[i]
                cl.point_b = ap(self.t_now, (u.top + u.bottom) * 0.5)
                if self.uni_full and self.ok_d():
                    self.chart.draw(cl)
                if self.ok_d():
                    self.chart.draw(rx)
                if self.ok_d():
                    self.chart.draw(lb)
            elif (not u.tapped) and ((u.bull and l <= u.top) or ((not u.bull) and h >= u.bottom)):
                u.tapped = True
                lb2 = self.uni_lb[i]
                lb2.text = self.uni_cap(u)
                if self.ok_d():
                    self.chart.draw(lb2)
        while len(self.unis) > 12:
            self.uni_del(0)

    def f_uni_sig(self, aV: float, mode: str, filled: bool, fill_t: int, mx: int, lbl_off: float, t: float) -> None:
        bi = self.bar_index
        o = self.open[0]
        h = self.high[0]
        l = self.low[0]
        c = self.close[0]
        # open trade: SL first (conservative), then TP1..TP3
        if self.ut_open and bi > self.ut_bar:
            lg = self.ut_side == 1
            if (lg and l <= self.ut_sl) or ((not lg) and h >= self.ut_sl):
                self.ut_open = False
                self.ut_state = '✖ SL' if self.ut_best == 0 else ('TP' + str(self.ut_best) + ' ✔ then SL')
            else:
                tps: list[float] = [self.ut_tp1, self.ut_tp2, self.ut_tp3]
                while self.ut_best < 3 and ((lg and h >= tps[self.ut_best]) or ((not lg) and l <= tps[self.ut_best])):
                    self.ut_best += 1
                if self.ut_best == 3:
                    self.ut_open = False
                    self.ut_state = 'TP3 ✔'
                elif self.ut_best > 0:
                    self.ut_state = 'TP' + str(self.ut_best) + ' ✔ running'
        for i in range(len(self.unis) - 1, -1, -1):
            u = self.unis[i]
            if u.dead or u.sig or u.born >= bi or bi - u.born > self.uni_swin:
                continue
            ce = (u.top + u.bottom) * 0.5
            ent = math.nan
            if u.bull:
                if mode == 'Close confirm':
                    if l <= u.top and c > o and c >= ce:
                        ent = c
                elif l <= ce:
                    ent = min(o, ce)
            else:
                if mode == 'Close confirm':
                    if h >= u.bottom and c < o and c <= ce:
                        ent = c
                elif h >= ce:
                    ent = max(o, ce)
            if isnan(ent):
                continue
            g = self.ft_gate_up if u.bull else self.ft_gate_dn
            if g == 0 or not self.pd_pass(u.bull):
                continue
            sl = u.ext - aV * 0.1 if u.bull else u.ext + aV * 0.1
            risk = (ent - sl) if u.bull else (sl - ent)
            u.sig = True
            if risk <= 0:
                continue
            dd = 1.0 if u.bull else -1.0
            tp3 = ent + dd * 3.0 * risk
            lq = self.nearest_liq(u.bull, ent)
            if (not isnan(lq)) and abs(lq - ent) > 2.0 * risk:
                tp3 = lq
            self.ut_side = 1 if u.bull else -1
            self.ut_open = True
            self.ut_bar = bi
            self.ut_e = ent
            self.ut_sl = sl
            self.ut_tp1 = ent + dd * risk
            self.ut_tp2 = ent + dd * 2.0 * risk
            self.ut_tp3 = tp3
            self.ut_best = 0
            self.ut_state = 'open'
            col = (self.c_bull if u.bull else self.c_bear) if g == 2 else self.c_inv
            txt = ('▲ UNICORN BUY' if u.bull else '▼ UNICORN SELL') + (' ⚠' if g == 1 else '') + ' · ' + f1(abs(tp3 - ent) / risk) + 'R' + self.pd_tag()
            y = l - aV * lbl_off * 3.0 if u.bull else h + aV * lbl_off * 3.0
            self.add_label(u.bull, y, txt, col, filled, fill_t, mx, t)
            self.uni_lines(t, ent, sl, self.ut_tp1, self.ut_tp2, tp3)
            break

    def uni_lines(self, t: float, ent: float, sl: float, tp1: float, tp2: float, tp3: float) -> None:
        t2 = t + 30.0 * self.tf_sec
        ys: list[float] = [ent, sl, tp1, tp2, tp3]
        for q in range(5):
            col = self.c_htf if q == 0 else (self.c_bear if q == 1 else self.c_bull)
            sty = line_style.SOLID if q == 0 else (line_style.DASHED if q < 4 else line_style.DOTTED)
            ln = LineSegment(ap(t, ys[q]), ap(t2, ys[q]), color=ca(col, 20), line_style=sty, line_width=1)
            if self.ok_d():
                self.chart.draw(ln)
            self.trade_lns.append(ln)
        while len(self.trade_lns) > 25:
            if self.ok_e():
                self.chart.erase(self.trade_lns[0])
            self.trade_lns.pop(0)

    def ut_txt(self, prec: int) -> str:
        if self.ut_side == 0:
            return '—'
        return ('BUY' if self.ut_side == 1 else 'SELL') + ' @ ' + px(self.ut_e, prec) + ' · SL ' + px(self.ut_sl, prec) + ' · TP ' + px(self.ut_tp1, prec) + ' / ' + px(self.ut_tp2, prec) + ' / ' + px(self.ut_tp3, prec) + ' · ' + self.ut_state + ' · ' + str(self.eng_bi - self.ut_bar) + 'b ago'

    def uni_txt(self, prec: int) -> str:
        for i in range(len(self.unis) - 1, -1, -1):
            u = self.unis[i]
            if not u.dead:
                return ('BULL' if u.bull else 'BEAR') + self.uni_tfl + ' ' + px(u.bottom, prec) + '–' + px(u.top, prec) + (' · tapped' if u.tapped else ' · fresh') + ' · ' + str(self.eng_bi - u.born) + 'b ago'
        return '—'

    # =========================================================================
    # ICT+ (v8.5.7): Reclaimed Block · Hidden CHoCH · CISD
    #   detection -> (HC: break) -> retest of a reaction zone -> confirmation candle (closed bar) -> BUY / SELL
    #   one signal per structure; filters optional; existing HTF / PD gate applies (STRICT blocks, WARN = grey ⚠)
    # =========================================================================
    def ix_new(self, kind: int, bull: bool, top: float, bottom: float, lvl: float, idx: int, st: int, ext: float, show: bool) -> None:
        bi = self.bar_index
        col = self.c_bull if bull else self.c_bear
        t0 = self.cd_tx if self.cd_tx > 0.0 else self.bt(idx)
        y = lvl if not isnan(lvl) else (bottom if bull else top)
        rx = Rectangle(ap(t0, top), ap(self.t_far, bottom), line_color=ca(col, 30), bg_color=ca(col, 82))
        rx.line_style = line_style.DASHED
        ln = LineSegment(ap(t0, y), ap(self.t_far, y), color=ca(col, 15), line_style=line_style.DASHED, line_width=1)
        s = IxS(kind, bull, top, bottom, lvl, idx, bi, st, bi, NA_I, ext, False, False)
        if show and kind == 1 and self.ok_d():
            self.chart.draw(rx)
            s.dz = True
        if show and kind == 2 and self.ok_d():
            self.chart.draw(ln)
            s.dl = True
        self.ix_s.append(s)
        self.ix_bx.append(rx)
        self.ix_ln.append(ln)
        while len(self.ix_s) > 16:
            d = 0
            if self.cd_h:      # a live HTF CISD lasts long: short chart setups go first
                for i in range(len(self.ix_s)):
                    if self.ix_s[i].kind != 2 or self.ix_s[i].st >= 3:
                        d = i
                        break
            self.ix_del(d)

    def ix_del(self, i: int) -> None:
        s = self.ix_s[i]
        if s.dz and self.ok_e():
            self.chart.erase(self.ix_bx[i])
        if s.dl and self.ok_e():
            self.chart.erase(self.ix_ln[i])
        self.ix_s.pop(i)
        self.ix_bx.pop(i)
        self.ix_ln.pop(i)

    def ix_end(self, i: int, dead: bool) -> None:
        # fired (3) / dead (4): cut the box and the line at this bar, grey when dead
        s = self.ix_s[i]
        s.st = 4 if dead else 3
        if self.cd_h and s.kind == 2:
            s.at = self.bar_index
        y = s.lvl if not isnan(s.lvl) else (s.bottom if s.bull else s.top)
        if s.dz:
            rx = self.ix_bx[i]
            rx.point_b = ap(self.t_now, s.bottom)
            if dead:
                rx.bg_color = ca(self.c_inv, 90)
                rx.line_color = ca(self.c_inv, 60)
            if self.ok_d():
                self.chart.draw(rx)
        if s.dl:
            ln = self.ix_ln[i]
            ln.point_b = ap(self.t_now, y)
            if dead:
                ln.color = ca(self.c_inv, 40)
            if self.ok_d():
                self.chart.draw(ln)

    def ix_mark(self, up: bool, y: float, txt: str, col: Color) -> None:
        lb = LabelAbs(txt, ap(self.t_now, y), font_size=self.zf, text_color=col, bg_color=color.TRANSPARENT, callout_position=callout_position.TOP_RIGHT if up else callout_position.BOTTOM_RIGHT)
        if self.ok_d():
            self.chart.draw(lb)
        self.ix_lb.append(lb)
        while len(self.ix_lb) > 30:
            if self.ok_e():
                self.chart.erase(self.ix_lb[0])
            self.ix_lb.pop(0)

    def ix_note(self, txt: str) -> None:
        self.ix_ev_t = txt
        self.ix_ev_bar = self.bar_index

    def ix_flt(self, bull: bool, k: int, win: int) -> bool:
        # 0 HTF rejection · 1 displacement · 2 displacement candle left an FVG · 3 FVG confirmation · 4 liquidity sweep
        bi = self.bar_index
        if k == 0:
            return (self.ft_htf_rej_bull or self.ft_htf_sweep_dn or self.ft_in_htf_fvg_b or self.ft_htf_manip_bull) if bull else (self.ft_htf_rej_bear or self.ft_htf_sweep_up or self.ft_in_htf_fvg_s or self.ft_htf_manip_bear)
        if k == 1:
            return (self.ix_disp_b >= 0 and bi - self.ix_disp_b <= win) if bull else (self.ix_disp_s >= 0 and bi - self.ix_disp_s <= win)
        if k == 2:
            return (self.ix_dfvg_b and bi - self.ix_disp_b <= win) if bull else (self.ix_dfvg_s and bi - self.ix_disp_s <= win)
        if k == 3:
            return (self.ft_at_bull_fvg or (self.bull_fvg_bar >= 0 and bi - self.bull_fvg_bar <= 3)) if bull else (self.ft_at_bear_fvg or (self.bear_fvg_bar >= 0 and bi - self.bear_fvg_bar <= 3))
        return (self.swept_low_bar >= 0 and bi - self.swept_low_bar <= win) if bull else (self.swept_high_bar >= 0 and bi - self.swept_high_bar <= win)

    def ix_track(self) -> None:
        bi = self.bar_index
        h = self.high[0]
        l = self.low[0]
        if self.ix_open and bi > self.ix_bar:
            lg = self.ix_side == 1
            if (lg and l <= self.ix_sl) or ((not lg) and h >= self.ix_sl):
                self.ix_open = False
                self.ix_state = '✖ SL' if self.ix_best == 0 else ('TP' + str(self.ix_best) + ' ✔ then SL')
            else:
                while self.ix_best < 3 and ((lg and h >= self.ix_tp[self.ix_best]) or ((not lg) and l <= self.ix_tp[self.ix_best])):
                    self.ix_best += 1
                if self.ix_best == 3:
                    self.ix_open = False
                    self.ix_state = 'TP3 ✔'
                elif self.ix_best > 0:
                    self.ix_state = 'TP' + str(self.ix_best) + ' ✔ running'

    def f_ix(self, aV: float, cf_b: bool, cf_s: bool, pre_trend: str, rb_on: bool, hc_on: bool, cd_on: bool, hc_zone: bool, cd_lvl: bool, cd_close: bool, cd_imp: float, inv_close: bool, win: int, fwin: int, retest: bool, ev_on: bool, f_htf: bool, f_disp: bool, f_fvg: bool, f_sw: bool, min_conf: int, mode: str, lbl: bool, lines: bool, filled: bool, fill_t: int, mx: int, lbl_off: float, t: float) -> None:
        bi = self.bar_index
        h = self.high[0]
        l = self.low[0]
        c = self.close[0]
        self.ix_track()
        # displacement memory (filter B): strong BOS leg, or a wide-body candle (previous bar) that left an FVG now
        r1 = self.high[1] - self.low[1]
        big1 = r1 >= 1.2 * aV and abs(self.close[1] - self.open[1]) >= 0.6 * r1
        if self.ft_disp_bull or (big1 and self.ft_new_bull_fvg):
            self.ix_disp_b = bi
            self.ix_dfvg_b = big1 and self.ft_new_bull_fvg
        if self.ft_disp_bear or (big1 and self.ft_new_bear_fvg):
            self.ix_disp_s = bi
            self.ix_dfvg_s = big1 and self.ft_new_bear_fvg
        # ---- 1 · Reclaimed Block = the engine's RCB zone (CHoCH -> LL / HH candle, 50% discount / premium check)
        if rb_on and (self.st_bull_choch or self.st_bear_choch):
            for z in self.zones:
                if z.kind == 'RCB' and (not z.broken) and z.bull == self.st_bull_choch:
                    key = z.idx * 2 + (1 if z.bull else 0)
                    seen = False
                    for kq in self.ix_seen:
                        if kq == key:
                            seen = True
                    if not seen:
                        self.ix_seen.append(key)
                        if len(self.ix_seen) > 40:
                            self.ix_seen.pop(0)
                        self.ix_new(0, z.bull, z.top, z.bottom, math.nan, z.idx, 1, z.bottom if z.bull else z.top, False)
                        self.ix_mk[0 if z.bull else 1] = c
                        self.ix_note('RB' + ('▲ ' if z.bull else '▼ ') + px(z.bottom, self.prec) + '–' + px(z.top, self.prec))
        # ---- 2 · Hidden CHoCH: trend -> pullback -> first FVG of the next leg -> its first candle = detection zone
        if hc_on:
            if self.st_pb_up and self.st_trend == 'BULLISH':
                self.ix_pb_u = bi
            if self.st_pb_dn and self.st_trend == 'BEARISH':
                self.ix_pb_d = bi
            if self.ft_new_bull_fvg and self.ix_pb_u >= 0 and bi - 2 >= self.ix_pb_u and self.st_trend == 'BULLISH':
                for i in range(len(self.ix_s) - 1, -1, -1):
                    if self.ix_s[i].kind == 1 and self.ix_s[i].st == 0 and not self.ix_s[i].bull:
                        self.ix_del(i)
                self.ix_new(1, False, self.high[2], self.low[2], self.low[2], bi - 2, 0, math.nan, hc_zone)
                self.ix_pb_u = -1
            if self.ft_new_bear_fvg and self.ix_pb_d >= 0 and bi - 2 >= self.ix_pb_d and self.st_trend == 'BEARISH':
                for i2 in range(len(self.ix_s) - 1, -1, -1):
                    if self.ix_s[i2].kind == 1 and self.ix_s[i2].st == 0 and self.ix_s[i2].bull:
                        self.ix_del(i2)
                self.ix_new(1, True, self.high[2], self.low[2], self.high[2], bi - 2, 0, math.nan, hc_zone)
                self.ix_pb_d = -1
            for j in range(len(self.ix_s) - 1, -1, -1):
                q = self.ix_s[j]
                if q.kind != 1 or q.st != 0 or q.born >= bi:
                    continue
                n = min(bi - q.idx + 1, 490)
                if q.bull:
                    if pre_trend != 'BEARISH' or self.st_bull_choch or bi - q.born > win * 3:
                        self.ix_end(j, True)
                    elif c > q.lvl and (isnan(self.major_high) or c < self.major_high):
                        q.st = 1
                        q.at = bi
                        q.ext = self.ll_n(n, 0)
                        self.ix_mk[2] = c
                        self.ix_note('hCHoCH▲ ' + px(q.lvl, self.prec))
                else:
                    if pre_trend != 'BULLISH' or self.st_bear_choch or bi - q.born > win * 3:
                        self.ix_end(j, True)
                    elif c < q.lvl and (isnan(self.major_low) or c > self.major_low):
                        q.st = 1
                        q.at = bi
                        q.ext = self.hh_n(n, 0)
                        self.ix_mk[3] = c
                        self.ix_note('hCHoCH▼ ' + px(q.lvl, self.prec))
                if q.st == 1:
                    col = self.c_bull if q.bull else self.c_bear
                    lnh = self.ix_ln[j]
                    lnh.point_b = ap(self.t_now, q.lvl)
                    lnh.line_style = line_style.DASHED
                    if self.ok_d():
                        self.chart.draw(lnh)
                        q.dl = True
                    if ev_on:
                        self.ix_mark(q.bull, l - aV * lbl_off * 2.0 if q.bull else h + aV * lbl_off * 2.0, 'hCHoCH▲' if q.bull else 'hCHoCH▼', col)
        # ---- 3 · CISD inside an established trend (bearish CISD needs a bullish trend and vice versa); one per delivery leg
        if cd_on:
            if pre_trend == 'BULLISH' and (not isnan(self.cisd_up_ref)) and self.cisd_up_ref_bar != self.ix_cl_u and ((c < self.cisd_up_ref) if cd_close else (l < self.cisd_up_ref)):
                self.ix_cl_u = self.cisd_up_ref_bar
                ex = self.hh_n(min(bi - self.cisd_up_ref_bar + 1, 490), 0)
                if ex - self.cisd_up_ref >= cd_imp * aV:
                    self.ix_new(2, False, ex, self.cisd_up_ref, self.cisd_up_ref, self.cisd_up_ref_bar, 1, ex, cd_lvl)
                    self.ix_mk[5] = c
                    self.ix_note('CISD▼ ' + px(self.cisd_up_ref, self.prec))
                    if ev_on:
                        self.ix_mark(False, h + aV * lbl_off * 2.0, 'CISD▼', self.c_bear)
            if pre_trend == 'BEARISH' and (not isnan(self.cisd_dn_ref)) and self.cisd_dn_ref_bar != self.ix_cl_d and ((c > self.cisd_dn_ref) if cd_close else (h > self.cisd_dn_ref)):
                self.ix_cl_d = self.cisd_dn_ref_bar
                ex2 = self.ll_n(min(bi - self.cisd_dn_ref_bar + 1, 490), 0)
                if self.cisd_dn_ref - ex2 >= cd_imp * aV:
                    self.ix_new(2, True, self.cisd_dn_ref, ex2, self.cisd_dn_ref, self.cisd_dn_ref_bar, 1, ex2, cd_lvl)
                    self.ix_mk[4] = c
                    self.ix_note('CISD▲ ' + px(self.cisd_dn_ref, self.prec))
                    if ev_on:
                        self.ix_mark(True, l - aV * lbl_off * 2.0, 'CISD▲', self.c_bull)
        # ---- retest of a reaction zone -> confirmation candle
        for k in range(6):
            self.ix_k[k] = False
        cb: list[int] = []
        cs: list[int] = []
        for i3 in range(len(self.ix_s)):
            s = self.ix_s[i3]
            if s.st == 0 or s.st >= 3:
                continue
            hk = self.cd_h and s.kind == 2
            if bi - s.at > (win * self.cd_k if hk else win):
                self.ix_end(i3, True)
                continue
            inv = False
            if hk and inv_close:
                if self.cd_new:
                    hc = self.hh_c[len(self.hh_c) - 1]
                    inv = (hc < s.ext) if s.bull else (hc > s.ext)
            elif s.bull:
                inv = (c < s.ext) if inv_close else (l < s.ext)
            else:
                inv = (c > s.ext) if inv_close else (h > s.ext)
            if inv:
                self.ix_end(i3, True)
                if ev_on:
                    self.ix_mark(s.bull, l - aV * lbl_off * 2.0 if s.bull else h + aV * lbl_off * 2.0, '✖', self.c_inv)
                continue
            if (not hk) or s.st == 2 or bi - s.at <= win:
                self.ix_k[s.kind + (0 if s.bull else 3)] = True
            touch = False
            if s.bull:
                if s.kind == 0:
                    touch = l <= s.top
                elif s.kind == 1:
                    touch = l <= s.top or self.ft_at_bull_fvg or self.ft_at_demand or self.ft_at_support
                else:
                    touch = l <= s.lvl or ((not hk) and (self.ft_at_bull_fvg or self.ft_at_demand or self.ft_at_support))
            else:
                if s.kind == 0:
                    touch = h >= s.bottom
                elif s.kind == 1:
                    touch = h >= s.bottom or self.ft_at_bear_fvg or self.ft_at_supply or self.ft_at_resist
                else:
                    touch = h >= s.lvl or ((not hk) and (self.ft_at_bear_fvg or self.ft_at_supply or self.ft_at_resist))
            if touch and bi > s.at:
                if s.st == 1 and retest:
                    self.ix_mark(s.bull, l - aV * lbl_off if s.bull else h + aV * lbl_off, '↺', ca(self.c_bull if s.bull else self.c_bear, 30))
                s.st = 2
                s.rt = bi
            if s.st == 2:
                if bi - s.rt > 3:
                    s.st = 1
                elif ((s.bull and cf_b) or ((not s.bull) and cf_s)) and ((not hk) or ((c > s.ext) if s.bull else (c < s.ext))):
                    if s.bull:
                        cb.append(i3)
                    else:
                        cs.append(i3)
        if len(cb) > 0:
            self.ix_fire(True, cb, aV, fwin, f_htf, f_disp, f_fvg, f_sw, min_conf, mode, lbl, lines, filled, fill_t, mx, lbl_off, t)
        if len(cs) > 0:
            self.ix_fire(False, cs, aV, fwin, f_htf, f_disp, f_fvg, f_sw, min_conf, mode, lbl, lines, filled, fill_t, mx, lbl_off, t)
        while len(self.ix_s) > 0 and self.ix_s[0].st >= 3 and bi - self.ix_s[0].at > 200:
            self.ix_del(0)

    def f_cdh(self, aV: float, lvl_on: bool, by_close: bool, imp: float, ev_on: bool, lbl_off: float) -> None:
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

    def ix_fire(self, bull: bool, ids: list[int], aV: float, win: int, f_htf: bool, f_disp: bool, f_fvg: bool, f_sw: bool, min_conf: int, mode: str, lbl: bool, lines: bool, filled: bool, fill_t: int, mx: int, lbl_off: float, t: float) -> None:
        bi = self.bar_index
        h = self.high[0]
        l = self.low[0]
        c = self.close[0]
        fa = self.ix_flt(bull, 0, win)
        fb = self.ix_flt(bull, 1, win)
        fbf = self.ix_flt(bull, 2, win)
        ff = self.ix_flt(bull, 3, win)
        fs = self.ix_flt(bull, 4, win)
        g = self.ft_gate_up if bull else self.ft_gate_dn
        if g == 0 or (not self.pd_pass(bull)) or (f_htf and not fa) or (f_disp and not fb) or (f_fvg and not ff) or (f_sw and not fs):
            return
        o3 = 0 if bull else 3
        nk = (1 if self.ix_k[o3] else 0) + (1 if self.ix_k[o3 + 1] else 0) + (1 if self.ix_k[o3 + 2] else 0)
        score = nk + (1 if fa else 0) + (1 if fb else 0) + (1 if fbf else 0) + (1 if ff else 0) + (1 if fs else 0)
        conf = score >= min_conf
        if mode == 'Confluence' and not conf:
            return
        h0 = False
        h1 = False
        h2 = False
        sl = math.nan
        for i in ids:
            s = self.ix_s[i]
            if s.kind == 0:
                h0 = True
            elif s.kind == 1:
                h1 = True
            else:
                h2 = True
            if isnan(sl) or (bull and s.ext < sl) or ((not bull) and s.ext > sl):
                sl = s.ext
            self.ix_end(i, False)
        names = ('RB' if h0 else '') + ('+' if h0 and h1 else '') + ('hCHoCH' if h1 else '') + ('+' if (h0 or h1) and h2 else '') + (('CISD' + (self.htf_tag if self.cd_h else '')) if h2 else '')
        sl = sl - aV * 0.1 if bull else sl + aV * 0.1
        ent = c
        risk = (ent - sl) if bull else (sl - ent)
        if risk <= 0:
            return
        dd = 1.0 if bull else -1.0
        tp3 = ent + dd * 3.0 * risk
        lq = self.nearest_liq(bull, ent)
        if (not isnan(lq)) and abs(lq - ent) > 2.0 * risk:
            tp3 = lq
        self.ix_side = 1 if bull else -1
        self.ix_open = True
        self.ix_bar = bi
        self.ix_e = ent
        self.ix_sl = sl
        self.ix_tp[0] = ent + dd * risk
        self.ix_tp[1] = ent + dd * 2.0 * risk
        self.ix_tp[2] = tp3
        self.ix_best = 0
        self.ix_state = 'open'
        self.ix_name = names
        self.ix_mk[6 if bull else 7] = c
        if conf:
            self.ix_mk[8 if bull else 9] = c
        col = (self.c_bull if bull else self.c_bear) if g == 2 else self.c_inv
        rr = ' · ' + f1(abs(tp3 - ent) / risk) + 'R'
        y0 = l - aV * lbl_off * 3.0 if bull else h + aV * lbl_off * 3.0
        # Individual = concept label · Confluence = ★ ICT label only when confluence is met · Combined = concept label, ★ when met
        if lbl and mode == 'Confluence':
            self.add_label(bull, y0, '★ ICT ' + ('BUY' if bull else 'SELL') + (' ⚠' if g == 1 else '') + ' · ' + names + ' · ' + str(score) + '✓' + rr + self.pd_tag(), col, filled, fill_t, mx, t)
        elif lbl:
            self.add_label(bull, y0, ('★ ' if (conf and mode == 'Combined') else ('▲ ' if bull else '▼ ')) + names + (' BUY' if bull else ' SELL') + (' ⚠' if g == 1 else '') + ' · ' + str(score) + '✓' + rr + self.pd_tag(), col, filled, fill_t, mx, t)
        if lines:
            self.uni_lines(t, ent, sl, self.ix_tp[0], self.ix_tp[1], tp3)

    def ix_txt(self, prec: int) -> str:
        if self.ix_side != 0 and self.ix_bar >= self.ix_ev_bar:
            return self.ix_name + (' BUY @ ' if self.ix_side == 1 else ' SELL @ ') + px(self.ix_e, prec) + ' · SL ' + px(self.ix_sl, prec) + ' · TP ' + px(self.ix_tp[0], prec) + ' / ' + px(self.ix_tp[1], prec) + ' / ' + px(self.ix_tp[2], prec) + ' · ' + self.ix_state + ' · ' + str(self.eng_bi - self.ix_bar) + 'b ago'
        if self.ix_ev_t != '':
            return self.ix_ev_t + ' · ' + str(self.eng_bi - self.ix_ev_bar) + 'b ago · waiting retest'
        return '—'

    # =========================================================================
    # PD array (v8.5.10): dealing range draw · buy / sell array matrix · discount / premium signal filter
    # =========================================================================
    def pd_pass(self, bull: bool) -> bool:
        # BUY needs price at / below EQ, SELL at / above EQ; no range known = pass
        m = self.pd_sig_m
        if m == 0:
            return True
        if (m == 1 or m == 3) and self.pd_ok_l:
            p = self.ft_pd_pct
            if (bull and p > 0.5) or ((not bull) and p < 0.5):
                return False
        if (m == 2 or m == 3) and not isnan(self.hpd_pct):
            q = self.hpd_pct
            if (bull and q > 0.5) or ((not bull) and q < 0.5):
                return False
        return True

    def pd_tag(self) -> str:
        if (not self.pd_lbl_on) or not self.pd_ok_l:
            return ''
        p = self.ft_pd_pct
        return ' · ' + ('D' if p < 0.5 else ('P' if p > 0.5 else 'EQ')) + f0(p * 100.0)

    def pd_in_ote(self, c: float) -> bool:
        if (not self.pd_ok_l) or self.pd_bull == 0:
            return False
        r = self.pd_hv - self.pd_lv
        if self.pd_bull == 1:
            return c <= self.pd_hv - 0.62 * r and c >= self.pd_hv - 0.79 * r
        return c >= self.pd_lv + 0.62 * r and c <= self.pd_lv + 0.79 * r

    def pd_add(self, ds: list[float], ts: list[str], bull: bool, top: float, bot: float, nm: str, c: float, a: float, eq: float, prec: int) -> None:
        # candidate array below price (buy) / above price (sell); keep the 2 nearest, ascending distance
        d = 0.0
        if bull:
            if bot > c:
                return
            d = c - top if top < c else 0.0
        else:
            if top < c:
                return
            d = bot - c if bot > c else 0.0
        mid = (top + bot) * 0.5
        ok = (not isnan(eq)) and ((bull and mid <= eq) or ((not bull) and mid >= eq))
        ds.append(d)
        ts.append(nm + ' ' + px(top if bull else bot, prec) + (' at' if d <= 0.0 else ' ' + f1(d / a) + 'A') + (' ✓' if ok else ''))
        k = len(ds) - 1
        while k > 0 and ds[k] < ds[k - 1]:
            dt = ds[k]
            ds[k] = ds[k - 1]
            ds[k - 1] = dt
            st = ts[k]
            ts[k] = ts[k - 1]
            ts[k - 1] = st
            k -= 1
        if len(ds) > 2:
            ds.pop(len(ds) - 1)
            ts.pop(len(ts) - 1)

    def pd_mx(self, bull: bool, prec: int, kl_min: int) -> str:
        c = self.eng_close
        a = self.pd_atr if self.pd_atr > 0 else 1.0
        eq = (self.pd_hv + self.pd_lv) * 0.5 if self.pd_ok_l else math.nan
        ds: list[float] = []
        ts: list[str] = []
        for u in self.unis:
            if (not u.dead) and u.bull == bull:
                self.pd_add(ds, ts, bull, u.top, u.bottom, 'UNI', c, a, eq, prec)
        for z in self.zones:
            if z.broken or z.weak or (not z.confirmed) or z.bull != bull or (z.kind == 'SR' and z.kl < kl_min):
                continue
            self.pd_add(ds, ts, bull, z.top, z.bottom, 'KL' if z.kind == 'SR' else z.kind, c, a, eq, prec)
        for g in self.fvgs:
            if (not g.mitigated) and g.is_bull == bull:
                self.pd_add(ds, ts, bull, g.top, g.bottom, 'FVG', c, a, eq, prec)
        for L in self.lv:
            if (not L.done) and L.is_high != bull:
                self.pd_add(ds, ts, bull, L.price, L.price, L.kind, c, a, eq, prec)
        if self.pd_ok_l and self.pd_bull == (1 if bull else -1):
            r = self.pd_hv - self.pd_lv
            if bull:
                self.pd_add(ds, ts, bull, self.pd_hv - 0.62 * r, self.pd_hv - 0.79 * r, 'OTE', c, a, eq, prec)
            else:
                self.pd_add(ds, ts, bull, self.pd_lv + 0.79 * r, self.pd_lv + 0.62 * r, 'OTE', c, a, eq, prec)
        if len(ts) == 0:
            return '—'
        out = ''
        for i in range(len(ts)):
            out += (' | ' if i > 0 else '') + ts[i]
        return out

    def pd_paint(self, on_l: bool, on_h: bool) -> None:
        # one reused set of objects per range; redrawn only when the range (high / low / start / leg side) changes
        # realtime bar with a busy engine update, or no room for the whole set (12 changes): wait one bar
        if self.n_dr > 73 or (self.is_last_bar and self.n_dr > 8):
            return
        if on_l and self.pd_ok_l:
            hi = self.pd_hv
            lo = self.pd_lv
            t0 = self.bt(self.pd_ix)
            if (not self.pd_on_l) or hi != self.pd_dh or lo != self.pd_dl or t0 != self.pd_dt or self.pd_bull != self.pd_db:
                self.pd_dh = hi
                self.pd_dl = lo
                self.pd_dt = t0
                self.pd_db = self.pd_bull
                self.pd_on_l = True
                eq = (hi + lo) * 0.5
                r = hi - lo
                tf_ = self.t_far
                self.pd_rp.point_a = ap(t0, hi)
                self.pd_rp.point_b = ap(tf_, eq)
                self.pd_rp.bg_color = ca(self.c_bear, 93)
                self.pd_rp.line_color = color.TRANSPARENT
                self.pd_rd.point_a = ap(t0, eq)
                self.pd_rd.point_b = ap(tf_, lo)
                self.pd_rd.bg_color = ca(self.c_bull, 93)
                self.pd_rd.line_color = color.TRANSPARENT
                self.pd_eq.point_a = ap(t0, eq)
                self.pd_eq.point_b = ap(tf_, eq)
                self.pd_eq.color = ca(self.c_neut, 20)
                self.pd_eq.line_style = line_style.DASHED
                self.pd_eq.line_width = 1
                self.pd_lp.text = 'PREMIUM ' + px(hi, self.prec)
                self.pd_lp.position = ap(t0, hi)
                self.pd_lp.text_color = ca(self.c_bear, 20)
                self.pd_lp.font_size = self.zf
                self.pd_lp.callout_position = self.cap_cp
                self.pd_ld.text = 'DISCOUNT ' + px(lo, self.prec)
                self.pd_ld.position = ap(t0, lo)
                self.pd_ld.text_color = ca(self.c_bull, 20)
                self.pd_ld.font_size = self.zf
                self.pd_ld.callout_position = self.cap_cp
                self.pd_le.text = 'EQ 50% ' + px(eq, self.prec)
                self.pd_le.position = ap(t0, eq)
                self.pd_le.text_color = ca(self.c_neut, 10)
                self.pd_le.font_size = self.zf
                self.pd_le.callout_position = self.cap_cp
                if self.ok_d():
                    self.chart.draw(self.pd_rp)
                if self.ok_d():
                    self.chart.draw(self.pd_rd)
                if self.ok_d():
                    self.chart.draw(self.pd_eq)
                if self.ok_d():
                    self.chart.draw(self.pd_lp)
                if self.ok_d():
                    self.chart.draw(self.pd_ld)
                if self.ok_d():
                    self.chart.draw(self.pd_le)
                if self.pd_bull != 0:
                    ot = hi - 0.62 * r if self.pd_bull == 1 else lo + 0.79 * r
                    ob = hi - 0.79 * r if self.pd_bull == 1 else lo + 0.62 * r
                    self.pd_ro.point_a = ap(t0, ot)
                    self.pd_ro.point_b = ap(tf_, ob)
                    self.pd_ro.bg_color = ca(self.c_htf, 88)
                    self.pd_ro.line_color = ca(self.c_htf, 50)
                    self.pd_ro.line_style = line_style.DOTTED
                    self.pd_lo_.text = 'OTE 62–79%'
                    self.pd_lo_.position = ap(t0, ot)
                    self.pd_lo_.text_color = ca(self.c_htf, 10)
                    self.pd_lo_.font_size = self.zf
                    self.pd_lo_.callout_position = self.cap_cp
                    self.pd_ote_on = True
                    if self.ok_d():
                        self.chart.draw(self.pd_ro)
                    if self.ok_d():
                        self.chart.draw(self.pd_lo_)
                elif self.pd_ote_on:
                    self.pd_ote_on = False
                    if self.ok_e():
                        self.chart.erase(self.pd_ro)
                    if self.ok_e():
                        self.chart.erase(self.pd_lo_)
        elif self.pd_on_l:
            self.pd_on_l = False
            if self.ok_e():
                self.chart.erase(self.pd_rp)
            if self.ok_e():
                self.chart.erase(self.pd_rd)
            if self.ok_e():
                self.chart.erase(self.pd_eq)
            if self.ok_e():
                self.chart.erase(self.pd_lp)
            if self.ok_e():
                self.chart.erase(self.pd_ld)
            if self.ok_e():
                self.chart.erase(self.pd_le)
            if self.pd_ote_on:
                self.pd_ote_on = False
                if self.ok_e():
                    self.chart.erase(self.pd_ro)
                if self.ok_e():
                    self.chart.erase(self.pd_lo_)
        if on_h and self.hpd_ok:
            hh = self.hpd_hv
            hl = self.hpd_lv
            t1 = self.hpd_t0
            if (not self.hpd_on) or hh != self.hpd_dh or hl != self.hpd_dl or t1 != self.hpd_dt:
                self.hpd_dh = hh
                self.hpd_dl = hl
                self.hpd_dt = t1
                self.hpd_on = True
                he = (hh + hl) * 0.5
                tf2 = self.t_far
                self.hpd_h.point_a = ap(t1, hh)
                self.hpd_h.point_b = ap(tf2, hh)
                self.hpd_h.color = ca(self.c_htf, 35)
                self.hpd_h.line_style = line_style.SOLID
                self.hpd_h.line_width = 2
                self.hpd_l.point_a = ap(t1, hl)
                self.hpd_l.point_b = ap(tf2, hl)
                self.hpd_l.color = ca(self.c_htf, 35)
                self.hpd_l.line_style = line_style.SOLID
                self.hpd_l.line_width = 2
                self.hpd_e.point_a = ap(t1, he)
                self.hpd_e.point_b = ap(tf2, he)
                self.hpd_e.color = ca(self.c_htf, 25)
                self.hpd_e.line_style = line_style.DASHED
                self.hpd_e.line_width = 2
                self.hpd_lb.text = 'HTF ' + self.htf_lbl + ' range · EQ ' + px(he, self.prec)
                self.hpd_lb.position = ap(t1, he)
                self.hpd_lb.text_color = ca(self.c_htf, 10)
                self.hpd_lb.font_size = self.zf
                self.hpd_lb.callout_position = self.cap_cp
                if self.ok_d():
                    self.chart.draw(self.hpd_h)
                if self.ok_d():
                    self.chart.draw(self.hpd_l)
                if self.ok_d():
                    self.chart.draw(self.hpd_e)
                if self.ok_d():
                    self.chart.draw(self.hpd_lb)
        elif self.hpd_on:
            self.hpd_on = False
            if self.ok_e():
                self.chart.erase(self.hpd_h)
            if self.ok_e():
                self.chart.erase(self.hpd_l)
            if self.ok_e():
                self.chart.erase(self.hpd_e)
            if self.ok_e():
                self.chart.erase(self.hpd_lb)

    # =========================================================================
    # L5 HTF
    # =========================================================================
    def f_htf(self, is_new: bool, o1: float, h1: float, l1: float, c1: float, h2: float, l2: float, c2: float, ph: float, pl: float, h3: float, l3: float, sweep_val: int, manip_wick: float, rej_w: float) -> None:
        h = self.high[0]
        l = self.low[0]
        c = self.close[0]
        if is_new and not isnan(c1):
            self.h_bar_count += 1
            self.h_pre = self.h_trend
            self.h_ev = 0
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
                    self.h_ev = 1
                    self.h_trend = 'BULL'
                    self.h_major_low = self.h_cur_low
                elif ch_dn_h:
                    self.h_ev = -1
                    self.h_trend = 'BEAR'
                    self.h_major_high = self.h_cur_high
                elif b_brk and self.h_trend != 'BEAR':
                    self.h_ev = 1
                    self.h_trend = 'BULL'
                    self.h_major_low = self.h_cur_low
                elif s_brk and self.h_trend != 'BULL':
                    self.h_ev = -1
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
            self.ft_htf_manip_bull = l1 < l2 and c1 > h2 and c1 > o1 and dn_w >= manip_wick
            self.ft_htf_manip_bear = h1 > h2 and c1 < l2 and c1 < o1 and up_w >= manip_wick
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

    # =========================================================================
    # liquidity target
    # =========================================================================
    def nearest_liq(self, is_long: bool, pxv: float) -> float:
        best = math.nan
        for L in self.lv:
            if L.done or L.is_high != is_long:
                continue
            if (is_long and L.price > pxv and (isnan(best) or L.price < best)) or ((not is_long) and L.price < pxv and (isnan(best) or L.price > best)):
                best = L.price
        return best

    # =========================================================================
    # drawing helpers
    # =========================================================================
    def add_label(self, is_up: bool, y: float, txt: str, col: Color, filled: bool, fill_t: int, mx: int, t: float) -> None:
        bgc = ca(col, fill_t) if filled else color.TRANSPARENT
        tc = self.c_txt if filled else col
        lb = LabelAbs(txt, ap(t, y), font_size=self.lf, text_color=tc, bg_color=bgc, callout_position=callout_position.TOP_RIGHT if is_up else callout_position.BOTTOM_RIGHT)
        if self.ok_d():
            self.chart.draw(lb)
        self.labs.append(lb)
        while len(self.labs) > mx:
            if self.ok_e():
                self.chart.erase(self.labs[0])
            self.labs.pop(0)

    def ev_line(self, xa: int, y: float, col: Color, sty: line_style, mx: int, t: float) -> None:
        st2 = line_style.DOTTED if xa < self.bar_index - 495 else sty
        ln = LineSegment(ap(self.bt(xa), y), ap(t, y), color=col, line_style=st2, line_width=1)
        if self.ok_d():
            self.chart.draw(ln)
        self.lns.append(ln)
        while len(self.lns) > mx:
            if self.ok_e():
                self.chart.erase(self.lns[0])
            self.lns.pop(0)

    def htf_lines(self, o1: float, h1: float, l1: float, c1: float, c_look: int, t: float) -> None:
        cc = ca(self.c_htf, self.line_t)
        t2 = self.t_far
        lvls: list[float] = [h1, l1, o1, c1]
        for q in range(4):
            sty = line_style.SOLID if q < 2 else (line_style.DOTTED if q == 2 else line_style.DASHED)
            ln = LineSegment(ap(t, lvls[q]), ap(t2, lvls[q]), color=cc, line_style=sty, line_width=1)
            if self.ok_d():
                self.chart.draw(ln)
            self.h_lns.append(ln)
            self.h_ext.append(True)
        nl = len(self.h_lns)
        if nl > 4:
            for i in range(nl - 4):
                if self.h_ext[i]:
                    self.h_ext[i] = False
                    old = self.h_lns[i]
                    old.point_b = ap(t, old.point_a.price)
                    if self.ok_d():
                        self.chart.draw(old)
        while len(self.h_lns) > c_look * 4:
            if self.ok_e():
                self.chart.erase(self.h_lns[0])
            self.h_lns.pop(0)
            self.h_ext.pop(0)

    def draw_tl(self, sup_valid: bool, res_valid: bool, slope_s: float, slope_r: float, tl_s: float, tl_r: float, t: float) -> None:
        if sup_valid:
            x1 = self.tl_sx1
            self.tl_sup_ln.point_a = ap(self.bt(x1), self.tl_sy1)
            self.tl_sup_ln.point_b = ap(self.t_far, tl_s + slope_s * (self.t_far - t) / self.tf_sec)
            self.tl_sup_ln.color = ca(self.c_bull, 30)
            self.tl_sup_ln.line_style = line_style.SOLID
            self.tl_sup_ln.line_width = 2
            if self.ok_d():
                self.chart.draw(self.tl_sup_ln)
            self.tl_sup_on = True
            self.tl_sup_ext = True
            self.tl_sup_t = t
            self.tl_sup_p = tl_s
        elif self.tl_sup_on and self.tl_s_broken and self.tl_sup_ext:
            self.tl_sup_ext = False
            self.tl_sup_ln.point_b = ap(self.tl_sup_t, self.tl_sup_p)
            self.tl_sup_ln.color = ca(self.c_inv, 60)
            if self.ok_d():
                self.chart.draw(self.tl_sup_ln)
        if res_valid:
            x2 = self.tl_rx1
            self.tl_res_ln.point_a = ap(self.bt(x2), self.tl_ry1)
            self.tl_res_ln.point_b = ap(self.t_far, tl_r + slope_r * (self.t_far - t) / self.tf_sec)
            self.tl_res_ln.color = ca(self.c_bear, 30)
            self.tl_res_ln.line_style = line_style.SOLID
            self.tl_res_ln.line_width = 2
            if self.ok_d():
                self.chart.draw(self.tl_res_ln)
            self.tl_res_on = True
            self.tl_res_ext = True
            self.tl_res_t = t
            self.tl_res_p = tl_r
        elif self.tl_res_on and self.tl_r_broken and self.tl_res_ext:
            self.tl_res_ext = False
            self.tl_res_ln.point_b = ap(self.tl_res_t, self.tl_res_p)
            self.tl_res_ln.color = ca(self.c_inv, 60)
            if self.ok_d():
                self.chart.draw(self.tl_res_ln)

    # =========================================================================
    # last bar: extend live objects to the right (Pine extend.right) + panel
    # =========================================================================
    def ok_d(self) -> bool:
        # Exness allows 100 drawing changes per bar update (safety cap; normal closed bars change < 30)
        if self.n_dr >= 85:
            return False
        self.n_dr += 1
        return True

    def ok_e(self) -> bool:
        # erases / panel keep the last headroom (hard stop 97)
        if self.n_dr >= 95:
            return False
        self.n_dr += 1
        return True

    def live_draw(self, d_panel: bool, d_legend: bool, dash_pos: str, dash_w: float, dash_h: float, dash_x: float, dash_y: float, dash_font: int, pd_deep: float, entry_confirm: str, kl_min: int) -> None:
        # 97 = hard stop: panel 35 changes (17 rows), legend 17; skipped here = the last drawn one stays until the next tick
        if d_panel and self.n_dr <= 62:
            self.draw_panel(dash_pos, dash_w, dash_h, dash_x, dash_y, dash_font, pd_deep, entry_confirm, kl_min)
        if d_legend and self.n_dr <= 80:
            self.draw_legend(dash_font)

    def prow(self, k: str, v: str, tc: Color) -> None:
        self.p_rows += 1
        self.dash.append(TableRow([TableCell(k, text_color=self.c_txt, bg_color=ca(self.c_neut, 60)), TableCell(v, text_color=tc)]))

    def prow_bg(self, k: str, v: str, tc: Color, bg: Color) -> None:
        self.p_rows += 1
        self.dash.append(TableRow([TableCell(k, text_color=self.c_txt, bg_color=ca(self.c_neut, 60)), TableCell(v, text_color=tc, bg_color=bg)]))

    def draw_panel(self, dash_pos: str, dash_w: float, dash_h: float, dash_x: float, dash_y: float, dash_font: int, pd_deep: float, entry_confirm: str, kl_min: int) -> None:
        tb = self.dash
        tb.clear()
        self.p_rows = 0
        tb.font_size = dash_font
        is_right = dash_pos == 'Bottom right' or dash_pos == 'Top right'
        is_bottom = dash_pos == 'Bottom right' or dash_pos == 'Bottom left'
        xr = max(0.0, 0.995 - dash_w) if is_right else 0.06
        # Exness pins a table by its TOP-LEFT corner whatever the anchor says (va.BOTTOM / ha.RIGHT push it off-chart),
        # so every position is computed as a top-left point: bottom = 0.99 - height estimate, right = 0.995 - width estimate
        ytop = max(0.01, 0.99 - dash_h) if is_bottom else (0.03 if is_right else 0.08)
        if dash_pos == 'Custom X / Y':
            xr = dash_x
            ytop = dash_y
        tb.position = RelativePosition(va.TOP, ha.LEFT, ytop, xr)
        fg = color.WHITE
        c = self.eng_close
        prec = self.prec
        trend = self.st_trend
        bias = self.ft_htf_bias
        tcol = self.c_bull if trend == 'BULLISH' else (self.c_bear if trend == 'BEARISH' else self.c_neut)
        hcol = self.c_bull if bias == 'BULL' else (self.c_bear if bias == 'BEAR' else self.c_neut)
        mism = (trend == 'BULLISH' and bias == 'BEAR') or (trend == 'BEARISH' and bias == 'BULL')
        n_bsl = self.nearest_liq(True, c)
        n_ssl = self.nearest_liq(False, c)
        is_l = bias != 'BEAR'
        f_a = (is_l and bias == 'BULL') or ((not is_l) and bias == 'BEAR')
        f_b = (is_l and trend == 'BULLISH') or ((not is_l) and trend == 'BEARISH')
        zz = self.ft_zb if is_l else self.ft_zs
        f_c = zz.dep_strong
        f_d = (is_l and self.ft_bsl_above >= 1) or ((not is_l) and self.ft_ssl_below >= 1)
        chk = ('✅' if f_a else '❌') + ('✅' if f_b else '❌') + ('✅' if f_c else '❌') + ('✅' if f_d else '❌')
        tfm = int(self.tf_sec / 60.0)
        tf_txt = str(tfm) if tfm < 1440 else ('D' if tfm < 10080 else 'W')
        self.prow('Chart / HTF', tf_txt + ' → ' + self.htf_lbl + '  · ' + str(self.n_done) + ' bars', fg)
        self.prow_bg('LTF structure', trend, self.c_txt, ca(tcol, 40))
        self.prow_bg('HTF bias', bias + (' ⚠' if mism else ''), self.c_txt, ca(hcol, 40))
        self.prow('Regime', trend + (' · range' if self.ft_in_range else ''), fg)
        self.prow('Last event', self.last_evt + ((' · ' + str(self.eng_bi - self.last_evt_bar) + 'b ago') if self.last_evt_bar >= 0 else ''), fg)
        self.prow('Move phase', self.st_move_phase, fg)
        zb = self.ft_zb
        zs = self.ft_zs
        zb_t = ''
        if zb.kind != '':
            zb_t = 'Bull ' + (('KL★' if zb.kl >= 4 else 'KL') if zb.kind == 'SR' else zb.kind) + (' ?' if zb.pend else '') + (' (fresh)' if zb.touches <= 1 else ' (×' + str(zb.touches) + ')') + (' ⚠SWEEP REQ' if zb.sweep_req else '')
        zs_t = ''
        if zs.kind != '':
            zs_t = 'Bear ' + (('KL★' if zs.kl >= 4 else 'KL') if zs.kind == 'SR' else zs.kind) + (' ?' if zs.pend else '') + (' (fresh)' if zs.touches <= 1 else ' (×' + str(zs.touches) + ')') + (' ⚠SWEEP REQ' if zs.sweep_req else '')
        self.prow('Active zone', '—' if (zb_t == '' and zs_t == '') else zb_t + (' · ' if (zb_t != '' and zs_t != '') else '') + zs_t, fg)
        self.prow('Nearest BSL', px(n_bsl, prec), self.c_bear)
        self.prow('Nearest SSL', px(n_ssl, prec), self.c_bull)
        self.prow('4-factor', 'watch ' + chk + '  (HTF·trend·dep·liq)', fg)
        pp = self.ft_pd_pct
        pd_t = '—'
        if self.ft_pd_beyond:
            pd_t = 'beyond leg (expansion)'
        elif self.ft_in_premium or self.ft_in_discount:
            pd_t = f0(pp * 100.0) + '% of leg · ' + ('premium (sell side)' if pp > 0.5 else ('discount (buy side)' if pp < 0.5 else 'equilibrium'))
        if self.pd_mx_on and self.pd_ok_l and (self.ft_in_premium or self.ft_in_discount):
            pd_t += ' · EQ ' + px((self.pd_hv + self.pd_lv) * 0.5, prec) + (' · in OTE' if self.pd_in_ote(c) else '')
        hpp = self.ft_htf_pd_pct
        if not isnan(hpp):
            pd_t += ' · ' + self.htf_lbl + ' ' + f0(hpp * 100.0) + '%' + (' deep' if (hpp > pd_deep or hpp < 1.0 - pd_deep) else '')
        self.prow('PD array', pd_t, self.c_bear if pp > 0.5 else (self.c_bull if pp < 0.5 else fg))
        if self.pd_mx_on:
            self.prow('PD arrays ▲ / ▼', '▲ ' + self.pd_mx(True, prec, kl_min) + '  ‖  ▼ ' + self.pd_mx(False, prec, kl_min), fg)
        ses_t = ('— (outside killzones)' if self.ft_sess_name == '' else self.ft_sess_name + ('' if self.ft_sb_sess_ok else ' ⛔'))
        if not isnan(self.ny_open):
            ses_t += ' · >00:00 open' if c > self.ny_open else ' · <00:00 open'
        self.prow('Session', ses_t, fg)
        w_txt = '—'
        if bias != 'NEUTRAL':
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
                idm_t = ''
                if self.idm_on and not isnan(wz.idm_lvl):
                    idm_t = ' · IDM✓' if wz.idm_swept else ' · IDM ' + px(wz.idm_lvl, prec)
                w_txt = ('LONG · ' if w_l else 'SHORT · ') + wz.kind + ('▲ ' if w_l else '▼ ') + px(wz.bottom, prec) + '–' + px(wz.top, prec) + (((' · sweep SSL ' if w_l else ' · sweep BSL ') + px(lq, prec) + ' first') if lq_in else '') + idm_t + ' · ' + entry_confirm
        if self.uni_on:
            self.prow('Unicorn', self.uni_txt(prec), self.c_uni)
        if self.uni_sig_on:
            self.prow('Unicorn trade', self.ut_txt(prec), self.c_uni)
        if self.ix_on:
            self.prow('ICT+', self.ix_txt(prec), self.c_uni)
        self.prow('Watch', w_txt, fg)
        self.n_dr += 2 * self.p_rows + 1
        self.chart.draw(tb)

    def draw_legend(self, dash_font: int) -> None:
        tb = self.lgd
        tb.clear()
        tb.font_size = dash_font
        fg = color.WHITE
        tb.append(TableRow([TableCell('▲ ▼ ★', text_color=self.c_txt, bg_color=ca(self.c_bull, 40)), TableCell('UNICORN / ICT+ signal · ★ = confluence · grey ⚠ = against HTF bias / trend', text_color=fg)]))
        tb.append(TableRow([TableCell('BOS / CHoCH / CISD', text_color=self.c_txt, bg_color=ca(self.c_bull, 40)), TableCell('solid = displaced · dotted grey = weak / internal · dashed grey = sweep · dotted, or dashed + TF = CISD', text_color=fg)]))
        tb.append(TableRow([TableCell('SWEEP✕ · RUN', text_color=self.c_txt, bg_color=ca(self.c_bear, 40)), TableCell('liquidity sweep (trade) · run (avoid)', text_color=fg)]))
        tb.append(TableRow([TableCell('OB★ BRK RCB RJB QM', text_color=self.c_txt, bg_color=ca(self.c_brk, 40)), TableCell('zones (T1/T1b/T2/G2 = OB candle) · dashed grey = weak · ⚠SWEEP REQ · IDM✓ · ★★', text_color=fg)]))
        tb.append(TableRow([TableCell('KL / KL★', text_color=self.c_txt, bg_color=ca(self.c_neut, 40)), TableCell('key level (criteria ≥ min) / 4+', text_color=fg)]))
        tb.append(TableRow([TableCell('▮ FVG', text_color=self.c_bull, bg_color=ca(self.c_bull, 85)), TableCell('fair value gap · deleted when mitigated', text_color=fg)]))
        tb.append(TableRow([TableCell('┈┈ ╌╌', text_color=self.c_pool, bg_color=ca(self.c_pool, 85)), TableCell('dotted = BSL/SSL · thick dashed orange = POOL/EQH/EQL · grey = PDH/PDL', text_color=fg)]))
        tb.append(TableRow([TableCell('━ entry ╌ SL ╌ TP', text_color=self.c_htf, bg_color=ca(self.c_htf, 85)), TableCell('blue entry · red SL · green TP1/TP2/TP3 · HTF candle H/L/O/C blue', text_color=fg)]))
        self.n_dr += 17
        self.chart.draw(tb)
