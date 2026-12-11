"""Render the ICT Unicorn drawings of SMC CORE (Indie) on real MT5 bars to PNG (mock runtime, final object state).
usage: python -X utf8 draw_uni.py [SYM,SYM] [tf_sec] [n_per_symbol]
Draws exactly the objects the indicator creates: Unicorn box + label, breaker box, FVG box, ✕ sweep, leg line,
CE 50% line, UNICORN BUY / SELL label and the entry / SL / TP1-3 lines."""
import sys, os, bisect, datetime
UTC = datetime.timezone.utc
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle as MRect
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rd

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'charts')
BG = '#131722'
GRID = '#232837'
LS = {'solid': '-', 'dashed': '--', 'dotted': ':', None: '-'}


def rgba(c, fallback=(1, 1, 1, 1)):
    if c is None:
        return fallback
    return (c.r / 255.0, c.g / 255.0, c.b / 255.0, c.a)


def capture(sym, tf):
    raw = rd.m1(sym)
    data = raw if tf == 60 else rd.agg(raw, tf)
    m, kw = rd.load(rd.D + 'SMC_v8.5.9_EXNESS_CORE.py')
    kw.update({'start_date': '', 'uni_tf': 'HTF', 'ix_rb': False, 'ix_hc': False, 'ix_cd': False})
    obj = m.Main.__new__(m.Main)
    obj._boot(float(tf))
    obj.info.price_precision = rd.PREC[sym]
    rd.indie._CTX = obj
    m.Main.__init__(obj)
    zones, sigs, lines = [], [], []
    o_add = obj.uni_add_t

    def add_t(u, *a):
        o_add(u, *a)
        zones.append(dict(u=u, bx=obj.uni_bx[-1], lb=obj.uni_lb[-1], kx=obj.uni_kx[-1], fx=obj.uni_fx[-1],
                          sw=obj.uni_sw[-1], lg=obj.uni_lg[-1], ce=obj.uni_ce[-1], t=obj.time[0]))
    obj.uni_add_t = add_t
    o_lab = obj.add_label

    def lab(is_up, y, txt, col, *a):
        if 'UNICORN' in txt:
            sigs.append(dict(t=obj.time[0], y=y, txt=txt, up=is_up, col=col, i=obj.bar_index))
        return o_lab(is_up, y, txt, col, *a)
    obj.add_label = lab
    o_ln = obj.uni_lines

    def uln(t, e, sl, a, b, c):
        lines.append((t, e, sl, a, b, c))
        return o_ln(t, e, sl, a, b, c)
    obj.uni_lines = uln
    n = len(data)
    for i, (ts, o, h, l, c) in enumerate(data):
        for s_, v in ((obj.time, ts), (obj.open, o), (obj.high, h), (obj.low, l), (obj.close, c)):
            s_.v.append(v)
        obj.bar_index = i
        obj.is_last_bar = i == n - 1
        obj.is_closed_bar = True
        obj.calc(**kw)
    return data, zones, sigs, lines, obj.htf_lbl


def outcome(data, i, side, e, sl):
    risk = abs(e - sl)
    for j in range(i + 1, min(i + 2000, len(data))):
        _, o, h, l, c = data[j]
        if (side == 1 and l <= sl) or (side == -1 and h >= sl):
            return -1, j
        if (side == 1 and h >= e + 2 * risk) or (side == -1 and l <= e - 2 * risk):
            return 2, j
    return 0, len(data) - 1


def render(sym, tf, data, zones, sig, ln, res, htf, fn):
    times = [r[0] for r in data]
    z = None
    for zz in zones:
        if zz['t'] <= sig['t'] and (z is None or zz['t'] >= z['t']) and zz['u'].bull == sig['up']:
            z = zz
    t_a = min(z['sw'].position.time, z['kx'].point_a.time) - 3 * 3600
    t_b = sig['t'] + 140 * tf
    i0 = max(bisect.bisect_left(times, t_a), 0)
    i1 = min(bisect.bisect_right(times, t_b), len(data))
    W = data[i0:i1]
    wt = times[i0:i1]

    def X(t):
        k = bisect.bisect_left(wt, t)
        if k >= len(wt):
            return len(wt) - 1 + (t - wt[-1]) / tf
        if k == 0:
            return (t - wt[0]) / tf
        return k - 1 + (t - wt[k - 1]) / (wt[k] - wt[k - 1]) if wt[k] != wt[k - 1] else k
    xmax = len(W) + 2
    fig, ax = plt.subplots(figsize=(16, 8.5), dpi=110)
    fig.patch.set_facecolor(BG)
    ax.set_facecolor(BG)
    for k, (ts, o, h, l, c) in enumerate(W):
        col = '#089981' if c >= o else '#f23645'
        ax.plot([k, k], [l, h], color=col, lw=0.8, zorder=2)
        ax.add_patch(MRect((k - 0.35, min(o, c)), 0.7, max(abs(c - o), 1e-9), color=col, zorder=3))
    lo = min(r[3] for r in W)
    hi = max(r[2] for r in W)

    def rect(rx, z_=1):
        xa = X(rx.point_a.time)
        xb = min(X(rx.point_b.time), xmax)
        ya, yb = rx.point_a.price, rx.point_b.price
        ax.add_patch(MRect((xa, min(ya, yb)), xb - xa, abs(ya - yb), facecolor=rgba(getattr(rx, 'bg_color', None)),
                           edgecolor=rgba(getattr(rx, 'line_color', None)), lw=getattr(rx, 'line_width', 1),
                           ls=LS[getattr(rx, 'line_style', None)], zorder=z_))

    def seg(s, z_=4):
        xa = X(s.point_a.time)
        xb = min(X(s.point_b.time), xmax)
        ax.plot([xa, xb], [s.point_a.price, s.point_b.price], color=rgba(getattr(s, 'color', None)),
                lw=getattr(s, 'line_width', 1) + 0.4, ls=LS[getattr(s, 'line_style', None)], zorder=z_)

    for zz in zones:
        if zz['kx'].point_a.time > wt[-1] or zz['bx'].point_b.time < wt[0]:
            continue
        rect(zz['kx'], 1)
        rect(zz['fx'], 1)
        rect(zz['bx'], 1.5)
        seg(zz['ce'])
        seg(zz['lg'])
        sw = zz['sw']
        ax.annotate(sw.text, (X(sw.position.time), sw.position.price), color=rgba(sw.text_color), fontsize=11,
                    fontweight='bold', ha='center', va='top' if zz['u'].bull else 'bottom', zorder=6,
                    xytext=(0, -6 if zz['u'].bull else 6), textcoords='offset points')
        lb = zz['lb']
        ax.text(X(lb.position.time) + 0.5, lb.position.price, ' ' + lb.text, color=rgba(lb.text_color), fontsize=10,
                fontweight='bold', va='bottom', zorder=6)
        lo = min(lo, zz['u'].ext)
        hi = max(hi, zz['u'].ext)
    t, e, sl, tp1, tp2, tp3 = ln
    xs = X(t)
    xe = min(X(t + 30 * tf), xmax)
    for y, c_, s_, nm in ((e, '#2962ff', '-', 'Entry'), (sl, '#f23645', '--', 'SL'), (tp1, '#089981', '--', 'TP1'),
                          (tp2, '#089981', '--', 'TP2'), (tp3, '#089981', ':', 'TP3')):
        if nm == 'TP3' and not (lo - (hi - lo) * 0.6 <= y <= hi + (hi - lo) * 0.6):
            continue
        ax.plot([xs, xe], [y, y], color=c_, ls=s_, lw=1.4, zorder=5)
        ax.text(xe + 0.5, y, '%s %.*f' % (nm, rd.PREC[sym], y), color=c_, fontsize=9, va='center', zorder=6)
        lo, hi = min(lo, y), max(hi, y)
    bull = sig['up']
    sc = rgba(sig['col'])
    ax.annotate(sig['txt'], (X(sig['t']), sig['y']), color='white', fontsize=11, fontweight='bold',
                ha='center', va='top' if bull else 'bottom', zorder=7,
                bbox=dict(boxstyle='round,pad=0.35', fc=(sc[0], sc[1], sc[2], 0.85), ec='none'),
                xytext=(0, -34 if bull else 34), textcoords='offset points',
                arrowprops=dict(arrowstyle='-|>', color=sc[:3], lw=1.5))
    pad = (hi - lo) * 0.08
    ax.set_ylim(lo - pad, hi + pad)
    ax.set_xlim(-1, xmax + 12)
    step = max(len(W) // 10, 1)
    ax.set_xticks(range(0, len(W), step))
    ax.set_xticklabels([datetime.datetime.fromtimestamp(wt[k], UTC).strftime('%m-%d %H:%M') for k in range(0, len(W), step)],
                       color='#b2b5be', fontsize=8)
    ax.tick_params(axis='y', colors='#b2b5be', labelsize=8)
    ax.yaxis.tick_right()
    ax.grid(color=GRID, lw=0.6)
    for s in ax.spines.values():
        s.set_color(GRID)
    r_txt = {2: 'result: TP2 (+2R) hit before SL', -1: 'result: SL hit (-1R)', 0: 'result: still open at data end'}[res[0]]
    r_txt += ' at ' + datetime.datetime.fromtimestamp(times[res[1]], UTC).strftime('%m-%d %H:%M')
    ax.set_title('%s  %dm chart  ·  Unicorn setup on %s  ·  SMC v8.5.9 CORE (uni_tf = HTF)  ·  %s  (UTC)' % (
        sym, tf // 60, htf, r_txt), color='#d1d4dc', fontsize=12, loc='left')
    leg = ('gold box = UNICORN zone (breaker ∩ FVG)   ·   dashed gold = breaker candle   ·   dotted green/red = FVG of the leg\n'
           '✕ SSL/BSL = liquidity sweep   ·   dotted gold line = sweep → MSS leg   ·   dotted = CE 50%   ·   blue Entry · red SL · green TP1/TP2/TP3')
    fig.text(0.01, 0.01, leg, color='#9598a1', fontsize=9)
    fig.tight_layout(rect=(0, 0.045, 1, 1))
    fig.savefig(fn, facecolor=BG)
    plt.close(fig)


if __name__ == '__main__':
    syms = sys.argv[1].split(',') if len(sys.argv) > 1 else ['XAUUSD', 'USTEC', 'EURUSD']
    tf = int(sys.argv[2]) if len(sys.argv) > 2 else 300
    per = int(sys.argv[3]) if len(sys.argv) > 3 else 2
    os.makedirs(OUT, exist_ok=True)
    for sym in syms:
        data, zones, sigs, lines, htf = capture(sym, tf)
        rows = []
        for s, ln in zip(sigs, lines):
            side = 1 if s['up'] else -1
            rows.append((s, ln, outcome(data, s['i'], side, ln[1], ln[2])))
        print(sym, 'zones', len(zones), 'signals', len(rows), [r[2][0] for r in rows])
        # one winner per side when available, then the rest in time order
        pick = []
        for want in ((True, 2), (False, 2), (True, -1), (False, -1)):
            for r in rows:
                if r[0]['up'] == want[0] and r[2][0] == want[1] and r not in pick:
                    pick.append(r)
                    break
        for k, (s, ln, res) in enumerate(pick[:per]):
            fn = os.path.join(OUT, 'unicorn_%s_%dm_%d.png' % (sym, tf // 60, k + 1))
            render(sym, tf, data, zones, s, ln, res, htf, fn)
            print('  ', fn, s['txt'], res[0])
