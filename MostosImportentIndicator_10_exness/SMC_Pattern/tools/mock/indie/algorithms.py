import math
import indie


class _AtrSeries:
    def __init__(self, n):
        self.n = n
        self.vals = []
        self.last_bi = -1
        self.prev_rma = math.nan
        self.trs = []

    def update(self, ctx):
        if ctx.bar_index == self.last_bi:
            return
        self.last_bi = ctx.bar_index
        h, l, pc = ctx.high[0], ctx.low[0], ctx.close[1]
        tr = h - l if math.isnan(pc) else max(h - l, abs(h - pc), abs(l - pc))
        self.trs.append(tr)
        if len(self.trs) < self.n:
            r = math.nan
        elif len(self.trs) == self.n:
            r = sum(self.trs) / self.n
        else:
            r = (self.prev_rma * (self.n - 1) + tr) / self.n
        self.prev_rma = r
        self.vals.append(r)

    def __getitem__(self, k):
        i = len(self.vals) - 1 - k
        return self.vals[i] if i >= 0 else math.nan


class Atr:
    _cache = {}

    @staticmethod
    def new(n):
        ctx = indie._CTX
        cache = ctx.__dict__.setdefault('_atr_cache', {})
        a = cache.get(n)
        if a is None:
            a = cache[n] = _AtrSeries(n)
        a.update(ctx)
        return a


class Ema:
    pass


class Sma:
    pass
