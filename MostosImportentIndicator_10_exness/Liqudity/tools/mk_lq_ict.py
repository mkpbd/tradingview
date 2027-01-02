"""LQ ICT v1.1 = ICT Unicorn + CRT + VWAP as their own Exness indicator, to be loaded next to LQ-SD-PA v3.8.14.
The logic is taken method by method from liqudity_trap_trading.v3.8.13.py (nothing there reads the main engine), only the
frame (params, HTF candle builder, live refresh) is written here. Reason: v3.8.13 was too much code for one file.
v1.1: v1.0 stopped on Exness with "name `sz` is reserved for a generated import alias"; all new short names replaced.
usage: python -X utf8 mk_lq_ict.py   (reads liqudity_trap_trading.v3.8.13.py, writes LQ_ICT_Unicorn_CRT_VWAP.v1.1.py)
then:  python -X utf8 mk_compact.py ../LQ_ICT_Unicorn_CRT_VWAP.v1.1.py"""
import ast
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from indie_names import rename

HERE = Path(__file__).resolve().parent.parent
SRC = HERE / 'liqudity_trap_trading.v3.8.13.py'
DST = HERE / 'LQ_ICT_Unicorn_CRT_VWAP.v1.1.py'
src = SRC.read_text(encoding='utf-8')
rows = src.split('\n')
tree = ast.parse(src)
main = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == 'Main')


def part(nodes, name):
    n = next(x for x in nodes if isinstance(x, (ast.ClassDef, ast.FunctionDef)) and x.name == name)
    a = min([n.lineno] + [d.lineno for d in n.decorator_list])
    t = '\n'.join(rows[a - 1:n.end_lineno]) + '\n'
    t = re.sub(r'^ +self\.n_dr \+= 1\n', '', t, flags=re.M)          # the count only served the dashboard
    return re.sub(r'\bAP\(', 'AbsolutePosition(', t)


data = '\n\n'.join(part(tree.body, n) for n in ('Swg', 'UniP', 'Uni', 'Crt'))
meth = '\n'.join(part(main.body, n) for n in ('vwap_step', 'vwap_w', 'uni_cap', 'hx_close', 'hx_uni', 'hx_mss', 'uni_add', 'crt_cap', 'crt_add', 'hx_live'))
if 'n_dr' in meth:
    sys.exit('n_dr left in a method')

s = '''# indie:lang_version = 5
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


''' + data + '''

@indicator('LQ-ICT v1.1 EXNESS', overlay_main_pane=True)
@param.str('htf', default='Auto', options=['Auto', '15', '30', '60', '240', 'D'], title='HTF for Unicorn and CRT (Auto: 1m > 15m, 3m > 30m, 5m > 1h, 15m > 4h)')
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
        self.hx_sh: list[Swg] = []
        self.hx_sl: list[Swg] = []
        self.uni_p: list[UniP] = []
        self.unis: list[Uni] = []
        self.uni_bx: list[Rectangle] = []
        self.uni_lb: list[LabelAbs] = []
        self.uni_kx: list[Rectangle] = []
        self.uni_fx: list[Rectangle] = []
        self.uni_sw: list[LabelAbs] = []
        # CRT
        self.crts: list[Crt] = []
        self.crt_bx: list[Rectangle] = []
        self.crt_ln: list[LineSegment] = []
        self.crt_lb: list[LabelAbs] = []
        # VWAP
        self.vw_id = -1
        self.vw_pv = 0.0
        self.vw_v = 0.0
        self.o_vw = math.nan
        self.vw_w = 0

    def calc(self, htf, show_uni, uni_full, uni_win, uni_sz, uni_max, crt_on, crt_rng, crt_life, crt_max, vw_on, vw_anchor, vw_color, vw_width, lbl_font):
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
            if htf == 'Auto':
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
            elif htf != 'D':
                p_min = int(htf)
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

''' + meth
s = rename(s, {
    'sz': 'min_size', 'bd': 'body_h', 'best': 'best_ov', 'big': 'c1_big', 'cu': 'col_uni', 'f0': 'fvg_t0', 'f1': 'fvg_t1', 'fc': 'col_side',
    'fx': 'fvg_box', 'g_b': 'fvg_bot', 'g_t': 'fvg_top', 'gb': 'gap_bot', 'gt': 'gap_top', 'ha_r': 'atr_htf', 'hc': 'htf_cls', 'hi': 'took_hi',
    'lo': 'took_lo', 'htf': 'htf_sel', 'i2': 'crt_i', 'j2': 'gap_i', 'j3': 'after_i', 'jb': 'brk_i', 'jf': 'fvg_i', 'kb': 'brk_bot',
    'kt': 'brk_top', 'kx': 'brk_box', 'mi': 'mss_i', 'na': 'n_avg', 'pi': 'pend_i', 'pid': 'period', 'q2': 'look_i', 'sec': 'tf_secs',
    'sel': 'sel_i', 'si': 'swing_i', 'tk': 'brk_time', 'u_on': 'uni_do', 'c_on': 'crt_do', 'vol': 'bar_vol', 'xk': 'mss_ext',
    'z_b': 'zone_bot', 'z_t': 'zone_top', 'Swg': 'SwingPt', 'Crt': 'CrtSet',
}, {'kb': 'brk_bot', 'kt': 'brk_top', 'mi': 'mss_i', 'si': 'swing_i', 'tk': 'brk_time'})
s = s.replace("@param.str('htf',", "@param.str('htf_sel',")
DST.write_text(s, encoding='utf-8', newline='\n')
print(f'{DST.name}: {len(s.encode())} bytes, {s.count(chr(10))} lines, {sum(1 for _ in ast.walk(ast.parse(s)))} nodes')
