def t_at_y(d, key, y):
    b = d.boxes[key]
    return (y - b["y"]) / b["h"]


def t_at_x(d, key, x):
    b = d.boxes[key]
    return (x - b["x"]) / b["w"]


def hlink(d, left, right, y, **kw):
    """Horizontal link from the right side of `left` to the left side of `right` at height y."""
    return d.link((left, "right", t_at_y(d, left, y)), (right, "left", t_at_y(d, right, y)), **kw)


def vlink(d, top, bottom, x, **kw):
    """Vertical link from the bottom of `top` to the top of `bottom` at x."""
    return d.link((top, "bottom", t_at_x(d, top, x)), (bottom, "top", t_at_x(d, bottom, x)), **kw)
