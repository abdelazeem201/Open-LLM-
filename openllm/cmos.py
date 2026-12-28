"""Static CMOS transistor netlists: generate, parse and prove at switch level.

A device is (type 'n'|'p', drain, gate, source). Transmission gates and
pass-transistor logic are rejected: they need SPICE-based proof, not this one.
"""
import itertools
from collections import Counter
from . import boolean

VDD, VSS, OUT = "VDD", "VSS", "Y"

def factor(cubes):
    """SOP -> factored series/parallel tree. Leaves are (input index, polarity)."""
    if len(cubes) == 1:
        lits = sorted(cubes[0])
        return lits[0] if len(lits) == 1 else ["and"] + lits
    lit, n = Counter(l for c in cubes for l in c).most_common(1)[0]
    if n < 2:
        return ["or"] + [factor([c]) for c in cubes]
    with_, without = [c - {lit} for c in cubes if lit in c], [c for c in cubes if lit not in c]
    inner = lit if set() in with_ else ["and", lit, factor(with_)]
    return inner if not without else ["or", inner, factor(without)]

def build(tt, inputs, inverted_output):
    """Netlist for truth table tt. inverted_output=False adds an output inverter."""
    n = len(inputs)
    node = OUT if inverted_output else "yb"
    want_pdn = 0 if inverted_output else 1      # value of tt for which `node` must be low
    pdn_minterms = [m for m, v in enumerate(tt) if v == want_pdn]
    if not pdn_minterms or len(pdn_minterms) == len(tt):
        raise ValueError("constant function")
    tree = factor(boolean.cover(pdn_minterms, n))
    devs, count, negs = [], itertools.count(1), set()
    def gate(lit):
        k, pol = lit
        if pol:
            return inputs[k]
        negs.add(inputs[k])
        return inputs[k] + "_n"
    def net(t, top, bot, series_op, kind):
        if isinstance(t, tuple):
            devs.append((kind, top, gate(t), bot))
        elif t[0] == series_op:
            a = top
            for k, child in enumerate(t[1:]):
                b = bot if k == len(t) - 2 else "%s%d" % (kind, next(count))
                net(child, a, b, series_op, kind)
                a = b
        else:
            for child in t[1:]:
                net(child, top, bot, series_op, kind)
    net(tree, node, VSS, "and", "n")
    net(tree, node, VDD, "or", "p")           # dual network
    def inverter(a, y):
        devs.extend([("p", y, a, VDD), ("n", y, a, VSS)])
    for x in sorted(negs):
        inverter(x, x + "_n")
    if not inverted_output:
        inverter("yb", OUT)
    return devs

def synthesize(tt, inputs):
    """Fewest-transistor candidate of the two output polarities."""
    return min((build(tt, inputs, p) for p in (True, False)), key=len)

def _reach(devs, kind, rail, values):
    seen, stack = {rail}, [rail]
    while stack:
        x = stack.pop()
        for k, d, g, s in devs:
            if k != kind or values.get(g) != (1 if kind == "n" else 0):
                continue
            for a, b in ((d, s), (s, d)):
                if a == x and b not in seen and b not in (VDD, VSS):
                    seen.add(b)
                    stack.append(b)
    return seen - {rail}

def prove(devs, inputs, tt):
    """Exhaustive check. Returns None when correct, else a description of the failure."""
    gates = {d[2] for d in devs}
    for row, vec in enumerate(itertools.product((0, 1), repeat=len(inputs))):
        values = dict(zip(inputs, vec))
        values.update({VDD: 1, VSS: 0})
        for _ in range(len(devs) + 1):
            low, high = _reach(devs, "n", VSS, values), _reach(devs, "p", VDD, values)
            if low & high:
                return "short at %s for inputs %s" % (sorted(low & high), vec)
            new = {**{x: 0 for x in low}, **{x: 1 for x in high}}
            if all(values.get(k) == v for k, v in new.items()):
                break
            values.update({k: v for k, v in new.items() if k not in inputs})
        floating = [g for g in gates | {OUT} if g not in values]
        if floating:
            return "floating %s for inputs %s" % (sorted(floating), vec)
        if values[OUT] != tt[row]:
            return "wrong output for inputs %s" % (vec,)
    return None

def to_spice(name, inputs, devs, nmos="nch", pmos="pch", wn=0.2, wp=0.3, l=0.03):
    lines = [".subckt %s %s %s VDD VSS" % (name, " ".join(inputs), OUT)]
    for i, (k, d, g, s) in enumerate(devs):
        model, bulk, w = (nmos, VSS, wn) if k == "n" else (pmos, VDD, wp)
        lines.append("M%d %s %s %s %s %s W=%gu L=%gu" % (i, d, g, s, bulk, model, w, l))
    return "\n".join(lines + [".ends %s" % name]) + "\n"

def from_spice(text, nmos="nch", pmos="pch"):
    devs = []
    for line in text.splitlines():
        f = line.split()
        if f and f[0][0] in "Mm" and len(f) >= 6:
            kind = {nmos: "n", pmos: "p"}.get(f[5])
            if not kind:
                raise ValueError("unknown model " + f[5])
            devs.append((kind, f[1], f[2], f[3]))
    if not devs:
        raise ValueError("no transistors found")
    return devs
