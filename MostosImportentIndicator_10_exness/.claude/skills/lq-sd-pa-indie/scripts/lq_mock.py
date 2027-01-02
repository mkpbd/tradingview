"""Run an LQ-SD-PA Indie file offline (mock Indie runtime) on real MT5 M1 bars.

Catches runtime exceptions, counts signals, measures drawing changes per update (Exness limit: 100) and,
with --compare, tells whether two files produce the same plot outputs and the same drawings.

usage:
  python -X utf8 lq_mock.py FILE.py [--sym XAUUSD] [--tf 300] [--bars 6000] [--rt 300] [--set name=value ...] [--show 8] [--why 8]
  python -X utf8 lq_mock.py NEW.py --compare OLD.py [--set name=value ...] [--set-b name=value ...]

  --tf    chart timeframe in seconds (M1 bars are aggregated)        --bars  last N chart bars
  --rt    last N bars are played as realtime (dashboard + live refresh run every bar there)
  --set   parameter override for FILE (and for OTHER unless --set-b is given); names unknown to a file are ignored
  --set-b parameter override for OTHER only
  --novol volume series = 0 (default: bar range in ticks, because the CSVs carry no volume)
  --show  print the last N signal / zone labels            --why   top N reasons the master machine dropped a setup

Needs the shared mock + data of this project: SMC_Pattern/tools/mock and SMC_Pattern/tools/realdata/data
(found by walking up from FILE). The mock is patched here at import time; the SMC tools are not touched.

Limits of the mock (say so when reporting results): no static typing, no block-scope rule, no code-size or
execution-time budget, HTF values come from chart bars aggregated to the HTF (close to Indie, not identical),
ATR / EMA warm-up differs slightly. A clean run means "no Python-level bug", not "compiles on Exness".
"""
import argparse
import ast
import calendar
import csv
import hashlib
import importlib.util
import inspect
import math
import os
import re
import sys
import textwrap
import time
from collections import Counter

sys.dont_write_bytecode = True      # importing the indicator must not touch the tracked __pycache__ files

ap = argparse.ArgumentParser()
ap.add_argument('file')
ap.add_argument('--sym', default='XAUUSD')
ap.add_argument('--tf', type=int, default=300)
ap.add_argument('--bars', type=int, default=6000)
ap.add_argument('--rt', type=int, default=300)
ap.add_argument('--set', action='append', default=[])
ap.add_argument('--set-b', action='append', default=None)
ap.add_argument('--compare')
ap.add_argument('--show', type=int, default=0)
ap.add_argument('--novol', action='store_true')
ap.add_argument('--why', type=int, default=8)
A = ap.parse_args()

root = os.path.dirname(os.path.abspath(A.file))
while not os.path.isfile(os.path.join(root, 'SMC_Pattern', 'tools', 'mock', 'indie', '__init__.py')):
    up = os.path.dirname(root)
    if up == root:
        sys.exit('mock runtime not found: expected SMC_Pattern/tools/mock above ' + A.file)
    root = up
sys.path.insert(0, os.path.join(root, 'SMC_Pattern', 'tools', 'mock'))
import indie                      # noqa: E402
import indie.algorithms as alg    # noqa: E402
import indie.drawings as drw      # noqa: E402

DATA = os.path.join(root, 'SMC_Pattern', 'tools', 'realdata', 'data')
PREC = {'XAUUSD': 2, 'USTEC': 2, 'EURUSD': 5}
DST_END = calendar.timegm((2026, 10, 25, 1, 0, 0))      # the CSVs are MT5 server time (EET / EEST)

# ------------------------------------------------------------------ mock patches (runtime only)
KINDS = {}
CUR = {}          # resolved parameter values of the run in progress


class TF:
    def __init__(self, sec):
        self.sec = int(sec)

    def to_seconds(self):
        return self.sec

    def to_minutes(self):
        return self.sec // 60


def parse_tf(s):
    m = re.fullmatch(r'(\d+)\s*([smhDWM]?)', str(s))
    if not m:
        raise ValueError('time frame ' + repr(s))
    return TF(int(m.group(1)) * {'s': 1, '': 60, 'm': 60, 'h': 3600, 'D': 86400, 'W': 604800, 'M': 2592000}[m.group(2)])


class _Param:
    def __getattr__(self, kind):
        def deco(name, default=None, **kw):
            if kind == 'str' and 'options' in kw:
                assert default in kw['options'], (name, default)
            indie.PARAMS.append((name, default))
            KINDS[name] = kind
            return lambda f: f
        return deco


def param_ref(name):
    def d(f):
        f._prefs = [name] + getattr(f, '_prefs', [])
        return f
    return d


def sec_context(f):
    return f


def slot(make):
    """Indie keeps one object per `.new()` call site; here: one per call order inside a context."""
    ctx = indie._CTX
    if ctx._si == len(ctx._slots):
        ctx._slots.append(make())
    o = ctx._slots[ctx._si]
    ctx._si += 1
    return o


class _VarObj:
    def __init__(self, v):
        self.v = v

    def get(self):
        return self.v

    def set(self, v):
        self.v = v


class _VarT:
    def new(self, init):
        return slot(lambda: _VarObj(init))


class Var:
    def __class_getitem__(cls, t):
        return _VarT()


class _Hist:
    def __init__(self):
        self.vals = []
        self.bi = -1

    def __getitem__(self, k):
        i = len(self.vals) - 1 - k
        return self.vals[i] if i >= 0 else math.nan

    def push(self, v):
        bi = indie._CTX.bar_index
        if bi == self.bi:
            self.vals[-1] = v
        else:
            self.vals.append(v)
            self.bi = bi


class _MutS(_Hist):
    pass


class MutSeriesF:
    @staticmethod
    def new(v):
        s = slot(_MutS)
        s.push(v)
        return s


class Ema:
    @staticmethod
    def new(src, n):
        s = slot(_Hist)
        x, prev = src[0], (s[0] if indie._CTX.bar_index != s.bi else s[1])
        s.push(x if math.isnan(prev) else prev + 2.0 / (n + 1.0) * (x - prev))
        return s


class Sma:
    @staticmethod
    def new(src, n):
        s = slot(_Hist)
        w = [src[k] for k in range(n)]
        s.push(math.nan if any(math.isnan(v) for v in w) else sum(w) / n)
        return s


class Sec:
    """One calc_on(): HTF candles built from chart bars; the main context sees the last CLOSED candle."""

    def __init__(self, fn, tf):
        self.fn, self.tf = fn, tf.to_seconds()
        node = ast.parse(textwrap.dedent(inspect.getsource(fn))).body[0]
        rets = [n for n in ast.walk(node) if isinstance(n, ast.Return)]
        self.k = len(rets[-1].value.elts) if rets and isinstance(rets[-1].value, ast.Tuple) else 1
        self.outs = tuple(indie.Series() for _ in range(self.k))
        self.last = [math.nan] * self.k
        self.bucket, self.cur = None, None
        c = indie.MainContext.__new__(indie.MainContext)
        c._boot(self.tf)
        c.time_frame = TF(self.tf)
        c._slots, c._si = [], 0
        self.ctx = c

    def feed(self, ts, o, h, l, c):
        b = math.floor(ts / self.tf)
        if b != self.bucket:
            if self.bucket is not None:
                self.close_bar()
            self.bucket, self.cur = b, [b * self.tf, o, h, l, c]
        else:
            self.cur[2], self.cur[3], self.cur[4] = max(self.cur[2], h), min(self.cur[3], l), c
        for s, v in zip(self.outs, self.last):
            s.v.append(v)

    def close_bar(self):
        x = self.ctx
        for s, v in zip((x.time, x.open, x.high, x.low, x.close), self.cur):
            s.v.append(v)
        x.bar_index += 1
        x._si = 0
        keep, indie._CTX = indie._CTX, x
        ret = self.fn(x, *[CUR[n] for n in getattr(self.fn, '_prefs', [])])
        indie._CTX = keep
        ms = [s for s in x._slots if isinstance(s, _MutS)][-self.k:]
        # the function returns series[1] (previous candle); the candle just closed is series[0]
        self.last = [s[0] for s in ms] if len(ms) == self.k else list(ret if isinstance(ret, tuple) else (ret,))


def calc_on(self, fn, time_frame=None, lookahead=False, **kw):
    s = Sec(fn, time_frame)
    self._secs.append(s)
    return s.outs


class _Line:
    def __init__(self, value, color=None, offset=0):
        self.value, self.color, self.text = value, color, repr(color)


indie._Plot.Line = _Line
indie.param = _Param()
indie.param_ref = param_ref
indie.sec_context = sec_context
indie.Var = Var
indie.MutSeriesF = MutSeriesF
indie.MainContext.calc_on = calc_on
alg.Ema, alg.Sma = Ema, Sma
if not hasattr(drw, 'LabelRel'):
    drw.LabelRel = drw.LabelAbs
for _n, _rgb in (('RED', (255, 0, 0)), ('GREEN', (0, 128, 0)), ('BLUE', (0, 0, 255)), ('MAROON', (128, 0, 0)),
                 ('TEAL', (0, 128, 128)), ('NAVY', (0, 0, 128)), ('PURPLE', (128, 0, 128)), ('ORANGE', (255, 165, 0)),
                 ('BLACK', (0, 0, 0)), ('GRAY', (128, 128, 128)), ('LIME', (0, 255, 0)), ('YELLOW', (255, 255, 0)),
                 ('AQUA', (0, 255, 255)), ('FUCHSIA', (255, 0, 255)), ('OLIVE', (128, 128, 0))):
    if not hasattr(indie.color, _n):
        setattr(indie.color, _n, indie.color.rgba(*_rgb, 1.0))


class Chart:
    """Counts changes like the shared mock (a Table = 1 + one per cell) and fingerprints what is drawn."""

    def __init__(self):
        self.draws = self.erases = 0
        self.bar = hashlib.md5()
        self.kinds = Counter()
        self.live, self.state = {}, 0      # objects now visible -> fingerprint; order-free sum of the fingerprints
        self.sigs = []
        self.now = 0.0

    @staticmethod
    def sig(o):
        t = type(o).__name__
        if hasattr(o, 'point_a'):
            return f'{t}:{o.point_a.time:.0f},{o.point_a.price:.6f},{o.point_b.time:.0f},{o.point_b.price:.6f}'
        if hasattr(o, 'position') and hasattr(o.position, 'price'):
            return f'{t}:{o.text}@{o.position.time:.0f},{o.position.price:.6f}'
        return t

    def see(self, o, on):
        self.state -= self.live.pop(id(o), (0, None))[0]
        if on:
            look = [repr(getattr(o, a, None)) for a in ('color', 'line_color', 'bg_color', 'text_color', 'line_style', 'line_width', 'font_size', 'callout_position')]
            h = int.from_bytes(hashlib.md5((self.sig(o) + '|'.join(look)).encode()).digest()[:8], 'big')
            self.live[id(o)] = (h, o)          # keeps the object alive, so its id stays unique
            self.state += h

    def draw(self, o):
        rows = getattr(o, 'rows', None)
        if rows is not None:
            self.draws += 1 + sum(len(r.cells) for r in rows)
            return
        self.draws += 1
        self.see(o, True)
        self.bar.update(('D' + self.sig(o)).encode())
        if isinstance(o, drw.LabelAbs) and not getattr(o, '_seen', False):
            o._seen = True
            first = o.text.split('\n')[0]
            kind = ('main ' + first.split(' ')[0] if re.match(r'(BUY|SELL) (A\+|A|B|C) ', first) else
                    'HP ' + ('BUY' if 'BUY' in first else 'SELL') if ('HP BUY' in first or 'HP SELL' in first) else
                    'DT ' + ('BUY' if 'BUY' in first else 'SELL') if first.startswith(('DT ', 'MS-DT ')) else
                    'UNICORN' if first.startswith('UNICORN') else
                    'structure' if first in ('MSS', 'CHoCH', 'BOS', 'iCHoCH', 'iBOS') else '')
            if kind:
                self.kinds[kind] += 1
                if kind != 'structure':
                    self.sigs.append((self.now, first))

    def erase(self, o):
        self.erases += 1
        self.see(o, False)
        self.bar.update(('E' + self.sig(o)).encode())


def m1(sym):
    p = os.path.join(DATA, 'bars_%s_M1.csv' % sym)
    if not os.path.isfile(p):
        sys.exit('no data file ' + p)
    out = []
    with open(p) as f:
        for r in csv.reader(f):
            ts = int(r[0])
            ts -= 3 * 3600 if ts < DST_END + 3 * 3600 else 2 * 3600
            out.append((float(ts), float(r[1]), float(r[2]), float(r[3]), float(r[4])))
    return out


def agg(rows, tf):
    out, cur = [], None
    for ts, o, h, l, c in rows:
        b = math.floor(ts / tf) * tf
        if cur is None or b != cur[0]:
            if cur is not None:
                out.append(tuple(cur))
            cur = [b, o, h, l, c]
        else:
            cur[2], cur[3], cur[4] = max(cur[2], h), min(cur[3], l), c
    if cur is not None:
        out.append(tuple(cur))
    return out


def conv(name, raw):
    d = CUR[name]
    if KINDS.get(name) == 'time_frame':
        return parse_tf(raw)
    if isinstance(d, bool):
        return raw.lower() in ('1', 'true', 'on', 'yes')
    if isinstance(d, int):
        return int(raw)
    if isinstance(d, float):
        return float(raw)
    return raw


def norm(v):
    if isinstance(v, float):
        return 'nan' if math.isnan(v) else round(v, 8)
    if hasattr(v, 'value'):
        return ('M', norm(v.value), getattr(v, 'text', ''))
    if hasattr(v, 'c'):
        return ('B', repr(v.c))
    return v


def run(path, data, tf, sets):
    indie.PARAMS.clear()
    KINDS.clear()
    spec = importlib.util.spec_from_file_location('lq_%x' % abs(hash(path + str(time.time()))), path)
    m = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = m
    spec.loader.exec_module(m)
    CUR.clear()
    CUR.update(dict(indie.PARAMS))
    for n, k in KINDS.items():
        if k == 'time_frame':
            CUR[n] = parse_tf(CUR[n])
    ignored = []
    for s in sets:
        n, _, raw = s.partition('=')
        if n in CUR:
            CUR[n] = conv(n, raw)
        else:
            ignored.append(n)
    obj = m.Main.__new__(m.Main)
    obj._boot(tf)
    obj.time_frame = TF(tf)
    obj.chart = Chart()
    obj.info.price_precision = PREC.get(A.sym, 2)
    obj.info.tick_size = 10.0 ** -obj.info.price_precision
    obj.info.ticker = A.sym
    obj._secs, obj._slots, obj._si = [], [], 0
    indie._CTX = obj
    m.Main.__init__(obj, **{a: CUR[a] for a in list(inspect.signature(m.Main.__init__).parameters)[1:]})
    kw = {a: CUR[a] for a in list(inspect.signature(m.Main.calc).parameters)[1:]}
    n, ch = len(data), obj.chart
    obj.volume = indie.Series()          # the CSVs have no volume: bar range in ticks stands in for tick volume
    obj._vis = []
    outs, draws, worst = [], [], [0, -1, 0, -1]          # history max / bar, realtime max / bar
    obj._funnel, obj._why = Counter(), Counter()         # master machine: stages entered / why setups died
    st = {'l': (0, ''), 's': (0, '')}
    for i, (ts, o, h, l, c) in enumerate(data):
        for sec in obj._secs:
            sec.feed(ts, o, h, l, c)
        for s_, v in ((obj.time, ts), (obj.open, o), (obj.high, h), (obj.low, l), (obj.close, c)):
            s_.v.append(v)
        obj.volume.v.append(0.0 if A.novol else max(1.0, round((h - l) / obj.info.tick_size)))
        obj.bar_index = i
        rt = i >= n - A.rt
        obj.is_realtime, obj.is_history = rt, not rt
        obj.is_last_history_bar = i == n - A.rt - 1
        obj.is_last_bar = i == n - 1
        obj.is_closed_bar = True
        ch.bar, ch.now = hashlib.md5(), ts
        b0 = ch.draws + ch.erases
        obj._si = 0
        out = obj.calc(**kw)
        d = ch.draws + ch.erases - b0
        k = 2 if rt else 0
        if d > worst[k]:
            worst[k], worst[k + 1] = d, i
        outs.append(tuple(norm(v) for v in (out if isinstance(out, tuple) else (out,))))
        for sd in ('l', 's'):
            cur = (getattr(obj, 'su_' + sd, 0), getattr(obj, 'su_' + sd + '_reason', ''))
            if cur[0] > st[sd][0]:
                obj._funnel[(sd, cur[0])] += 1
            if cur[1] and (cur[1] != st[sd][1] or (cur[0] < st[sd][0] and st[sd][0] != 4)):
                obj._why[re.sub(r'\d+(\.\d+)?', '#', cur[1])] += 1
            st[sd] = cur
        draws.append(ch.bar.hexdigest())
        obj._vis.append(ch.state)
        obj.is_closed_bar = False                        # an intrabar tick must not draw or move state
        b1 = ch.draws + ch.erases
        obj._si = 0
        obj.calc(**kw)
        assert ch.draws + ch.erases == b1, f'bar {i}: drawing on a non-closed bar (repaint)'
    return obj, outs, draws, worst, ignored


def report(tag, path, res, secs):
    obj, outs, draws, worst, ignored = res
    g = lambda a, d=0: getattr(obj, a, d)
    ch = obj.chart
    print(f'== {tag}: {os.path.basename(path)}  ({len(outs)} bars, {len(outs[0])} outputs, {secs:.1f}s)')
    if ignored:
        print('   ignored --set names (not params of this file):', ', '.join(ignored))
    print(f'   main engine : BUY {g("cnt_long")} / SELL {g("cnt_short")} · TP1 {g("cnt_tp1")} TP2 {g("cnt_tp2")} TP3 {g("cnt_tp3")} '
          f'· SL {g("cnt_sl")} · BE {g("cnt_be")}')
    dn = g('dt_n', None)
    if dn is not None:
        print(f'   Dual Trap   : BUY {dn[0] + dn[2]} / SELL {dn[1] + dn[3]} (candle {dn[0] + dn[1]}, structure {dn[2] + dn[3]}) '
              f'· TP2 {g("dt_w")} BE {g("dt_p")} SL {g("dt_ls")}')
    fu = obj._funnel
    print('   setup funnel: ' + ' · '.join(f'{nm} L {fu[("l", k)]} / S {fu[("s", k)]}' for k, nm in ((1, 'SWEPT'), (2, 'AT POI'), (3, 'SHIFTED'), (4, 'ENTRY'))))
    if obj._why:
        print('   setups died : ' + ' · '.join(f'{v}x {k}' for k, v in obj._why.most_common(A.why)))
    print('   labels      :', ', '.join(f'{k} {v}' for k, v in sorted(ch.kinds.items())) or '-')
    print(f'   zones live  : {len(g("zones", []))} · FVG {len(g("bfv", []))}+{len(g("sfv", []))} · HP tracked {len(g("hss", []))} '
          f'· unicorns {len(g("unis", []))}')
    flag = lambda v: '  <-- OVER THE 100 LIMIT' if v > 100 else ('  (tight: keep <= 90)' if v > 90 else '')
    print(f'   draw changes / update: history max {worst[0]} (bar {worst[1]}){flag(worst[0])} · realtime max {worst[2]} '
          f'(bar {worst[3]}){flag(worst[2])}')
    for ts, txt in ch.sigs[-A.show:] if A.show else []:
        print('     ', time.strftime('%Y-%m-%d %H:%M', time.gmtime(ts)), 'UTC ', txt)


def first_diff(a, b):
    return next((i for i in range(min(len(a), len(b))) if a[i] != b[i]), None)


rows = agg(m1(A.sym), A.tf)[-A.bars:]
print(f'{A.sym} tf={A.tf}s bars={len(rows)} ({time.strftime("%Y-%m-%d", time.gmtime(rows[0][0]))} .. '
      f'{time.strftime("%Y-%m-%d", time.gmtime(rows[-1][0]))} UTC), last {A.rt} bars as realtime')
t0 = time.time()
ra = run(os.path.abspath(A.file), rows, A.tf, A.set)
report('A', A.file, ra, time.time() - t0)
if A.compare:
    t0 = time.time()
    rb = run(os.path.abspath(A.compare), rows, A.tf, A.set if A.set_b is None else A.set_b)
    report('B', A.compare, rb, time.time() - t0)
    k = min(len(ra[1][0]), len(rb[1][0]))
    i = first_diff([o[:k] for o in ra[1]], [o[:k] for o in rb[1]])
    print(f'== compare: first {k} plot outputs ' + ('IDENTICAL on every bar' if i is None else
          f'DIFFER from bar {i}: columns {[j for j in range(k) if ra[1][i][j] != rb[1][i][j]]}'))
    if len(ra[1][0]) != len(rb[1][0]):
        print(f'   output count differs: A {len(ra[1][0])} / B {len(rb[1][0])} (extra outputs are not compared)')
    j = first_diff(ra[2], rb[2])
    print('== compare: chart drawings (tables excluded) ' + ('IDENTICAL on every bar' if j is None else
          f'DIFFER from bar {j} ({time.strftime("%Y-%m-%d %H:%M", time.gmtime(rows[j][0]))} UTC)'))
    j = first_diff(ra[0]._vis, rb[0]._vis)
    print('== compare: visible chart after each bar, colours and styles included (tables excluded) ' + ('IDENTICAL on every bar' if j is None else
          f'DIFFER from bar {j} ({time.strftime("%Y-%m-%d %H:%M", time.gmtime(rows[j][0]))} UTC), {sum(x != y for x, y in zip(ra[0]._vis, rb[0]._vis))} bars'))
