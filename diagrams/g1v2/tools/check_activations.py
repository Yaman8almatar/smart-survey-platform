"""Check execution specifications (activation bars) against D-267 (1), standard v2 S6.

A1 every actor is activated before the first message and deactivated last (whole interaction).
A2 every synchronous call to another lifeline (not an actor, not an already-active client) is
   followed by `activate <callee>`.
A3 a call to the database or a self call is followed by `activate X` and `deactivate X` (short bar).
A4 every lifeline that sends a call or a reply is active when it sends (actors excepted).
A5 no bar is deactivated when not active; every bar is closed at the end.
Prints one line per file and a last line `ACTIVATIONS PASS: <n> diagrams` or `ACTIVATIONS FAIL: <k> of <n>`.
Usage: python check_activations.py <folder>
"""
import glob, os, re, sys

PART = re.compile(r'^\s*(actor|participant|database)\s+("[^"]*"|\S+)\s+as\s+(\w+)(.*)$')
MSG = re.compile(r'^\s*(\[|\w+)\s*(-->|->)\s*(\]|\w+)\s*:')
GATE_RET = re.compile(r'^\s*\[\s*<--\s*(\w+)\s*:')
ACT = re.compile(r'^\s*(activate|deactivate)\s+(\w+)\s*$')

def check(path):
    lines = open(path, encoding="utf-8").read().splitlines()
    kinds, colour = {}, {}
    for l in lines:
        m = PART.match(l)
        if m:
            kinds[m.group(3)] = m.group(1); colour[m.group(3)] = m.group(4)
    actors = [n for n, k in kinds.items() if k == "actor"]
    clients = {n for n, c in colour.items() if "$CLIENT" in c}
    dbs = {n for n, k in kinds.items() if k == "database"}
    body = [(i + 1, l.strip()) for i, l in enumerate(lines) if l.strip() and not l.strip().startswith(("note", "'"))]
    errs = []
    act = {n: 0 for n in kinds}
    msg_idx = [k for k, (_, s) in enumerate(body) if MSG.match(s) or GATE_RET.match(s)]
    if actors and msg_idx:
        first = msg_idx[0]
        for a in actors:
            if not any(ACT.match(s) and ACT.match(s).groups() == ("activate", a) for _, s in body[:first]):
                errs.append(f"A1 actor {a} not active before the first message")
        acts = [s for _, s in body if ACT.match(s)]
        if acts and acts[-1] != f"deactivate {actors[0]}":
            errs.append(f"A1 actor {actors[0]} is not the last bar to end")
    for k, (ln, s) in enumerate(body):
        m = ACT.match(s)
        if m:
            a, n = m.groups()
            act[n] = act.get(n, 0) + (1 if a == "activate" else -1)
            if act[n] < 0:
                errs.append(f"A5 L{ln} deactivate {n} while inactive"); act[n] = 0
            continue
        g = GATE_RET.match(s)
        if g:
            if act.get(g.group(1), 0) <= 0:
                errs.append(f"A4 L{ln} {g.group(1)} replies while inactive")
            continue
        m = MSG.match(s)
        if not m:
            continue
        a, arrow, b = m.groups()
        if a != "[" and a not in actors and act.get(a, 0) <= 0:
            errs.append(f"A4 L{ln} {a} sends while inactive")
        if a == "[" or arrow != "->" or b == "]" or b in actors:
            if a == "[" and arrow == "->":
                nxt = body[k + 1][1] if k + 1 < len(body) else ""
                if nxt != f"activate {b}":
                    errs.append(f"A2 L{ln} found message to {b} without activation")
            continue
        nxt = body[k + 1][1] if k + 1 < len(body) else ""
        nxt2 = body[k + 2][1] if k + 2 < len(body) else ""
        if b == a or b in dbs:
            if nxt != f"activate {b}" or nxt2 != f"deactivate {b}":
                errs.append(f"A3 L{ln} {'self call' if b == a else 'database call'} without a short bar")
        elif b in clients and act.get(b, 0) > 0:
            pass
        elif nxt != f"activate {b}":
            errs.append(f"A2 L{ln} call to {b} without activation")
    for n, c in act.items():
        if c != 0:
            errs.append(f"A5 {n} left with {c} open bar(s)")
    return errs

if __name__ == "__main__":
    files = sorted(glob.glob(os.path.join(sys.argv[1], "*.puml")))
    bad = 0
    for p in files:
        e = check(p)
        print(("PASS  " if not e else "FAIL  ") + os.path.basename(p))
        for x in e[:8]:
            print("      " + x)
        bad += bool(e)
    print(f"ACTIVATIONS PASS: {len(files)} diagrams" if not bad else f"ACTIVATIONS FAIL: {bad} of {len(files)}")
