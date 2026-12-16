"""Page-fit check for the thesis figures (D-264 (3), DIAGRAM-STANDARD-G1 v2).

Usage: python check_pages.py <folder> [<folder> ...]
A PNG at 300 dpi is placed on a 453.5 x 666 pt text area; its printed font is
drawn font x min(1, 453.5 / width pt, 666 / height pt). PlantUML figures (seq, act, state)
are drawn at 11 pt; the hand-placed use case and class figures and the Chen ERD at 9 pt
(8.5 pt for cls-classes); the process figure of Chapter 2 (fig/) at 8 pt. A figure passes
at 7.95 pt or more. The last line is
"ALL PASS: n figures" or "FAIL: k of n figures".
"""
import struct
import sys
from pathlib import Path

LIMIT = 7.95
WIDTH_PT, HEIGHT_PT, DPI = 453.5, 666.0, 300.0


def png_size(path):
    with open(path, "rb") as f:
        head = f.read(24)
    if head[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError(f"{path} is not a PNG")
    return struct.unpack(">II", head[16:24])


def drawn_font(path):
    name = path.name
    if name.startswith("cls-classes"):
        return 8.5
    if name.startswith(("cls-", "uc-", "erd-")):
        return 9.0
    if name.startswith("fig"):
        return 8.0
    return 11.0


def main(folders):
    total = failed = 0
    for folder in folders:
        for png in sorted(Path(folder).glob("*.png")):
            w, h = png_size(png)
            wpt, hpt = w / DPI * 72, h / DPI * 72
            printed = drawn_font(png) * min(1.0, WIDTH_PT / wpt, HEIGHT_PT / hpt)
            ok = printed >= LIMIT
            total += 1
            failed += 0 if ok else 1
            print(f"{'PASS' if ok else 'FAIL'}  {printed:5.2f} pt  {png}  ({round(wpt)} x {round(hpt)} pt)")
    if total == 0:
        print("FAIL: no PNG found")
        return 1
    print(f"ALL PASS: {total} figures" if failed == 0 else f"FAIL: {failed} of {total} figures")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:] or ["."]))
