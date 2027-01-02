"""v3.8.15 = v3.8.14 with longer names, nothing else. Exness refused the name `sz` in the companion indicator ("reserved for a
generated import alias"); the list is not documented, so every short name that the running v3.8.9 did not have is replaced.
usage: python -X utf8 mk_v3815.py   (reads liqudity_trap_trading.v3.8.14.py, writes liqudity_trap_trading.v3.8.15.py)
then:  python -X utf8 mk_compact.py ../liqudity_trap_trading.v3.8.15.py"""
import ast
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from indie_names import rename

HERE = Path(__file__).resolve().parent.parent
SRC = HERE / 'liqudity_trap_trading.v3.8.14.py'
DST = HERE / 'liqudity_trap_trading.v3.8.15.py'
s = SRC.read_text(encoding='utf-8')
old = '# v3.8.14 (2027-01-02): less code'
for a, b in (("Price Action v3.8.14  —", "Price Action v3.8.15  —"), ("@indicator('LQ-SD-PA v3.8.14 ", "@indicator('LQ-SD-PA v3.8.15 "),
             ("TableCell('LQ-SD-PA v3.8.14'", "TableCell('LQ-SD-PA v3.8.15'"),
             (old, '# v3.8.15 (2027-01-02): longer names only (Exness reserves some short ones), same code\n' + old)):
    if s.count(a) != 1:
        sys.exit(f'anchor found {s.count(a)}x: {a!r}')
    s = s.replace(a, b)
s = rename(s, {
    'e': 'entry_p0', 'ed': 'edge_txt', 'end': 'stop_t', 'gd': 'grade_c', 'gi': 'grade_i', 'hb': 'bias_dir', 'kz': 'in_kzone', 'mq': 'min_q_dt',
    'nd': 'n_done', 'nan0': 'nan_f', 'p0': 'pos_zero', 'rg': 'bar_rng', 'rs': 'res_txt', 'sid': 'side_txt', 'sn': 'label_no', 'tr': 'trap_t',
    'wr': 'win_txt', 'dl': 'draw_ln', 'dr': 'draw_bx', 'dt': 'draw_tx', 'el': 'erase_ln', 'er': 'erase_bx', 'et': 'erase_tx',
}, {'e': 'entry_p0', 'sn': 'label_no', 'dl': 'draw_ln', 'dr': 'draw_bx', 'dt': 'draw_tx', 'el': 'erase_ln', 'er': 'erase_bx', 'et': 'erase_tx'})
DST.write_text(s, encoding='utf-8', newline='\n')
print(f'{DST.name}: {len(s.encode())} bytes, {s.count(chr(10))} lines, {sum(1 for _ in ast.walk(ast.parse(s)))} nodes')
