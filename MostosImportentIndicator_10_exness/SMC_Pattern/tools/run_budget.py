"""Check Exness 'max 100 drawing changes per bar update' on CORE / SIGNALS in the mock runtime.
History bars closed, then a realtime phase: every live bar gets several ticks (is_closed_bar False)
and finally its close update. Reports the max draw+erase calls in any single calc() call and
whether the incremental repaint finished.  usage: python run_budget.py FILE.py [FILE2.py ...]"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from run_parity import bars, load, TF
import indie

LIMIT = 100


def run(path, data, n_live, ticks):
    m, kw = load(path)
    obj = m.Main.__new__(m.Main)
    obj._boot(TF)
    indie._CTX = obj
    m.Main.__init__(obj)
    ch = obj.chart
    worst = (0, -1, '')
    pair = [0, 0]          # [previous call usage, worst sum of two consecutive calls]
    calls_to_paint = [-1, 0]
    n = len(data)
    first_live = n - n_live

    def call(i, closed, tag):
        nonlocal worst
        before = ch.draws + ch.erases
        obj.bar_index = i
        obj.is_last_bar = i >= first_live
        obj.is_closed_bar = closed
        obj.calc(**kw)
        used = ch.draws + ch.erases - before
        if used > worst[0]:
            worst = (used, i, tag)
        pair[1] = max(pair[1], pair[0] + used)
        pair[0] = used
        if obj.is_last_bar:
            calls_to_paint[1] += 1
            if calls_to_paint[0] < 0 and getattr(obj, 'rp_i', 0) < 0 and getattr(obj, 'live', False):
                calls_to_paint[0] = calls_to_paint[1]

    for i, (ts, o, h, l, c) in enumerate(data):
        for s_, v in ((obj.time, ts), (obj.open, o), (obj.high, h), (obj.low, l), (obj.close, c)):
            s_.v.append(v)
        if i >= first_live:
            for k in range(ticks):
                call(i, False, 'tick')
        call(i, True, 'close' if i >= first_live else 'hist')
    return worst, pair[1], calls_to_paint[0], ch.draws, ch.erases


if __name__ == '__main__':
    bad = 0
    for path in sys.argv[1:]:
        for seed in (1, 2, 3):
            data = bars(seed, 3000)
            for n_live, ticks in ((1, 1), (5, 3), (30, 2)):
                worst, pr, cp, d, e = run(path, data, n_live, ticks)
                ok = pr <= LIMIT
                bad += 0 if ok else 1
                print(f'{os.path.basename(path)} seed {seed} live={n_live}x{ticks}: max changes/update = {worst[0]} (bar {worst[1]} {worst[2]}) 2 calls sum = {pr} {"OK" if ok else "OVER LIMIT"} · first full paint after {cp} live calls · draws {d} erases {e}')
    print('OVER-LIMIT RUNS:', bad)
