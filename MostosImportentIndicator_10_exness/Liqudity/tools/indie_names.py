"""Rename identifiers in Indie source by token (strings, comments and keyword arguments of calls stay as they are).
Exness refuses some short names: "name `sz` is reserved for a generated import alias and cannot be used". The list is not
documented, so short names that a running file never used are replaced by longer ones."""
import io
import sys
import tokenize


def rename(src, names, attrs=None):
    """names: old -> new for variables, arguments, functions, types; attrs: old -> new after a dot (fields, methods)"""
    attrs = attrs or {}
    toks = list(tokenize.generate_tokens(io.StringIO(src).readline))
    have = {t.string for t in toks if t.type == tokenize.NAME}
    clash = sorted(v for v in set(names.values()) | set(attrs.values()) if v in have)
    gone = sorted(k for k in set(names) | set(attrs) if k not in have)
    if clash or gone:
        sys.exit(f'rename: new names already used {clash}, old names not found {gone}')
    rows = src.split('\n')
    edits = []
    for i, t in enumerate(toks):
        if t.type != tokenize.NAME:
            continue
        dot = i > 0 and toks[i - 1].string == '.'
        new = (attrs if dot else names).get(t.string)
        if new:
            edits.append((t.start, t.end, new))
    for (r, a), (_, b), new in sorted(edits, reverse=True):
        rows[r - 1] = rows[r - 1][:a] + new + rows[r - 1][b:]
    return '\n'.join(rows)
