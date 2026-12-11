"""Run TEMA_Trendline_EMA_Pro_EXNESS.py in the mock Indie runtime on real MT5 M1 bars.
Reports: signals, BUY/SELL, TP/SL first-touch win rate, max drawing changes per update.
usage: python -X utf8 run_mock.py [mode] [tf_sec] [file]"""
import sys, os, math, time, importlib.util, csv, calendar
HERE = os.path.dirname(os.path.abspath(__file__))
SMC = os.path.join(HERE, '..', '..', 'SMC_Pattern', 'tools')
sys.path.insert(0, os.path.join(SMC, 'mock'))
import indie
indie.plot.fill = lambda *a, **k: (lambda f: f)          # mock lacks @plot.fill
for _n, _rgb in (('LIME', (0, 255, 0)), ('YELLOW', (255, 255, 0)), ('GREEN', (0, 128, 0)), ('RED', (255, 0, 0)), ('BLUE', (0, 0, 255))):
    if not hasattr(indie.color, _n):
        setattr(indie.color, _n, indie.color.rgba(*_rgb, 1.0))
DATA = os.path.join(SMC, 'realdata', 'data')
PREC = {'XAUUSD': 2, 'USTEC': 2, 'EURUSD': 5}
DST_END = calendar.timegm((2026, 10, 25, 1, 0, 0))


def m1(sym):
    out = []
    with open(os.path.join(DATA, 'bars_%s_M1.csv' % sym)) as f:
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
            cur[2] = max(cur[2], h); cur[3] = min(cur[3], l); cur[4] = c
    if cur is not None:
        out.append(tuple(cur))
    return out


def load(path):
    indie.PARAMS.clear()
    spec = importlib.util.spec_from_file_location('m%x' % abs(hash(path + str(time.time()))), path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m, dict(indie.PARAMS)


def run(path, data, tf, over, prec, sym):
    m, kw = load(path)
    kw.update({k: v for k, v in over.items() if k in kw})
    obj = m.Main.__new__(m.Main)
    obj._boot(tf)
    obj.info.price_precision = prec
    obj.info.tick_size = 10.0 ** -prec
    obj.info.ticker = sym
    indie._CTX = obj
    m.Main.__init__(obj)
    n = len(data)
    ch = obj.chart
    worst, worst_i = 0, -1
    for i, (ts, o, h, l, c) in enumerate(data):
        for s_, v in ((obj.time, ts), (obj.open, o), (obj.high, h), (obj.low, l), (obj.close, c)):
            s_.v.append(v)
        obj.bar_index = i
        obj.is_last_bar = i == n - 1
        obj.is_closed_bar = True
        b0 = ch.draws + ch.erases
        out = obj.calc(**kw)
        d = ch.draws + ch.erases - b0
        if d > worst:
            worst, worst_i = d, i
        # intrabar tick on the same bar must not draw or change state
        obj.is_closed_bar = False
        b1 = ch.draws + ch.erases
        out2 = obj.calc(**kw)
        assert ch.draws + ch.erases == b1, 'drawing on a non-closed bar'
    return obj, worst, worst_i


def sim(data, sigs):
    w = l_ = 0
    for s in sigs:
        res = 0
        for j in range(s.bar + 1, len(data)):
            _, o, h, lo, c = data[j]
            if (s.d == 1 and lo <= s.sl) or (s.d == -1 and h >= s.sl):
                res = -1; break
            if (s.d == 1 and h >= s.tp) or (s.d == -1 and lo <= s.tp):
                res = 1; break
        if res > 0: w += 1
        elif res < 0: l_ += 1
    return w, l_


if __name__ == '__main__':
    mode = sys.argv[1] if len(sys.argv) > 1 else 'Standard'
    tf = int(sys.argv[2]) if len(sys.argv) > 2 else 60
    path = sys.argv[3] if len(sys.argv) > 3 else os.path.join(HERE, '..', 'TEMA_Trendline_EMA_Pro_EXNESS.py')
    for sym in ('XAUUSD', 'EURUSD', 'USTEC'):
        data = agg(m1(sym), tf)
        t0 = time.time()
        obj, worst, wi = run(path, data, float(tf), {'mode': mode, 'max_sig': 100000}, PREC[sym], sym)
        allsigs = list(obj.sigs)
        w, l_ = sim(data, allsigs)
        nb = sum(1 for s in allsigs if s.d > 0)
        print('%-7s tf=%4ds bars=%6d  %-12s signals=%5d (BUY %d / SELL %d)  W %d / L %d  winrate=%.1f%%  pivots=%d  max draw changes/update=%d (bar %d)  %.1fs'
              % (sym, tf, len(data), mode, len(allsigs), nb, len(allsigs) - nb, w, l_, 100.0 * w / max(1, w + l_), obj.n_piv, worst, wi, time.time() - t0))
