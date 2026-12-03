"""Indie block-scope checker: name first bound inside if/for/while/with/try body, used after that block."""
import ast, sys, builtins
src = open(sys.argv[1], encoding='utf-8').read()
tree = ast.parse(src)
glob = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store) and False}
top = set(dir(builtins))
for node in tree.body:
    if isinstance(node, (ast.FunctionDef, ast.ClassDef)): top.add(node.name)
    elif isinstance(node, (ast.Import, ast.ImportFrom)):
        for a in node.names: top.add((a.asname or a.name).split('.')[0])
    elif isinstance(node, ast.Assign):
        for t in node.targets:
            for n in ast.walk(t):
                if isinstance(n, ast.Name): top.add(n.id)
bad = []
def stores(n):
    out = set()
    for x in ast.walk(n):
        if isinstance(x, ast.Name) and isinstance(x.ctx, ast.Store): out.add(x.id)
    return out
def loads(n):
    return [x for x in ast.walk(n) if isinstance(x, ast.Name) and isinstance(x.ctx, ast.Load)]
def block(stmts, env, fn):
    env = set(env)
    for st in stmts:
        if isinstance(st, (ast.If, ast.For, ast.While, ast.With, ast.Try)):
            heads = [st.test] if isinstance(st, (ast.If, ast.While)) else ([st.iter] if isinstance(st, ast.For) else [])
            for h in heads:
                for x in loads(h):
                    if x.id not in env and x.id not in top: bad.append((x.lineno, x.id, fn))
            inner = set(env)
            if isinstance(st, ast.For): inner |= stores(st.target)
            for body in ([st.body, st.orelse] if hasattr(st, 'orelse') else [st.body]):
                block(body, inner, fn)
        elif isinstance(st, (ast.FunctionDef,)):
            continue
        else:
            for x in loads(st):
                if x.id not in env and x.id not in top: bad.append((x.lineno, x.id, fn))
            env |= stores(st)
            if isinstance(st, ast.AugAssign): pass
for cls in [n for n in tree.body if isinstance(n, ast.ClassDef)] + [tree]:
    for f in cls.body:
        if isinstance(f, ast.FunctionDef):
            args = {a.arg for a in f.args.args}
            block(f.body, args, f.name)
for b in sorted(set(bad)): print(*b)
print('issues', len(set(bad)))
