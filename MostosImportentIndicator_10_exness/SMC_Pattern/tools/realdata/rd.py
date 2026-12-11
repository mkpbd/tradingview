"""Run SMC CORE (Indie) on real MT5 bars in the mock runtime; collect Unicorn zones + Unicorn trades.
usage: python -X utf8 rd.py"""
import sys, os, math, time, importlib.util, csv, calendar
T = r'd:/Learning/tradingview/MostosImportentIndicator_10_exness/SMC_Pattern/tools'
sys.path.insert(0, os.path.join(T, 'mock'))
import indie

D = r'd:/Learning/tradingview/MostosImportentIndicator_10_exness/SMC_Pattern/'
DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data')
PREC = {'XAUUSD': 2, 'USTEC': 2, 'EURUSD': 5}
DST_END = calendar.timegm((2026, 10, 25, 1, 0, 0))   # EU DST end (server clock EET: +3 before, +2 after)


def m1(sym):
    out = []
    with open(os.path.join(DATA, 'bars_%s_M1.csv' % sym)) as f:
        for r in csv.reader(f):
            ts = int(r[0])
            ts -= 3 * 3600 if ts < DST_END + 3 * 3600 else 2 * 3600
            out.append((float(ts), float(r[1]), float(r[2]), float(r[3]), float(r[4])))
    return out


def agg(rows, tf):
    out = []
    cur = None
    for ts, o, h, l, c in rows:
        b = math.floor(ts / tf) * tf
        if cur is None or b != cur[0]:
            if cur is not None:
                out.append(tuple(cur))
            cur = [b, o, h, l, c]
        else:
            cur[2] = max(cur[2], h)
            cur[3] = min(cur[3], l)
            cur[4] = c
    if cur is not None:
        out.append(tuple(cur))
    return out


def load(path):
    indie.PARAMS.clear()
    spec = importlib.util.spec_from_file_location('m%x' % abs(hash(path + str(time.time()))), path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m, dict(indie.PARAMS)


def run(path, data, tf, over, prec=2):
    m, kw = load(path)
    kw.update({k: v for k, v in over.items() if k in kw})
    obj = m.Main.__new__(m.Main)
    obj._boot(tf)
    obj.info.price_precision = prec
    indie._CTX = obj
    m.Main.__init__(obj)
    zones = []
    for nm in ('uni_add', 'uni_add_t'):
        if hasattr(obj, nm):
            orig = getattr(obj, nm)

            def wrap(u, *a, _o=orig):
                zones.append((obj.bar_index, u.bull, u.top, u.bottom, u.ext))
                return _o(u, *a)
            setattr(obj, nm, wrap)
    trades = {}
    worst = 0
    n = len(data)
    ch = obj.chart
    for i, (ts, o, h, l, c) in enumerate(data):
        for s_, v in ((obj.time, ts), (obj.open, o), (obj.high, h), (obj.low, l), (obj.close, c)):
            s_.v.append(v)
        obj.bar_index = i
        obj.is_last_bar = i == n - 1
        obj.is_closed_bar = True
        b0 = ch.draws + ch.erases
        obj.calc(**kw)
        worst = max(worst, ch.draws + ch.erases - b0)
        if getattr(obj, 'ut_side', 0) != 0 and obj.ut_bar == i:
            trades[i] = (obj.ut_side, obj.ut_e, obj.ut_sl)
    return zones, trades, worst, obj


def sim(data, trades):
    # forward test each signal on the same bars: SL first when SL and target share a bar (conservative)
    res = []
    for i, (side, e, sl) in sorted(trades.items()):
        risk = abs(e - sl)
        if risk <= 0:
            continue
        out = {1: 0, 2: 0, 3: 0}
        for tgt in (1, 2, 3):
            tp = e + side * tgt * risk
            for j in range(i + 1, min(i + 2000, len(data))):
                _, o, h, l, c = data[j]
                if (side == 1 and l <= sl) or (side == -1 and h >= sl):
                    out[tgt] = -1
                    break
                if (side == 1 and h >= tp) or (side == -1 and l <= tp):
                    out[tgt] = 1
                    break
        res.append((risk / e * 1e4, out))
    return res


def summary2(res):
    n = len(res)
    w = [sum(1 for _, o in res if o[k] == 1) for k in (1, 2, 3)]
    l_ = [sum(1 for _, o in res if o[k] == -1) for k in (1, 2, 3)]
    exp = [(w[k] * (k + 1) - l_[k]) / max(w[k] + l_[k], 1) for k in range(3)]
    return n, w, l_, exp


def summary(trades):
    w1 = sum(1 for t in trades.values() if t[6] >= 1)
    sl = sum(1 for t in trades.values() if t[5].startswith('✖'))
    tp3 = sum(1 for t in trades.values() if t[6] == 3)
    op = sum(1 for t in trades.values() if t[5] == 'open' or 'running' in t[5])
    # R result: TP1/TP2 then SL counted at the best target reached (trail-free approximation: 1R per target, TP3 = its R)
    r = 0.0
    for side, e, slp, tp1, tp3p, st, best in trades.values():
        risk = abs(e - slp)
        if st.startswith('✖'):
            r -= 1.0
        elif best == 3:
            r += abs(tp3p - e) / risk if risk > 0 else 0.0
        elif best > 0:
            r += float(best) if 'running' not in st else float(best)
    return len(trades), w1, tp3, sl, op, r


if __name__ == '__main__':
    modes = sys.argv[1].split(',') if len(sys.argv) > 1 else ['HTF', 'Chart', 'Classic']
    tfs = [int(x) for x in sys.argv[2].split(',')] if len(sys.argv) > 2 else [60, 300, 900]
    path = sys.argv[3] if len(sys.argv) > 3 else D + 'SMC_v8.5.9_EXNESS_CORE.py'
    extra = eval(sys.argv[4]) if len(sys.argv) > 4 else {}
    for sym in ('XAUUSD', 'USTEC', 'EURUSD'):
        raw = m1(sym)
        for tf in tfs:
            data = raw if tf == 60 else agg(raw, tf)
            for md in modes:
                over = {'start_date': '', 'uni_tf': md}
                over.update(extra)
                t0 = time.perf_counter()
                z, tr, w, obj = run(path, data, float(tf), over, PREC[sym])
                n, wn, ln, ex = summary2(sim(data, tr))
                print('%-6s %4ds %-7s bars %6d | zones %3d | signals %3d | win-before-SL 1R %3d/%-3d 2R %3d/%-3d 3R %3d/%-3d | exp/trade 1R %+.2f 2R %+.2f 3R %+.2f | worst %2d | %.0fs' % (
                    sym, tf, md, len(data), len(z), n, wn[0], wn[0] + ln[0], wn[1], wn[1] + ln[1], wn[2], wn[2] + ln[2], ex[0], ex[1], ex[2], w, time.perf_counter() - t0), flush=True)
