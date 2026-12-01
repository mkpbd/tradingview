"""Panel position: presets + 'Custom X / Y' (top-left corner as chart fractions). CORE default Bottom right."""
import re, sys, ast
for p, default in ((sys.argv[1], 'Bottom right'), (sys.argv[2], None)):
    s = open(p, encoding='utf-8').read()
    def rep(o, n, c=1):
        global s
        k = s.count(o); assert k == c, (p, o[:70], k); s = s.replace(o, n)
    m = re.search(r"@param\.str\('dash_pos', default='([^']+)', options=\['Bottom right', 'Top right', 'Bottom left', 'Top left'\], title='([^']*)'\)", s)
    assert m, p
    d = default or m.group(1)
    s = s.replace(m.group(0), f"@param.str('dash_pos', default='{d}', options=['Bottom right', 'Top right', 'Bottom left', 'Top left', 'Custom X / Y'], title='Panel position (Custom = use Panel X / Panel Y below)')")
    h = re.search(r"@param\.float\('dash_h'[^\n]*\n", s).group(0)
    s = s.replace(h, h + "@param.float('dash_x', default=0.70, min=0.0, max=0.98, step=0.01, title='Panel X for Custom: left edge (0 = chart left, 1 = chart right)')\n"
                         "@param.float('dash_y', default=0.45, min=0.0, max=0.98, step=0.01, title='Panel Y for Custom: top edge (0 = chart top, 1 = chart bottom)')\n")
    rep("dash_h: float, dash_font: int", "dash_h: float, dash_x: float, dash_y: float, dash_font: int", s.count("dash_h: float, dash_font: int"))
    rep("dash_h, dash_font", "dash_h, dash_x, dash_y, dash_font", s.count("dash_h, dash_font"))
    rep("        tb.position = RelativePosition(va.TOP, ha.LEFT, ytop, xr)\n",
        "        if dash_pos == 'Custom X / Y':\n            xr = dash_x\n            ytop = dash_y\n        tb.position = RelativePosition(va.TOP, ha.LEFT, ytop, xr)\n")
    s = re.sub(r"(# BUILD SMC-v8\.5\.4-EXNESS-\w+-)(\d+)", lambda mm: mm.group(1) + str(int(mm.group(2)) + 1), s, count=1)
    ast.parse(s)
    open(p, 'w', encoding='utf-8', newline='\n').write(s)
    print(p, s.split('\n')[1][:45], '| default', d)
