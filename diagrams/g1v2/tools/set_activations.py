"""Usage: python set_activations.py <file.puml> ...  (rewrites the files in place)

Rewrite every activate/deactivate of a PlantUML sequence file by the D-267 (1) rule.

Rule: every actor is active for the whole interaction; the client (the actor's boundary,
$CLIENT) stays active from its first message to the end; a synchronous call activates the
callee and its reply (or the caller's next message) ends it; a call to the database and a
self call get a short nested bar; inside break and every branch of alt/par but the last,
a bar opened before the fragment is not ended (the replies are drawn, the bars go on);
a bar opened inside a branch ends at the end of that branch at the latest; the entry
lifeline of a part (the first sender, not an actor or client) is active for the whole part.
"""
import re, sys

PART = re.compile(r'^\s*(actor|participant|database)\s+("[^"]*"|\S+)\s+as\s+(\w+)(.*)$')
MSG = re.compile(r'^\s*(\[|\w+)\s*(-->|->)\s*(\]|\w+)\s*:')
OPEN = re.compile(r'^\s*(alt|opt|loop|break|critical|par|group)\b')
ELSE = re.compile(r'^\s*else\b')
END = re.compile(r'^\s*end\s*$')
GATE_RET = re.compile(r'^\s*\[\s*<--\s*(\w+)\s*:')
ACT = re.compile(r'^\s*(activate|deactivate)\s+\w+\s*$')

def structure(lines):
    """For each fragment-opening or else line index: is the branch that starts there final?"""
    final = {}
    stack = []
    for i, l in enumerate(lines):
        if OPEN.match(l):
            stack.append({"kind": OPEN.match(l).group(1), "branches": [i]})
        elif ELSE.match(l) and stack:
            stack[-1]["branches"].append(i)
        elif END.match(l) and stack:
            f = stack.pop()
            for j, b in enumerate(f["branches"]):
                last = j == len(f["branches"]) - 1
                if f["kind"] == "break":
                    final[b] = False
                elif f["kind"] in ("alt", "par"):
                    final[b] = last
                else:
                    final[b] = True
    return final

DB_BARS = True
IND = ['']
WARN = []

def normalize(text):
    IND[0] = ''
    lines = [l for l in text.splitlines() if not ACT.match(l)]
    kinds, colour = {}, {}
    for l in lines:
        m = PART.match(l)
        if m:
            kinds[m.group(3)] = m.group(1)
            colour[m.group(3)] = m.group(4)
    actors = [n for n, k in kinds.items() if k == "actor"]
    clients = {n for n, c in colour.items() if "$CLIENT" in c}
    dbs = {n for n, k in kinds.items() if k == "database"}
    final = structure(lines)
    out = []
    es = []            # logical execution stack (callees, entries)
    drawn = []         # bars drawn and still open, in order
    persistent = []    # actors and clients, open until the end
    frames = []        # {"snap": es copy, "drawn": len(drawn), "final": bool}
    started = False

    def can_close(name):
        # a bar that existed when a non-final branch began is not ended inside it
        for f in frames:
            if not f["final"] and name in f["protect"]:
                return False
        return True

    def pop_to(name, inclusive):
        """Pop the logical stack down to name; emit deactivate where allowed."""
        if name not in es:
            return
        while es:
            top = es[-1]
            if top == name and not inclusive:
                break
            es.pop()
            if top in drawn and can_close(top):
                out.append(IND[0] + f"deactivate {top}")
                # remove the last occurrence
                k = len(drawn) - 1 - drawn[::-1].index(top)
                drawn.pop(k)
            if top == name:
                break

    def pop_all():
        while es:
            pop_to(es[-1], True)

    entry = None
    for l in lines:
        m = MSG.match(l)
        if m:
            s0 = m.group(1)
            if s0 != "[" and s0 not in actors and s0 not in clients:
                entry = s0
            break

    def start():
        nonlocal started
        if not started:
            for a in actors:
                out.append(f"activate {a}")
                persistent.append(a)
            if entry:
                out.append(f"activate {entry}")
                persistent.append(entry)
            started = True

    def ensure_sender(a):
        if a in actors:
            pop_all(); return
        if a in clients:
            pop_all()
            if a not in persistent:
                out.append(IND[0] + f"activate {a}"); persistent.append(a)
            return
        if a in persistent:
            pop_all(); return
        if a in es:
            pop_to(a, False)
        else:
            WARN.append(f"{a} sends without a call (line {i + 1})")
            out.append(IND[0] + f"activate {a}"); es.append(a); drawn.append(a)

    i = 0
    for i, l in enumerate(lines):
        s = l.strip()
        IND[0] = re.match(r'\s*', l).group(0) if (MSG.match(l) or GATE_RET.match(l)) else IND[0]
        if s.startswith("$legend") or s == "@enduml":
            IND[0] = ""
            if started or es or persistent:
                pop_all_final = True
                while es:
                    top = es.pop()
                    if top in drawn:
                        out.append(IND[0] + f"deactivate {top}"); drawn.remove(top)
                for p in reversed(persistent):
                    out.append(IND[0] + f"deactivate {p}")
                persistent.clear(); started = False
            out.append(l)
            continue
        if OPEN.match(l):
            start()
            out.append(l)
            frames.append({"snap": list(es), "mark": len(drawn), "final": final.get(i, True),
                           "protect": set(es)})
            continue
        if ELSE.match(l) and frames:
            f = frames[-1]
            # close bars opened inside the branch
            while len(drawn) > f["mark"]:
                top = drawn.pop(); out.append(IND[0] + f"deactivate {top}")
                if top in es: es.remove(top)
            es[:] = list(f["snap"])
            # reopen any snapshot bar a final branch closed (cannot happen: else follows non-final)
            out.append(l)
            f["final"] = final.get(i, True)
            f["protect"] = set(es)
            continue
        if END.match(l) and frames:
            f = frames.pop()
            while len(drawn) > f["mark"]:
                top = drawn.pop(); out.append(IND[0] + f"deactivate {top}")
                if top in es: es.remove(top)
            if not f["final"]:
                es[:] = list(f["snap"])
            out.append(l)
            continue
        g = GATE_RET.match(l)
        if g:
            start()
            r = g.group(1)
            if r in es:
                pop_to(r, False)
            out.append(l)
            if r in es:
                pop_to(r, True)
            continue
        m = MSG.match(l)
        if not m:
            out.append(l)
            continue
        start()
        a, arrow, b = m.groups()
        if a == "[":                      # found message from the gate
            out.append(l)
            if arrow == "->" and b not in es:
                out.append(IND[0] + f"activate {b}"); es.append(b); drawn.append(b)
            continue
        if b == "]":
            ensure_sender(a); out.append(l); continue
        if a == "[" or b == "[":
            out.append(l); continue
        if arrow == "-->":                # reply
            if a in es:
                pop_to(a, False)
            out.append(l)
            if a in es:
                pop_to(a, True)
            continue
        # synchronous call
        ensure_sender(a)
        out.append(l)
        if b in dbs and not DB_BARS:
            pass
        elif b == a or b in dbs:
            out.append(IND[0] + f"activate {b}"); out.append(IND[0] + f"deactivate {b}")
        elif b in actors:
            pass
        elif b in clients:
            if b not in persistent:
                out.append(IND[0] + f"activate {b}"); persistent.append(b)
        else:
            out.append(IND[0] + f"activate {b}"); es.append(b); drawn.append(b)
    return "\n".join(out) + "\n"

if __name__ == "__main__":
    for p in sys.argv[1:]:
        t = open(p).read()
        WARN.clear()
        n = normalize(t)
        for w in WARN:
            print(p, "WARN", w)
        if n != t:
            open(p, "w").write(n)
