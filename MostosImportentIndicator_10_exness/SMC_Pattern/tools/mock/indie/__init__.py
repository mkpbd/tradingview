"""Minimal mock of the Indie v5 runtime — enough to execute SMC/LQ indicator files offline."""
import math

_CTX = None  # current MainContext (set by the runner)


class _Col:
    def __init__(self, r, g, b, a=1.0):
        self.r, self.g, self.b, self.a = r, g, b, a

    def __call__(self, a):
        return _Col(self.r, self.g, self.b, a)

    def __repr__(self):
        return f'rgba({self.r},{self.g},{self.b},{self.a:.2f})'


Color = _Col


class color:
    TRANSPARENT = _Col(0, 0, 0, 0.0)
    WHITE = _Col(255, 255, 255)
    SILVER = _Col(192, 192, 192)

    @staticmethod
    def rgba(r, g, b, a):
        return _Col(r, g, b, a)


class line_style:
    SOLID = 'solid'
    DOTTED = 'dotted'
    DASHED = 'dashed'


PARAMS = []  # (name, default) in declaration order (decorators apply bottom-up -> we reverse later)


class _Param:
    def _mk(self, kind):
        def deco(name, default=None, **kw):
            if kind == 'str' and 'options' in kw:
                assert default in kw['options'], (name, default)
            PARAMS.append((name, default))
            return lambda f: f
        return deco

    def __getattr__(self, k):
        return self._mk(k)


param = _Param()


def indicator(*a, **k):
    return lambda f: f


class _Plot:
    class Background:
        def __init__(self, c):
            self.c = c

    def background(self, **k):
        return lambda f: f

    def line(self, *a, **k):
        return lambda f: f

    def marker(self, *a, **k):
        return lambda f: f


plot = _Plot()


class Series:
    def __init__(self):
        self.v = []

    def request_size(self, n):
        pass

    def __getitem__(self, k):
        if not isinstance(k, int):
            raise TypeError('series index must be int, got %r' % type(k))
        if k < 0:
            raise IndexError('negative series offset')
        i = len(self.v) - 1 - k
        return self.v[i] if i >= 0 else math.nan


SeriesF = Series


class _Info:
    price_precision = 2
    tick_size = 0.01


class _TF:
    def __init__(self, sec):
        self.sec = sec

    def to_seconds(self):
        return self.sec


class _Chart:
    def __init__(self):
        self.draws = 0
        self.erases = 0

    def draw(self, o):
        # a Table is counted per cell (+1 frame) — worst case for Exness' 100-changes-per-update limit
        rows = getattr(o, 'rows', None)
        if rows is not None:
            self.draws += 1 + sum(len(r.cells) for r in rows)
        else:
            self.draws += 1

    def erase(self, o):
        self.erases += 1


class MainContext:
    def _boot(self, tf_sec):
        self.open, self.high, self.low, self.close, self.time = Series(), Series(), Series(), Series(), Series()
        self.info = _Info()
        self.time_frame = _TF(tf_sec)
        self.chart = _Chart()
        self.bar_index = -1
        self.is_closed_bar = True
        self.is_last_bar = False


# plot.marker outputs (alert proxies, v8.5.7)
class _MS:
    CIRCLE = 'circle'
    CROSS = 'cross'
    LABEL = 'label'
    NONE = 'none'


class _MP:
    ABOVE = 'above'
    BELOW = 'below'
    CENTER = 'center'


class _Marker:
    def __init__(self, value=math.nan, text='', **k):
        self.value = value
        self.text = text


_Plot.Marker = _Marker
_Plot.marker_style = _MS
_Plot.marker_position = _MP
