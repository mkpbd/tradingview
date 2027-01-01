"""List what a candidate Indie file uses that the previous version never used.

The mock runtime is plain Python and accepts anything; Exness compiles a smaller, statically typed language.
A construct the previous (ideally Exness-confirmed) file never used is therefore a compile risk nothing local
can test. This listing finds those mechanically so the reader only has to judge them.

usage:  python -X utf8 -B lq_diff.py PREV.py CAND.py
Reads both files with ast (never imports them), writes nothing, always exits 0.

Limits: a familiar name used in a new way, a type change of a variable, and a write to engine state through an
alias (z = self.zones[i]; z.tests += 1) are not listed - read the diff for those.
"""
import ast
import sys
from collections import Counter
from pathlib import Path

# public Indie reference (charting.com/docs, builtins page + types); Exness embeds its own build
INDIE_BUILTINS = {'abs', 'bool', 'dict', 'enumerate', 'float', 'int', 'len', 'list', 'max', 'min', 'range', 'round',
                  'str', 'sum', 'tuple'}


def dotted(n):
    if isinstance(n, ast.Attribute):
        return dotted(n.value) + '.' + n.attr
    return n.id if isinstance(n, ast.Name) else ''


class Facts:
    def __init__(self, path):
        self.tree = ast.parse(Path(path).read_text(encoding='utf-8'))
        self.params, self.plots = [], []
        self.calls, self.attrs, self.kwargs, self.kinds, self.imports = {}, {}, {}, {}, {}
        self.defined, self.stored, self.writes = set(), set(), Counter()
        for n in ast.walk(self.tree):
            ln = getattr(n, 'lineno', 0)
            self.kinds.setdefault(type(n).__name__, ln)
            if isinstance(n, (ast.FunctionDef, ast.ClassDef)):
                self.defined.add(n.name)
                if isinstance(n, ast.ClassDef) and n.name == 'Main':
                    for d in n.decorator_list:
                        if isinstance(d, ast.Call) and d.args and isinstance(d.args[0], ast.Constant) and dotted(d.func).startswith('param.'):
                            self.params.append(d.args[0].value)
                        elif isinstance(d, ast.Call) and dotted(d.func).startswith('plot.'):
                            t = next((k.value.value for k in d.keywords if k.arg == 'title' and isinstance(k.value, ast.Constant)), '')
                            self.plots.append(dotted(d.func) + ' ' + str(d.args[0].value if d.args and isinstance(d.args[0], ast.Constant) else t))
            elif isinstance(n, (ast.Import, ast.ImportFrom)):
                mod = getattr(n, 'module', None) or ''
                for a in n.names:
                    self.imports.setdefault((mod + '.' if mod else '') + a.name, ln)
                    self.defined.add((a.asname or a.name).split('.')[0])
            elif isinstance(n, ast.Call):
                f = n.func
                key = f.id if isinstance(f, ast.Name) else ('.' + f.attr if isinstance(f, ast.Attribute) else '')
                if key:
                    self.calls.setdefault(key, ln)
                for k in n.keywords:
                    if k.arg:
                        self.kwargs.setdefault(k.arg, ln)
            elif isinstance(n, ast.Attribute):
                self.attrs.setdefault(n.attr, ln)
            elif isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store):
                self.stored.add(n.id)
            if isinstance(n, ast.AnnAssign) and isinstance(n.target, ast.Name):
                self.defined.add(n.target.id)        # dataclass fields
            if isinstance(n, (ast.Assign, ast.AugAssign, ast.AnnAssign)):
                for t in (n.targets if isinstance(n, ast.Assign) else [n.target]):
                    for x in ast.walk(t):
                        base = x.value if isinstance(x, ast.Subscript) else x
                        if isinstance(base, ast.Attribute) and isinstance(base.value, ast.Name) and base.value.id == 'self' and isinstance(base.ctx if base is x else x.ctx, ast.Store):
                            self.writes[base.attr] += 1


def new(a, b):
    return sorted((k, v) for k, v in b.items() if k not in a)


prev, cand = Facts(sys.argv[1]), Facts(sys.argv[2])
print(f'prev {Path(sys.argv[1]).name}  ->  cand {Path(sys.argv[2]).name}')

k = len(prev.params)
ok = cand.params[:k] == prev.params
print(f'params: {k} -> {len(cand.params)} · old list is a prefix of the new one: {"yes" if ok else "NO - a param was inserted, removed or reordered (shifts every later calc argument)"}')
print('  added:', ', '.join(cand.params[k:]) if ok and cand.params[k:] else ('-' if ok else ', '.join(p for p in cand.params if p not in prev.params) or '-'))
k = len(prev.plots)
ok = cand.plots[:k] == prev.plots
print(f'plots : {k} -> {len(cand.plots)} · old list is a prefix: {"yes" if ok else "NO - plot outputs were inserted, removed or reordered"}')
if cand.plots[k:]:
    print('  added (each needs a value in BOTH returns of calc):', '; '.join(cand.plots[k:]))

for title, items in (('new syntax node kinds', new(prev.kinds, cand.kinds)), ('new imports', new(prev.imports, cand.imports)),
                     ('new keyword-argument names', new(prev.kwargs, cand.kwargs)), ('new attribute names (own state, methods and fields left out)',
                      [x for x in new(prev.attrs, cand.attrs) if x[0] not in cand.defined and x[0] not in cand.writes])):
    print(f'{title}: ' + (', '.join(f'{n} (line {ln})' for n, ln in items) if items else '-'))

print('new called names:')
calls = new(prev.calls, cand.calls)
for n, ln in calls:
    if n.startswith('.') and n[1:] in cand.defined:
        note = 'method defined in this file'
    elif n.startswith('.'):
        note = 'method / attribute call'
    elif n in cand.defined:
        note = 'defined in this file'
    elif n in cand.stored:
        note = 'local variable called'
    elif n in INDIE_BUILTINS:
        note = 'Indie builtin, first use in this file'
    else:
        note = 'NOT in the public Indie builtin list and not defined here - compile risk'
    print(f'  {n} (line {ln}): {note}')
if not calls:
    print('  -')

more = sorted((a, prev.writes[a], c) for a, c in cand.writes.items() if a in prev.writes and c > prev.writes[a])
print('state that existed before and now has more write sites (add-on modules must not write engine state):')
for a, p, c in more:
    print(f'  self.{a}: {p} -> {c}')
if not more:
    print('  -')
added = sorted(a for a in cand.writes if a not in prev.writes)
print(f'new state attributes: {len(added)}' + (' · ' + ', '.join(added) if added else ''))
