"""Draw the Chen ERD from Graphviz's layout (DIAGRAM-STANDARD-G1 E1 to E4, colours section 8).

Usage: python3 erd_render.py erd-overview.dot erd-overview
Graphviz dot places the nodes and routes the edges (splines=ortho); this script draws them:
entity types as rectangles, relationship types as diamonds (line ends clipped to the
diamond's outline), total participation as a double line, the cardinality ratio (1, N, M)
beside each line next to its diamond (Elmasri and Navathe), and the legend. It writes
<name>.svg and <name>.png (rsvg-convert, 300 dpi) and prints a check of the labels.
"""
import json
import subprocess
import sys

from PIL import ImageFont

FONT = "Liberation Sans"
INK = "#2F3B4C"
AREAS = [("Users and profiles", "#DDEBF7"), ("Survey design", "#E2EFDA"),
         ("Responses and answers", "#FFF2CC"), ("Quality and sentiment", "#FCE4D6")]
SIZE = 9.0
GAP = 1.3  # half distance between the two lines of a double line
TTF = ImageFont.truetype("/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf", 180)


def tw(text, size=SIZE):
    return TTF.getlength(text) / 20.0 * size / 9.0


def esc(t):
    return t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def main(dot_file, name):
    layout = json.loads(subprocess.run(["dot", "-Tjson0", dot_file], check=True,
                                       capture_output=True, text=True).stdout)
    bb = [float(v) for v in layout["bb"].split(",")]
    H = bb[3]
    nodes = {}
    for n in layout["objects"]:
        if "pos" not in n:
            continue
        x, y = (float(v) for v in n["pos"].split(","))
        nodes[n["_gvid"]] = dict(name=n["name"], x=x, y=H - y, w=float(n["width"]) * 72,
                                 h=float(n["height"]) * 72, shape=n.get("shape", "box"),
                                 label=n.get("label", n["name"]).replace("\\N", n["name"]),
                                 area=n.get("area"))
    out = []
    pad = 6
    W, HH = bb[2] + 2 * pad, H + 2 * pad
    out.append(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W:.1f}pt" height="{HH:.1f}pt" '
               f'viewBox="{-pad} {-pad} {W:.1f} {HH:.1f}">')
    out.append(f'<rect x="{-pad}" y="{-pad}" width="{W:.1f}" height="{HH:.1f}" fill="#FFFFFF"/>')
    labels = []
    segs_all = []
    for e in layout["edges"]:
        pts = [tuple(float(v) for v in p.split(",")) for p in e["pos"].split()]
        poly = [(x, H - y) for x, y in pts[::3]]
        t, h = nodes[e["tail"]], nodes[e["head"]]
        # clip the end that touches a diamond to the diamond's outline
        for end, node in ((0, t), (-1, h)):
            if node["shape"] != "diamond":
                continue
            a, b = node["w"] / 2, node["h"] / 2
            px, py = poly[end]
            qx, qy = poly[1] if end == 0 else poly[-2]
            if abs(px - qx) < 0.01:  # vertical end segment
                dx = abs(px - node["x"])
                dy = b * (1 - min(dx / a, 1))
                py = node["y"] - dy if qy < node["y"] else node["y"] + dy
            else:  # horizontal
                dy = abs(py - node["y"])
                dx = a * (1 - min(dy / b, 1))
                px = node["x"] - dx if qx < node["x"] else node["x"] + dx
            poly[end] = (px, py)
        segs_all.append(poly)
        d = " ".join(f"{x:.2f},{y:.2f}" for x, y in poly)
        if e.get("total") == "1":
            for off in (-GAP, GAP):
                out.append(f'<polyline points="{offset(poly, off)}" fill="none" stroke="{INK}" '
                           f'stroke-width="0.7"/>')
        else:
            out.append(f'<polyline points="{d}" fill="none" stroke="{INK}" stroke-width="0.7"/>')
        # cardinality beside the line, next to the diamond
        dia_end = 0 if t["shape"] == "diamond" else -1
        p0 = poly[dia_end]
        p1 = poly[1] if dia_end == 0 else poly[-2]
        labels.append((e["card"], p0, p1, e.get("total") == "1"))
    for n in nodes.values():
        x, y, w, h = n["x"], n["y"], n["w"], n["h"]
        if n["name"] == "legend":
            out.extend(legend(x - w / 2, y - h / 2))
            continue
        lines = n["label"].split("\\n")
        if n["shape"] == "diamond":
            out.append(f'<polygon points="{x-w/2:.2f},{y:.2f} {x:.2f},{y-h/2:.2f} {x+w/2:.2f},{y:.2f} '
                       f'{x:.2f},{y+h/2:.2f}" fill="#FFFFFF" stroke="{INK}" stroke-width="0.8"/>')
        else:
            fill = AREAS[int(n["area"])][1]
            out.append(f'<rect x="{x-w/2:.2f}" y="{y-h/2:.2f}" width="{w:.2f}" height="{h:.2f}" '
                       f'fill="{fill}" stroke="{INK}" stroke-width="0.8"/>')
        y0 = y - (len(lines) - 1) * SIZE * 1.15 / 2 + SIZE * 0.35
        for i, line in enumerate(lines):
            out.append(f'<text x="{x:.2f}" y="{y0 + i*SIZE*1.15:.2f}" font-family="{FONT}" '
                       f'font-size="{SIZE}" text-anchor="middle" fill="#000000">{esc(line)}</text>')
    problems = 0
    boxes = [(n["x"] - n["w"] / 2, n["y"] - n["h"] / 2, n["x"] + n["w"] / 2, n["y"] + n["h"] / 2)
             for n in nodes.values()]
    placed = []
    for card, p0, p1, total in labels:
        best = None
        for along in (9, 13, 17):
            for side in (1, -1):
                lx, ly, anchor = place(p0, p1, along, side, total)
                r = text_rect(card, lx, ly, anchor)
                score = hits(r, boxes, segs_all, placed)
                if best is None or score < best[0]:
                    best = (score, lx, ly, anchor, r)
                if score == 0:
                    break
            if best[0] == 0:
                break
        score, lx, ly, anchor, r = best
        problems += 1 if score else 0
        placed.append(r)
        out.append(f'<text x="{lx:.2f}" y="{ly:.2f}" font-family="{FONT}" font-size="{SIZE}" '
                   f'text-anchor="{anchor}" fill="#000000">{card}</text>')
    out.append("</svg>")
    open(f"{name}.svg", "w").write("\n".join(out))
    subprocess.run(["rsvg-convert", "-d", "300", "-p", "300", "-o", f"{name}.png", f"{name}.svg"],
                   check=True)
    print(f"{name}: {len(nodes)-1} nodes, {len(layout['edges'])} lines, "
          f"{W:.0f} x {HH:.0f} pt; label problems: {problems}")


def offset(poly, d):
    """Offset an axis-aligned polyline by d (left of travel positive)."""
    res = []
    for i, (x, y) in enumerate(poly):
        ox = oy = 0.0
        for j in (i - 1, i):
            if 0 <= j < len(poly) - 1:
                (ax, ay), (bx, by) = poly[j], poly[j + 1]
                L = ((bx - ax) ** 2 + (by - ay) ** 2) ** 0.5 or 1
                nx, ny = -(by - ay) / L, (bx - ax) / L
                if abs(nx) > abs(ox):
                    ox = nx
                if abs(ny) > abs(oy):
                    oy = ny
        # sign: use the normals' direction
        sx = sy = 0
        for j in (i - 1, i):
            if 0 <= j < len(poly) - 1:
                (ax, ay), (bx, by) = poly[j], poly[j + 1]
                L = ((bx - ax) ** 2 + (by - ay) ** 2) ** 0.5 or 1
                sx += -(by - ay) / L
                sy += (bx - ax) / L
        ox = d * (1 if sx > 0 else -1 if sx < 0 else 0)
        oy = d * (1 if sy > 0 else -1 if sy < 0 else 0)
        res.append((x + ox, y + oy))
    return " ".join(f"{x:.2f},{y:.2f}" for x, y in res)


def place(p0, p1, along, side, total):
    (x0, y0), (x1, y1) = p0, p1
    L = ((x1 - x0) ** 2 + (y1 - y0) ** 2) ** 0.5 or 1
    ux, uy = (x1 - x0) / L, (y1 - y0) / L
    cx, cy = x0 + ux * along, y0 + uy * along
    off = 3.5 + (GAP if total else 0)
    if abs(ux) < 0.5:  # vertical line: label left or right
        anchor = "start" if side > 0 else "end"
        return cx + side * off, cy + SIZE * 0.35, anchor
    return cx, cy - off if side > 0 else cy + off + SIZE * 0.7, "middle"


def text_rect(t, x, y, anchor):
    w = tw(t)
    x0 = x if anchor == "start" else x - w if anchor == "end" else x - w / 2
    return (x0, y - SIZE * 0.75, x0 + w, y + SIZE * 0.2)


def hits(r, boxes, segs, placed):
    n = 0
    for b in boxes + placed:
        if r[0] < b[2] and r[2] > b[0] and r[1] < b[3] and r[3] > b[1]:
            n += 1
    for poly in segs:
        for (ax, ay), (bx, by) in zip(poly, poly[1:]):
            lo_x, hi_x, lo_y, hi_y = min(ax, bx) - 1, max(ax, bx) + 1, min(ay, by) - 1, max(ay, by) + 1
            if r[0] < hi_x and r[2] > lo_x and r[1] < hi_y and r[3] > lo_y:
                n += 1
    return n


def legend(x, y):
    out = []
    ly = y + 2
    for label, colour in AREAS:
        out.append(f'<rect x="{x:.2f}" y="{ly:.2f}" width="12" height="9" fill="{colour}" '
                   f'stroke="{INK}" stroke-width="0.5"/>')
        out.append(f'<text x="{x+16:.2f}" y="{ly+7.5:.2f}" font-family="{FONT}" font-size="{SIZE}" '
                   f'fill="#000000">{esc(label)}</text>')
        ly += 12.5
    for off in (-GAP, GAP):
        out.append(f'<line x1="{x:.2f}" y1="{ly+4+off:.2f}" x2="{x+12:.2f}" y2="{ly+4+off:.2f}" '
                   f'stroke="{INK}" stroke-width="0.7"/>')
    out.append(f'<text x="{x+16:.2f}" y="{ly+7.5:.2f}" font-family="{FONT}" font-size="{SIZE}" '
               f'fill="#000000">Total participation</text>')
    ly += 12.5
    out.append(f'<text x="{x:.2f}" y="{ly+7.5:.2f}" font-family="{FONT}" font-size="{SIZE}" '
               f'fill="#000000">1, N, M  Cardinality ratio</text>')
    return out


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
