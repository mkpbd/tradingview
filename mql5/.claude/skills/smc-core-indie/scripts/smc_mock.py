"""Run an SMC CORE Indie file offline (mock Indie runtime) on real MT5 M1 bars and report what the engine did.

Answers "how often / which step kills it" with numbers instead of reasoning: structure events, sweeps, zones,
the ICT Unicorn funnel, the ICT+ funnel (with the reason a confirmed retest did not print), a forward test of
every signal, and the drawing changes per update (Exness limit: 100). With --compare it tells whether two
files (or one file under two settings) produce the same plot outputs and the same drawings.

usage:
  python -X utf8 smc_mock.py FILE.py [--sym XAUUSD] [--tf 300] [--bars 15000] [--rt 300] [--ticks 2]
                                     [--set name=value ...] [--show 8]
  python -X utf8 smc_mock.py NEW.py --compare OLD.py [--set name=value ...] [--set-b name=value ...]

  --sym    XAUUSD | USTEC | EURUSD                 --tf    chart timeframe in seconds (M1 bars are aggregated)
  --bars   last N chart bars (0 = all)             --rt    last N bars are played as realtime (ticks + close)
  --ticks  unfinished-bar updates per realtime bar --show  print the last N BUY / SELL labels
  --set    parameter override (names unknown to a file are ignored). 'start_date' is forced to '' (all
           history) unless you set it.             --set-b overrides for OTHER only (default: same as --set)

Needs this project's shared mock + data: SMC_Pattern/tools/mock and SMC_Pattern/tools/realdata (found by
walking up from FILE, then from this script).

Limits of the mock (say so when reporting): no static typing, no block-scope rule, no code-size or
execution-time budget, no realtime rollback (ticks only re-run the panel), ATR warm-up differs slightly.
A clean run means "no Python-level bug and this is what the logic does on these bars" - not "compiles on
Exness". The forward test ignores spread / commission and counts SL first when SL and target share a bar;
it describes past bars, it is not an expected live result.
"""
import argparse
import datetime
import math
import os
import sys

sys.dont_write_bytecode = True
LIMIT = 100


def find_tools(start):
    p = os.path.abspath(start)
    for _ in range(8):
        p = os.path.dirname(p)
        cand = os.path.join(p, 'SMC_Pattern', 'tools')
        if os.path.isfile(os.path.join(cand, 'realdata', 'rd.py')):
            return cand
        cand = os.path.join(p, 'tools')
        if os.path.isfile(os.path.join(cand, 'realdata', 'rd.py')):
            return cand
    return None


def conv(raw, default):
    if isinstance(default, bool):
        return raw.strip().lower() in ('1', 'true', 'on', 'yes')
    if isinstance(default, int):
        return int(raw)
    if isinstance(default, float):
        return float(raw)
    return raw


def sig_of(o):
    n = type(o).__name__
    if n == 'LabelAbs':
        return ('L', o.text, round(o.position.time, 3), round(o.position.price, 6))
    if n in ('Rectangle', 'LineSegment'):
        return (n, round(o.point_a.time, 3), round(o.point_a.price, 6), round(o.point_b.time, 3), round(o.point_b.price, 6))
    return (n,)


def run(rd, indie, path, data, tf, sets, prec, rt, ticks):
    m, kw = rd.load(path)
    kw = dict(kw)
    over = {'start_date': ''}
    over.update(sets)
    unknown = [k for k in over if k not in kw]
    for k, v in over.items():
        if k in kw:
            kw[k] = conv(v, kw[k]) if isinstance(v, str) else v
    obj = m.Main.__new__(m.Main)
    obj._boot(tf)
    obj.info.price_precision = prec
    indie._CTX = obj
    m.Main.__init__(obj)
    R = {'unknown': unknown, 'kw': kw, 'log': [], 'outs': [], 'labels': [], 'n': len(data)}
    cnt = {}

    def add(key, n=1):
        cnt[key] = cnt.get(key, 0) + n
    R['cnt'] = cnt
    ch = obj.chart
    od, oe = ch.draw, ch.erase

    def draw(o):
        s = sig_of(o)
        R['log'].append((obj.bar_index, 'd') + s)
        if s[0] == 'L' and ('BUY' in s[1] or 'SELL' in s[1]):
            R['labels'].append((obj.bar_index, s[2], s[1]))
        od(o)

    def erase(o):
        R['log'].append((obj.bar_index, 'e') + sig_of(o))
        oe(o)
    ch.draw, ch.erase = draw, erase
    # dropped drawings: the file's own budget guard refused a draw (ok_d) or an erase (ok_e)
    for nm in ('ok_d', 'ok_e'):
        if hasattr(obj, nm):
            def guard(_o=getattr(obj, nm), _n=nm):
                r = _o()
                if not r:
                    add('refused ' + _n)
                return r
            setattr(obj, nm, guard)
    if hasattr(obj, 'z_add'):
        z_add0 = obj.z_add

        def z_add(aV, kind, bull, *a):
            n0 = len(obj.zones)
            r = z_add0(aV, kind, bull, *a)
            if len(obj.zones) > n0:
                add('zone ' + kind)
            return r
        obj.z_add = z_add
    # RUN = a level broken and held; counted once per bar and side (v8.5.11 dropped the ft_run_* flags nothing read)
    run_seen = set()
    if hasattr(obj, 'lv_resolve'):
        lv0 = obj.lv_resolve

        def lv_resolve(i, res):
            k = (obj.bar_index, obj.lv[i].is_high)
            if res == 'RUN' and k not in run_seen:
                run_seen.add(k)
                add('run up' if k[1] else 'run dn')
            lv0(i, res)
        obj.lv_resolve = lv_resolve
    uni_ref = []
    for nm in ('uni_add', 'uni_add_t'):
        if hasattr(obj, nm):
            def uwrap(u, *a, _o=getattr(obj, nm)):
                uni_ref.append(u)
                return _o(u, *a)
            setattr(obj, nm, uwrap)
    if hasattr(obj, 'ux_mss'):
        ux0 = obj.ux_mss

        def ux_mss(*a):
            n0 = len(obj.ux_p)
            add('uni mss')
            ux0(*a)
            if len(obj.ux_p) > n0:
                add('uni pend')
        obj.ux_mss = ux_mss
    blocked = {}
    if hasattr(obj, 'ix_fire'):
        fire0 = obj.ix_fire

        def ix_fire(bull, ids, aV, win, f_htf, f_disp, f_fvg, f_sw, min_conf, mode, *a):
            g = obj.ft_gate_up if bull else obj.ft_gate_dn
            fl = [obj.ix_flt(bull, k, win) for k in range(5)]
            o3 = 0 if bull else 3
            score = sum(1 for k in range(3) if obj.ix_k[o3 + k]) + sum(1 for x in fl if x)
            why = ''
            if g == 0:
                why = 'gate value 0 (gate=STRICT or pd_gate)'
            elif hasattr(obj, 'pd_pass') and not obj.pd_pass(bull):
                why = 'PD filter (pd_sig)'
            elif f_htf and not fl[0]:
                why = 'filter: HTF rejection (ix_f_htf)'
            elif f_disp and not fl[1]:
                why = 'filter: displacement (ix_f_disp)'
            elif f_fvg and not fl[3]:
                why = 'filter: FVG confirmation (ix_f_fvg)'
            elif f_sw and not fl[4]:
                why = 'filter: liquidity sweep (ix_f_sw)'
            elif mode == 'Confluence' and score < min_conf:
                why = 'confluence %d < ix_min %d' % (score, min_conf)
            add('ix confirm')
            fire0(bull, ids, aV, win, f_htf, f_disp, f_fvg, f_sw, min_conf, mode, *a)
            if not (obj.ix_bar == obj.bar_index and obj.ix_side == (1 if bull else -1)):
                why = why or 'other (risk <= 0, or a block this script has no name for)'
                blocked[why] = blocked.get(why, 0) + 1
            else:
                add('ix score %d' % score)
        obj.ix_fire = ix_fire
    R['blocked'] = blocked
    ix_seen = {}
    uni_tr, ix_tr = {}, {}
    worst_h = worst_r = 0
    worst_ndr = 0
    n = len(data)
    first_live = n - rt
    t_tr = {}
    t_bias = {}

    def call(i, closed):
        nonlocal worst_h, worst_r, worst_ndr
        b0 = ch.draws + ch.erases
        obj.bar_index = i
        obj.is_last_bar = i >= first_live
        obj.is_closed_bar = closed
        out = obj.calc(**kw)
        used = ch.draws + ch.erases - b0
        if i >= first_live:
            worst_r = max(worst_r, used)
        else:
            worst_h = max(worst_h, used)
        worst_ndr = max(worst_ndr, getattr(obj, 'n_dr', 0))
        return out

    for i, (ts, o, h, l, c) in enumerate(data):
        for s_, v in ((obj.time, ts), (obj.open, o), (obj.high, h), (obj.low, l), (obj.close, c)):
            s_.v.append(v)
        if i >= first_live:
            for _ in range(ticks):
                call(i, False)
        out = call(i, True)
        R['outs'].append(tuple(repr(getattr(x, 'c', None)) if hasattr(x, 'c') else (None if (isinstance(getattr(x, 'value', None), float) and math.isnan(x.value)) else getattr(x, 'value', None)) for x in out))
        for k, x in enumerate(out[1:]):
            v = getattr(x, 'value', math.nan)
            if isinstance(v, float) and not math.isnan(v):
                add('marker %d' % k)
        g = getattr
        if g(obj, 'eng_bi', -1) != i:
            continue
        t_tr[obj.st_trend] = t_tr.get(obj.st_trend, 0) + 1
        t_bias[obj.ft_htf_bias] = t_bias.get(obj.ft_htf_bias, 0) + 1
        for flag, key in (('st_bull_choch', 'CHoCH up'), ('st_bear_choch', 'CHoCH dn'), ('st_bull_bos', 'BOS up'), ('st_bear_bos', 'BOS dn'),
                          ('st_weak_bull', 'weak up'), ('st_weak_bear', 'weak dn'), ('st_int_bull', 'iBOS up'), ('st_int_bear', 'iBOS dn'),
                          ('st_cisd_bull', 'CISD up'), ('st_cisd_bear', 'CISD dn'), ('ft_swept_high', 'sweep high'), ('ft_swept_low', 'sweep low'),
                          ('ft_swept_high_q', 'sweep high qualified'), ('ft_swept_low_q', 'sweep low qualified')):
            if g(obj, flag, False):
                add(key)
        if (obj.st_bull_choch or obj.st_bear_choch) and g(obj, 'choch_real', False):
            add('CHoCH real')
        if (obj.st_bull_bos or obj.st_bear_bos) and g(obj, 'mv_strong', False):
            add('BOS strong')
        if str(g(obj, 'ft_evt_up', ''))[0:3] == 'BRK' or str(g(obj, 'ft_evt_dn', ''))[0:3] == 'BRK':
            add('OB->BRK')
        if g(obj, 'ut_side', 0) != 0 and obj.ut_bar == i:
            uni_tr[i] = (obj.ut_side, obj.ut_e, obj.ut_sl)
        if g(obj, 'ix_side', 0) != 0 and g(obj, 'ix_bar', -1) == i:
            ix_tr[i] = (obj.ix_side, obj.ix_e, obj.ix_sl)
            add('ix fired ' + obj.ix_name)
        for s in g(obj, 'ix_s', []):
            rec = ix_seen.get(id(s))
            if rec is None:
                ix_seen[id(s)] = [s, s.st, False]
                add('ix new %d' % s.kind)
                rec = ix_seen[id(s)]
            if s.st != rec[1]:
                if rec[1] == 0 and s.st == 1:
                    add('ix hc break')
                if s.st == 4:
                    add('ix dead from %d' % rec[1] + (' retested' if rec[2] else ''))
                rec[1] = s.st
            if s.st == 2 and not rec[2]:
                rec[2] = True
                add('ix retested %d' % s.kind)
    R.update(uni=uni_ref, uni_tr=uni_tr, ix_tr=ix_tr, worst_h=worst_h, worst_r=worst_r, worst_ndr=worst_ndr, trend=t_tr, bias=t_bias, obj=obj)
    return R


def share(d):
    tot = sum(d.values()) or 1
    return ' · '.join('%s %d%%' % (k, round(100.0 * v / tot)) for k, v in sorted(d.items(), key=lambda kv: -kv[1]))


def fwd(rd, data, trades):
    if not trades:
        return 'no signals'
    n, w, l_, ex = rd.summary2(rd.sim(data, trades))
    return 'signals %d | target before SL: 1R %d/%d  2R %d/%d  3R %d/%d | exp per trade 1R %+.2f  2R %+.2f  3R %+.2f' % (
        n, w[0], w[0] + l_[0], w[1], w[1] + l_[1], w[2], w[2] + l_[2], ex[0], ex[1], ex[2])


def report(rd, R, data, args, path):
    c = R['cnt']
    g = lambda k: c.get(k, 0)
    d0 = datetime.datetime.fromtimestamp(data[0][0], datetime.timezone.utc).strftime('%Y-%m-%d')
    d1 = datetime.datetime.fromtimestamp(data[-1][0], datetime.timezone.utc).strftime('%Y-%m-%d %H:%M')
    print('== %s | %s %ds | %d bars %s .. %s UTC | realtime tail %d x %d ticks' % (os.path.basename(path), args.sym, args.tf, len(data), d0, d1, args.rt, args.ticks))
    if R['unknown']:
        print('   ignored overrides (not a param of this file): ' + ', '.join(R['unknown']))
    kw = R['kw']
    print('   gate=%s lbl_mode=%s htf_mode=%s uni_tf=%s ix_mode=%s ix_min=%s entry(uni)=%s' % tuple(kw.get(k, '-') for k in ('gate', 'lbl_mode', 'htf_mode', 'uni_tf', 'ix_mode', 'ix_min', 'uni_entry')))
    print('STRUCTURE  trend: %s | HTF bias: %s' % (share(R['trend']), share(R['bias'])))
    print('   CHoCH %d up / %d dn (real %d) | BOS %d up / %d dn (strong %d) | weak break %d | iBOS %d | CISD %d up / %d dn' % (
        g('CHoCH up'), g('CHoCH dn'), g('CHoCH real'), g('BOS up'), g('BOS dn'), g('BOS strong'), g('weak up') + g('weak dn'), g('iBOS up') + g('iBOS dn'), g('CISD up'), g('CISD dn')))
    print('LIQUIDITY  sweep high %d (qualified %d) | sweep low %d (qualified %d) | run up %d / dn %d' % (
        g('sweep high'), g('sweep high qualified'), g('sweep low'), g('sweep low qualified'), g('run up'), g('run dn')))
    print('ZONES new  ' + ' · '.join('%s %d' % (k[5:], v) for k, v in sorted(c.items()) if k.startswith('zone ')) + ' | OB->BRK %d' % g('OB->BRK'))
    un = R['uni']
    print('UNICORN    MSS candidates %d -> sweep+window ok %d -> zones %d (tapped %d, dead %d) -> signals %d' % (
        g('uni mss'), g('uni pend'), len(un), sum(1 for u in un if u.tapped), sum(1 for u in un if u.dead), len(R['uni_tr'])))
    print('   forward: ' + fwd(rd, data, R['uni_tr']))
    print('ICT+       setups: RB %d · hCHoCH zones %d (broke %d) · CISD %d | retested: RB %d · hCHoCH %d · CISD %d' % (
        g('ix new 0'), g('ix new 1'), g('ix hc break'), g('ix new 2'), g('ix retested 0'), g('ix retested 1'), g('ix retested 2')))
    print('   died: hCHoCH zone never broke %d | no retest (expired / invalidated) %d | retested, no confirmation %d' % (
        g('ix dead from 0'), g('ix dead from 1'), g('ix dead from 1 retested') + g('ix dead from 2 retested') + g('ix dead from 2')))
    print('   confirmed retests %d -> fired %d | ' % (g('ix confirm'), len(R['ix_tr'])) + (' · '.join('%s %d' % (k[9:], v) for k, v in sorted(c.items()) if k.startswith('ix fired ')) or '-'))
    print('   score at fire: ' + (' · '.join('%s✓ x%d' % (k[9:], v) for k, v in sorted(c.items()) if k.startswith('ix score ')) or '-') + ' | ★ confluence markers %d' % (g('marker 8') + g('marker 9')))
    if R['blocked']:
        print('   confirmed but not printed: ' + ' · '.join('%s x%d' % kv for kv in sorted(R['blocked'].items(), key=lambda kv: -kv[1])))
    print('   forward: ' + fwd(rd, data, R['ix_tr']))
    warn = sum(1 for _, _, t in R['labels'] if '⚠' in t)
    print('SIGNAL LABELS %d (with ⚠ = against HTF bias / LTF trend: %d)' % (len(R['labels']), warn))
    over = max(R['worst_h'], R['worst_r']) > LIMIT
    print('DRAW       max changes per update: history %d · realtime %d (limit %d)%s | file counter n_dr max %d | refused by the file guard: draws %d · erases %d' % (
        R['worst_h'], R['worst_r'], LIMIT, '  ** OVER LIMIT **' if over else '', R['worst_ndr'], g('refused ok_d'), g('refused ok_e')))
    if args.show > 0:
        for bi, t, txt in R['labels'][-args.show:]:
            print('   %s  bar %d  %s' % (datetime.datetime.fromtimestamp(t, datetime.timezone.utc).strftime('%m-%d %H:%M'), bi, txt))
    return over


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('file')
    ap.add_argument('--sym', default='XAUUSD')
    ap.add_argument('--tf', type=int, default=300)
    ap.add_argument('--bars', type=int, default=15000)
    ap.add_argument('--rt', type=int, default=300)
    ap.add_argument('--ticks', type=int, default=2)
    ap.add_argument('--set', action='append', default=[])
    ap.add_argument('--set-b', action='append', default=None)
    ap.add_argument('--show', type=int, default=0)
    ap.add_argument('--compare')
    args = ap.parse_args()
    path = os.path.abspath(args.file)
    tools = find_tools(path) or find_tools(os.path.abspath(__file__))
    if tools is None:
        sys.exit('SMC_Pattern/tools/realdata/rd.py not found above %s' % path)
    sys.path.insert(0, os.path.join(tools, 'mock'))
    sys.path.insert(0, os.path.join(tools, 'realdata'))
    import indie
    import rd
    if args.sym not in rd.PREC:
        sys.exit('unknown symbol %s (have: %s)' % (args.sym, ', '.join(rd.PREC)))
    raw = rd.m1(args.sym)
    data = raw if args.tf == 60 else rd.agg(raw, args.tf)
    if args.bars > 0:
        data = data[-args.bars:]
    args.rt = min(args.rt, len(data))
    sa = dict(s.split('=', 1) for s in args.set)
    A = run(rd, indie, path, data, float(args.tf), sa, rd.PREC[args.sym], args.rt, args.ticks)
    bad = report(rd, A, data, args, path)
    if args.compare:
        other = os.path.abspath(args.compare)
        sb = dict(s.split('=', 1) for s in args.set_b) if args.set_b is not None else sa
        B = run(rd, indie, other, data, float(args.tf), sb, rd.PREC[args.sym], args.rt, args.ticks)
        print()
        report(rd, B, data, args, other)
        print()
        same_o = A['outs'] == B['outs']
        same_d = A['log'] == B['log']
        print('COMPARE    plot outputs: %s | drawings: %s (%d vs %d changes)' % ('IDENTICAL' if same_o else 'DIFFERENT', 'IDENTICAL' if same_d else 'DIFFERENT', len(A['log']), len(B['log'])))
        if not same_o:
            k = next(i for i in range(min(len(A['outs']), len(B['outs']))) if A['outs'][i] != B['outs'][i])
            print('   first output difference at bar %d: %s  vs  %s' % (k, A['outs'][k], B['outs'][k]))
        if not same_d:
            k = next((i for i in range(min(len(A['log']), len(B['log']))) if A['log'][i] != B['log'][i]), min(len(A['log']), len(B['log'])))
            print('   first drawing difference at change #%d:' % k)
            print('     A: %s' % (A['log'][k],) if k < len(A['log']) else '     A: (ended)')
            print('     B: %s' % (B['log'][k],) if k < len(B['log']) else '     B: (ended)')
        bad = bad or not (same_o and same_d)
    sys.exit(2 if bad else 0)


if __name__ == '__main__':
    main()
