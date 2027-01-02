"""Static pre-paste checks for an Exness Terminal (Indie v5) indicator file.

These are the compile / load errors the mock runtime cannot catch, each one seen on Exness at least once.
usage:  python -X utf8 lq_lint.py FILE.py        (full file or its _compact twin)
exit code 1 when an ERROR is found; WARN lines do not fail the run.
"""
import ast
import builtins
import re
import sys
from pathlib import Path

KNOWN_GOOD_KB = 155.0   # largest file known to load on Exness (KB = bytes / 1000); a 207 KB file hit "Execution timed out"
WARN_KB = 150.0
# The load follows the amount of code, which minifying does not reduce. AST nodes of the files tried on Exness:
# LQ v3.8.9 44,740 ran · SMC P2 47,973 and PROBE_B 48,856 timed out · LQ v3.8.13 50,591 "Something went wrong"
NODES_RAN = 44740
NODES_FAILED = 47973

path = Path(sys.argv[1]).resolve()
src = path.read_text(encoding='utf-8')
tree = ast.parse(src)
errs, warns, notes = [], [], []


def dotted(n):
    if isinstance(n, ast.Attribute):
        return dotted(n.value) + '.' + n.attr
    if isinstance(n, ast.Name):
        return n.id
    return ''


# ---- 1 · language pragma
if not src.split('\n', 1)[0].strip().startswith('# indie:lang_version'):
    errs.append('line 1 must be the pragma "# indie:lang_version = 5"')

# ---- 2 · decorators of Main: params / plots, in source order
main = next((n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == 'Main'), None)
if main is None:
    errs.append('no "class Main(MainContext)" found')
    params, plots, title = [], [], ''
else:
    params, plots, title = [], [], ''
    for d in main.decorator_list:
        if not isinstance(d, ast.Call):
            continue
        name = dotted(d.func)
        if name.startswith('param.') and d.args and isinstance(d.args[0], ast.Constant):
            params.append(d.args[0].value)
        elif name.startswith('plot.'):
            plots.append(name)
            if name == 'plot.fill':
                warns.append(f'line {d.lineno}: @plot.fill counts as a plot and needs its own return value '
                             '(type unknown on Exness) - the TEMA port had to drop it')
        elif name == 'indicator' and d.args and isinstance(d.args[0], ast.Constant):
            title = d.args[0].value
    dup = sorted({p for p in params if params.count(p) > 1})
    if dup:
        errs.append(f'duplicate @param names: {dup}')
    fns = {f.name: f for f in main.body if isinstance(f, ast.FunctionDef)}
    calc = fns.get('calc')
    if calc is None:
        errs.append('Main has no calc()')
    else:
        # ---- 3 · decorator order == calc signature order (Indie binds params by position)
        args = [a.arg for a in calc.args.args][1:]
        if args != params:
            k = next((i for i in range(min(len(args), len(params))) if args[i] != params[i]), min(len(args), len(params)))
            errs.append(f'@param order != calc() argument order: {len(params)} params vs {len(args)} args, first difference '
                        f'at position {k}: param {params[k] if k < len(params) else None!r} / arg {args[k] if k < len(args) else None!r}')
        # ---- 4 · every return of calc carries one value per @plot
        for r in [n for n in ast.walk(calc) if isinstance(n, ast.Return)]:
            n = len(r.value.elts) if isinstance(r.value, ast.Tuple) else (0 if r.value is None else 1)
            if n != len(plots):
                errs.append(f'line {r.lineno}: calc returns {n} values but there are {len(plots)} @plot decorators')
    init = fns.get('__init__')
    if init is not None:
        for a in [a.arg for a in init.args.args][1:]:
            if a not in params:
                errs.append(f'__init__ argument {a!r} is not an @param name')

# ---- 5 · sec_context functions: @param_ref names exist and match the argument order
for f in [n for n in tree.body if isinstance(n, ast.FunctionDef)]:
    refs = [d.args[0].value for d in f.decorator_list
            if isinstance(d, ast.Call) and dotted(d.func) == 'param_ref' and d.args and isinstance(d.args[0], ast.Constant)]
    if any(dotted(d) == 'sec_context' for d in f.decorator_list):
        a = [x.arg for x in f.args.args][1:]
        if a != refs:
            errs.append(f'{f.name}: @param_ref order {refs} != arguments {a}')
        for r in refs:
            if r not in params:
                errs.append(f'{f.name}: @param_ref({r!r}) has no matching @param')

# ---- 6 · calls Indie rejects
for n in ast.walk(tree):
    if isinstance(n, ast.Lambda):
        errs.append(f'line {n.lineno}: lambda - the Indie docs list lambdas as not supported; write a loop or a named function')
    if isinstance(n, ast.Call):
        fn = dotted(n.func)
        if fn in ('min', 'max') and len(n.args) > 3:
            errs.append(f'line {n.lineno}: {fn}() with {len(n.args)} arguments - Indie has only the 2 / 3 argument and '
                        'single-list forms; nest the calls')
        if fn.endswith('strptime'):
            errs.append(f'line {n.lineno}: strptime is forbidden ("import of `_strptime` is not allowed") - parse by hand')
    if isinstance(n, ast.Assign) and isinstance(n.value, (ast.List, ast.Dict)) and not (n.value.elts if isinstance(n.value, ast.List) else n.value.keys):
        warns.append(f'line {n.lineno}: empty list / dict without a type annotation - write "x: list[float] = []"')

# ---- 6b · short names: Exness reserves some for generated import aliases; the list is not documented, only these are known good
SHORT_OK = set('''Atr Ema Fvg Hsd NA Sma Uni Var _d _h _j _k _q _r _u _z a a1 a2 abs act adr adv age arm atr b bar be bg bi bos bot bs bs2
bx c c1 cap cc cd cf cf2 chg col d dev dow dup ea eb ema en ent eph epl ev ext f f2 fav fl fr fs g h h1 ha hd hh hit hp hq i ia inb ins int j k
k_b k_s kd l l1 lb ld len lhi liq ll llo ln ln2 lp lt lv lvl m m1 max mid min mit mkp mx n n1 nb nl nm ns nsw o o1 ob off ok ot p pd pdh pdl pdt
pen ph phi pin pl plo pm poi pr pts pwh pwl px pz q q_b q_s qz r r50 raw reg res rng rr rr2 rw rws rx rx2 s sc sl spr src st str sum sup sw t t0
t1 t2 tag tb tc te tgt tl top tp1 tp2 tp3 trd trg ts txt u use v va val vd w win x y z z2 zc zi zn zo zs zz'''.split())   # all in LQ v3.8.9 (ran)
short = {}
for n in ast.walk(tree):
    nm = n.id if isinstance(n, ast.Name) else n.arg if isinstance(n, ast.arg) else n.name if isinstance(n, (ast.FunctionDef, ast.ClassDef)) else ''
    if nm == 'sz':
        errs.append(f'line {n.lineno}: name "sz" - Exness: "reserved for a generated import alias and cannot be used"')
    elif nm and len(nm) <= 3 and nm not in SHORT_OK:
        short.setdefault(nm, getattr(n, 'lineno', 0))
if short:
    warns.append('short names no running file has used (Exness may reserve them, use 4+ letters): ' + ', '.join(f'{k} (line {v})' for k, v in sorted(short.items())))

# ---- 7 · block scope: a name first bound inside if / for / while dies at the end of that block
top = set(dir(builtins))
for node in tree.body:
    if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
        top.add(node.name)
    elif isinstance(node, (ast.Import, ast.ImportFrom)):
        for a in node.names:
            top.add((a.asname or a.name).split('.')[0])
    elif isinstance(node, ast.Assign):
        for t in node.targets:
            top.update(x.id for x in ast.walk(t) if isinstance(x, ast.Name))
scope_bad = set()


def stores(n):
    return {x.id for x in ast.walk(n) if isinstance(x, ast.Name) and isinstance(x.ctx, ast.Store)}


def loads(n):
    lam = {a.arg for y in ast.walk(n) if isinstance(y, ast.Lambda) for a in y.args.args}      # reported by check 6
    return [x for x in ast.walk(n) if isinstance(x, ast.Name) and isinstance(x.ctx, ast.Load) and x.id not in lam]


def block(stmts, env, fn):
    env = set(env)
    for st in stmts:
        if isinstance(st, (ast.If, ast.For, ast.While, ast.With, ast.Try)):
            heads = [st.test] if isinstance(st, (ast.If, ast.While)) else ([st.iter] if isinstance(st, ast.For) else [])
            for h in heads:
                for x in loads(h):
                    if x.id not in env and x.id not in top:
                        scope_bad.add((x.lineno, x.id, fn))
            inner = set(env)
            if isinstance(st, ast.For):
                inner |= stores(st.target)
            for body in ([st.body, st.orelse] if hasattr(st, 'orelse') else [st.body]):
                block(body, inner, fn)
        elif isinstance(st, ast.FunctionDef):
            continue
        else:
            for x in loads(st):
                if x.id not in env and x.id not in top:
                    scope_bad.add((x.lineno, x.id, fn))
            env |= stores(st)


for holder in [n for n in tree.body if isinstance(n, ast.ClassDef)] + [tree]:
    for f in holder.body:
        if isinstance(f, ast.FunctionDef):
            block(f.body, {a.arg for a in f.args.args}, f.name)
for ln, nm, fn in sorted(scope_bad):
    errs.append(f'line {ln}: {nm!r} in {fn}() is used outside the block that first assigned it '
                '("Unknown symbol ... variable scopes in Indie end with indentation") - declare it before the block')

# ---- 8 · version stamp: file name, @indicator title and the dashboard title agree
m = re.search(r'^(.*?)v(\d+(?:\.\d+)+)', title)
fm = re.search(r'v(\d+(?:\.\d+)+)', path.name)
if m:
    prefix, ver = m.group(1), m.group(2)
    if fm and fm.group(1) != ver:
        errs.append(f'file name says v{fm.group(1)} but @indicator title says v{ver}')
    if prefix:
        for n in ast.walk(tree):
            if isinstance(n, ast.Constant) and isinstance(n.value, str) and n.value.startswith(prefix + 'v'):
                v2 = re.match(r'v(\d+(?:\.\d+)+)', n.value[len(prefix):])
                if v2 and v2.group(1) != ver:
                    errs.append(f'line {n.lineno}: text {n.value!r} still carries v{v2.group(1)} (title is v{ver})')

# ---- 9 · size of the paste file + full / compact twins in sync
is_compact = path.stem.endswith('_compact')
full = path.with_name(path.stem[:-len('_compact')] + '.py') if is_compact else path
comp = path if is_compact else path.with_name(path.stem + '_compact.py')
paste = comp if comp.exists() else path
kb = len(paste.read_bytes()) / 1000.0
msg = f'paste file {paste.name}: {kb:.1f} KB'
if kb > KNOWN_GOOD_KB:
    warns.append(msg + f' - above the largest size known to load ({KNOWN_GOOD_KB:.0f} KB); expect "Execution timed out"')
elif kb > WARN_KB:
    warns.append(msg + f' - close to the known-good ceiling ({KNOWN_GOOD_KB:.0f} KB)')
else:
    notes.append(msg)
if not comp.exists():
    warns.append(f'no {comp.name} yet - build it with tools/mk_compact.py; the user pastes the compact file')
elif full.exists():
    if ast.dump(ast.parse(full.read_text(encoding='utf-8'))) != ast.dump(ast.parse(comp.read_text(encoding='utf-8'))):
        errs.append(f'{comp.name} is stale: its AST differs from {full.name} - rebuild it with tools/mk_compact.py')
    else:
        notes.append(f'{comp.name} matches {full.name} (AST identical)')
if b'\r\n' in paste.read_bytes():
    warns.append(f'{paste.name} has CRLF line endings (write with newline="\\n")')

nodes = sum(1 for _ in ast.walk(tree))
msg = f'{nodes} AST nodes (largest file that ran: {NODES_RAN}, smallest that failed: {NODES_FAILED})'
if nodes >= NODES_FAILED:
    errs.append(msg + ' - too much code for one Exness indicator: "Execution timed out" / "Something went wrong"; move a module to its own file')
elif nodes > NODES_RAN:
    warns.append(msg + ' - untested size')
else:
    notes.append(msg)
notes.append(f'{len(params)} params, {len(plots)} plots, {src.count(chr(10))} lines, {len(src.encode()) / 1000.0:.1f} KB ({path.name})')
for x in notes:
    print('ok   ', x)
for x in warns:
    print('WARN ', x)
for x in errs:
    print('ERROR', x)
print(f'{len(errs)} error(s), {len(warns)} warning(s)')
sys.exit(1 if errs else 0)
