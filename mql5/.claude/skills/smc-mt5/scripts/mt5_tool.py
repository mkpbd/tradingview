"""MetaEditor / MetaTrader 5 helper for the SMC MT5 files.

  python -X utf8 mt5_tool.py status [FILE.mq5]            terminal running? deployed copies equal to the repo files?
  python -X utf8 mt5_tool.py compile FILE.mq5 [...]       compile a temporary copy, print errors / warnings (project files untouched)
  python -X utf8 mt5_tool.py compile FILE.mq5 --keep      compile in place: writes FILE.ex5 next to the source
  python -X utf8 mt5_tool.py deploy FILE.mq5 [--force]    copy .mq5 + .ex5 into the terminal (MQL5/Indicators, Experts or Scripts + /SMC)
  python -X utf8 mt5_tool.py tester EA_NAME --sym XAUUSD --tf M1 --from 2026.11.17 --to 2026.12.02 [--timeout 1500]
                                                          run SMC/EA_NAME.ex5 in the Strategy Tester (open prices), print its journal lines

compile works while the terminal is open. tester needs it closed: this script never closes it, it stops and says so.
Exit codes: 0 ok, 1 error / compile errors, 2 tester run did not finish, 3 finished without a PASS, 4 terminal is open (tester not run).
Without a login the tester first waits about 9 minutes on history synchronization; that is not a hang.
"""
import glob, hashlib, os, re, shutil, subprocess, sys, tempfile, time

INST = os.environ.get('MT5_DIR') or r'C:\Program Files\MetaTrader 5'


def data_dir():
    for o in glob.glob(os.path.join(os.environ['APPDATA'], 'MetaQuotes', 'Terminal', '*', 'origin.txt')):
        if open(o, encoding='utf-16').read().strip().lower() == INST.lower():
            return os.path.dirname(o)
    sys.exit('no data folder found for ' + INST)


def running():
    r = subprocess.run(['tasklist', '/FI', 'IMAGENAME eq terminal64.exe', '/FO', 'CSV', '/NH'], capture_output=True, text=True, errors='replace')
    return 'terminal64.exe' in r.stdout


def kind(path):
    s = open(path, encoding='utf-8-sig').read()
    return 'Indicators' if 'int OnCalculate(' in s else 'Scripts' if 'void OnStart(' in s else 'Experts'


def md5(p):
    return hashlib.md5(open(p, 'rb').read()).hexdigest() if os.path.exists(p) else None


def compile_(path, keep):
    path = os.path.abspath(path)
    tmp = tempfile.mkdtemp(prefix='smc_mq5_')
    src = path if keep else shutil.copy(path, tmp)
    log = os.path.join(tmp, 'c.log')
    subprocess.run('"%s" /compile:"%s" /include:"%s" /log:"%s"' % (os.path.join(INST, 'MetaEditor64.exe'), src, os.path.join(data_dir(), 'MQL5'), log), timeout=300)
    txt = open(log, encoding='utf-16').read() if os.path.exists(log) else ''
    lines = [x.replace(src, os.path.basename(src)) for x in txt.splitlines() if ' error ' in x or ' warning ' in x or x.startswith('Result')]
    print('\n'.join(lines[:40]) or 'no compiler log (%s)' % path)
    shutil.rmtree(tmp, ignore_errors=True)
    return any(x.startswith('Result: 0 errors') for x in lines)


def tester(a):
    o = {a[i]: a[i + 1] for i in range(1, len(a) - 1, 2)}
    if running():
        print('TERMINAL OPEN: MetaTrader 5 is running, so the Strategy Tester cannot be started from here. Ask the user to close it; do not close it yourself.')
        return 4
    d = data_dir()
    if not os.path.exists(os.path.join(d, 'MQL5', 'Experts', 'SMC', a[0] + '.ex5')):
        print('not deployed: Experts/SMC/%s.ex5 (compile --keep, then deploy)' % a[0])
        return 1
    ini = os.path.join(tempfile.gettempdir(), 'smc_tester.ini')
    open(ini, 'w').write('[Tester]\nExpert=SMC\\%s.ex5\nSymbol=%s\nPeriod=%s\nModel=2\nFromDate=%s\nToDate=%s\nShutdownTerminal=1\nVisual=0\n'
                         % (a[0], o.get('--sym', 'XAUUSD'), o.get('--tf', 'M1'), o['--from'], o['--to']))
    t0 = time.time()
    p = subprocess.Popen([os.path.join(INST, 'terminal64.exe'), '/config:' + ini])
    try:
        p.wait(int(o.get('--timeout', 1500)))
    except subprocess.TimeoutExpired:
        print('no result after the timeout; the terminal started by this script (pid %d) is still working' % p.pid)
        return 1
    tid = os.path.basename(d)
    logs = glob.glob(os.path.join(d, 'Tester', 'logs', '*.log')) + glob.glob(os.path.join(os.environ['APPDATA'], 'MetaQuotes', 'Tester', tid, '*', 'logs', '*.log'))
    since = time.strftime('%H:%M:%S', time.localtime(t0))
    seen = []
    for lg in logs:
        if os.path.getmtime(lg) < t0:
            continue
        # a log holds the whole day: keep only the lines of this run
        L = [x for x in open(lg, encoding='utf-16', errors='replace').read().splitlines()
             if len(x.split('\t')) > 3 and (x.split('\t')[2] >= since or time.localtime().tm_yday != time.localtime(t0).tm_yday)]
        seen += L
        print('--', lg)
        print('\n'.join(x for x in L if any(k in x for k in ('SMC', 'PASS', 'mismatch', 'rror', 'failed', 'interrupted', 'unexpected', 'Test passed'))))
    # "Test passed" is only MetaTrader saying the run ended; the verdict is the line the EA prints
    if any('interrupted' in x or 'unexpected end' in x for x in seen) or not any('Test passed' in x for x in seen):
        print('NO RESULT: the test did not run to its end (terminal closed, or history not loaded). This is not a pass.')
        return 2
    if not any(re.search(r'\bPASS\b', x) for x in seen) or any(re.search(r'\bFAIL\b|copy failed|iCustom . failed|first mismatch', x) for x in seen):
        print('NOT PASSED: no PASS line from the EA in this run; read the lines above.')
        return 3
    return 0


def main():
    a = sys.argv[1:]
    if not a or a[0] not in ('status', 'compile', 'deploy', 'tester'):
        sys.exit(__doc__)
    cmd, a = a[0], a[1:]
    if cmd == 'tester':
        sys.exit(tester(a))
    files = [x for x in a if not x.startswith('--')]
    for f in files:
        if not os.path.isfile(f):
            sys.exit('no such file: ' + f)
    if cmd == 'compile':
        ok = True
        for f in files:
            print(os.path.basename(f))
            ok &= compile_(f, '--keep' in a)
        sys.exit(0 if ok else 1)
    d = data_dir()
    if cmd == 'status':
        print('terminal:', 'OPEN' if running() else 'closed', '| data folder:', d)
    for f in files:
        dst = os.path.join(d, 'MQL5', kind(f), 'SMC')
        for p in (f, f[:-4] + '.ex5'):
            q = os.path.join(dst, os.path.basename(p))
            if cmd == 'status':
                print('  %-32s repo %s  terminal %s  %s' % (os.path.basename(p), 'yes' if md5(p) else 'no', 'yes' if md5(q) else 'no', 'same' if md5(p) == md5(q) else 'DIFFERENT'))
                continue
            if not os.path.exists(p):
                sys.exit('missing %s - run compile --keep first' % p)
            if md5(q) not in (None, md5(p)) and '--force' not in a:
                sys.exit('%s already exists in the terminal with other content; --force overwrites it' % q)
            os.makedirs(dst, exist_ok=True)
            shutil.copy2(p, q)
            print('copied', q)
        if cmd == 'status' and os.path.exists(f[:-4] + '.ex5') and os.path.getmtime(f[:-4] + '.ex5') < os.path.getmtime(f):
            print('  the .ex5 is older than the .mq5: recompile')


if __name__ == '__main__':
    main()
