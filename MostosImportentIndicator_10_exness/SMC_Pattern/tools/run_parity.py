"""Run P2 (reference, all layers) and SIGNALS on identical synthetic bars; compare every signal + signal label.
usage: python run_parity.py P2.py SIGNALS.py [CORE.py]"""
import sys, os, math, random, time, importlib.util
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'mock'))
import indie

T0 = 1792108800.0  # 2026-10-16 00:00 UTC
TF = 300.0


def bars(seed, n):
    rnd = random.Random(seed)
    p = 2650.0
    drift = 0.0
    out = []
    for i in range(n):
        if i % rnd.randint(60, 240) == 0:
            drift = rnd.choice([-1, 1]) * rnd.uniform(0.0, 0.6)
        vol = rnd.uniform(0.6, 2.4)
        o = p
        c = o + drift + rnd.gauss(0, vol)
        if rnd.random() < 0.06:            # spike / sweep candle
            c = o + rnd.choice([-1, 1]) * rnd.uniform(3, 8)
        hi = max(o, c) + abs(rnd.gauss(0, vol * 0.7))
        lo = min(o, c) - abs(rnd.gauss(0, vol * 0.7))
        if rnd.random() < 0.08:            # long wick
            if rnd.random() < 0.5:
                lo -= rnd.uniform(2, 6)
            else:
                hi += rnd.uniform(2, 6)
        out.append((T0 + i * TF, o, hi, lo, c))
        p = c
    return out


def load(path):
    indie.PARAMS.clear()
    spec = importlib.util.spec_from_file_location('m%x' % abs(hash(path + str(time.time()))), path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m, dict(indie.PARAMS)


def run(path, data, over):
    m, defaults = load(path)
    kw = dict(defaults)
    for k, v in over.items():
        if k in kw:
            kw[k] = v
    obj = m.Main.__new__(m.Main)
    obj._boot(TF)
    indie._CTX = obj
    m.Main.__init__(obj)
    sigs = []
    labs = []
    orig_add = obj.add_label

    def add_label(is_up, y, txt, *a):
        if txt[:1] in '▲▼·⏳✖':
            labs.append((obj.bar_index, is_up, txt))
        return orig_add(is_up, y, txt, *a)
    obj.add_label = add_label
    orig_done = getattr(obj, 'ret_done', None)

    def ret_done(lid, txt):
        labs.append((obj.bar_index, 'done', txt))
        return orig_done(lid, txt)
    if orig_done: obj.ret_done = ret_done
    t = time.perf_counter()
    n = len(data)
    for i, (ts, o, h, l, c) in enumerate(data):
        for s_, v in ((obj.time, ts), (obj.open, o), (obj.high, h), (obj.low, l), (obj.close, c)):
            s_.v.append(v)
        obj.bar_index = i
        obj.is_last_bar = i == n - 1
        obj.is_closed_bar = i < n - 1
        obj.calc(**kw)
        if obj.is_closed_bar and getattr(obj, 'eng_bi', -1) == i and hasattr(obj, 'has_l'):
            for side, has, g in ((1, obj.has_l, obj.sig_l), (-1, obj.has_s, obj.sig_s)):
                if has:
                    sigs.append((i, side, g.name, g.score, round(g.entry, 6), round(g.sl, 6), round(g.tp1, 6), round(g.tp2, 6), round(g.tp3, 6), g.tgt))
    dt = time.perf_counter() - t
    panel = [[c_.text for c_ in r.cells] for r in obj.dash.rows]
    return sigs, labs, dt, obj.chart.draws, panel


COMBOS = [
    {},
    {'entry_confirm': 'IMMEDIATE', 'gate': 'OFF', 'min_score': 4},
    {'entry_px': 'RETRACE', 'm10_conf': 'CISD', 'min_score': 5},
    {'fixed_r': True, 'gate': 'STRICT', 'entry_confirm': 'MSS', 'min_score': 3, 'rr_real': False, 'tp_path': 'OFF'},
    {'set_mode': 'All off'},
    {'sym_kind': 'Crypto / stocks', 'htf_mode': 'Aggressive', 'entry_px': 'ZONE EDGE', 'entry_mode': 'BOTH', 'min_score': 3, 'gate': 'OFF'},
]

if __name__ == '__main__':
    p2, sg = sys.argv[1], sys.argv[2]
    core = sys.argv[3] if len(sys.argv) > 3 else None
    bad = 0
    for seed in (1, 2, 3):
        data = bars(seed, 3000)
        for ci, cb in enumerate(COMBOS):
            ref = run(p2, data, dict(cb, dbg_stop='All layers'))
            got = run(sg, data, cb)
            same_s = ref[0] == got[0]
            same_l = ref[1] == got[1]
            print(f'seed {seed} combo {ci}: signals ref={len(ref[0])} got={len(got[0])} {"OK" if same_s else "DIFF"} · labels ref={len(ref[1])} got={len(got[1])} {"OK" if same_l else "DIFF"} · time ref={ref[2]:.1f}s got={got[2]:.1f}s')
            if not same_s:
                bad += 1
                for a, b in zip(ref[0], got[0]):
                    if a != b:
                        print('   first diff ref', a, '\n              got', b)
                        break
            if not same_l:
                bad += 1
                for a, b in zip(ref[1], got[1]):
                    if a != b:
                        print('   first label diff ref', a, '\n                    got', b)
                        break
        if core:
            cr = run(core, data, {'dbg_stop': 'All layers'})
            print(f'  CORE seed {seed}: ran {cr[2]:.1f}s, draws={cr[3]}, panel rows={len(cr[4])}')
    if seed == 3:
        print('SIGNALS panel:', got[4])
    print('MISMATCHES:', bad)
