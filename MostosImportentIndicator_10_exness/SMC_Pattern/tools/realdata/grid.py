import sys
sys.argv = ['x']
from rd import *
cfgs = [('base', {}), ('limitCE', {'uni_entry': 'Limit @ CE (50%)'}), ('no-disp', {'uni_disp': False}),
        ('minsz.25', {'uni_minsz': 0.25}), ('piv3', {'uni_piv': 3}), ('gateOFF', {'gate': 'OFF'})]
raws = {s: m1(s) for s in ('XAUUSD', 'USTEC', 'EURUSD')}
for tf in (60, 300):
    for name, ex in cfgs:
        tot_n = 0; tw = [0, 0, 0]; tl = [0, 0, 0]; per = []
        for sym, raw in raws.items():
            data = raw if tf == 60 else agg(raw, tf)
            over = {'start_date': '', 'uni_tf': 'HTF'}; over.update(ex)
            z, tr, w, obj = run(D + 'SMC_v8.5.9_EXNESS_CORE.py', data, float(tf), over, PREC[sym])
            n, wn, ln, e = summary2(sim(data, tr))
            tot_n += n
            for k in range(3): tw[k] += wn[k]; tl[k] += ln[k]
            per.append('%s %+.2f(%d)' % (sym[:3], e[1], n))
        ex2 = [(tw[k] * (k + 1) - tl[k]) / max(tw[k] + tl[k], 1) for k in range(3)]
        print('%4ds %-9s n=%3d  exp 1R %+.2f 2R %+.2f 3R %+.2f | 2R by sym: %s' % (tf, name, tot_n, ex2[0], ex2[1], ex2[2], '  '.join(per)), flush=True)
