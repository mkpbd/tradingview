"""Run the SMC MT5 indicator offline on real M1 bars and report what it does.

  python -X utf8 smc_sim.py FILE.mq5 [--sym XAUUSD] [--tf M5] [--bars N] [--from D] [--to D] [--set i_x=v ...]
                            [--show N] [--labels N] [--panel] [--live N] [--compare OTHER.mq5 [--set-b i_x=v ...]] [--csv OUT] [--log OUT]

The .mq5 itself is translated to C++ (sim/mql_shim.h = the MQL5 functions it calls) and compiled with MSVC; the exe
is cached by content in %TEMP%/smc_mt5_sim. So the numbers come from the real indicator code, not from a re-write.

  --sym    XAUUSD | USTEC | EURUSD (M1 exports 2026-09-15 .. 2026-12-01, server time), or --data FILE.csv --digits N
  --tf     chart timeframe M1 .. H4. HTF / D1 / W1 candles are built from the same bars
  --bars   the input "Bars to calculate" (default: everything loaded; the indicator's own default is 5000)
  --from / --to   YYYY-MM-DD[THH:MM] server time: count only from / load only up to (bars before --from still warm the engine up)
  --set    input by its code name: numbers, true / false, enum names (i_gate=G3_STRICT). Unknown names stop the run
  --live N repaint check: last N bars replayed one by one with nothing later visible, all buffers compared with the history pass
  --compare  same bars through a second file: buffers, signals and labels must match (exit code 2 when they differ)

Limits: no spread / commission / slippage; tick volume is constant (i_klVol is meaningless); drawing is not checked; the
session clock uses one fixed server offset (--gmt, default 2) as the indicator does; a data gap is not a broker's gap.
It is not a compile check: MetaEditor is stricter and different (mt5_tool.py compile).
Exit codes: 0 ok, 1 tool / translation failure, 2 compare or live mismatch, 3 stopped inside the indicator (e.g. array out of range).
"""
import argparse, calendar, collections, hashlib, os, re, subprocess, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, *['..'] * 5))          # .../tradingview
DATA = os.environ.get('SMC_BARS') or os.path.join(ROOT, 'MostosImportentIndicator_10_exness', 'SMC_Pattern', 'tools', 'realdata', 'data')
DIGITS = {'XAUUSD': 2, 'USTEC': 2, 'EURUSD': 5}
CACHE = os.path.join(tempfile.gettempdir(), 'smc_mt5_sim')
REJ = {2: 'gate / PD block', 3: 'outside killzone', 4: 'no valid SL / TP1 / path', 5: 'score < min', 6: 'other side stronger',
       7: 'signal gap', 8: 'same setup repeat', 9: 'limit armed', 0: 'PRINTED', -1: 'limit -> SL same bar'}


def die(m):
    print('TOOL ERROR:', m)
    sys.exit(1)


# ---------------------------------------------------------------- MQL5 -> C++
def split_code(src):
    """[(is_code, text)] - strings become S_("..."), comments are dropped, C'r,g,b' becomes a number"""
    out, i, n = [], 0, len(src)
    buf = []
    while i < n:
        c = src[i]
        if src.startswith('//', i):
            j = src.find('\n', i)
            i = n if j < 0 else j
        elif src.startswith('/*', i):
            j = src.find('*/', i) + 2
            buf.append('\n' * src.count('\n', i, j))
            i = j
        elif c == '"':
            j = i + 1
            while src[j] != '"':
                j += 2 if src[j] == '\\' else 1
            buf.append('S_(' + src[i:j + 1] + ')')
            i = j + 1
        elif c == 'C' and src.startswith("C'", i):
            j = src.index("'", i + 2)
            r, g, b = [int(x) for x in src[i + 2:j].split(',')]
            buf.append(str(r | g << 8 | b << 16))
            i = j + 1
        else:
            buf.append(c)
            i += 1
    return ''.join(buf)


def arrays(code, types):
    T = r'(?:%s)' % '|'.join(sorted(map(re.escape, types), key=len, reverse=True))
    code = re.sub(r'(const\s+)?\b(%s)\s*&\s*(\w+)\s*\[\s*\]' % T, lambda m: '%sArr<%s>& %s' % (m[1] or '', m[2], m[3]), code)
    code = re.sub(r'\b(%s)\s+(\w+)\s*\[\s*\]\s*=\s*\{' % T, r'Arr<\1> \2 = {', code)

    def decl(m):
        ty, body = m[2], m[3]
        if '[' not in body:
            return m[0]
        parts, depth, cur = [], 0, ''
        for ch in body:
            depth += ch in '([{'
            depth -= ch in ')]}'
            if ch == ',' and depth == 0:
                parts.append(cur)
                cur = ''
            else:
                cur += ch
        parts.append(cur)
        out = []
        for p in parts:
            a = re.match(r'^\s*(\w+)\s*\[([^\]]*)\]\s*$', p)
            if a:
                out.append('Arr<%s> %s%s;' % (ty, a[1], '(%s)' % a[2] if a[2].strip() else ''))
            elif re.match(r'^\s*\w+\s*(=.*)?$', p, re.S):
                out.append('%s %s;' % (ty, p.strip()))
            else:
                return m[0]
        return m[1] + ' '.join(out)
    return re.sub(r'(^[ \t]*|[;{}][ \t]*)(%s)\s+([^;(){}]*\[[^;(){}]*)\s*;' % T, decl, code, flags=re.M)


def transpile(path):
    src = open(path, encoding='utf-8-sig').read().replace('\r\n', '\n')
    enums = re.findall(r'^\s*enum\s+(\w+)\s*\{(.*?)\}', src, re.M | re.S)
    src = re.sub(r'^[ \t]*#(property|include)[^\n]*', '', src, flags=re.M)
    src = re.sub(r'^[ \t]*input\s+group[^\n]*', '', src, flags=re.M)
    code = split_code(src)
    for a, b in (('long', 'int64'), ('ulong', 'uint64'), ('clrNONE', '(-1)'), ('clrWhite', '0xFFFFFF'), ('clrBlack', '0')):
        code = re.sub(r'\b%s\b' % a, b, code)
    inputs = re.findall(r'^[ \t]*input\s+(\w+)\s+(\w+)\s*=', code, re.M)
    ends = [m.end() for m in re.finditer(r'^[ \t]*input\s[^;\n]*;', code, re.M)]
    code = code[:ends[-1]] + '\n@@INPUTS_END@@\n' + code[ends[-1]:]
    code = re.sub(r'^([ \t]*)input\s+', r'\1', code, flags=re.M)
    structs = re.findall(r'^\s*struct\s+(\w+)', code, re.M)
    enum_names = [e[0] for e in enums] + ['ENUM_TIMEFRAMES']
    intlike = sorted(set(re.findall(r'\bENUM_[A-Z0-9_]+\b', code)) - set(enum_names))
    types = ['int', 'int64', 'uint64', 'uint', 'uchar', 'double', 'bool', 'string', 'datetime', 'color', 'MqlRates', 'T'] + structs + enum_names + intlike
    code = arrays(code, types)
    known = set()
    for _, b in enums:
        known |= set(re.findall(r'(\w+)\s*(?:=|,|$)', re.sub(r'//[^\n]*', '', b)))
    consts = set(re.findall(r'\b(?:OBJPROP|OBJ|CHART|CHARTEVENT|STYLE|CORNER|ANCHOR|ALIGN|BORDER|COLOR|INDICATOR|PLOT|SYMBOL|DRAW|TIME)_[A-Z0-9_]+\b', code)) - known
    consts |= {'OBJPROP_TEXT', 'OBJ_EDIT'}
    head = ['#include "mql_shim.h"']
    head += ['typedef int %s;' % x for x in intlike]
    head.append('enum SimConst { %s };' % ', '.join('%s = %d' % (c, i + 1) for i, c in enumerate(sorted(consts))))
    head.append('inline int64 SymbolInfoInteger(const string &, int) { return %s; }' % ('SYMBOL_CALC_MODE_FOREX' if 'SYMBOL_CALC_MODE_FOREX' in consts else '0'))
    head.append('inline string SymbolInfoString(const string &, int) { return MStr("Forex"); }')
    # functions may be used before they are defined: prototypes after the inputs
    protos = ['struct %s;' % s for s in structs]
    for m in re.finditer(r'^((?:const\s+)?\w+)\s+(\w+)\s*\(([^)]*)\)\s*\{', code, re.M):
        if m[1] in types + ['void'] and m[1] != 'T' and not re.search(r'\bT\b', m[3]):
            protos.append('%s %s(%s);' % (m[1], m[2], ' '.join(m[3].split())))
    a, b = code.split('@@INPUTS_END@@')
    for ln in re.findall(r'^Arr<[^\n]*', b, re.M):              # global arrays may be used before they are defined too
        protos += ['extern Arr<%s> %s;' % x for x in re.findall(r'Arr<(\w+)>\s+(\w+)\s*[;(]', ln)]
    has_ix = re.search(r'Arr<IxS>\s+ixS', b)
    hooks = 0
    b, k = re.subn(r'(B11\[i\]\s*=\s*rejL \* 10 \+ rejS;)', r'\1 SIM_BAR(bL.n, bS.n, rejL, rejS, stpL, stpS, stpNameL, stpNameS, fillL, fillS, sigL, sigS);', b)
    hooks += k
    if has_ix:
        b = re.sub(r'(void IxFire\(const bool bull, const Arr<int>& ids, const double aV\)\s*\{)', r'\1 SIM_IXTRY();', b)
        b = re.sub(r'(void IxDel\(const int i\)\s*\{)', r'\1 SIM_IXGONE(i, 0);', b)
        b = re.sub(r'(void IxEnd\(const int i, const bool dead\)\s*\{)', r'\1 SIM_IXGONE(i, dead ? 1 : 2);', b)
    if hooks != 1:
        die('hook line "B11[i] = rejL * 10 + rejS;" not found exactly once - the file changed there, update transpile()')
    hookp = ('struct Sig; void SIM_IXTRY(); void SIM_IXGONE(int, int); void SIM_BAR(const string, const string, const int, const int, const bool, const bool, const string, const string, '
             'const bool, const bool, const Sig &, const Sig &);')
    names = {c for e in enums for c in re.findall(r'(\w+)\s*=', e[1])}
    st = ['static std::map<std::string, int> SIM_ENUM = {%s};' % ', '.join('{"%s", (int)%s}' % (c, c) for c in sorted(names))]
    st.append('static bool SimSet_(const std::string &n, const std::string &v) {')
    st.append(' auto en = [&](int &o) { if(SIM_ENUM.count(v)) { o = SIM_ENUM[v]; return true; } for(const SimTf &x : SIM_TF) if(v == std::string("PERIOD_") + x.n || v == x.n) { o = x.p; return true; }'
              ' char *e; o = strtol(v.c_str(), &e, 10); return *e == 0 && !v.empty(); };')
    st.append(' auto nu = [&](double &o) { char *e; o = strtod(v.c_str(), &e); return *e == 0 && !v.empty(); }; int k; double d; (void)k; (void)d;')
    for ty, n in inputs:
        if ty == 'bool':
            st.append(' if(n == "%s") { if(v != "true" && v != "false" && v != "1" && v != "0") return false; %s = v == "true" || v == "1"; return true; }' % (n, n))
        elif ty == 'double':
            st.append(' if(n == "%s") { if(!nu(d)) return false; %s = d; return true; }' % (n, n))
        elif ty == 'string':
            st.append(' if(n == "%s") { %s = MStr(v); return true; }' % (n, n))
        else:
            st.append(' if(n == "%s") { if(!en(k)) return false; %s = (%s)k; return true; }' % (n, n, ty))
    st.append(' return false; }')
    ix = ['#define SIM_HAS_IX', '#define SIM_LIFE ' + ('ixLife' if re.search(r'\bixLife\b', b) else 'i_ixWin')] if has_ix else []
    return '\n'.join(head) + '\n' + a + '\n' + '\n'.join(protos) + '\n' + hookp + '\n' + b + '\n' + '\n'.join(st + ix) + '\n#include "sim_main.h"\n'


def vcvars():
    import glob
    c = sorted(glob.glob(r'C:\Program Files*\Microsoft Visual Studio\*\*\VC\Auxiliary\Build\vcvars64.bat'))
    return c[-1] if c else die('MSVC not found (Visual Studio C++ tools are needed for the offline run)')


def build(path):
    if not os.path.isfile(path):
        die('no such file: ' + path)
    cpp = transpile(path)
    sim = os.path.join(HERE, 'sim')
    h = hashlib.sha1((cpp + ''.join(open(os.path.join(sim, f), encoding='utf-8').read() for f in ('mql_shim.h', 'sim_main.h'))).encode()).hexdigest()[:16]
    os.makedirs(CACHE, exist_ok=True)
    exe = os.path.join(CACHE, h + '.exe')
    if os.path.exists(exe):
        return exe
    u = '%s_%d' % (h, os.getpid())          # parallel runs may build the same file
    src = os.path.join(CACHE, u + '.cpp')
    open(src, 'w', encoding='utf-8', newline='\n').write(cpp)
    bat = os.path.join(CACHE, u + '.bat')
    open(bat, 'w').write('@echo off\r\ncall "%s" >nul\r\ncd /d "%s"\r\ncl /nologo /std:c++17 /O2 /EHsc /utf-8 /w /bigobj /I"%s" "%s" /Fe:"%s.tmp.exe" /Fo:"%s.obj"\r\n'
                         % (vcvars(), CACHE, sim, src, os.path.join(CACHE, u), os.path.join(CACHE, u)))
    r = subprocess.run(['cmd', '/c', bat], capture_output=True, text=True, encoding='utf-8', errors='replace')
    tmp = os.path.join(CACHE, u + '.tmp.exe')
    if not os.path.exists(tmp):
        err = [x for x in r.stdout.splitlines() if 'error' in x]
        die('C++ build failed (a construct the translator does not know, not necessarily an MQL5 error):\n' + '\n'.join(err[:12] or r.stdout.splitlines()[-12:]) + '\nsource: ' + src)
    try:
        os.replace(tmp, exe)
    except PermissionError:          # another run finished first and is using it
        pass
    for x in (bat, src, tmp, os.path.join(CACHE, u + '.obj')):
        if os.path.exists(x):
            os.remove(x)
    return exe


# ---------------------------------------------------------------- run + report
def ts(s, end=False):
    for f in ('%Y-%m-%dT%H:%M', '%Y-%m-%d'):
        try:
            return calendar.timegm(time.strptime(s, f))
        except ValueError:
            pass
    die('bad date ' + s)


def run(path, a, sets, extra=()):
    csv = a.data or os.path.join(DATA, 'bars_%s_M1.csv' % a.sym)
    if not os.path.exists(csv):
        die('no bars: %s (export M1 bars with SMC_Pattern/tools/realdata/BarExport.mq5)' % csv)
    cmd = [build(path), '--csv', csv, '--sym', a.sym, '--tf', a.tf, '--digits', str(a.digits if a.digits is not None else DIGITS.get(a.sym, 2)), '--gmt', str(a.gmt)]
    if a.bars:
        cmd += ['--bars', str(a.bars)]
    if getattr(a, 'from'):
        cmd += ['--from', str(ts(getattr(a, 'from')))]
    if a.to:
        cmd += ['--to', str(ts(a.to))]
    for s in sets:
        cmd += ['--set', s]
    r = subprocess.run(cmd + list(extra), capture_output=True, text=True, encoding='utf-8', errors='replace')
    if r.returncode:
        print(r.stderr.strip() or 'the simulation crashed, exit code %d' % r.returncode)
        sys.exit(3)
    d = collections.defaultdict(list)
    for ln in r.stdout.splitlines():
        p = ln.split('\t')
        d[p[0]].append(p[1:])
    return d


def wl(rows, col, rr):
    w = sum(x[col] == 'W' for x in rows)
    l = sum(x[col] == 'L' for x in rows)
    if not w + l:
        return '-'
    e = (sum(rr(x) for x in rows if x[col] == 'W') - l) / (w + l)
    return '%d/%d %+.2f' % (w, w + l, e)


def report(d, path, a, sets):
    i = d['INFO'][0]
    C = collections.Counter({k: int(v) for k, v in d['CNT']})
    days = max(1, (calendar.timegm(time.strptime(i[3], '%Y.%m.%d %H:%M')) - calendar.timegm(time.strptime(i[2], '%Y.%m.%d %H:%M'))) / 86400)
    print('%s  %s %s -> HTF %s  bars %s  %s .. %s  (%.0f days)%s' % (os.path.basename(path), a.sym, a.tf, i[0], C['bars'], i[2], i[3], days, '  SET ' + ' '.join(sets) if sets else ''))
    print('STRUCTURE  CHoCH %d (real %d) | BOS %d (strong %d) | weak %d | internal %d | CISD %d' % (C['choch'], C['choch_real'], C['bos'], C['bos_strong'], C['bos_weak'], C['bos_int'], C['cisd']))
    print('LIQUIDITY  sweep bars %d (qualified %d) | FVG bars %d | killzone-ok bars %d%% | HTF bias bull %d%% bear %d%%'
          % (C['sweep'], C['sweep_q'], C['fvg'], 100 * C['sess_ok'] / max(C['bars'], 1), 100 * C['htf_bull'] / max(C['bars'], 1), 100 * C['htf_bear'] / max(C['bars'], 1)))
    print('ZONES new  ' + ' | '.join('%s %d' % (k[5:], v) for k, v in sorted(C.items()) if k.startswith('zone_')))
    S = d['SIG']
    M = [s for s in S if s[2] == 'M' and s[10] != 'LIMSL']
    hid = [s for s in S if s[10] == 'LIMSL']
    rrM = lambda x: abs(float(x[8]) - float(x[6])) / max(abs(float(x[6]) - float(x[7])), 1e-12)
    print('\nM-SETUPS   printed %d (%.1f/day) | limits armed %d, filled %d, filled+SL on the same bar %d (loss, in no buffer)' % (len(M), len(M) / days, C['lim_arm'], C['lim_fill'], C['lim_sl']))
    tot = collections.Counter()
    per = collections.defaultdict(collections.Counter)
    for n, r, k in d['MOD']:
        tot[int(r)] += int(k)
        per[n.split()[0]][int(r)] += int(k)
    cand = sum(v for k, v in tot.items() if k != -1 and k != 0) + sum(per[m][0] for m in per if m != 'fill')
    print('  candidate bars %d ->' % cand, ' | '.join('%s %d' % (REJ[k], tot[k]) for k in (3, 2, 4, 5, 6, 7, 8, 9, 0) if tot[k]))
    if M or hid:
        fw = M + [s[:11] + [s[11]] + ['L'] * 4 for s in hid]
        fx = lambda rows, c, r: wl(rows, c, (lambda x: r) if r else (lambda x: rrM(x) if x[10] != 'LIMSL' else 0))
        print('  forward    1R %s | 2R %s | TP1 %s   (wins/resolved, expectancy in R; same-bar limit losses included)' % (fx(fw, 12, 1), fx(fw, 13, 2), fx(fw, 15, 0)))
        print('  %-6s %7s %7s %6s %6s %6s %6s %6s %8s  %s' % ('module', 'session', 'gate/PD', 'SL/TP', 'score', 'limit', 'print', 'lim-SL', '', '1R | TP1'))
        for m in sorted(per, key=lambda m: -sum(per[m].values())):
            if m == 'fill':
                continue
            q = per[m]
            rows = [s for s in fw if s[4] == m]
            print('  %-6s %7d %7d %6d %6d %6d %6d %6d %8s  %s | %s' % (m, q[3], q[2], q[4], q[5], q[9], len([s for s in rows if s[10] != 'LIMSL']), q[-1], '', fx(rows, 12, 1), fx(rows, 15, 0)))
    X = [s for s in S if s[2] == 'IX']
    if 'ix_try' in C or C['ix_evt'] or X:
        print('\nICT+       fired %d (%.1f/day) on %d bars | with star %d | with warning %d | blocked attempts %d' % (len(X), len(X) / days, C['ix_sig'], C['ix_star'], C['ix_warn'], C['ix_try'] - len(X)))
        print('  events   ' + ' | '.join('%s %d' % (k[3:], C[k]) for k in ('ix_RB+', 'ix_RB-', 'ix_hCHoCH+', 'ix_hCHoCH-', 'ix_CISD+', 'ix_CISD-')) + ' | event bars %d' % C['ix_evt'])
        nm = {'0': 'RB', '1': 'hCHoCH', '2': 'CISD'}
        F = collections.defaultdict(collections.Counter)
        for k, s, v in d['SET']:
            F[nm[k]][s] += int(v)
        for k in ('RB', 'hCHoCH', 'CISD'):
            if F[k]:
                print('  %-8s setups %d: %s' % (k, sum(F[k].values()), ', '.join('%s %d' % x for x in F[k].items())))
        if X:
            rr = lambda x: abs(float(x[9]) - float(x[6])) / max(abs(float(x[6]) - float(x[7])), 1e-12)
            f = lambda rows: '1R %s | 2R %s | 3R %s | TP3 %s' % (wl(rows, 12, lambda x: 1), wl(rows, 13, lambda x: 2), wl(rows, 14, lambda x: 3), wl(rows, 15, rr))
            print('  forward  ' + f(X))
            for t, rows in (('no warning', [s for s in X if s[11] == '2']), ('warning', [s for s in X if s[11] != '2']), ('star', [s for s in X if s[5] == '2'])):
                if rows and len(rows) != len(X):
                    print('    %-10s %4d  %s' % (t, len(rows), f(rows)))
    for p in d['LIVE']:
        print('\nLIVE REPLAY  last %s bars: %s values compared, %s mismatches -> %s%s' % (p[0], p[1], p[2], 'PASS' if p[2] == '0' else 'FAIL', '' if p[2] == '0' else '  ' + p[3]))
    if d['PNL']:
        print('\nPANEL (last closed bar)')
        for n, v in d['PNL']:
            print('  %-14s %s' % (n, v))
    if a.show:
        print('\nLAST SIGNALS')
        for s in S[-a.show:]:
            print('  %s  %-4s %-4s %-16s %s' % (s[1], 'ICT+' if s[2] == 'IX' else 'M', 'BUY' if s[3] == '1' else 'SELL', s[4],
                  'limit filled and stopped on the same bar' if s[10] == 'LIMSL' else 'score %s entry %s SL %s TP1 %s %s%s -> 1R %s TP %s' % (s[5], s[6], s[7], s[8], s[10], ' ⚠' if s[11] == '1' else '', s[12], s[15])))
    if a.labels:
        print('\nLAST LABELS')
        for t, x in d['LBL'][-a.labels:]:
            print('  %s  %s' % (t, x))


def main():
    p = argparse.ArgumentParser(add_help=True, description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('file')
    p.add_argument('--sym', default='XAUUSD')
    p.add_argument('--tf', default='M5')
    p.add_argument('--data')
    p.add_argument('--digits', type=int)
    p.add_argument('--gmt', type=int, default=2)
    p.add_argument('--bars', type=int, default=0)
    p.add_argument('--from')
    p.add_argument('--to')
    p.add_argument('--set', action='append', default=[])
    p.add_argument('--set-b', action='append', default=None)
    p.add_argument('--compare')
    p.add_argument('--live', type=int, default=0)
    p.add_argument('--show', type=int, default=0)
    p.add_argument('--labels', type=int, default=0)
    p.add_argument('--panel', action='store_true')
    p.add_argument('--log', metavar='FILE', help='write the Print() output of the indicator (first pass) to FILE, TAB separated: for research copies')
    p.add_argument('--csv', help='write every signal to this file')
    a = p.parse_args()
    ex = (['--live', str(a.live)] if a.live else []) + (['--panel'] if a.panel else []) + (['--log'] if a.log else []) + (['--labels'] if a.labels or a.compare else []) + (['--buffers'] if a.compare else [])
    d = run(a.file, a, a.set, ex)
    report(d, a.file, a, a.set)
    if a.log:
        with open(a.log, 'w', encoding='utf-8', newline='\n') as f:
            f.writelines('\t'.join(x) + '\n' for x in d['LOG'])
    if a.csv:
        with open(a.csv, 'w', encoding='utf-8', newline='\n') as f:
            f.write('bar,time,engine,dir,name,score,entry,sl,tp1,tp3,target,gate,r1,r2,r3,tp\n' + ''.join(','.join(s) + '\n' for s in d['SIG']))
    bad = any(x[2] != '0' for x in d['LIVE'])
    if a.compare:
        sb = a.set_b
        if sb is None:          # same settings for the other file, minus inputs it does not have
            names = set(re.findall(r'^input\s+\w+\s+(\w+)\s*=', open(a.compare, encoding='utf-8-sig').read(), re.M))
            sb = [s for s in a.set if s.split('=')[0] in names]
            skip = [s for s in a.set if s not in sb]
            if skip:
                print('\nnot in %s, skipped there: %s' % (os.path.basename(a.compare), ' '.join(skip)))
        e = run(a.compare, a, sb, [x for x in ex if x in ('--labels', '--buffers')])
        print('\nCOMPARE with %s%s' % (os.path.basename(a.compare), '  SET ' + ' '.join(sb) if sb else ''))
        nb = min(len(d['BUF'][0]), len(e['BUF'][0])) - 1
        if len(d['BUF'][0]) != len(e['BUF'][0]):
            print('  buffer count differs (%d / %d): the first %d are compared' % (len(d['BUF'][0]) - 1, len(e['BUF'][0]) - 1, nb))
        for b in range(1, nb + 1):
            k = [x[0] for x, y in zip(d['BUF'], e['BUF']) if x[b] != y[b]]
            if k:
                bad = True
                print('  buffer %d differs on %d bars, first %s' % (b - 1, len(k), k[0]))
        for nme, u, v in (('M signals', [s for s in d['SIG'] if s[2] == 'M'], [s for s in e['SIG'] if s[2] == 'M']), ('ICT+ signals', [s for s in d['SIG'] if s[2] == 'IX'], [s for s in e['SIG'] if s[2] == 'IX']), ('labels', d['LBL'], e['LBL'])):
            if u == v:
                print('  %s: IDENTICAL (%d)' % (nme, len(u)))
            else:
                bad = True
                x = next((k for k, (m, n) in enumerate(zip(u, v)) if m != n), min(len(u), len(v)))
                print('  %s: DIFFERENT (%d / %d), first: %s  <>  %s' % (nme, len(u), len(v), ' '.join(u[x]) if x < len(u) else '(none)', ' '.join(v[x]) if x < len(v) else '(none)'))
        print('  RESULT: ' + ('DIFFERENT' if bad else 'IDENTICAL'))
    sys.exit(2 if bad else 0)


if __name__ == '__main__':
    main()
