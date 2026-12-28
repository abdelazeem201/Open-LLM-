"""Liberty boolean expressions: parse, evaluate, minimise."""
import itertools, re

TOKEN = re.compile(r"\s*([A-Za-z_]\w*|[01]|[()!'*&+|^])")

def parse(text):
    """AST: ('v', name) | ('c', 0/1) | ('not', x) | ('and'|'or'|'xor', a, b)."""
    toks, pos = [], 0
    text = text.strip()
    while pos < len(text):
        m = TOKEN.match(text, pos)
        if not m:
            raise ValueError("bad expression: " + text)
        toks.append(m.group(1))
        pos = m.end()
    i = 0
    def peek():
        return toks[i] if i < len(toks) else None
    def take():
        nonlocal i
        i += 1
        return toks[i - 1]
    def or_():
        n = xor_()
        while peek() in ("+", "|"):
            take()
            n = ("or", n, xor_())
        return n
    def xor_():
        n = and_()
        while peek() == "^":
            take()
            n = ("xor", n, and_())
        return n
    def and_():
        n = unary()
        while peek() is not None and peek() not in ("+", "|", "^", ")", "'"):
            if peek() in ("*", "&"):
                take()
            n = ("and", n, unary())
        return n
    def unary():
        t = take()
        if t == "!":
            return ("not", unary())
        if t == "(":
            n = or_()
            take()
        elif t in ("0", "1"):
            n = ("c", int(t))
        else:
            n = ("v", t)
        while peek() == "'":
            take()
            n = ("not", n)
        return n
    tree = or_()
    if i != len(toks):
        raise ValueError("bad expression: " + text)
    return tree

def evaluate(n, env):
    op = n[0]
    if op == "v":
        return env[n[1]]
    if op == "c":
        return n[1]
    if op == "not":
        return 1 - evaluate(n[1], env)
    a, b = evaluate(n[1], env), evaluate(n[2], env)
    return a & b if op == "and" else a | b if op == "or" else a ^ b

def names(n):
    if n[0] == "v":
        return {n[1]}
    return set().union(*[names(x) for x in n[1:] if isinstance(x, tuple)] or [set()])

def table(tree, inputs):
    return [evaluate(tree, dict(zip(inputs, v))) for v in itertools.product((0, 1), repeat=len(inputs))]

def primes(minterms, n):
    """Quine-McCluskey. A cube is a string over '0', '1', '-'."""
    cubes = {format(m, "0%db" % n) for m in minterms}
    result = set()
    while cubes:
        used, nxt = set(), set()
        for a, b in itertools.combinations(sorted(cubes), 2):
            diff = [k for k in range(n) if a[k] != b[k]]
            if len(diff) == 1 and "-" not in (a[diff[0]], b[diff[0]]):
                nxt.add(a[:diff[0]] + "-" + a[diff[0] + 1:])
                used |= {a, b}
        result |= cubes - used
        cubes = nxt
    return result

def cover(minterms, n):
    """Greedy sum-of-products cover, returned as a list of sets of (input index, polarity)."""
    left, cubes, chosen = set(minterms), sorted(primes(minterms, n)), []
    def hits(c):
        return {m for m in left if all(x in ("-", y) for x, y in zip(c, format(m, "0%db" % n)))}
    while left:
        best = max(cubes, key=lambda c: (len(hits(c)), c.count("-")))
        left -= hits(best)
        chosen.append({(k, int(x)) for k, x in enumerate(best) if x != "-"})
    return chosen
