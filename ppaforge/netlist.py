"""Replace mined clusters with merged cells in a flat gate-level netlist."""
import re
from miner.mine_clusters import CONN, INST, norm, strip_comments

def rewrite(text, patterns):
    """patterns: [{'cell': name, 'copies': [...]}] in priority order. Returns (netlist, counts)."""
    stmts = strip_comments(text).split(";")
    where, raw = {}, {}
    for i, s in enumerate(stmts):
        s = re.sub(r"^\s*(endmodule\s*)+", "", s)
        m = INST.match(s)
        if m:
            where[norm(m.group(2))] = i
            for _, net in CONN.findall(m.group(3)):
                raw[norm(net)] = net + (" " if net.startswith("\\") else "")
    used, added, counts = set(), [], {}
    for p in patterns:
        for c in p["copies"]:
            if used & set(c["instances"]):
                continue
            used |= set(c["instances"])
            n = counts.get(p["cell"], 0)
            counts[p["cell"]] = n + 1
            pins = [".i%d(%s)" % (k, raw[x]) for k, x in enumerate(c["inputs"])]
            added.append("  %s U_%s_%d (%s, .Y(%s));" % (p["cell"], p["cell"], n, ", ".join(pins), raw[c["output"]]))
    drop = {where[x] for x in used}
    out = ";".join(s for i, s in enumerate(stmts) if i not in drop)
    head, sep, tail = out.rpartition("endmodule")
    if not sep:
        raise ValueError("no endmodule found")
    return head + "\n".join(added) + "\nendmodule" + tail, counts

def model(cell, inputs, function):
    """Behavioural Verilog used by Formality before the cell has a .db."""
    expr = function.replace("!", "~").replace("*", "&").replace("+", "|")
    return "module %s (%s, Y);\n  input %s;\n  output Y;\n  assign Y = %s;\nendmodule\n" % (
        cell, ", ".join(inputs), ", ".join(inputs), expr)
