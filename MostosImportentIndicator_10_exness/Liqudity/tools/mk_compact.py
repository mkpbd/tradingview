# Minify an Indie file: X.py -> X_compact.py (the file to paste into Exness).  usage: python mk_compact.py [X.py]
# Tokenizer re-print: comments dropped, 1-space indent, spaces only where Python needs them
# (between two words / numbers / strings) and around keywords (kept for readability/safety).
# f-strings are copied verbatim. Refuses to write unless ast.dump() of both files is identical.
import ast, io, keyword, sys, tokenize
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
SRC = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else HERE / 'liqudity_trap_trading.v3.8.9.py'
DST = SRC.with_name(SRC.stem + '_compact.py')
src = SRC.read_text(encoding='utf-8')
rows = src.split('\n')
FS_START = getattr(tokenize, 'FSTRING_START', -1)
FS_END = getattr(tokenize, 'FSTRING_END', -2)
WORD = (tokenize.NAME, tokenize.NUMBER, tokenize.STRING, FS_START)


def slice_src(a, b):
    (r0, c0), (r1, c1) = a, b
    if r0 == r1:
        return rows[r0 - 1][c0:c1]
    return '\n'.join([rows[r0 - 1][c0:]] + rows[r0:r1 - 1] + [rows[r1 - 1][:c1]])


def is_kw(t):
    return t[0] == tokenize.NAME and keyword.iskeyword(t[1])


toks = list(tokenize.generate_tokens(io.StringIO(src).readline))
out = [rows[0], '# ' + SRC.name + ' minified (same code, AST-checked) - edit the full file, not this one']
cur = []
prev = None
level = 0
i = 0
while i < len(toks):
    tk = toks[i]
    ty = tk.type
    if ty == tokenize.INDENT:
        level += 1
    elif ty == tokenize.DEDENT:
        level -= 1
    elif ty in (tokenize.COMMENT, tokenize.NL, tokenize.ENCODING):
        pass
    elif ty == tokenize.NEWLINE:
        if cur:
            out.append(' ' * level + ''.join(cur))
        cur = []
        prev = None
    elif ty == tokenize.ENDMARKER:
        break
    else:
        text = tk.string
        if ty == FS_START:                       # copy the whole f-string as written
            depth = 1
            j = i + 1
            while depth:
                if toks[j].type == FS_START:
                    depth += 1
                elif toks[j].type == FS_END:
                    depth -= 1
                j += 1
            text = slice_src(tk.start, toks[j - 1].end)
            i = j - 1
        t = (ty, text)
        if prev is not None and ((prev[0] in WORD and ty in WORD) or is_kw(prev) or is_kw(t)):
            cur.append(' ')
        cur.append(text)
        prev = t
    i += 1
dst = '\n'.join(out) + '\n'
if ast.dump(ast.parse(src)) != ast.dump(ast.parse(dst)):
    sys.exit('AST differs - not written')
DST.write_text(dst, encoding='utf-8', newline='\n')
print(f'{DST.name}: {len(dst.encode())} bytes, {dst.count(chr(10))} lines (AST identical to {SRC.name})')
