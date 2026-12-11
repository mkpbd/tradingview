import sys
sys.argv = ['x']
from rd import *
from indie.drawings import LabelAbs, LineSegment, Rectangle
def sig(o):
    if isinstance(o, LabelAbs): return ('L', o.text, round(o.position.time, 3), round(o.position.price, 6))
    if isinstance(o, (Rectangle, LineSegment)): return (type(o).__name__, round(o.point_a.time, 3), round(o.point_a.price, 6), round(o.point_b.time, 3), round(o.point_b.price, 6))
    return (type(o).__name__,)
def logged(path, data, tf, over, prec):
    m, kw = load(path); kw.update({k: v for k, v in over.items() if k in kw})
    obj = m.Main.__new__(m.Main); obj._boot(tf); obj.info.price_precision = prec; indie._CTX = obj; m.Main.__init__(obj)
    log = []; od, oe = obj.chart.draw, obj.chart.erase
    obj.chart.draw = lambda o: (log.append((obj.bar_index, 'd') + sig(o)), od(o)); obj.chart.erase = lambda o: (log.append((obj.bar_index, 'e') + sig(o)), oe(o))
    for i, (ts, o, h, l, c) in enumerate(data):
        for s_, v in ((obj.time, ts), (obj.open, o), (obj.high, h), (obj.low, l), (obj.close, c)): s_.v.append(v)
        obj.bar_index = i; obj.is_last_bar = i == len(data) - 1; obj.is_closed_bar = True; obj.calc(**kw)
    return log
OLD = D + 'SMC_v8.5.7_EXNESS_CORE.py'; NEW = D + 'SMC_v8.5.9_EXNESS_CORE.py'
for sym in ('XAUUSD', 'EURUSD'):
    data = agg(m1(sym), 300)[:6000]
    a = logged(OLD, data, 300.0, {'start_date': ''}, PREC[sym]); b = logged(NEW, data, 300.0, {'start_date': '', 'uni_tf': 'Classic'}, PREC[sym])
    print(sym, 'Classic == v8.5.7 draws:', a == b, len(a))
    # non-repaint: zones + signals before the cut identical between full and truncated runs (HTF mode)
    full = agg(m1(sym), 300)
    zf, tf_, _, _ = run(NEW, full, 300.0, {'start_date': ''}, PREC[sym])
    for cut in (9000, 12000):
        zp, tp, _, _ = run(NEW, full[:cut], 300.0, {'start_date': ''}, PREC[sym])
        same = [z for z in zf if z[0] < cut - 1] == [z for z in zp if z[0] < cut - 1] and {k: v for k, v in tf_.items() if k < cut - 1} == {k: v for k, v in tp.items() if k < cut - 1}
        print(sym, 'HTF prefix', cut, 'zones+signals identical:', same, len([z for z in zp if z[0] < cut - 1]), len([k for k in tp if k < cut - 1]))
