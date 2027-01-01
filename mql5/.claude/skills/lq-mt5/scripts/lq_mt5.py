r"""LQ-SD-PA MT5 tool: lint, compile, simulate and tester-run liqudity/LQ_v*_MT5.mq5. The project file is never changed.

  python -X utf8 -B lq_mt5.py lint    FILE                         static checks (repaint, reset, stamps, buffers)
  python -X utf8 -B lq_mt5.py compile FILE [--deploy]              MetaEditor; works while MetaTrader is open
  python -X utf8 -B lq_mt5.py inputs  FILE [--grep TEXT]           code name = default (type) label
  python -X utf8 -B lq_mt5.py sim     FILE [run options] [--brief] [--panel] [--quick] [--data CSV --digits N]
  python -X utf8 -B lq_mt5.py test    FILE [run options]           the real Strategy Tester; MetaTrader must be closed

Run options: --sym XAUUSD,USTEC,EURUSD  --tf M5  --from 2026.10.12  --to 2026.12.01  --gmt 2  --bars 5000
  --set name=value (repeatable)   --variant "name=value name=value" (repeatable: one more run, on top of --set)
  --compare OTHER.mq5 (repeats every run with the other file and compares all events; inputs it lacks are left out)
  --show N (last N signals)   --events FILE (every event line; the other file's events go to FILE.other)

`sim` translates the .mq5 itself to C++ (MSVC) and runs it on exported M1 bars: about 8 s to build a file once, then 1-7 s for
a batch. Use it for every question and every edit. `test` runs the same probe in MetaTrader: use it once per release, in the
background. Both add read-only probe buffers and an event file to a temporary copy and compare three instances per run:
  A  created at the start, fed bar by bar            = what a live chart does
  B  created at the end, same first bar as A         = history in one pass.   A != B means repaint / live-vs-history bug
  C  created at the end with only --bars of history  = the chart re-opened.   A != C means the result depends on load depth
Exit code 0 = ran and A equals B, 1 = A differs from B or a runtime error, 2 = could not run (reason printed),
3 = --compare found a difference.

Limits of both: closed-bar engine, ticks do not matter; look of the chart and alerts are not checked; results are the indicator's
own tracker, without spread unless spreadIn is set. `sim` only: three symbols (or --data), 2026-09-15 .. 11-30, server GMT+2,
so the first weeks lack daily / weekly warm-up; it is no compile check.
`test` only: refuses to start while terminal64.exe runs and never closes it. About 30 s + 25 s per run of 7600 M5 bars with a
valid login; with an expired login it first waits about 9 minutes for the server.
"""
import argparse, calendar, collections, concurrent.futures, hashlib, os, re, shutil, subprocess, sys, tempfile, time
from pathlib import Path

MT5 = Path(os.environ.get('MT5_DIR', r'C:\Program Files\MetaTrader 5'))
ROOT = Path(os.environ['APPDATA']) / 'MetaQuotes' / 'Terminal'
TMP = r'LQ\_lqt'
HERE = os.path.dirname(os.path.abspath(__file__))
DATA = Path(os.environ.get('LQ_BARS') or Path(HERE).parents[4] / 'MostosImportentIndicator_10_exness/SMC_Pattern/tools/realdata/data')
DIGITS = {'XAUUSD': 2, 'USTEC': 2, 'EURUSD': 5}
CACHE = os.path.join(tempfile.gettempdir(), 'lq_mt5_sim')


def die(msg):
    print('CANNOT RUN:', msg)
    sys.exit(2)


def data_dir():
    """Data folder of the installed terminal (origin.txt holds the install path)."""
    hits = []
    for d in ROOT.iterdir():
        o = d / 'origin.txt'
        if (d / 'MQL5').is_dir():
            txt = o.read_bytes().decode('utf-16', 'ignore').strip() if o.exists() else ''
            hits.append((txt.lower() == str(MT5).lower(), d.stat().st_mtime, d))
    if not hits:
        die(f'no terminal data folder under {ROOT}')
    return max(hits)[2]


def read_src(p):
    p = Path(p)
    if not p.is_file():
        die(f'file not found: {p}')
    return p.read_bytes().decode('utf-8-sig').replace('\r\n', '\n')


def write_src(p, s):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(b'\xef\xbb\xbf' + s.encode('utf-8'))


def read16(p):
    b = Path(p).read_bytes()
    return b.decode('utf-16' if b[:2] in (b'\xff\xfe', b'\xfe\xff') else 'utf-8', 'replace')


def compile_mq5(path):
    """Returns (errors, warnings, lines). The .mq5 must be inside the terminal's MQL5 folder (includes)."""
    log = path.with_suffix('.log')
    ex5 = path.with_suffix('.ex5')
    for f in (log, ex5):
        if f.exists():
            f.unlink()
    subprocess.run([str(MT5 / 'MetaEditor64.exe'), f'/compile:{path}', f'/log:{log}'], timeout=300)
    if not log.exists():
        die(f'MetaEditor wrote no log for {path}')
    txt = read16(log)
    log.unlink()
    m = re.search(r'(\d+) errors?, (\d+) warnings?', txt)
    if not m:
        die('no Result line in the compile log:\n' + txt[-800:])
    lines = [l.strip() for l in txt.splitlines() if re.search(r' : (error|warning) ', l)]
    if int(m[1]) == 0 and not ex5.exists():
        die('compile reported 0 errors but wrote no .ex5')
    return int(m[1]), int(m[2]), lines


INPUT = re.compile(r'^(input\s+(?!group\b)(\w+)\s+(\w+)\s*=\s*)([^;]+)(;[ \t]*(?://[ \t]*(.*))?)$', re.M)


def inputs(src):
    return {m[3]: (m[2], m[4].strip(), m[6] or '') for m in INPUT.finditer(src)}


def apply_sets(src, sets):
    inp = inputs(src)
    for kv in sets or []:
        if '=' not in kv:
            die(f'--set needs name=value, got {kv!r}')
        n, v = (x.strip() for x in kv.split('=', 1))
        if n not in inp:
            near = [k for k in inp if n.lower() in k.lower()]
            die(f'unknown input {n!r}' + (f' - did you mean {near}?' if near else '') + ' (list them with: inputs FILE)')
        t = inp[n][0]
        if t == 'bool':
            if v not in ('true', 'false'):
                die(f'{n} is bool: use true or false')
        elif t in ('int', 'double'):
            if not re.fullmatch(r'-?\d+' if t == 'int' else r'-?\d+(\.\d+)?', v):
                die(f'{n} is {t}: {v!r} does not fit')
        elif t == 'string':
            v = '"' + v.strip('"').replace('\\', '\\\\') + '"'
        else:
            e = re.search(r'enum\s+' + t + r'\s*\{(.*?)\}', src, re.S)
            names = re.findall(r'(\w+)\s*=\s*\d+', e[1]) if e else []
            if v not in names:
                die(f'{n} is {t}: use one of {names}')
        src = re.sub(r'^(input\s+\w+\s+' + n + r'\s*=\s*)[^;]+', lambda m: m[1] + v, src, count=1, flags=re.M)
    return src


# ---------------------------------------------------------------- lint
def strip_code(line):
    return re.sub(r'//.*', '', re.sub(r'"(\\.|[^"\\])*"', '""', line))


def lint(path):
    raw = Path(path).read_bytes()
    src = read_src(path)
    L = src.split('\n')
    err, warn = [], []
    name = Path(path).name
    m = re.match(r'LQ_v(\d+)\.(\d+)\.(\d+)_MT5\.mq5$', name)
    if raw[:3] != b'\xef\xbb\xbf':
        err.append('no UTF-8 BOM: MetaEditor would read the marks and arrows as broken characters')
    if not m:
        warn.append(f'file name {name} is not LQ_vX.Y.Z_MT5.mq5, version stamps not checked')
    else:
        v, flat = f'{m[1]}.{m[2]}.{m[3]}', f'{m[1]}{m[2]}{m[3]}'
        for what, pat in (('header comment, line 2', r'^//\|\s*LQ_v' + re.escape(v) + '_MT5'),
                          ('#property version', r'#property version\s+"' + re.escape(f'{m[1]}.{m[2]}{m[3]}') + '"'),
                          ('#property copyright', r'#property copyright\s+"[^"]*v' + re.escape(v)),
                          ('object prefix PFX', r'#define PFX "LQ' + flat + '_"'),
                          ('canvas name CVNAME', r'#define CVNAME "LQ' + flat + 'cv"'),
                          ('indicator short name', r'INDICATOR_SHORTNAME, "[^"]*v' + re.escape(v)),
                          ('dashboard title', r'c0\[0\] = "[^"]*v' + re.escape(v))):
            if not re.search(pat, src, re.M):
                err.append(f'version stamp not {v}: {what}')
    nb = int(re.search(r'#property indicator_buffers\s+(\d+)', src)[1])
    np = int(re.search(r'#property indicator_plots\s+(\d+)', src)[1])
    idx = sorted(int(x) for x in re.findall(r'SetIndexBuffer\((\d+)', src))
    if idx != list(range(nb)):
        err.append(f'indicator_buffers {nb} but SetIndexBuffer indexes {idx}')
    if np > nb:
        err.append(f'{np} plots for {nb} buffers')
    # state that survives a history reload: initialised global, assigned inside an engine module, absent from ResetState
    rs = re.search(r'void ResetState\(\)\s*\{(.*?)\n\}', src, re.S)
    reset = rs[1] if rs else ''
    if not rs:
        err.append('ResetState() not found')
    depth, glob = 0, {}
    for n, l in enumerate(L, 1):
        c = strip_code(l)
        if depth == 0 and re.match(r'\s*(double|int|bool|string|long|datetime|color|[A-Z]\w+)\s+[A-Za-z_]', c) and c.rstrip().endswith(';') \
                and not re.match(r'\s*(input|struct|enum|union|#)', c) and '(' not in c.split('=')[0]:
            for g in re.finditer(r'([A-Za-z_]\w*)\s*(?:\[\])?\s*(=\s*[^,;]+)?[,;]', re.sub(r'^\s*\w+\s+', '', c)):
                glob[g[1]] = (n, bool(g[2]) or '[]' in g[0])
        depth += c.count('{') - c.count('}')
    src_nc = '\n'.join(strip_code(x) for x in L)
    bodies = {m[1]: m[2] for m in re.finditer(r'^(?:void|bool|int|double|string|Zone|Fvg) (\w+)\([^)]*\)\s*\{(.*?)\n\}', src_nc, re.S | re.M)}
    engine = '\n'.join(b for k, b in bodies.items() if re.fullmatch(r'M\d+B?|Stamp\w+|Ses\w+|Struct\w+|Zone\w+|FlipZone|NextZones|Visual|LastBarDraw', k))
    for g, (n, init) in glob.items():
        if re.search(r'\b' + g + r'\b', reset) or not init:
            continue
        # set unconditionally on every bar (statement at function level, old value not read) = not state
        pushed = re.search(r'(APush|SPush)\(' + g + r'\b', engine)
        every, assigned = False, False
        for el in engine.split('\n'):
            for st in re.finditer(r'(?:^|[;{}\)]|\?)\s*' + g + r'\s*(=(?!=)|\+\+|\+=|-=)([^;]*)', el):
                assigned = True
                if re.match(r' {3}\S', el) and not re.match(r'\s*(if|else|for|while)\b', el) and st[1] == '=' and not re.search(r'\b' + g + r'\b', st[2]):
                    every = True
        if pushed or (assigned and not every):
            warn.append(f'line {n}: {g} keeps its value between bars but ResetState() does not reset it')
    for n, l in enumerate(L, 1):
        c = strip_code(l)
        if re.search(r'\b(iOpen|iHigh|iLow|iClose|iTime|iBarShift|iATR|iMA|SymbolInfoTick)\s*\(', c):
            warn.append(f'line {n}: live series call {c.strip()[:70]!r} - can read the unfinished bar')
        if re.search(r'\b(OrderSend|CTrade)\b', c):
            err.append(f'line {n}: trading call in an indicator')
    print(f'{name}: {len(L)} lines, {len(raw) // 1024} KB, {len(inputs(src))} inputs, {nb} buffers / {np} plots')
    for x in err:
        print('ERROR', x)
    for x in warn:
        print('WARN ', x)
    print(f'lint: {len(err)} errors, {len(warn)} warnings')
    return 1 if err else 0


# ---------------------------------------------------------------- probe + EA
NP = 7
PROBE = r'''
// ==== LQT probe (temporary copy only, reads engine state, changes nothing) ====
int lqt_f = INVALID_HANDLE;
bool lqt_on = false;      // true on every incrementally processed bar
bool lqt_r[20];
string lqt_n[10] = {"MC","SD","IB","DOJI","TL","CRT","TS","HCRT","HTS","LT"};
void LqtOut(const string s)
{
   if(!lqt_on) return;
   if(lqt_f == INVALID_HANDLE) lqt_f = FileOpen("lqt_ev_@VAR@_" + _Symbol + ".txt", FILE_WRITE | FILE_TXT | FILE_UNICODE | FILE_COMMON);
   if(lqt_f != INVALID_HANDLE) { FileWriteString(lqt_f, TimeToString(gT[g_bi]) + "|" + s + "\r\n"); FileFlush(lqt_f); }
}
void LqtPre()
{
   bool t[20] = {false};
   t[0] = sigMCLong; t[1] = sigSDLong; t[2] = sig3Long; t[3] = sig4Long; t[4] = sigTLLong; t[5] = sigCRTLong; t[6] = sigTBSLong; t[7] = sigHCrtLong; t[8] = sigHTbsLong; t[9] = sigLTLong;
   t[10] = sigMCShort; t[11] = sigSDShort; t[12] = sig3Short; t[13] = sig4Short; t[14] = sigTLShort; t[15] = sigCRTShort; t[16] = sigTBSShort; t[17] = sigHCrtShort; t[18] = sigHTbsShort; t[19] = sigLTShort;
   for(int k = 0; k < 20; k++) lqt_r[k] = t[k];
}
string LqtWhy(const bool l, const bool mc)
{
   string w = "";
   if(!(l ? biasOkL : biasOkS)) w += "bias ";
   if(!(l ? lockOkL : lockOkS)) w += "lock ";
   if(!kzOK) w += "killzone ";
   if(!newsOK) w += "volwindow ";
   if(!dowOK) w += "day ";
   if(!(l ? longCdOK : shortCdOK)) w += "cooldown ";
   if(!(l ? chopOKL : chopOKS)) w += "chop ";
   if(!sbOnlyOK) w += "sbonly ";
   if(!govTrdOK) w += "maxsignals ";
   if(!govLossOK) w += "maxloss ";
   if(!(l ? mcPdOKL : mcPdOKS)) w += "pd ";
   if(minScore > 0 && (l ? gateScoreL : gateScoreS) < minScore) w += "score ";
   if(!mc && (l ? tierLong : tierShort) < minRank) w += "tier ";
   if(mc && (l ? mcTierL : mcTierS) < minRank) w += "tier ";
   return w == "" ? "other(conflict/veto/plan/SB) " : w;
}
void LqtSide(const bool l)
{
   string d = l ? "L" : "S";
   int off = l ? 0 : 10, su = l ? suL : suS, psu = l ? pSuL : pSuS, sb = l ? suLBar : suSBar;
   string rs = l ? suLReason : suSReason, gk = l ? gateKillL : gateKillS;
   bool fired = l ? anyLong : anyShort;
   string raw = "";
   for(int k = 0; k < 10; k++) if(lqt_r[off + k]) raw += lqt_n[k] + " ";
   if(raw != "") LqtOut("RAW|" + d + "|" + raw + "|" + (fired ? "FIRED" : planKill != "" ? "plan" : LqtWhy(l, lqt_r[off])) + "|" + planKill);
   if(gk != "") LqtOut("GATE|" + d + "|" + gk);
   else if(su != psu || (su >= 1 && sb == g_bi)) LqtOut("ST|" + d + "|" + IntegerToString(psu) + ">" + IntegerToString(su) + "|" + (su == 0 || (sb == g_bi && su <= psu) ? rs : "") + "|" + IntegerToString(l ? sbTagL : sbTagS) + "|" + ((l ? suLCont : suSCont) ? "cont" : "sweep"));
   if(fired)
   {
      string src = "";
      bool m = l ? sigMCLong : sigMCShort;
      if(m) src = (l ? sbFireL : sbFireS) ? "SB" : "MC";
      bool e[9];
      e[0] = l ? sigSDLong : sigSDShort; e[1] = l ? sig3Long : sig3Short; e[2] = l ? sig4Long : sig4Short; e[3] = l ? sigTLLong : sigTLShort; e[4] = l ? sigCRTLong : sigCRTShort;
      e[5] = l ? sigTBSLong : sigTBSShort; e[6] = l ? sigHCrtLong : sigHCrtShort; e[7] = l ? sigHTbsLong : sigHTbsShort; e[8] = l ? sigLTLong : sigLTShort;
      for(int k = 0; k < 9; k++) if(e[k]) src += (src == "" ? "" : "+") + lqt_n[k + 1];
      LqtOut("SIG|" + d + "|" + src + "|" + f_tierTxt(l ? finalTierL : finalTierS) + "|" + IntegerToString(l ? scoreLong : scoreShort) + "|E " + fmtPx(entryP) + "|SL " + fmtPx(slP) + "|TP2 " + fmtPx(tp2P) + "|" + regime);
   }
}
void LqtProbe(const int i)
{
   LqtSide(true); LqtSide(false);
   if(trdOutEvt) LqtOut("OUT|" + exitMsg);
   LQT0[i] = anyLong ? 1000 + finalTierL * 100 + scoreLong * 0.1 : anyShort ? -1000 - finalTierS * 100 - scoreShort * 0.1 : 0;
   LQT1[i] = suL * 10 + suS;
   LQT2[i] = trdDir == 0 ? 0 : trdSL * trdDir;
   LQT3[i] = htfB * 100 + hsDir * 10 + emaBias;
   LQT4[i] = isna(entryP) ? 0 : entryP;
   LQT5[i] = isna(nbTop) ? 0 : nbTop;
   LQT6[i] = isna(nsBot) ? 0 : nsBot;
}
'''
EA = r'''#property version "1.00"
#define NB @NB@
#define NBASE @NBASE@
string SY[] = {@SYMS@};
string IN[] = {@INDS@};
int NJ, hA[]; datetime lastBar = 0; datetime t0[];
int Mk(const int j, const int bars) { return iCustom(SY[j], _Period, IN[j], "", bars, @GMT@); }
int OnInit()
{
   NJ = ArraySize(SY); ArrayResize(hA, NJ); ArrayResize(t0, NJ);
   for(int j = 0; j < NJ; j++)
   {
      t0[j] = 0;
      SymbolSelect(SY[j], true);
      hA[j] = Mk(j, @BARS@);
      if(hA[j] == INVALID_HANDLE) Print("LQT iCustom failed ", SY[j], " ", GetLastError());
   }
   return INIT_SUCCEEDED;
}
void OnTick()
{
   datetime t = iTime(_Symbol, _Period, 0);
   if(t == lastBar) return;
   lastBar = t;
   double v[1];
   for(int j = 0; j < NJ; j++)
      if(hA[j] != INVALID_HANDLE && CopyBuffer(hA[j], 0, 1, 1, v) == 1 && t0[j] == 0) t0[j] = iTime(SY[j], _Period, 0);
}
bool Same(const double a, const double b)
{
   bool ea = a == EMPTY_VALUE || !MathIsValidNumber(a), eb = b == EMPTY_VALUE || !MathIsValidNumber(b);
   if(ea || eb) return ea == eb;
   return MathAbs(a - b) <= 1e-8 * MathMax(1.0, MathAbs(a));
}
string NM(const int b) { string n[7] = {"SIGNAL","SETUP STAGE","TRADE SL","HTF BIAS","ENTRY","NEXT DEMAND","NEXT SUPPLY"}; return b < NBASE ? "plot " + IntegerToString(b) : n[b - NBASE]; }
void Cmp(const int f, const int j, const int hB, const string tag, const int m)
{
   datetime tm[]; CopyTime(SY[j], _Period, 1, m, tm);
   for(int b = 0; b < NB; b++)
   {
      double x[], y[];
      int ca = CopyBuffer(hA[j], b, 1, m, x), cb = CopyBuffer(hB, b, 1, m, y);
      if(ca != m || cb != m) { FileWriteString(f, tag + "|" + NM(b) + "|COPYFAIL|" + IntegerToString(ca) + "/" + IntegerToString(cb) + "\r\n"); continue; }
      int bad = 0, na = 0, nb = 0, both = 0; string first = "";
      for(int i = 0; i < m; i++)
      {
         if(b == NBASE)
         {
            bool p = x[i] != 0 && x[i] != EMPTY_VALUE, q = y[i] != 0 && y[i] != EMPTY_VALUE;
            if(p) na++; if(q) nb++; if(p && q && x[i] * y[i] > 0) both++;
         }
         if(!Same(x[i], y[i])) { bad++; if(first == "") first = TimeToString(tm[i]) + " " + DoubleToString(x[i], 5) + " vs " + DoubleToString(y[i], 5); }
      }
      FileWriteString(f, tag + "|" + NM(b) + "|" + IntegerToString(bad) + "|" + IntegerToString(m) + "|" + first + "|" + IntegerToString(na) + "/" + IntegerToString(nb) + "/" + IntegerToString(both) + "\r\n");
   }
}
void OnDeinit(const int reason)
{
   for(int j = 0; j < NJ; j++)
   {
      int f = FileOpen("lqt_ea_" + IntegerToString(j) + ".txt", FILE_WRITE | FILE_TXT | FILE_UNICODE | FILE_COMMON);
      if(f == INVALID_HANDLE) { Print("LQT no file ", GetLastError()); continue; }
      double st[], v[1];
      if(hA[j] != INVALID_HANDLE && t0[j] > 0)
      {
         CopyBuffer(hA[j], 0, 1, 1, v);
         int n = Bars(SY[j], _Period);
         n = CopyBuffer(hA[j], NBASE + 1, 0, n, st);          // oldest first
         int s = 0;
         while(s < n && st[s] == EMPTY_VALUE) s++;             // first bar A processed
         int live = iBarShift(SY[j], _Period, t0[j]);
         FileWriteString(f, "INFO|" + AccountInfoString(ACCOUNT_SERVER) + "|" + TimeToString(t0[j]) + "|" + TimeToString(iTime(SY[j], _Period, 1)) + "|" + IntegerToString(live) + "|" + IntegerToString(n) + "\r\n");
         int hB = Mk(j, n - 1 - s), hC = Mk(j, @BARS@ - 1);    // startIdx = rates_total - 1 - bars, so B starts on A's first bar
         for(int k = 0; k < 600 && (BarsCalculated(hB) < n || BarsCalculated(hC) < n); k++) Sleep(50);
         if(s < n - 2) { Cmp(f, j, hB, "AB", n - 1 - s); Cmp(f, j, hC, "AC", MathMin(live, @BARS@ - 1000)); }
         IndicatorRelease(hB); IndicatorRelease(hC);
      }
      FileWriteString(f, "DONE\r\n");
      FileClose(f);
   }
}
'''


def rep(src, old, new, what):
    if src.count(old) != 1:
        die(f'probe anchor {what!r} found {src.count(old)} times - the file changed shape, update PROBE anchors in lq_mt5.py')
    return src.replace(old, new)


def instrument(src, var):
    nb = int(re.search(r'#property indicator_buffers\s+(\d+)', src)[1])
    src = re.sub(r'(#property indicator_buffers\s+)\d+', lambda m: m[1] + str(nb + NP), src, count=1)
    src = rep(src, '#include <Canvas\\Canvas.mqh>', '#include <Canvas\\Canvas.mqh>\ndouble ' + ', '.join(f'LQT{i}[]' for i in range(NP)) + ';', 'include')
    src = rep(src, '   IndicatorSetString(INDICATOR_SHORTNAME', ''.join(f'   SetIndexBuffer({nb + i}, LQT{i}, INDICATOR_CALCULATIONS);\n' for i in range(NP)) +
              '   IndicatorSetString(INDICATOR_SHORTNAME', 'short name')
    src = rep(src, '      ResetState();\n', '      ResetState();\n' + ''.join(f'      ArrayInitialize(LQT{i}, EMPTY_VALUE);\n' for i in range(NP)), 'ResetState call')
    src = rep(src, 'void ProcessBar(const int i)\n', PROBE.replace('@VAR@', str(var)) + 'void ProcessBar(const int i)\n', 'ProcessBar')
    src = rep(src, ' M17(); M18();', ' M17(); LqtPre(); M18();', 'M17/M18 call')
    src = rep(src, '   Alerts();\n', '   Alerts();\n   LqtProbe(i);\n', 'Alerts call')
    src = rep(src, '      g_live = !full && i == lastClosed;\n', '      g_live = !full && i == lastClosed;\n      lqt_on = !full;\n', 'g_live')
    src = re.sub(r'(#define PFX ")', lambda m: m[1] + f'T{var}', src, count=1)
    src = re.sub(r'(#define CVNAME ")', lambda m: m[1] + f'T{var}', src, count=1)
    return src, nb


def running():
    out = subprocess.run(['tasklist', '/FI', 'IMAGENAME eq terminal64.exe'], capture_output=True, text=True, errors='replace').stdout
    return 'terminal64.exe' in out


def run_all(variants, syms, a):
    """variants: [(label, file, sets)]. One tester launch; returns one result dict per variant x symbol."""
    dd = data_dir()
    ind, exp = dd / 'MQL5/Indicators' / TMP, dd / 'MQL5/Experts' / TMP
    common = ROOT / 'Common' / 'Files'
    wipe = lambda: [f.unlink() for f in common.glob('lqt_e*.txt')]
    jobs, nbs = [], set()
    try:
        for n, (label, path, sets) in enumerate(variants):
            src, nb = instrument(apply_sets(read_src(path), sets), n)
            nbs.add(nb)
            write_src(ind / f'LQT_{n}.mq5', src)
            jobs += [(n, label, s) for s in syms]
        if len(nbs) > 1:
            die(f'the two files have a different number of buffers {nbs}; test them in separate commands')
        nb = nbs.pop()
        ea = EA
        q = lambda xs: ', '.join(f'"{x}"' for x in xs)
        for k, v in (('@NB@', nb + NP), ('@NBASE@', nb), ('@GMT@', a.gmt), ('@BARS@', a.bars), ('@SYMS@', q(j[2] for j in jobs)),
                     ('@INDS@', q((TMP + f'\\LQT_{j[0]}').replace('\\', '\\\\') for j in jobs))):
            ea = ea.replace(k, str(v))
        write_src(exp / 'LQT_EA.mq5', ea)
        for f in [*sorted(ind.glob('LQT_*.mq5')), exp / 'LQT_EA.mq5']:
            e, w, lines = compile_mq5(f)
            if e:
                die(f'{f.name} does not compile ({e} errors)\n' + '\n'.join(lines[:10]))
        common.mkdir(parents=True, exist_ok=True)
        wipe()
        ini = exp / 'lqt.ini'
        ini.write_text('\n'.join(['[Tester]', f'Expert={TMP}\\LQT_EA', f'Symbol={syms[0]}', f'Period={a.tf}', 'Model=2', f'FromDate={a.frm}', f'ToDate={a.to}',
                                  'Deposit=10000', 'Optimization=0', 'Visual=0', 'ShutdownTerminal=1', '']), encoding='utf-8')
        dirs = [dd / 'Tester' / 'logs', dd / 'logs']
        before = {f: f.stat().st_size for d in dirs if d.is_dir() for f in d.glob('*.log')}
        t = time.time()
        p = subprocess.Popen([str(MT5 / 'terminal64.exe'), f'/config:{ini}'])
        try:
            p.wait(timeout=a.timeout)
        except subprocess.TimeoutExpired:
            p.kill()
            die(f'tester did not finish in {a.timeout} s (this script closed the terminal it had started)')
        log = ''
        for d in dirs:
            for f in d.glob('*.log'):
                b = f.read_bytes()
                log += (b[before[f]:] if f in before else b[2:]).decode('utf-16-le', 'replace')
        msgs = [l.split('\t')[-1].strip() for l in log.splitlines()]
        bad = [m for m in msgs if re.search(r'out of range|zero divide|critical|cannot load|no history|stack overflow|invalid pointer|LQT ', m) and 'Alert:' not in m]
        sync = next((m[1] for x in msgs if (m := re.search(r'synchronized in ([\d:.]+)', x))), '?')
        print(f'tester launch {time.time() - t:.0f} s, of which history sync {sync}')
        if any('authorization' in m and 'failed' in m for m in msgs):
            print('NOTE: the terminal login is refused (expired demo account?). Cached history was used; a valid login makes this start in seconds.')
        if any(re.search(r'start ".*liveupdate.*/update', m) for m in msgs):
            die('MetaTrader used this launch to install its own update and has probably re-opened itself. Nothing was tested. '
                'Ask the user to close the terminal, then run the same command again.')
        res = []
        for j, (n, label, s) in enumerate(jobs):
            f = common / f'lqt_ea_{j}.txt'
            if not f.exists():
                die('the tester run produced no result file\n' + '\n'.join(bad[:8] or msgs[-12:]))
            ev = common / f'lqt_ev_{n}_{s}.txt'
            res.append(dict(label=label, sym=s, var=n, res=read16(f).splitlines(), ev=[e for e in read16(ev).splitlines() if e] if ev.exists() else []))
        return res, bad
    finally:
        for d in (ind, exp):
            shutil.rmtree(d, ignore_errors=True)
        if exp.parent.is_dir() and not any(exp.parent.iterdir()):
            exp.parent.rmdir()
        if common.is_dir():
            wipe()


# ---------------------------------------------------------------- offline run: the .mq5 translated to C++ (MSVC)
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
                out.append('Arr<%s> %s%s;' % (ty, a[1], ' = Arr<%s>(%s)' % (ty, a[2]) if a[2].strip() else ''))
            elif re.match(r'^\s*\w+\s*(=.*)?$', p, re.S):
                out.append('%s %s;' % (ty, p.strip()))
            else:
                return m[0]
        return m[1] + ' '.join(out)
    return re.sub(r'(^[ \t]*|[;{}][ \t]*)(%s)\s+([^;(){}]*\[[^;(){}]*)\s*;' % T, decl, code, flags=re.M)


def transpile(src):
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
    hookp = 'void SimEvent(const string &);'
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
    return '\n'.join(head) + '\n' + a + '\n' + '\n'.join(protos) + '\n' + hookp + '\n' + b + '\n' + '\n'.join(st) + '\n#include "sim_main.h"\n'


def vcvars():
    import glob
    c = sorted(glob.glob(r'C:\Program Files*\Microsoft Visual Studio\*\*\VC\Auxiliary\Build\vcvars64.bat'))
    return c[-1] if c else die('MSVC not found (Visual Studio C++ tools are needed for the offline run)')


def build(path):
    src, _ = instrument(read_src(path), 0)
    a = src.index('void LqtOut('); b = src.index('void LqtPre()')
    cpp = transpile(src[:a] + 'void LqtOut(const string s) { SimEvent(s); }\n' + src[b:])
    sim = os.path.join(HERE, 'sim')
    h = hashlib.sha1((cpp + ''.join(open(os.path.join(sim, f), encoding='utf-8').read() for f in ('mql_shim.h', 'sim_main.h'))).encode()).hexdigest()[:16]
    os.makedirs(CACHE, exist_ok=True)
    exe = os.path.join(CACHE, h + '.exe')
    if os.path.exists(exe):
        return exe
    own = os.path.join(CACHE, f'{h}_{os.getpid()}')          # own work files: two commands may build the same source at once
    cppf = own + '.cpp'
    open(cppf, 'w', encoding='utf-8', newline='\n').write(cpp)
    bat = own + '.bat'
    open(bat, 'w').write('@echo off\r\ncall "%s" >nul\r\ncd /d "%s"\r\ncl /nologo /std:c++17 /O2 /EHsc /utf-8 /w /bigobj /I"%s" "%s" /Fe:"%s.exe" /Fo:"%s.obj"\r\n'
                         % (vcvars(), CACHE, sim, cppf, own, own))
    r = subprocess.run(['cmd', '/c', bat], capture_output=True, text=True, encoding='utf-8', errors='replace')
    if not os.path.exists(own + '.exe'):
        err = [x for x in r.stdout.splitlines() if 'error' in x]
        die('C++ build failed (a construct the translator does not know, not necessarily an MQL5 error):\n' + '\n'.join(err[:12] or r.stdout.splitlines()[-12:]) + '\nsource: ' + cppf)
    try:
        os.replace(own + '.exe', exe)
    except PermissionError:                                  # the other command was first and is already running it
        if not os.path.exists(exe):
            raise
    for x in (own + '.exe', bat, own + '.obj', cppf):
        if os.path.exists(x):
            os.remove(x)
    return exe


def ts(d):
    for f in ('%Y.%m.%d %H:%M', '%Y.%m.%dT%H:%M', '%Y.%m.%d', '%Y-%m-%dT%H:%M', '%Y-%m-%d'):
        try:
            return calendar.timegm(time.strptime(d, f))
        except ValueError:
            pass
    die(f'bad date {d!r}, use 2026.11.01 or "2026.11.01 14:30"')


DST = ('none', 'us', 'eu')


def sim_all(variants, syms, a):
    for _, path, sets in variants:
        apply_sets(read_src(path), sets)                     # names and values are checked here, applied at run time
    if a.dst == 'none':                                      # typed offset, as `test` does: AUTO would look for a summer time that this clock does not have
        variants = [(l, p, (sets if any(x.startswith('i_srvGmt=') for x in sets) else [*sets, f'i_srvGmt={a.gmt}'])) for l, p, sets in variants]
    exes = {path: build(path) for path in dict.fromkeys(v[1] for v in variants)}

    def one(job):
        (n, (label, path, sets)), s = job
        csv = Path(a.data or DATA / f'bars_{s}_M1.csv')
        if not csv.is_file():
            die(f'no bars: {csv}')
        cmd = [exes[path], '--csv', str(csv), '--sym', s, '--tf', a.tf, '--digits', str(DIGITS.get(s, a.digits)), '--gmt', str(a.gmt), '--dst', str(DST.index(a.dst)), '--bars', str(a.bars),
               '--from', str(ts(a.frm)), '--to', str(ts(a.to))] + [x for v in sets for x in ('--set', v)] + (['--panel'] if a.panel else []) + (['--quick'] if a.quick else [])
        r = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace')
        L = r.stdout.splitlines()
        return dict(label=label, sym=s, var=n, err=r.stderr.strip() or (f'crashed, exit code {r.returncode}' if r.returncode else ''),
                    res=[x for x in L if not x.startswith('EV|')], ev=[x[3:] for x in L if x.startswith('EV|')])
    with concurrent.futures.ThreadPoolExecutor(max_workers=max(2, min(6, (os.cpu_count() or 4) // 2))) as ex:
        res = list(ex.map(one, [(v, s) for v in enumerate(variants) for s in syms]))
    bad = [f"{r['label']} {r['sym']}: {r['err']}" for r in res if r['err']]
    return res, bad


def tally(c, n=12):
    return ', '.join(f'{k} {v}' for k, v in c.most_common(n)) or '-'


def brief(r):
    E = [e.split('|') for e in r['ev']]
    sig = [e for e in E if e[1] == 'SIG']
    rr = [float(next((x[1:] for x in e if re.match(r'R-?[\d.]+$', x)), 0)) for e in E if e[1] == 'OUT']
    sh = sum(e[1] == 'ST' and e[3][-1] == '3' for e in E)
    ab = [l.split('|')[2] for l in r['res'] if l.startswith('AB|')]
    print(f"{r['sym']:<7} BUY {sum(e[2] == 'L' for e in sig):>3} SELL {sum(e[2] == 'S' for e in sig):>3} | closed {len(rr):>3}, R>0 {sum(x > 0 for x in rr):>3}, sum {sum(rr):+7.2f} R | shifted {sh:>3}"
          f" | {tally(collections.Counter(e[3] for e in sig), 5)} | live=history {'-' if not ab else 'yes' if set(ab) == {'0'} else 'NO'} | {r['label'].split(' ', 1)[-1]}")
    for x in [l.split('|') for l in r['res'] if l.startswith('AB|')]:
        if x[2] != '0':
            print(f'        {x[1]}: {x[2]} bars differ' + (f', first {x[4]}' if len(x) > 4 else ''))
    return 1 if ab and set(ab) != {'0'} else 0


def report(r, a, show):
    C = collections.Counter
    info = next((l.split('|') for l in r['res'] if l.startswith('INFO')), None)
    print(f"\n== {r['label']} | {r['sym']} {a.tf}")
    if not info:
        print('NO DATA: the indicator never calculated in the tester')
        return 1
    print(f'server {info[1]}, GMT offset used {a.gmt}, live window {info[2]} .. {info[3]} = {info[4]} bars, start depth {a.bars}')
    E = [e.split('|') for e in r['ev']]
    sig = [e for e in E if e[1] == 'SIG']
    print(f"SIGNALS  BUY {sum(e[2] == 'L' for e in sig)}  SELL {sum(e[2] == 'S' for e in sig)}  | by source: {tally(C(e[3] for e in sig))} | tier: {tally(C(e[4] for e in sig))}")
    out = [e for e in E if e[1] == 'OUT']
    rr = [float(next((x[1:] for x in e if re.match(r'R-?[\d.]+$', x)), 0)) for e in out]
    print(f"TRACKER  closed {len(out)}: {tally(C(e[7] for e in out if len(e) > 7))} | sum {sum(rr):+.2f} R (indicator's own tracker, not a forecast)")
    st = [e for e in E if e[1] == 'ST']
    gate = [e for e in E if e[1] == 'GATE']
    for d in 'LS':
        ent = C()
        for e in st:
            if e[2] != d:
                continue
            p, q = map(int, e[3].split('>'))
            if q >= 1:
                ent[q] += 1
        arm = sum(1 for e in st if e[2] == d and int(e[3][-1]) >= 1 and (e[3][0] == '0' or int(e[3][-1]) == 1))
        fired = sum(1 for e in sig if e[2] == d and e[3].split('+')[0] in ('MC', 'SB'))
        print(f"SETUP {d}  armed {arm}  ->  entered AT POI {ent[2]}  ->  entered SHIFTED {ent[3]}  ->  machine signal {fired}   (entry tries stopped by a gate: {sum(e[2] == d for e in gate)})")
    print('SETUP ENDED BY (events):', tally(C(re.sub(r'[\d.]+', '#', e[4]) for e in st if e[4])))
    print('MACHINE GATE KILLS (events):', tally(C(re.sub(r'\d+', '#', e[3]) for e in gate)))
    raw = [e for e in E if e[1] == 'RAW']
    n, k, why = C(), C(), C()
    for e in raw:
        for s in e[3].split():
            n[s] += 1
            k[s] += e[4] == 'FIRED'
        if e[4] not in ('FIRED',):
            why.update(e[4].split() if e[4] != 'plan' else ['plan:' + re.sub(r'[\d.]+', '#', e[5])[:40]])
    print('RAW CANDIDATES (on a bar that fired / all):', ', '.join(f'{s} {k[s]}/{v}' for s, v in n.most_common()) or '-')
    print(f'BLOCKED BY (of {sum(e[4] != "FIRED" for e in raw)} blocked bars, a bar can fail several gates):', tally(why, 16))
    pn = [l.split('|', 2)[1:] for l in r['res'] if l.startswith('PNL|')]
    if pn:
        print('DASHBOARD + DEBUG TABLE on the last closed bar:')
        for x in pn:
            print(f'   {x[0]:<22} {x[1]}')
    rc = 0
    for tag, txt in (('AB', 'LIVE vs HISTORY, same first bar'), ('AC', f'LIVE vs RE-OPENED chart with {a.bars} bars (last {a.bars - 1000} bars at most)')):
        rows = [l.split('|') for l in r['res'] if l.startswith(tag + '|')]
        if not rows and getattr(a, 'quick', False):
            continue
        diff = [x for x in rows if x[2] != '0']
        s = next((x for x in rows if x[1] == 'SIGNAL'), None)
        sc = f'signals live/other/both {s[5]}' if s and len(s) > 5 else ''
        print(f"{txt}: {'IDENTICAL' if rows and not diff else 'DIFFER'} over {rows[0][3] if rows else 0} bars, {len(rows)} series; {sc}")
        for x in diff[:15]:
            print(f'   {x[1]}: {x[2]} bars differ' + (f', first {x[4]}' if len(x) > 4 else f' {x[3]}'))
        if tag == 'AB' and (diff or not rows):
            rc = 1
    for e in sig[-show:] if show else []:
        print('  ', ' | '.join(e[:1] + e[2:]))
    return rc


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    for c in ('lint', 'compile', 'inputs', 'sim', 'test'):
        s = sub.add_parser(c)
        s.add_argument('file')
        if c == 'compile':
            s.add_argument('--deploy', action='store_true', help='also install .mq5 + .ex5 in MQL5/Indicators/LQ')
        if c == 'inputs':
            s.add_argument('--grep', default='')
        if c in ('sim', 'test'):
            s.add_argument('--sym', default='XAUUSD')
            s.add_argument('--tf', default='M5')
            s.add_argument('--from', dest='frm', default='2026.10.12' if c == 'sim' else '2026.11.02')
            s.add_argument('--to', default='2026.12.01')
            s.add_argument('--gmt', type=int, default=2, help='server GMT offset in hours; auto detection is always 0 in the tester')
            s.add_argument('--bars', type=int, default=5000)
            s.add_argument('--set', action='append', default=[])
            s.add_argument('--compare')
            s.add_argument('--variant', action='append', default=[], help='extra run: settings added to --set, separated by spaces')
            s.add_argument('--show', type=int, default=0)
            s.add_argument('--brief', action='store_true', help='one line per run')
            s.add_argument('--events', help='write every event line to this file')
        if c == 'sim':
            s.add_argument('--dst', choices=DST, default='none', help='summer time of the server clock: none = typed fixed offset as in `test`; eu = the clock a live MetaQuotes-Demo chart has')
            s.add_argument('--data', help='other M1 file: epoch,open,high,low,close per line, server time')
            s.add_argument('--digits', type=int, default=2)
            s.add_argument('--panel', action='store_true', help='dashboard and debug table as they stood at --to')
            s.add_argument('--quick', action='store_true', help='live pass only, no live-vs-history comparison')
        if c == 'test':
            s.add_argument('--timeout', type=int, default=2400)
    a = ap.parse_args()
    if a.cmd == 'lint':
        return lint(a.file)
    if a.cmd == 'inputs':
        for k, (t, v, d) in inputs(read_src(a.file)).items():
            if a.grep.lower() in f'{k} {t} {d}'.lower():
                print(f'{k} = {v}  ({t})  {d}')
        return 0
    if a.cmd == 'compile':
        src = read_src(a.file)
        d = data_dir() / 'MQL5/Indicators' / f'{TMP}c{os.getpid()}'      # own folder: a tester run may be using TMP right now
        f = d / Path(a.file).name
        try:
            write_src(f, src)
            e, w, lines = compile_mq5(f)
            print(f'{f.name}: {e} errors, {w} warnings', *lines[:20], sep='\n  ')
            if a.deploy and e == 0:
                dst = d.parent
                shutil.copy2(a.file, dst / f.name)
                shutil.copy2(f.with_suffix('.ex5'), dst / f.with_suffix('.ex5').name)
                print('deployed to', dst)
        finally:
            shutil.rmtree(d, ignore_errors=True)
        return 1 if e else 0
    if a.cmd == 'test' and running():
        die('MetaTrader 5 is open. The tester needs it closed - ask the user to close it; do not close it yourself.')
    name = Path(a.file).name
    V = [(f"{name} {' '.join(a.set) or '(defaults)'}", a.file, a.set)]
    V += [(f"{name} {' '.join(a.set + v.split())}", a.file, a.set + v.split()) for v in a.variant]
    nv = len(V)
    if a.compare:                                            # every run gets a twin with the other file
        old, new = inputs(read_src(a.compare)), inputs(read_src(a.file))
        skip = sorted({x.split('=')[0].strip() for v in V for x in v[2]} - set(old))
        if skip:
            print(f'{Path(a.compare).name} has no input {", ".join(skip)}: left out there')
        V += [(f"OTHER {Path(a.compare).name} {' '.join(k) or '(defaults)'}", a.compare, k)
              for k in ([x for x in v[2] if x.split('=')[0].strip() in old] for v in V)]
        if list(new)[:len(old)] != list(old):
            x = next((k for k, o in zip(new, old) if k != o), '(missing at the end)')
            print(f'INPUT ORDER: the first {len(old)} inputs differ from the other file, first at {x} - breaks iCustom calls and saved templates')
        ch = [f'{k} {old[k][1]} -> {new[k][1]}' for k in old if k in new and old[k][:2] != new[k][:2]]
        if ch:
            print('CHANGED DEFAULTS:', ', '.join(ch[:10]))
    R, bad = (sim_all if a.cmd == 'sim' else run_all)(V, a.sym.split(','), a)
    rc = max(brief(r) if a.brief else report(r, a, a.show) for r in R)
    if a.events:
        for f, lo in ((a.events, 0), (a.events + '.other', nv)):
            if lo < len(V):
                Path(f).write_text('\n'.join(f"{r['var'] - lo}|{r['sym']}|{e}" for r in R if lo <= r['var'] < lo + nv for e in r['ev']) + '\n', encoding='utf-8')
    if a.compare:
        print()
        for v in range(nv):
            for s in a.sym.split(','):
                x, y = (next(r['ev'] for r in R if r['var'] == k and r['sym'] == s) for k in (v, v + nv))
                X, Y = set(x), set(y)
                only = [('first', e) for e in x if e not in Y] + [('other', e) for e in y if e not in X]
                print(f"COMPARE {s} {' '.join(V[v][2]) or '(defaults)'}: signals, candidates, stages, gates, exits {'IDENTICAL' if x == y else 'DIFFER'} ({len(x)} vs {len(y)} events)")
                for w, e in sorted(only, key=lambda t: t[1])[:10]:
                    print(f'   only in {w}: {e[:150]}')
                if x != y:
                    rc = rc or 3
    if bad:
        print('\nRUNTIME MESSAGES:', *bad[:8], sep='\n   ')
        rc = 1
    return rc


if __name__ == '__main__':
    sys.exit(main())
