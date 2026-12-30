"""Figure 2.1 Development process (Kanban with Agile Modeling), redrawn 15 Dec 2026.

Hand-placed SVG in points (text width 453.5 pt), rendered at 300 dpi with rsvg-convert.
Serif text (Liberation Serif, metric twin of Times New Roman), 8 pt or more, so it prints at
7.95 pt or more at full width. Changes from draft 3's picture: "Iteration 0" reads "Inception
phase" (the report's name for it); "supervisors" reads "supervisor" (D-381 (1)).
"""
import subprocess
from PIL import ImageFont

SERIF = "Liberation Serif"
R = ImageFont.truetype("/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf", 200)
B = ImageFont.truetype("/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf", 200)
INK, NAVY, BLUE, PALE, ORANGE, PEACH, GREY = ("#1F1F1F", "#2F5496", "#6FA0DC", "#EDF2F9",
                                              "#E07B28", "#FCE9DB", "#555555")
W = 453.5
out = []
widths = []


def tw(t, size, bold=False):
    return (B if bold else R).getlength(t) / 200 * size


def text(x, y, t, size=8.5, bold=False, anchor="middle", fill=INK):
    w = tw(t, size, bold)
    x0 = x - w / 2 if anchor == "middle" else x if anchor == "start" else x - w
    widths.append((x0, x0 + w, t))
    t = t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    out.append(f'<text x="{x:.2f}" y="{y:.2f}" font-family="{SERIF}" font-size="{size}" '
               f'font-weight="{"bold" if bold else "normal"}" text-anchor="{anchor}" fill="{fill}">{t}</text>')


def rect(x, y, w, h, fill, stroke, sw=0.8, rx=3):
    out.append(f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" rx="{rx}" '
               f'fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')


def arrow(x1, y, x2):
    out.append(f'<line x1="{x1}" y1="{y}" x2="{x2-4}" y2="{y}" stroke="{GREY}" stroke-width="1"/>')
    out.append(f'<polygon points="{x2},{y} {x2-5},{y-2.5} {x2-5},{y+2.5}" fill="{GREY}"/>')


# title: the Definition of Done, two lines
text(W / 2, 10, "Definition of Done: tests green in CI, reviewed by another member,", 8.5, True)
text(W / 2, 21, "diagrams updated, the item's report section written", 8.5, True)

top, bot = 32, 176
# Inception phase
rect(0.5, top, 80, bot - top, PALE, BLUE, 1.2, 5)
y = top + 13
text(40.5, y, "Inception", 9.5, True); y += 11
text(40.5, y, "phase", 9.5, True); y += 12
for line in ["22 Oct to", "1 Nov 2026", "", "Requirements", "envisioning", "Architecture",
             "envisioning", "Initial domain", "model", "Prototype", "(API + app)", "Product Backlog",
             "(24 issues)"]:
    if line:
        text(40.5, y, line, 8)
    y += 9.0 if line else 3
arrow(83, (top + bot) / 2, 93)

# Kanban board
bx, bw = 94, 296
rect(bx, top, bw, bot - top, "#FFFFFF", "#C6C6C6", 0.8, 0)
cols = [("Backlog", "", 3, ["Ordered by", "MoSCoW"]),
        ("Ready", "", 2, ["Acceptance", "criteria set"]),
        ("In Progress", "WIP 3", 3, ["Model", "storming,", "code + tests"]),
        ("Review", "WIP 2", 2, ["Pull request,", "CI, peer", "review"]),
        ("Done", "", 2, ["Merged into", "develop"]),
        ("Released", "", 1, ["Tagged on", "main every", "2 weeks"])]
cw = (bw - 8) / 6
for i, (h1, h2, cards, cap) in enumerate(cols):
    cx0 = bx + 4 + i * cw
    cxm = cx0 + cw / 2
    rect(cx0 + 1, top + 4, cw - 2, 22, NAVY, NAVY, 0.5, 3)
    if h2:
        text(cxm, top + 13.5, h1, 8, True, fill="#FFFFFF")
        text(cxm, top + 22.5, h2, 8, True, fill="#FFFFFF")
    else:
        text(cxm, top + 18, h1, 8, True, fill="#FFFFFF")
    if i < 5:
        out.append(f'<polygon points="{cx0+cw+1.5},{top+15} {cx0+cw-1.5},{top+12.5} {cx0+cw-1.5},{top+17.5}" '
                   f'fill="{GREY}"/>')
    for k in range(cards):
        rect(cx0 + 5, top + 32 + k * 15, cw - 10, 10, PALE, BLUE, 0.7, 2)
    for k, line in enumerate(cap):
        text(cxm, top + 100 + k * 10, line, 8)
arrow(bx + bw + 3, (top + bot) / 2, bx + bw + 13)

# Release
rx0 = bx + bw + 14
rect(rx0, top + 35, W - rx0 - 0.5, 88, PEACH, ORANGE, 1.2, 5)
rm = (rx0 + W - 0.5) / 2
text(rm, top + 55, "Release", 9.5, True)
for k, line in enumerate(["28 Dec 2026", "to", "10 Jan 2027"]):
    text(rm, top + 74 + k * 11, line, 8)

# notes and the two-weekly box
y = bot + 13
for line in ["Items are pulled in priority order (Must, Should, Could) when the WIP limit allows;",
             "four two-week Increments, 2 Nov to 27 Dec 2026",
             "Agile Modeling: diagrams are drawn when an item is pulled (sequence, activity,",
             "class / ERD, UI)"]:
    text(W / 2, y, line, 8, fill="#404040")
    y += 10.5
rect(70, y + 1, W - 140, 17, PEACH, ORANGE, 1, 4)
text(W / 2, y + 12.6, "Every two weeks: review with the supervisor, release tag, workflow review", 8)
H = y + 20

svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}pt" height="{H:.1f}pt" '
       f'viewBox="0 0 {W} {H:.1f}"><rect width="{W}" height="{H:.1f}" fill="#FFFFFF"/>'
       + "\n".join(out) + "</svg>")
open("fig2-1-process.svg", "w").write(svg)
subprocess.run(["rsvg-convert", "-d", "300", "-p", "300", "-o", "fig2-1-process.png",
                "fig2-1-process.svg"], check=True)
over = [t for x0, x1, t in widths if x0 < 0 or x1 > W]
print(f"{W} x {H:.1f} pt; text outside the width: {over or 'none'}")
