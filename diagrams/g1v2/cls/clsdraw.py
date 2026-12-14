"""Hand-placed UML class diagram renderer (SVG -> 300 dpi PNG).

Units are points, so a figure no wider than 453.5 pt prints at its true font size.
Every box position and every line route is given by hand; check() reports lines that
cross a box, labels that overlap boxes or each other, and line crossings.
"""
import subprocess
from PIL import ImageFont

FONT = "Liberation Sans"
INK = "#2F3B4C"
GREY = "#8A94A6"
FILL = {"class": "#F4F6F9", "enum": "#FFFFFF", "ref": "#FFFFFF"}
HEAD = {"class": "#E2E8F0", "enum": "#EEF1F5", "ref": "#FFFFFF"}
_TTF = {
    False: "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    True: "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
}
_cache = {}
# Subject-area colours, the same as the ERD (DIAGRAM-STANDARD-G1 section 8).
AREAS = [("Users and profiles", "#DDEBF7"), ("Survey design", "#E2EFDA"),
         ("Responses and answers", "#FFF2CC"), ("Quality and sentiment", "#FCE4D6")]
AREA_OF = {"User": 0, "RespondentProfile": 0, "Survey": 1, "TargetingCriteria": 1, "Question": 1,
           "QuestionOption": 1, "Response": 2, "ResponseDraft": 2, "Answer": 2, "AnswerSelection": 2,
           "ResponseQuality": 3, "SentimentAnalysisResult": 3}


def tw(text, size, bold=False):
    key = (size, bold)
    if key not in _cache:
        _cache[key] = ImageFont.truetype(_TTF[bold], int(size * 20))
    return _cache[key].getlength(text) / 20.0


def esc(t):
    lead = len(t) - len(t.lstrip(" "))
    t = "\u00a0" * lead + t[lead:]
    return t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


class Diagram:
    def __init__(self, w, h, name_size=10, member_size=9, label_size=9):
        self.w, self.h = w, h
        self.ns, self.ms, self.ls = name_size, member_size, label_size
        self.boxes = {}
        self.links = []
        self.texts = []  # (x, y, text, anchor, size, bold, colour)
        self.notes = []

    # ---------- boxes ----------
    def box(self, key, x, y, name=None, attrs=None, ops=None, stereo=None, kind="class", w=None, literals=None,
            h=None):
        name = name or key
        pad = 5
        ms, ns = self.ms, self.ns
        head_lines = ([("«%s»" % stereo, ms - 1, False)] if stereo else []) + [(name, ns, kind != "ref")]
        comps = []
        if kind == "enum":
            comps = [literals or []]
        else:
            if attrs is not None:
                comps.append(attrs)
            if ops is not None:
                comps.append(ops)
        widths = [tw(t, s, b) + 2 * pad for t, s, b in head_lines]
        for c in comps:
            widths += [tw(t, ms) + 2 * pad for t in c]
        bw = w or max(widths + [60])
        lh = ms * 1.32
        hh = sum(s * 1.3 for _, s, _ in head_lines) + 6
        heights = [hh] + [max(len(c), 0) * lh + 6 if c else 6 for c in comps]
        if h and len(heights) == 1:
            heights = [h]
        bh = sum(heights)
        self.boxes[key] = dict(x=x, y=y, w=bw, h=bh, head=head_lines, comps=comps, heights=heights,
                               kind=kind, lh=lh, pad=pad)
        return self.boxes[key]

    def anchor(self, key, side, t=0.5):
        b = self.boxes[key]
        x, y, w, h = b["x"], b["y"], b["w"], b["h"]
        if side == "top":
            return (x + w * t, y)
        if side == "bottom":
            return (x + w * t, y + h)
        if side == "left":
            return (x, y + h * t)
        if side == "right":
            return (x + w, y + h * t)
        raise ValueError(side)

    # ---------- links ----------
    def link(self, a, b, via=(), comp=None, mult_a=None, mult_b=None, label=None, dashed=False,
             flip_a=False, flip_b=False, gen=False):
        """a, b: (key, side, t) anchors or (x, y) points; comp: 'a' or 'b' marks the whole (filled diamond).
        label: (text, x, y, anchor) with optional reading arrow in the text (use '▸', '◂', '▴', '▾')."""
        pa = self.anchor(*a) if isinstance(a[0], str) else a
        pb = self.anchor(*b) if isinstance(b[0], str) else b
        pts = [pa] + list(via) + [pb]
        sa = a[1] if isinstance(a[0], str) else None
        sb = b[1] if isinstance(b[0], str) else None
        ends = {a[0] if isinstance(a[0], str) else None, b[0] if isinstance(b[0], str) else None}
        self.links.append(dict(pts=pts, comp=comp, dashed=dashed, ends=ends, gen=gen))
        if mult_a:
            self._mult(pa, sa, mult_a, flip_a, comp == "a")
        if mult_b:
            self._mult(pb, sb, mult_b, flip_b, comp == "b")
        if label:
            text, x, y, anchor = label
            self.texts.append((x, y, text, anchor, self.ls, False, "#111"))
        return pts

    def _mult(self, p, side, text, flip, diamond=False):
        x, y = p
        s = self.ls
        if diamond:  # keep the number clear of the filled diamond
            if side in ("top", "bottom"):
                x += -3 if flip else 3
            else:
                y += 3 if flip else -3
        if side == "top":
            self.texts.append((x - 3 if flip else x + 3, y - 3, text, "end" if flip else "start", s, False, "#111"))
        elif side == "bottom":
            self.texts.append((x - 3 if flip else x + 3, y + s + 1, text, "end" if flip else "start", s, False, "#111"))
        elif side == "left":
            self.texts.append((x - 3, y + s + 1 if flip else y - 3, text, "end", s, False, "#111"))
        elif side == "right":
            self.texts.append((x + 3, y + s + 1 if flip else y - 3, text, "start", s, False, "#111"))

    def legend(self, x, y, areas=(0, 1, 2, 3), cols=1, colw=120):
        """Subject-area colour key: swatch + label, in `cols` columns."""
        for i, a in enumerate(areas):
            cx = x + (i % cols) * colw
            cy = y + (i // cols) * 13
            self.boxes["__sw%d" % a] = dict(x=cx, y=cy, w=10, h=8, kind="swatch", colour=AREAS[a][1], head=[],
                                            comps=[], heights=[8], lh=0, pad=0)
            self.texts.append((cx + 14, cy + 7.5, AREAS[a][0], "start", self.ms, False, "#111"))

    def text(self, x, y, text, anchor="start", size=None, bold=False, colour="#111"):
        self.texts.append((x, y, text, anchor, size or self.ls, bold, colour))

    def note(self, x, y, lines, w=None):
        size = self.ms
        pad = 5
        bw = w or max(tw(t, size) for t in lines) + 2 * pad + 6
        bh = len(lines) * size * 1.3 + 2 * pad
        self.notes.append(dict(x=x, y=y, w=bw, h=bh, lines=lines, size=size, pad=pad))
        self.boxes["__note%d" % len(self.notes)] = dict(x=x, y=y, w=bw, h=bh, kind="note", head=[], comps=[],
                                                       heights=[], lh=0, pad=pad)
        return self.notes[-1]

    # ---------- checks ----------
    def _text_bbox(self, t):
        x, y, text, anchor, size, bold, _ = t
        w = tw(text, size, bold)
        x0 = x if anchor == "start" else (x - w if anchor == "end" else x - w / 2)
        return (x0, y - size * 0.8, x0 + w, y + size * 0.22)

    @staticmethod
    def _seg_rect(p, q, r, inset=0.6):
        (x0, y0), (x1, y1) = p, q
        rx0, ry0, rx1, ry1 = r[0] + inset, r[1] + inset, r[2] - inset, r[3] - inset
        # sample the segment
        n = 60
        for i in range(n + 1):
            x = x0 + (x1 - x0) * i / n
            y = y0 + (y1 - y0) * i / n
            if rx0 < x < rx1 and ry0 < y < ry1:
                return True
        return False

    @staticmethod
    def _overlap(a, b, m=0.5):
        return not (a[2] <= b[0] + m or b[2] <= a[0] + m or a[3] <= b[1] + m or b[3] <= a[1] + m)

    @staticmethod
    def _cross(p1, p2, p3, p4):
        def ccw(a, b, c):
            return (c[1] - a[1]) * (b[0] - a[0]) - (b[1] - a[1]) * (c[0] - a[0])
        d1, d2 = ccw(p3, p4, p1), ccw(p3, p4, p2)
        d3, d4 = ccw(p1, p2, p3), ccw(p1, p2, p4)
        return (d1 * d2 < 0) and (d3 * d4 < 0)

    def check(self):
        bad = []
        rects = {k: (b["x"], b["y"], b["x"] + b["w"], b["y"] + b["h"]) for k, b in self.boxes.items()}
        for i, L in enumerate(self.links):
            for p, q in zip(L["pts"], L["pts"][1:]):
                for k, r in rects.items():
                    if k in L["ends"]:
                        continue
                    if self._seg_rect(p, q, r):
                        bad.append(("line through box", i, k))
        tb = [self._text_bbox(t) for t in self.texts]
        for i, a in enumerate(tb):
            for k, r in rects.items():
                if self._overlap(a, r):
                    bad.append(("text on box", self.texts[i][2], k))
            for j in range(i + 1, len(tb)):
                if self._overlap(a, tb[j]):
                    bad.append(("text on text", self.texts[i][2], self.texts[j][2]))
            for L in self.links:
                for p, q in zip(L["pts"], L["pts"][1:]):
                    if self._seg_rect(p, q, a, inset=0.3):
                        bad.append(("text on line", self.texts[i][2], ""))
                        break
            if a[0] < 0 or a[1] < 0 or a[2] > self.w or a[3] > self.h:
                bad.append(("text outside", self.texts[i][2], ""))
        for k, b in self.boxes.items():
            for c in b.get("comps", []):
                for t in c:
                    ind = 12 if t.startswith("  ") else 0
                    if tw(t.strip(" "), self.ms) + b["pad"] + ind > b["w"] - 2:
                        bad.append(("text overflows box", k, t))
            for t, sz, bold in b.get("head", []):
                if tw(t, sz, bold) > b["w"] - 4:
                    bad.append(("name overflows box", k, t))
        for k, r in rects.items():
            if r[0] < 0 or r[1] < 0 or r[2] > self.w or r[3] > self.h:
                bad.append(("box outside", k, ""))
            for k2, r2 in rects.items():
                if k < k2 and self._overlap(r, r2, 0):
                    bad.append(("box overlap", k, k2))
        segs = [(i, p, q) for i, L in enumerate(self.links) for p, q in zip(L["pts"], L["pts"][1:])]
        for a in range(len(segs)):
            for b in range(a + 1, len(segs)):
                if segs[a][0] != segs[b][0] and self._cross(segs[a][1], segs[a][2], segs[b][1], segs[b][2]):
                    bad.append(("crossing", segs[a][0], segs[b][0]))
        return bad

    # ---------- drawing ----------
    def _diamond(self, p, q):
        import math
        (x0, y0), (x1, y1) = p, q
        L = math.hypot(x1 - x0, y1 - y0) or 1
        ux, uy = (x1 - x0) / L, (y1 - y0) / L
        l, w = 11, 3.6
        tip = (x0, y0)
        mid = (x0 + ux * l / 2, y0 + uy * l / 2)
        back = (x0 + ux * l, y0 + uy * l)
        left = (mid[0] - uy * w, mid[1] + ux * w)
        right = (mid[0] + uy * w, mid[1] - ux * w)
        pts = " ".join("%.1f,%.1f" % pt for pt in (tip, left, back, right))
        return '<polygon points="%s" fill="%s" stroke="%s" stroke-width="0.75"/>' % (pts, INK, INK), back

    def svg(self):
        o = ['<svg xmlns="http://www.w3.org/2000/svg" width="%spt" height="%spt" viewBox="0 0 %s %s" '
             'font-family="%s">' % (self.w, self.h, self.w, self.h, FONT),
             '<rect width="%s" height="%s" fill="white"/>' % (self.w, self.h)]
        for L in self.links:
            pts = list(L["pts"])
            extra = ""
            if L["comp"] == "a":
                d, back = self._diamond(pts[0], pts[1])
                extra = d
                pts[0] = back
            elif L["comp"] == "b":
                d, back = self._diamond(pts[-1], pts[-2])
                extra = d
                pts[-1] = back
            if L.get("gen"):
                import math
                (x1, y1), (x0, y0) = pts[-1], pts[-2]
                Ln = math.hypot(x1 - x0, y1 - y0) or 1
                ux, uy = (x1 - x0) / Ln, (y1 - y0) / Ln
                bx, by = x1 - ux * 10, y1 - uy * 10
                tri = [(x1, y1), (bx - uy * 6, by + ux * 6), (bx + uy * 6, by - ux * 6)]
                extra = '<polygon points="%s" fill="white" stroke="%s" stroke-width="0.8"/>' % (
                    " ".join("%.1f,%.1f" % t for t in tri), INK)
                pts[-1] = (bx, by)
            dash = ' stroke-dasharray="4,3"' if L["dashed"] else ""
            colour = GREY if L["dashed"] else INK
            o.append('<polyline points="%s" fill="none" stroke="%s" stroke-width="0.8"%s/>'
                     % (" ".join("%.1f,%.1f" % p for p in pts), colour, dash))
            if extra:
                o.append(extra)
        for k, b in self.boxes.items():
            if b["kind"] == "note":
                continue
            x, y, w, h = b["x"], b["y"], b["w"], b["h"]
            kind = b["kind"]
            if kind == "swatch":
                o.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="%s" stroke="%s" stroke-width="0.7"/>'
                         % (x, y, w, h, b["colour"], INK))
                continue
            border = GREY if kind == "ref" else INK
            body, head = FILL[kind], HEAD[kind]
            if kind == "class" and k in AREA_OF:
                head = AREAS[AREA_OF[k]][1]
                body = "#FFFFFF" if b["comps"] else head
            o.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="%s" stroke="%s" stroke-width="0.9"/>'
                     % (x, y, w, h, body, border))
            hh = b["heights"][0]
            o.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="%s" stroke="%s" stroke-width="0.9"/>'
                     % (x, y, w, hh, head, border))
            used = sum(sz * 1.3 for _, sz, _ in b["head"])
            cy = y + (hh - used) / 2 + 1
            if len(b["head"]) == 1 and not b["comps"]:
                cy = y + (hh + b["head"][0][1] * 0.7) / 2 - b["head"][0][1] * 1.12
            for text, size, bold in b["head"]:
                cy += size * 1.12
                wt = ' font-weight="bold"' if bold else ""
                o.append('<text x="%.1f" y="%.1f" font-size="%s" text-anchor="middle" fill="#111"%s>%s</text>'
                         % (x + w / 2, cy, size, wt, esc(text)))
                cy += size * 0.18
            yy = y + hh
            for c, ch in zip(b["comps"], b["heights"][1:]):
                o.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="0.7"/>'
                         % (x, yy, x + w, yy, border))
                ty = yy + 3 + self.ms
                for t in c:
                    ind = 12 if t.startswith("  ") else 0
                    o.append('<text x="%.1f" y="%.1f" font-size="%s" fill="#111">%s</text>'
                             % (x + b["pad"] + ind, ty, self.ms, esc(t.strip(" "))))
                    ty += b["lh"]
                yy += ch
        for n in self.notes:
            x, y, w, h = n["x"], n["y"], n["w"], n["h"]
            f = 6
            o.append('<polygon points="%.1f,%.1f %.1f,%.1f %.1f,%.1f %.1f,%.1f %.1f,%.1f" fill="#FFFFFF" '
                     'stroke="%s" stroke-width="0.8"/>' % (x, y, x + w - f, y, x + w, y + f, x + w, y + h, x, y + h, GREY))
            o.append('<polyline points="%.1f,%.1f %.1f,%.1f %.1f,%.1f" fill="none" stroke="%s" stroke-width="0.8"/>'
                     % (x + w - f, y, x + w - f, y + f, x + w, y + f, GREY))
            ty = y + n["pad"] + n["size"]
            for t in n["lines"]:
                o.append('<text x="%.1f" y="%.1f" font-size="%s" fill="#111">%s</text>'
                         % (x + n["pad"], ty, n["size"], esc(t)))
                ty += n["size"] * 1.3
        for x, y, text, anchor, size, bold, colour in self.texts:
            wt = ' font-weight="bold"' if bold else ""
            o.append('<text x="%.1f" y="%.1f" font-size="%s" text-anchor="%s" fill="%s"%s>%s</text>'
                     % (x, y, size, anchor, colour, wt, esc(text)))
        o.append("</svg>")
        return "\n".join(o)

    def save(self, stem):
        bad = self.check()
        open(stem + ".svg", "w").write(self.svg())
        subprocess.run(["rsvg-convert", "-d", "300", "-p", "300", "-f", "png", "-o", stem + ".png", stem + ".svg"],
                       check=True)
        return bad
