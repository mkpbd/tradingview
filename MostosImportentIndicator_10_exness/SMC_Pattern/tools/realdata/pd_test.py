"""v8.5.10 PD array checks on real MT5 bars.
1 parity: PD features off == v8.5.9 (every draw / erase, same order)
2 non-repaint: default + pd_sig Both, signals before the cut identical on a truncated run
3 PD signal filter: Unicorn + ICT+ signals forward-tested (1R/2R/3R, SL first) per pd_sig mode
usage: python -X utf8 pd_test.py [parity|prefix|filter] [tf,tf]"""
import sys
from rd import m1, agg, load, sim, summary2, D, PREC
import indie
from indie.drawings import LabelAbs, LineSegment, Rectangle

OLD = D + 'SMC_v8.5.9_EXNESS_CORE.py'
NEW = D + 'SMC_v8.5.10_EXNESS_CORE.py'
OFF = {'pd_draw': 'Off', 'pd_matrix': False, 'pd_lbl': False, 'pd_sig': 'Off'}


def sig(o):
    if isinstance(o, LabelAbs):
        return ('L', o.text, round(o.position.time, 3), round(o.position.price, 6))
    if isinstance(o, (Rectangle, LineSegment)):
        return (type(o).__name__, round(o.point_a.time, 3), round(o.point_a.price, 6), round(o.point_b.time, 3), round(o.point_b.price, 6))
    return (type(o).__name__,)


def go(path, data, tf, over, prec, log=False):
    m, kw = load(path)
    kw.update({k: v for k, v in over.items() if k in kw})
    obj = m.Main.__new__(m.Main)
    obj._boot(tf)
    obj.info.price_precision = prec
    indie._CTX = obj
    m.Main.__init__(obj)
    lg = []
    if log:
        od, oe = obj.chart.draw, obj.chart.erase
        obj.chart.draw = lambda o: (lg.append((obj.bar_index, 'd') + sig(o)), od(o))
        obj.chart.erase = lambda o: (lg.append((obj.bar_index, 'e') + sig(o)), oe(o))
    ut, ix = {}, {}
    worst = 0
    ch = obj.chart
    for i, (ts, o, h, l, c) in enumerate(data):
        for s_, v in ((obj.time, ts), (obj.open, o), (obj.high, h), (obj.low, l), (obj.close, c)):
            s_.v.append(v)
        obj.bar_index = i
        obj.is_last_bar = i == len(data) - 1
        obj.is_closed_bar = True
        b0 = ch.draws + ch.erases
        obj.calc(**kw)
        worst = max(worst, ch.draws + ch.erases - b0)
        if obj.ut_side != 0 and obj.ut_bar == i:
            ut[i] = (obj.ut_side, obj.ut_e, obj.ut_sl)
        if obj.ix_side != 0 and obj.ix_bar == i:
            ix[i] = (obj.ix_side, obj.ix_e, obj.ix_sl)
    return lg, ut, ix, worst, obj


def line(tag, data, tr):
    n, w, l_, ex = summary2(sim(data, tr))
    return '%s %3d sig | 1R %2d/%-3d 2R %2d/%-3d 3R %2d/%-3d | exp 1R %+.2f 2R %+.2f 3R %+.2f' % (
        tag, n, w[0], w[0] + l_[0], w[1], w[1] + l_[1], w[2], w[2] + l_[2], ex[0], ex[1], ex[2])


if __name__ == '__main__':
    what = sys.argv[1] if len(sys.argv) > 1 else 'filter'
    tfs = [int(x) for x in sys.argv[2].split(',')] if len(sys.argv) > 2 else [300]
    for sym in ('XAUUSD', 'USTEC', 'EURUSD'):
        raw = m1(sym)
        for tf in tfs:
            data = raw if tf == 60 else agg(raw, tf)
            if what == 'parity':
                d = data[:8000]
                a = go(OLD, d, float(tf), {'start_date': ''}, PREC[sym], True)
                b = go(NEW, d, float(tf), dict(OFF, start_date=''), PREC[sym], True)
                print(sym, tf, 'PD off == v8.5.9 draws:', a[0] == b[0], len(a[0]), '| unicorn', a[1] == b[1], '| ict+', a[2] == b[2], flush=True)
            elif what == 'prefix':
                f = go(NEW, data, float(tf), {'start_date': '', 'pd_sig': 'Both'}, PREC[sym])
                for cut in (9000, 12000):
                    p = go(NEW, data[:cut], float(tf), {'start_date': '', 'pd_sig': 'Both'}, PREC[sym])
                    same = all({k: v for k, v in x.items() if k < cut - 1} == {k: v for k, v in y.items() if k < cut - 1} for x, y in ((f[1], p[1]), (f[2], p[2])))
                    print(sym, tf, 'prefix', cut, 'signals identical:', same, len([k for k in p[1] if k < cut - 1]), len([k for k in p[2] if k < cut - 1]), flush=True)
            else:
                for md in ('Off', 'LTF leg', 'HTF range', 'Both'):
                    _, ut, ix, w, _ = go(NEW, data, float(tf), {'start_date': '', 'pd_sig': md}, PREC[sym])
                    print('%-6s %4ds %-9s | UNI %s || ICT+ %s | worst %d' % (sym, tf, md, line('', data, ut), line('', data, ix), w), flush=True)
