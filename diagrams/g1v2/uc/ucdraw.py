"""Hand-placed UML use case diagrams (UML 2.5.1 notation) as SVG, then PNG at 300 dpi.

Coordinates are in points: the report's text width is 16 cm = 453.5 pt, so a figure drawn 454 pt wide prints at
its own font size. Use cases of one actor sit on an arc around that actor (a fan), so no association line crosses
another use case; check() proves it for every figure.
"""
import math
import subprocess
import sys

FONT = "Liberation Sans"
INK = "#2F3B4C"
FILL = "#F4F6F9"


class Fig:
    def __init__(self, w, h, title="Smart Survey Platform"):
        self.w, self.h, self.title = w, h, title
        self.actors, self.ucs, self.links, self.box = {}, {}, [], None

    def actor(self, key, x, y, label):
        self.actors[key] = (x, y, label)

    def uc(self, key, x, y, lines, rx, ry):
        self.ucs[key] = (x, y, lines, rx, ry)

    def link(self, a, u, side="auto"):
        self.links.append((a, u))

    def set_box(self, x0, y0, x1, y1):
        self.box = (x0, y0, x1, y1)

    # ---------- geometry ----------
    def actor_anchor(self, a, toward):
        x, y, _ = self.actors[a]
        # line starts at the hand height of the figure, on the side facing the use case
        dx = 7 if toward[0] > x else -7
        return (x + dx, y - 2)

    @staticmethod
    def ellipse_hit(cx, cy, rx, ry, px, py):
        """Point where the segment from (px, py) to the centre crosses the ellipse."""
        dx, dy = px - cx, py - cy
        t = 1.0 / math.sqrt((dx / rx) ** 2 + (dy / ry) ** 2)
        return (cx + dx * t, cy + dy * t)

    def segment(self, a, u):
        cx, cy, _, rx, ry = self.ucs[u]
        p0 = self.actor_anchor(a, (cx, cy))
        p1 = self.ellipse_hit(cx, cy, rx, ry, *p0)
        return p0, p1

    def check(self):
        bad = []
        for a, u in self.links:
            (x0, y0), (x1, y1) = self.segment(a, u)
            for k, (cx, cy, _, rx, ry) in self.ucs.items():
                if k == u:
                    continue
                for i in range(1, 400):
                    t = i / 400
                    x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
                    if ((x - cx) / (rx + 2)) ** 2 + ((y - cy) / (ry + 2)) ** 2 < 1:
                        bad.append((a, u, k))
                        break
        keys = list(self.ucs)
        for i, k1 in enumerate(keys):
            for k2 in keys[i + 1:]:
                x1, y1, _, a1, b1 = self.ucs[k1]
                x2, y2, _, a2, b2 = self.ucs[k2]
                if abs(x1 - x2) < a1 + a2 + 2 and abs(y1 - y2) < b1 + b2 + 2:
                    # rough box test, then sample the first ellipse's rim against the second
                    for j in range(72):
                        th = j * math.pi / 36
                        px, py = x1 + a1 * math.cos(th), y1 + b1 * math.sin(th)
                        if ((px - x2) / (a2 + 3)) ** 2 + ((py - y2) / (b2 + 3)) ** 2 < 1:
                            bad.append(("overlap", k1, k2))
                            break
        if self.box:
            bx0, by0, bx1, by1 = self.box
            for k, (cx, cy, _, rx, ry) in self.ucs.items():
                if cx - rx < bx0 + 4 or cx + rx > bx1 - 4 or cy - ry < by0 + 18 or cy + ry > by1 - 4:
                    bad.append(("outside box", k, ""))
        return bad

    # ---------- drawing ----------
    def svg(self, font=8.5):
        o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}pt" height="{self.h}pt" '
             f'viewBox="0 0 {self.w} {self.h}" font-family="{FONT}">',
             f'<rect width="{self.w}" height="{self.h}" fill="white"/>']
        if self.box:
            x0, y0, x1, y1 = self.box
            o.append(f'<rect x="{x0}" y="{y0}" width="{x1 - x0}" height="{y1 - y0}" fill="none" stroke="{INK}" '
                     f'stroke-width="0.9"/>')
            o.append(f'<text x="{(x0 + x1) / 2}" y="{y0 + 12.5}" font-size="{font + 0.5}" font-weight="bold" '
                     f'text-anchor="middle" fill="{INK}">{self.title}</text>')
        for a, u in self.links:
            (x0, y0), (x1, y1) = self.segment(a, u)
            o.append(f'<line x1="{x0:.1f}" y1="{y0:.1f}" x2="{x1:.1f}" y2="{y1:.1f}" stroke="{INK}" '
                     f'stroke-width="0.75"/>')
        for k, (cx, cy, lines, rx, ry) in self.ucs.items():
            o.append(f'<ellipse cx="{cx:.1f}" cy="{cy:.1f}" rx="{rx}" ry="{ry}" fill="{FILL}" stroke="{INK}" '
                     f'stroke-width="0.85"/>')
            lh = font * 1.18
            top = cy - (len(lines) - 1) * lh / 2 + font * 0.35
            for i, line in enumerate(lines):
                weight = ' font-weight="bold"' if i == 0 and line.startswith("UC-") and len(lines) > 1 else ""
                o.append(f'<text x="{cx:.1f}" y="{top + i * lh:.1f}" font-size="{font}" text-anchor="middle" '
                         f'fill="#111"{weight}>{esc(line)}</text>')
        for k, (x, y, label) in self.actors.items():
            o.append(stick(x, y))
            for i, part in enumerate(label.split("\n")):
                o.append(f'<text x="{x}" y="{y + 27 + i * (font * 1.15)}" font-size="{font}" text-anchor="middle" '
                         f'fill="#111">{esc(part)}</text>')
        o.append("</svg>")
        return "\n".join(o)

    def save(self, stem, font=8.5):
        bad = self.check()
        open(stem + ".svg", "w").write(self.svg(font))
        subprocess.run(["rsvg-convert", "-d", "300", "-p", "300", "-f", "png", "-o", stem + ".png", stem + ".svg"],
                       check=True)
        return bad


def stick(x, y):
    s = INK
    return (f'<g stroke="{s}" stroke-width="0.9" fill="none">'
            f'<circle cx="{x}" cy="{y - 13}" r="4.2" fill="white"/>'
            f'<line x1="{x}" y1="{y - 8.8}" x2="{x}" y2="{y + 5}"/>'
            f'<line x1="{x - 8}" y1="{y - 3}" x2="{x + 8}" y2="{y - 3}"/>'
            f'<line x1="{x}" y1="{y + 5}" x2="{x - 6.5}" y2="{y + 16}"/>'
            f'<line x1="{x}" y1="{y + 5}" x2="{x + 6.5}" y2="{y + 16}"/></g>')


def esc(t):
    return t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def fan(fig, actor, keys_lines, ax, ay, rx, ry, deg, side, erx, ery):
    """Place use cases on an elliptic arc around the actor; side +1 opens right, -1 opens left."""
    n = len(keys_lines)
    for i, (k, lines) in enumerate(keys_lines):
        th = math.radians(-deg + (2 * deg) * (i / (n - 1) if n > 1 else 0.5))
        x = ax + side * rx * math.cos(th)
        y = ay + ry * math.sin(th)
        fig.uc(k, x, y, lines, erx, ery)
        fig.link(actor, k)


def fan_y(fig, actor, items, ax, ay, ys, rx, curve, side, erx, ery):
    """Use cases at the given heights; x follows an ellipse around the actor (curve = its vertical half-axis)."""
    for (k, lines), y in zip(items, ys):
        x = ax + side * rx * math.sqrt(max(0.0, 1 - ((y - ay) / curve) ** 2))
        fig.uc(k, x, y, lines, erx, ery)
        fig.link(actor, k)


def wrap(code, name, width):
    words, lines, cur = name.split(), [], ""
    for w in words:
        if cur and len(cur) + 1 + len(w) > width:
            lines.append(cur)
            cur = w
        else:
            cur = (cur + " " + w).strip()
    lines.append(cur)
    return [code] + lines


def fan_reach(fig, actor, items, ax, ay, ys, near, far, side, erx, ery):
    """Outermost use case centred `near` from the actor, the one level with it `far`; an ellipse in between."""
    dmax = max(abs(y - ay) for y in ys) or 1.0
    ratio = min(0.999, near / far)
    curve = dmax / math.sqrt(1 - ratio ** 2)
    fan_y(fig, actor, items, ax, ay, ys, far, curve, side, erx, ery)
