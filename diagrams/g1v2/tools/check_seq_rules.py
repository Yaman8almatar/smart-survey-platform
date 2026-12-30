"""Structural check of the design-level sequence diagrams against DIAGRAM-STANDARD-G1 v2.

Usage: python check_seq_rules.py <folder with .puml files>
Checks each *.puml except head.iuml:
  S1  no lifeline head names two participants (no ',' ' and ' '/' in a participant name);
  S3  lifeline order: actor, client, presentation, business, data source, ORM, database, external,
      read from the colour variables of head.iuml ($CLIENT ... $DB);
  S4  every message into PostgreSQL comes from the Django ORM lifeline; a diagram with PostgreSQL
      has the ORM lifeline;
  S7  no PlantUML 'group' fragment;
  S8  a frame line 'mainframe **sd** ...';
  S9  'autonumber' is set (here or in head.iuml);
  size: at most 9 lifelines and 40 arrows (a warning above 7 lifelines or 30 arrows).
The last line is "RULES PASS: n diagrams" or "RULES FAIL: k of n diagrams".
"""
import re
import sys
from pathlib import Path

ORDER = {"actor": 0, "$CLIENT": 1, "$VIEW": 2, "$SERVICE": 3, "$REPO": 4, "$ORM": 5, "$DB": 6, "$EXT": 7}
HEAD = re.compile(r'^\s*(actor|participant|database|boundary|control|entity|collections|queue)\s+'
                  r'("([^"]*)"|(\S+))(?:\s+as\s+(\S+))?(?:\s+(\$\w+))?')
ARROW = re.compile(r'^\s*(\[?[\w\]]*)\s*(-+>>?|<-+|-+\\\\|\.+>)\s*([\w\[]+)')


def check(path, head_has_autonumber):
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    problems, warnings = [], []
    heads = []
    for ln in lines:
        m = HEAD.match(ln)
        if not m:
            continue
        kind, display, alias, colour = m.group(1), m.group(3) or m.group(4), m.group(5), m.group(6)
        alias = alias or (m.group(4) or display)
        rank = 0 if kind == "actor" else ORDER.get(colour, None)
        if kind != "actor" and rank is None:
            problems.append(f"S3 lifeline '{display}' has no layer colour variable")
        name = display.replace("\\n", "")
        if re.search(r",| and |/", name):
            problems.append(f"S1 lifeline '{display}' names more than one participant")
        heads.append((alias, display, rank, kind))
    ranks = [r for _, _, r, _ in heads if r is not None]
    if ranks != sorted(ranks):
        problems.append("S3 lifelines are not in tier order: " + ", ".join(d for _, d, _, _ in heads))
    db = [a for a, d, r, k in heads if r == 6]
    orm = [a for a, d, r, k in heads if r == 5]
    if db and not orm:
        problems.append("S4 PostgreSQL without a Django ORM lifeline")
    arrows = 0
    for ln in lines:
        m = ARROW.match(ln)
        if not m:
            continue
        arrows += 1
        src, arrow, dst = m.group(1), m.group(2), m.group(3)
        if arrow.startswith("<"):
            src, dst = dst, src
        if dst in db and src not in orm:
            problems.append(f"S4 message into PostgreSQL from '{src}', not from the ORM")
    if re.search(r"^\s*group\b", text, re.M):
        problems.append("S7 PlantUML 'group' used")
    if not re.search(r"^\s*mainframe\s+\*\*sd\*\*\s+\S", text, re.M):
        problems.append("S8 no 'mainframe **sd** <name>' frame")
    if not head_has_autonumber and "autonumber" not in text:
        problems.append("S9 no autonumber")
    if len(heads) > 9 or arrows > 40:
        problems.append(f"size {len(heads)} lifelines, {arrows} arrows (max 9 and 40)")
    elif len(heads) > 7 or arrows > 30:
        warnings.append(f"size {len(heads)} lifelines, {arrows} arrows")
    return problems, warnings


def main(folder):
    folder = Path(folder)
    head = folder / "head.iuml"
    head_auto = head.exists() and "autonumber" in head.read_text(encoding="utf-8")
    files = sorted(p for p in folder.glob("*.puml"))
    failed = 0
    for p in files:
        problems, warnings = check(p, head_auto)
        status = "FAIL" if problems else "PASS"
        failed += 1 if problems else 0
        print(f"{status}  {p.name}" + ("" if not warnings else "  (warning: " + "; ".join(warnings) + ")"))
        for pr in problems:
            print(f"      - {pr}")
    if not files:
        print("RULES FAIL: no .puml found")
        return 1
    print(f"RULES PASS: {len(files)} diagrams" if not failed else f"RULES FAIL: {failed} of {len(files)} diagrams")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "."))
