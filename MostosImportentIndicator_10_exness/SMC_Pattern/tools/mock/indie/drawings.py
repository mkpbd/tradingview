class _Obj:
    def __init__(self, *a, **k):
        self.args = a
        for kk, v in k.items():
            setattr(self, kk, v)


class AbsolutePosition:
    def __init__(self, time, price):
        self.time = float(time)
        self.price = float(price)


class RelativePosition(_Obj):
    pass


class LabelAbs(_Obj):
    def __init__(self, text, position, **k):
        super().__init__(**k)
        self.text = text
        self.position = position


class LineSegment(_Obj):
    def __init__(self, point_a, point_b, **k):
        super().__init__(**k)
        self.point_a = point_a
        self.point_b = point_b


class Rectangle(LineSegment):
    pass


class TableCell(_Obj):
    def __init__(self, text, **k):
        super().__init__(**k)
        self.text = text


class TableRow(_Obj):
    def __init__(self, cells):
        self.cells = cells


class Table(_Obj):
    def __init__(self, **k):
        super().__init__(**k)
        self.rows = []

    def clear(self):
        self.rows = []

    def append(self, r):
        self.rows.append(r)


class callout_position:
    TOP_LEFT = 'TL'
    TOP_RIGHT = 'TR'
    BOTTOM_LEFT = 'BL'
    BOTTOM_RIGHT = 'BR'


class vertical_anchor:
    TOP = 'top'
    BOTTOM = 'bottom'


class horizontal_anchor:
    LEFT = 'left'
    RIGHT = 'right'
