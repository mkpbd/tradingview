"""v3.8.13 = v3.8.12 + ICT Unicorn and CRT on closed HTF candles (1m > 15m, 3m > 30m, 5m > 1h, 15m > 4h). Signals unchanged.
- HTF candles are the ones the HTF FVG POI already builds from chart bars (param poi_tf, Auto = the pairing above)
- Unicorn (replaces the chart-TF mark of v3.8.7; rules ported from SMC v8.5.9 'HTF' mode): swing -> leg that sweeps the
  earlier opposite swing -> HTF close through the swing (MSS, body >= 50%) -> breaker = last candle of the swing's colour
  -> FVG of the leg -> zone = breaker ∩ FVG, height >= uni_sz x HTF ATR
- CRT (new): candle 1 = range (>= crt_rng x HTF ATR), candle 2 takes one side and closes back inside -> target = the other
  side; ends at the target, on a chart close beyond the sweep, or after crt_life HTF candles
- marks only: read engine values, write none. Size: AbsolutePosition imported as AP, never-drawn PD / PW line objects removed
usage: python -X utf8 mk_v3813.py   (reads liqudity_trap_trading.v3.8.12.py, writes liqudity_trap_trading.v3.8.13.py)
then:  python -X utf8 mk_compact.py ../liqudity_trap_trading.v3.8.13.py"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
SRC = HERE / 'liqudity_trap_trading.v3.8.12.py'
DST = HERE / 'liqudity_trap_trading.v3.8.13.py'
s = SRC.read_text(encoding='utf-8')


def rep(o, n, c=1):
    global s
    k = s.count(o)
    if k != c:
        sys.exit(f'anchor found {k}x (want {c}): {o[:90]!r}')
    s = s.replace(o, n)


def cut(a, b, n=''):
    """replace from anchor a (included) up to anchor b (kept)"""
    global s
    if s.count(a) != 1 or s.count(b) < 1:
        sys.exit(f'cut anchors: {s.count(a)} / {s.count(b)}: {a[:70]!r}')
    i = s.index(a)
    j = s.index(b, i + len(a))
    s = s[:i] + n + s[j:]


# ---------------------------------------------------------------- version
rep("# Liquidity + S/D + Price Action v3.8.12  —  Exness Terminal (Indie) port, PHASE 1\n",
    "# Liquidity + S/D + Price Action v3.8.13  —  Exness Terminal (Indie) port, PHASE 1\n"
    "# v3.8.13 (2027-01-02): ICT Unicorn on HTF candles (1m > 15m, 5m > 1h ...) + new HTF CRT model, marks only. Same signals\n")
rep("@indicator('LQ-SD-PA v3.8.12 EXNESS P1', overlay_main_pane=True)", "@indicator('LQ-SD-PA v3.8.13 EXNESS P1', overlay_main_pane=True)")
rep("TableCell('LQ-SD-PA v3.8.12', text_color", "TableCell('LQ-SD-PA v3.8.13', text_color")

# ---------------------------------------------------------------- params
rep("title='HTF for the FVG POI')", "title='HTF for the FVG POI, ICT Unicorn and CRT (Auto: 1m > 15m, 3m > 30m, 5m > 1h, 15m > 4h)')")
rep("title='ICT Unicorn: mark breaker ∩ FVG zone on chart')", "title='ICT Unicorn: show the HTF model (sweep, MSS, breaker ∩ FVG)')")
rep("@param.int('uni_win', default=10, min=1, max=100, title='ICT Unicorn: FVG must form within N bars of the breaker')",
    "@param.int('uni_win', default=30, min=1, max=60, title='ICT Unicorn: max HTF candles sweep -> MSS')")
rep("title='[VWAP] Line width (1-4)')\n",
    "title='[VWAP] Line width (1-4)')\n"
    "@param.float('uni_sz', default=0.25, min=0.0, max=3.0, step=0.05, title='ICT Unicorn: min zone height (HTF ATR x)')\n"
    "@param.bool('uni_full', default=True, title='ICT Unicorn: also draw breaker, FVG and sweep')\n"
    "@param.bool('crt_on', default=True, title='[CRT] Show HTF CRT (range, sweep, target)')\n"
    "@param.float('crt_rng', default=1.2, min=0.0, max=5.0, step=0.1, title='[CRT] Min range of candle 1 (HTF ATR x)')\n"
    "@param.int('crt_life', default=3, min=1, max=20, title='[CRT] Target valid for N HTF candles')\n"
    "@param.int('crt_max', default=3, min=1, max=10, title='[CRT] Max models kept on chart')\n")
rep("vw_on, vw_anchor, vw_color, vw_width):\n", "vw_on, vw_anchor, vw_color, vw_width, uni_sz, uni_full, crt_on, crt_rng, crt_life, crt_max):\n")

# ---------------------------------------------------------------- old chart-TF Unicorn out
cut("@dataclass\nclass UniP:\n", "@dataclass\nclass Hsd:\n", '''@dataclass
class Swg:
    p: float
    i: int
    x: bool


@dataclass
class UniP:
    bull: bool
    kt: float
    kb: float
    tk: float
    ts: float
    ext: float
    si: int
    mi: int


@dataclass
class Uni:
    top: float
    bot: float
    bull: bool
    left_t: float
    ext: float
    born: int
    tapped: bool
    dead: bool


@dataclass
class Crt:
    bull: bool
    tgt: float
    ext: float
    t0: float
    born: int
    dead: bool


''')
cut("        # ICT Unicorn (breaker after sweep+structure", "        # Dual Trap (own state; closed bars only)", '''        # HTF candle history (closed candles) + ICT Unicorn + CRT (own state, marks only)
        self.c_uni = color.rgba(186, 104, 200, 1.0)
        self.c_crt = color.rgba(144, 202, 249, 1.0)
        self.hx_o: list[float] = []
        self.hx_h: list[float] = []
        self.hx_l: list[float] = []
        self.hx_c: list[float] = []
        self.hx_t: list[float] = []
        self.hx_n = 0
        self.hx_new = False
        self.hx_lb = ''
        self.h_cur_o = math.nan
        self.h_cur_t = 0.0
        self.hx_sh: list[Swg] = []
        self.hx_sl: list[Swg] = []
        self.uni_p: list[UniP] = []
        self.unis: list[Uni] = []
        self.uni_bx: list[Rectangle] = []
        self.uni_lb: list[LabelAbs] = []
        self.uni_kx: list[Rectangle] = []
        self.uni_fx: list[Rectangle] = []
        self.uni_sw: list[LabelAbs] = []
        self.crts: list[Crt] = []
        self.crt_bx: list[Rectangle] = []
        self.crt_ln: list[LineSegment] = []
        self.crt_lb: list[LabelAbs] = []
''')
rep("        self.uni_on = show_uni\n", "")
rep("        if show_uni:\n            self.uni_step(bi, t, h, l, c, uni_win, uni_max)\n", "")
cut("        if is_brk and self.uni_on:\n", "        col = self.c_bear if to_supply else self.c_bull\n")

# ---------------------------------------------------------------- feed: the HTF candles of the POI builder
rep("                    self.htf_close(self.h_cur_h, self.h_cur_l, self.h_cur_c, hpoi_age, hpoi_touch)\n",
    "                    self.htf_close(self.h_cur_h, self.h_cur_l, self.h_cur_c, hpoi_age, hpoi_touch)\n"
    "                    if show_uni or crt_on:\n"
    "                        self.hx_lb = ' D' if p_min >= 1440 else (f' {p_min // 60}h' if p_min >= 60 else f' {p_min}m')\n"
    "                        self.hx_close(t, float(p_min) * 60.0, show_uni, uni_win, uni_sz, uni_max, uni_full, crt_on, crt_rng, crt_life, crt_max)\n")
rep("                self.h_bucket = bucket\n", "                self.h_bucket = bucket\n                self.h_cur_o = o\n                self.h_cur_t = t\n")
rep("            self.h_cur_c = c\n        hpb_top = math.nan\n",
    "            self.h_cur_c = c\n            self.hx_live(t, h, l, c, crt_life)\n        hpb_top = math.nan\n")

# ---------------------------------------------------------------- methods
cut("    # ---- ICT Unicorn: breaker ∩ FVG (mark only)\n", "    # ---- zone registry\n", '''    # ---- ICT Unicorn + CRT on closed HTF candles (marks only)
    def uni_cap(self, u: Uni) -> str:
        return ('UNICORN ▲' if u.bull else 'UNICORN ▼') + self.hx_lb + (' ✖' if u.dead else (' ·tapped' if u.tapped else ''))

    def hx_close(self, t: float, sec: float, u_on: bool, win: int, sz: float, mx: int, full: bool, c_on: bool, c_rng: float, c_life: int, c_max: int) -> None:
        self.hx_o.append(self.h_cur_o)
        self.hx_h.append(self.h_cur_h)
        self.hx_l.append(self.h_cur_l)
        self.hx_c.append(self.h_cur_c)
        self.hx_t.append(self.h_cur_t)
        self.hx_n += 1
        self.hx_new = True
        if len(self.hx_c) > 100:
            self.hx_o.pop(0)
            self.hx_h.pop(0)
            self.hx_l.pop(0)
            self.hx_c.pop(0)
            self.hx_t.pop(0)
        n = len(self.hx_c)
        k = n - 1
        # HTF ATR = mean range of the last 14 HTF candles
        na = min(n, 14)
        ha_r = 0.0
        for q in range(n - na, n):
            ha_r += self.hx_h[q] - self.hx_l[q]
        ha_r = ha_r / float(na)
        if u_on:
            self.hx_uni(t, sec, ha_r, win, sz, mx, full)
        if c_on and n >= 5:
            h1 = self.hx_h[k - 1]
            l1 = self.hx_l[k - 1]
            big = h1 - l1 >= c_rng * ha_r
            ins = self.hx_c[k] > l1 and self.hx_c[k] < h1
            lo = self.hx_l[k] < l1
            hi = self.hx_h[k] > h1
            if big and ins and lo != hi:
                self.crt_add(Crt(lo, h1 if lo else l1, self.hx_l[k] if lo else self.hx_h[k], t, self.hx_n, False), h1, l1, self.hx_t[k - 1], sec, c_life, c_max)

    def hx_uni(self, t: float, sec: float, atr_h: float, win: int, sz: float, mx: int, full: bool) -> None:
        n = len(self.hx_c)
        k = n - 1
        base = self.hx_n - n
        # confirmed swings (2 HTF candles each side)
        j = k - 2
        if j >= 2:
            ph = True
            pl = True
            for q in range(j - 2, j + 3):
                if q != j:
                    if self.hx_h[q] >= self.hx_h[j]:
                        ph = False
                    if self.hx_l[q] <= self.hx_l[j]:
                        pl = False
            if ph:
                self.hx_sh.append(Swg(self.hx_h[j], base + j, False))
                if len(self.hx_sh) > 12:
                    self.hx_sh.pop(0)
            if pl:
                self.hx_sl.append(Swg(self.hx_l[j], base + j, False))
                if len(self.hx_sl) > 12:
                    self.hx_sl.pop(0)
        # MSS: HTF close through the newest unbroken swing, body >= 50% of the candle
        cc = self.hx_c[k]
        bd = cc - self.hx_o[k]
        strong = abs(bd) >= 0.5 * (self.hx_h[k] - self.hx_l[k])
        for side in range(2):
            bull = side == 0
            sw = self.hx_sh if bull else self.hx_sl
            sel = -1
            for i in range(len(sw) - 1, -1, -1):
                z = sw[i]
                if (not z.x) and ((bull and cc > z.p) or ((not bull) and cc < z.p)):
                    z.x = True
                    if sel < 0:
                        sel = z.i
            if sel >= 0 and strong and ((bull and bd > 0) or ((not bull) and bd < 0)):
                self.hx_mss(bull, sel, base, k, win)
        # pending: FVG of the leg (first candle at / after the sweep) overlapping the breaker
        for pi in range(len(self.uni_p) - 1, -1, -1):
            p = self.uni_p[pi]
            best = 0.0
            z_t = math.nan
            z_b = math.nan
            g_t = math.nan
            g_b = math.nan
            jf = -1
            for j2 in range(max(p.si - base, 0) + 2, n):
                gt = self.hx_l[j2] if p.bull else self.hx_l[j2 - 2]
                gb = self.hx_h[j2 - 2] if p.bull else self.hx_h[j2]
                ot = min(p.kt, gt)
                ob = max(p.kb, gb)
                if gt > gb and ot - ob > best:
                    best = ot - ob
                    z_t = ot
                    z_b = ob
                    g_t = gt
                    g_b = gb
                    jf = j2
            if jf >= 0 and best >= sz * atr_h:
                # not when an HTF candle after the FVG already closed through the zone
                ok = True
                for j3 in range(jf + 1, n):
                    if (p.bull and self.hx_c[j3] < z_b) or ((not p.bull) and self.hx_c[j3] > z_t):
                        ok = False
                if ok:
                    self.uni_add(Uni(z_t, z_b, p.bull, self.hx_t[jf - 1], p.ext, self.hx_n, False, False), p, g_t, g_b, self.hx_t[jf - 2], self.hx_t[jf] + sec, t, mx, full)
                self.uni_p.pop(pi)
            elif self.hx_n - 1 - p.mi >= 2:
                self.uni_p.pop(pi)

    def hx_mss(self, bull: bool, si: int, base: int, k: int, win: int) -> None:
        a = si - base
        if a < 0 or a >= k - 1:
            return
        # sweep extreme of the leg between the swing and the MSS candle
        b = a + 1
        for q in range(a + 1, k):
            if (bull and self.hx_l[q] < self.hx_l[b]) or ((not bull) and self.hx_h[q] > self.hx_h[b]):
                b = q
        ext = self.hx_l[b] if bull else self.hx_h[b]
        if k - b > win:
            return
        # the leg must run the newest opposite swing that formed before the swing
        pr = math.nan
        sw = self.hx_sl if bull else self.hx_sh
        for i in range(len(sw) - 1, -1, -1):
            if isnan(pr) and sw[i].i < si:
                pr = sw[i].p
        if isnan(pr) or (bull and ext >= pr) or ((not bull) and ext <= pr):
            return
        # the MSS candle itself may have gone further: true extreme for the mark and the invalidation
        ts = self.hx_t[b]
        xk = self.hx_l[k] if bull else self.hx_h[k]
        if (bull and xk < ext) or ((not bull) and xk > ext):
            ext = xk
            ts = self.hx_t[k]
        # breaker = last up-close (bull) / down-close (bear) candle at or just before the swing
        jb = -1
        for q2 in range(a, max(a - 5, -1), -1):
            if jb < 0 and ((bull and self.hx_c[q2] > self.hx_o[q2]) or ((not bull) and self.hx_c[q2] < self.hx_o[q2])):
                jb = q2
        if jb < 0:
            jb = a
        self.uni_p.append(UniP(bull, self.hx_h[jb], self.hx_l[jb], self.hx_t[jb], ts, ext, base + b, base + k))

    def uni_add(self, u: Uni, p: UniP, g_t: float, g_b: float, f0: float, f1: float, t: float, mx: int, full: bool) -> None:
        cu = self.c_uni
        fc = self.c_bull if u.bull else self.c_bear
        rx = Rectangle(AbsolutePosition(u.left_t, u.top), AbsolutePosition(t, u.bot), line_color=cu(0.9), bg_color=cu(0.22))
        lb = LabelAbs(self.uni_cap(u), AbsolutePosition(u.left_t, u.top if u.bull else u.bot), font_size=self.lf, text_color=color.WHITE, bg_color=cu(0.85), callout_position=callout_position.TOP_RIGHT if u.bull else callout_position.BOTTOM_RIGHT)
        kx = Rectangle(AbsolutePosition(p.tk, p.kt), AbsolutePosition(t, p.kb), line_color=cu(0.6), bg_color=cu(0.05), line_style=line_style.DASHED)
        fx = Rectangle(AbsolutePosition(f0, g_t), AbsolutePosition(f1, g_b), line_color=fc(0.6), bg_color=fc(0.08), line_style=line_style.DOTTED)
        sw = LabelAbs('✕ SSL' if u.bull else '✕ BSL', AbsolutePosition(p.ts, p.ext), font_size=self.lf, text_color=cu(1.0), bg_color=color.TRANSPARENT)
        self.chart.draw(rx)
        self.n_dr += 1
        self.chart.draw(lb)
        self.n_dr += 1
        if full:
            self.chart.draw(kx)
            self.n_dr += 1
            self.chart.draw(fx)
            self.n_dr += 1
            self.chart.draw(sw)
            self.n_dr += 1
        self.unis.append(u)
        self.uni_bx.append(rx)
        self.uni_lb.append(lb)
        self.uni_kx.append(kx)
        self.uni_fx.append(fx)
        self.uni_sw.append(sw)
        while len(self.unis) > mx:
            self.chart.erase(self.uni_bx[0])
            self.n_dr += 1
            self.chart.erase(self.uni_lb[0])
            self.n_dr += 1
            if full:
                self.chart.erase(self.uni_kx[0])
                self.n_dr += 1
                self.chart.erase(self.uni_fx[0])
                self.n_dr += 1
                self.chart.erase(self.uni_sw[0])
                self.n_dr += 1
            self.unis.pop(0)
            self.uni_bx.pop(0)
            self.uni_lb.pop(0)
            self.uni_kx.pop(0)
            self.uni_fx.pop(0)
            self.uni_sw.pop(0)

    def crt_cap(self, x: Crt, st: str) -> str:
        return ('CRT ▲' if x.bull else 'CRT ▼') + self.hx_lb + st

    def crt_add(self, x: Crt, h1: float, l1: float, t1: float, sec: float, life: int, mx: int) -> None:
        cc = self.c_crt
        bx = Rectangle(AbsolutePosition(t1, h1), AbsolutePosition(x.t0, l1), line_color=cc(0.8), bg_color=cc(0.08))
        ln = LineSegment(AbsolutePosition(x.t0, x.tgt), AbsolutePosition(x.t0 + float(life) * sec, x.tgt), color=cc(0.9), line_style=line_style.DASHED, line_width=1)
        lb = LabelAbs(self.crt_cap(x, ''), AbsolutePosition(x.t0, x.ext), font_size=self.lf, text_color=color.rgba(19, 23, 34, 1.0), bg_color=cc(0.85), callout_position=callout_position.BOTTOM_RIGHT if x.bull else callout_position.TOP_RIGHT)
        self.chart.draw(bx)
        self.n_dr += 1
        self.chart.draw(ln)
        self.n_dr += 1
        self.chart.draw(lb)
        self.n_dr += 1
        self.crts.append(x)
        self.crt_bx.append(bx)
        self.crt_ln.append(ln)
        self.crt_lb.append(lb)
        while len(self.crts) > mx:
            self.chart.erase(self.crt_bx[0])
            self.n_dr += 1
            self.chart.erase(self.crt_ln[0])
            self.n_dr += 1
            self.chart.erase(self.crt_lb[0])
            self.n_dr += 1
            self.crts.pop(0)
            self.crt_bx.pop(0)
            self.crt_ln.pop(0)
            self.crt_lb.pop(0)

    def hx_live(self, t: float, h: float, l: float, c: float, life: int) -> None:
        # Unicorn: dies on an HTF close through the zone, a chart close beyond the sweep, or after 30 HTF candles
        for i in range(len(self.unis)):
            u = self.unis[i]
            if u.dead:
                continue
            thru = False
            if self.hx_new and self.hx_n > u.born:
                hc = self.hx_c[len(self.hx_c) - 1]
                thru = (u.bull and hc < u.bot) or ((not u.bull) and hc > u.top)
            chg = False
            if thru or (u.bull and c < u.ext) or ((not u.bull) and c > u.ext) or self.hx_n - u.born > 30:
                u.dead = True
                chg = True
                rx = self.uni_bx[i]
                rx.point_b = AbsolutePosition(t, u.bot)
                rx.line_style = line_style.DOTTED
                rx.bg_color = self.c_uni(0.03)
                self.chart.draw(rx)
                self.n_dr += 1
            elif (not u.tapped) and ((u.bull and l <= u.top) or ((not u.bull) and h >= u.bot)):
                u.tapped = True
                chg = True
            if chg:
                self.uni_lb[i].text = self.uni_cap(u)
                self.chart.draw(self.uni_lb[i])
                self.n_dr += 1
        self.hx_new = False
        for i2 in range(len(self.crts)):
            x = self.crts[i2]
            if x.dead:
                continue
            st = ''
            if (x.bull and c < x.ext) or ((not x.bull) and c > x.ext):
                st = ' ✖'
            elif (x.bull and h >= x.tgt) or ((not x.bull) and l <= x.tgt):
                st = ' ✓target'
            elif self.hx_n - x.born >= life:
                st = ' ·expired'
            if st != '':
                x.dead = True
                ln = self.crt_ln[i2]
                ln.point_b = AbsolutePosition(t, x.tgt)
                self.chart.draw(ln)
                self.n_dr += 1
                self.crt_lb[i2].text = self.crt_cap(x, st)
                self.chart.draw(self.crt_lb[i2])
                self.n_dr += 1

''')

# ---------------------------------------------------------------- size: never-drawn PD / PW lines out (PDH / PDL are plots), short alias
cut("        self.pd_lns: list[LineSegment] = []\n", "        self.last_sig_txt = ''\n")
cut("        if show_pdwl:\n            t0 = t - 86400.0\n", "    def ses_tag(self, ", "\n")
rep("show_fvg: bool, show_ses: bool, show_pdwl: bool) -> None:\n", "show_fvg: bool, show_ses: bool) -> None:\n")
rep("show_fvg, show_ses, False)\n", "show_fvg, show_ses)\n")
rep("import LabelAbs, AbsolutePosition, RelativePosition", "import LabelAbs, AP_IMPORT, RelativePosition")
s = re.sub(r'\bAbsolutePosition\b', 'AP', s).replace('AP_IMPORT', 'AbsolutePosition as AP')

DST.write_text(s, encoding='utf-8', newline='\n')
print(f'{DST.name}: {len(s.encode())} bytes, {s.count(chr(10))} lines')
