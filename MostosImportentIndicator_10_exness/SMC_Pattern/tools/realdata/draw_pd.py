"""Render the v8.5.10 PD array drawings (LTF dealing range, EQ, OTE, HTF range) + Unicorn zones + signal labels +
the info panel on real MT5 bars. The engine runs up to 'stop' bars after a Unicorn signal; the picture is the chart
state at that bar.  usage: python -X utf8 draw_pd.py [SYM,SYM] [tf_sec]"""
import sys, os, bisect, datetime
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle as MRect
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rd
from draw_uni import rgba, LS, BG, GRID, OUT, outcome

UTC = datetime.timezone.utc
NEW = rd.D + 'SMC_v8.5.10_EXNESS_CORE.py'


def run_to(data, tf, prec, n_stop, over):
    m, kw = rd.load(NEW)
    kw.update({k: v for k, v in over.items() if k in kw})
    obj = m.Main.__new__(m.Main)
    obj._boot(float(tf))
    obj.info.price_precision = prec
    rd.indie._CTX = obj
    m.Main.__init__(obj)
    zones, labs, sigs = [], [], {}
    o_add = obj.uni_add_t

    def add_t(u, *a):
        o_add(u, *a)
        zones.append(dict(u=u, bx=obj.uni_bx[-1], lb=obj.uni_lb[-1], ce=obj.uni_ce[-1]))
    obj.uni_add_t = add_t
    o_lab = obj.add_label

    def lab(is_up, y, txt, col, *a):
        if 'UNICORN' in txt:
            labs.append(dict(t=obj.time[0], y=y, txt=txt, up=is_up, col=col))
        return o_lab(is_up, y, txt, col, *a)
    obj.add_label = lab
    for i, (ts, o, h, l, c) in enumerate(data[:n_stop]):
        for s_, v in ((obj.time, ts), (obj.open, o), (obj.high, h), (obj.low, l), (obj.close, c)):
            s_.v.append(v)
        obj.bar_index = i
        obj.is_last_bar = i == n_stop - 1
        obj.is_closed_bar = True
        obj.calc(**kw)
        if obj.ut_side != 0 and obj.ut_bar == i:
            sigs[i] = (obj.ut_side, obj.ut_e, obj.ut_sl)
    return obj, zones, labs, sigs


def render(sym, tf, data, obj, zones, labs, n_stop, fn):
    i0 = max(n_stop - 260, 0)
    W = data[i0:n_stop]
    wt = [r[0] for r in W]

    def X(t):
        k = bisect.bisect_left(wt, t)
        if k >= len(wt):
            return len(wt) - 1 + (t - wt[-1]) / tf
        if k == 0:
            return (t - wt[0]) / tf
        return k - 1 + (t - wt[k - 1]) / (wt[k] - wt[k - 1])
    xr = len(W) + 25
    fig = plt.figure(figsize=(19, 9), dpi=105)
    fig.patch.set_facecolor(BG)
    ax = fig.add_axes((0.035, 0.09, 0.60, 0.85))
    ax.set_facecolor(BG)
    for k, (ts, o, h, l, c) in enumerate(W):
        col = '#089981' if c >= o else '#f23645'
        ax.plot([k, k], [l, h], color=col, lw=0.8, zorder=3)
        ax.add_patch(MRect((k - 0.35, min(o, c)), 0.7, max(abs(c - o), 1e-9), color=col, zorder=4))
    lo = min(r[3] for r in W)
    hi = max(r[2] for r in W)

    def rect(rx, z_=1):
        xa = max(X(rx.point_a.time), -1)
        xb = min(X(rx.point_b.time), xr)
        ya, yb = rx.point_a.price, rx.point_b.price
        ax.add_patch(MRect((xa, min(ya, yb)), xb - xa, abs(ya - yb), facecolor=rgba(getattr(rx, 'bg_color', None)),
                           edgecolor=rgba(getattr(rx, 'line_color', None)), lw=getattr(rx, 'line_width', 1),
                           ls=LS[getattr(rx, 'line_style', None)], zorder=z_))

    def seg(s, z_=2):
        xa = max(X(s.point_a.time), -1)
        xb = min(X(s.point_b.time), xr)
        ax.plot([xa, xb], [s.point_a.price, s.point_b.price], color=rgba(getattr(s, 'color', None)),
                lw=getattr(s, 'line_width', 1) + 0.4, ls=LS[getattr(s, 'line_style', None)], zorder=z_)

    def text(lb, dy=0, z_=6):
        ax.annotate(lb.text, (max(X(lb.position.time), 0), lb.position.price), color=rgba(lb.text_color), fontsize=9.5,
                    fontweight='bold', va='bottom' if dy >= 0 else 'top', xytext=(3, dy), textcoords='offset points', zorder=z_)
    if obj.pd_on_l:
        rect(obj.pd_rp, 1)
        rect(obj.pd_rd, 1)
        seg(obj.pd_eq)
        text(obj.pd_lp, 2)
        text(obj.pd_ld, -2)
        text(obj.pd_le, 2)
        if obj.pd_ote_on:
            rect(obj.pd_ro, 1.2)
            text(obj.pd_lo_, 2)
        lo, hi = min(lo, obj.pd_dl), max(hi, obj.pd_dh)
    if obj.hpd_on:
        seg(obj.hpd_h)
        seg(obj.hpd_l)
        seg(obj.hpd_e)
        text(obj.hpd_lb, 2)
        span = hi - lo
        lo, hi = min(lo, max(obj.hpd_dl, lo - span)), max(hi, min(obj.hpd_dh, hi + span))
    for zz in zones:
        if zz['bx'].point_b.time < wt[0] or zz['bx'].point_a.time > wt[-1]:
            continue
        rect(zz['bx'], 1.5)
        seg(zz['ce'])
        text(zz['lb'], 2)
    for s in labs:
        if s['t'] < wt[0]:
            continue
        sc = rgba(s['col'])
        ax.annotate(s['txt'], (X(s['t']), s['y']), color='white', fontsize=10, fontweight='bold', ha='center',
                    va='top' if s['up'] else 'bottom', zorder=7, xytext=(0, -26 if s['up'] else 26), textcoords='offset points',
                    bbox=dict(boxstyle='round,pad=0.3', fc=(sc[0], sc[1], sc[2], 0.85), ec='none'),
                    arrowprops=dict(arrowstyle='-|>', color=sc[:3], lw=1.4))
    pad = (hi - lo) * 0.06
    ax.set_ylim(lo - pad, hi + pad)
    ax.set_xlim(-1, xr)
    step = max(len(W) // 8, 1)
    ax.set_xticks(range(0, len(W), step))
    ax.set_xticklabels([datetime.datetime.fromtimestamp(wt[k], UTC).strftime('%m-%d %H:%M') for k in range(0, len(W), step)], color='#b2b5be', fontsize=8)
    ax.tick_params(axis='y', colors='#b2b5be', labelsize=8)
    ax.yaxis.tick_right()
    ax.grid(color=GRID, lw=0.6)
    for s in ax.spines.values():
        s.set_color(GRID)
    ax.set_title('%s  %dm  ·  SMC v8.5.10 CORE  ·  PD array (LTF leg + HTF %s range)  ·  chart state at %s UTC' % (
        sym, tf // 60, obj.htf_lbl, datetime.datetime.fromtimestamp(wt[-1], UTC).strftime('%Y-%m-%d %H:%M')), color='#d1d4dc', fontsize=12, loc='left')
    # panel (the indicator's own table rows)
    px_ = fig.add_axes((0.675, 0.09, 0.315, 0.85))
    px_.axis('off')
    px_.set_facecolor(BG)
    rows = [(r.cells[0].text, r.cells[1].text, r.cells[1].text_color) for r in obj.dash.rows]
    y = 0.99
    for k, v, c in rows:
        hl = k.startswith('PD')
        px_.text(0.0, y, k, color='#ffffff' if hl else '#9598a1', fontsize=8.6, fontweight='bold' if hl else 'normal', va='top', family='DejaVu Sans')
        px_.text(0.30, y, v, color=rgba(c)[:3] if c is not None else '#d1d4dc', fontsize=8.6, va='top', wrap=True,
                 bbox=dict(fc=(0.16, 0.38, 1.0, 0.18), ec='none', pad=1.5) if hl else None)
        y -= 0.062 if len(v) > 62 else 0.045
    leg = ('red tint = PREMIUM (sell side, above EQ) · green tint = DISCOUNT (buy side, below EQ) · grey dashed = EQ 50% · blue dotted box = OTE 62–79% of the leg · '
           'thick blue lines = HTF dealing range high / low, dashed = HTF EQ · gold box = Unicorn · label end D32 / P68 = leg PD %')
    fig.text(0.01, 0.015, leg, color='#9598a1', fontsize=8.6, wrap=True)
    fig.savefig(fn, facecolor=BG)
    plt.close(fig)


if __name__ == '__main__':
    syms = sys.argv[1].split(',') if len(sys.argv) > 1 else ['XAUUSD', 'USTEC', 'EURUSD']
    tf = int(sys.argv[2]) if len(sys.argv) > 2 else 300
    os.makedirs(OUT, exist_ok=True)
    for sym in syms:
        raw = rd.m1(sym)
        data = raw if tf == 60 else rd.agg(raw, tf)
        _, _, _, sigs = run_to(data, tf, rd.PREC[sym], len(data), {'start_date': ''})
        win = [i for i, (sd, e, sl) in sorted(sigs.items()) if outcome(data, i, sd, e, sl)[0] == 2]
        i = win[len(win) // 2] if win else sorted(sigs)[-1]
        n_stop = i + 25
        obj, zones, labs, _ = run_to(data, tf, rd.PREC[sym], n_stop, {'start_date': ''})
        fn = os.path.join(OUT, 'pd_%s_%dm.png' % (sym, tf // 60))
        render(sym, tf, data, obj, zones, labs, n_stop, fn)
        print(fn)
