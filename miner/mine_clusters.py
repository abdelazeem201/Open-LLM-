#!/usr/bin/env python3
"""Find repeated, mergeable gate clusters in a flat gate-level netlist and rank them.

Inputs : flat Verilog netlist (from Design Compiler), Liberty .lib file(s),
         critical_paths.csv (from export_paths.tcl; timing constraints are applied there).
Outputs: clusters.csv (ranked) and clusters.json (instance lists per pattern).
"""
import argparse, csv, json, re, sys
from collections import defaultdict

def strip_comments(t):
    return re.sub(r"/\*.*?\*/|//[^\n]*|\(\*.*?\*\)", " ", t, flags=re.S)

def blocks(text, kind):
    """Yield (name, body) for every Liberty group `kind (name) { body }`."""
    for m in re.finditer(r"(?<![\w])%s\s*\(\s*\"?([^)\"]*)\"?\s*\)\s*\{" % kind, text):
        depth, i = 1, m.end()
        while depth and i < len(text):
            depth += {"{": 1, "}": -1}.get(text[i], 0)
            i += 1
        yield m.group(1).strip(), text[m.end():i - 1]

def read_lib(paths):
    cells = {}
    for path in paths:
        text = strip_comments(open(path).read()).replace("\\\n", " ")
        for name, body in blocks(text, "cell"):
            area = re.search(r"\barea\s*:\s*([\d.eE+-]+)", body)
            pins = {}
            for pin, pb in blocks(body, "pin"):
                d = re.search(r"\bdirection\s*:\s*\"?(\w+)", pb)
                f = re.search(r"\bfunction\s*:\s*\"([^\"]*)\"", pb)
                pins[pin] = (d.group(1) if d else None, f.group(1) if f else None)
            seq = bool(re.search(r"\b(ff|latch|ff_bank|latch_bank|statetable)\s*\(", body))
            cells[name] = {"area": float(area.group(1)) if area else 0.0, "pins": pins, "seq": seq}
    return cells

def norm(name):
    return re.sub(r"\s+", "", name.replace("\\", ""))

NAME = r"(?:\\\S+\s|[A-Za-z_][\w$]*)"
INST = re.compile(r"^\s*(%s)\s+(%s)\s*\((.*)\)\s*$" % (NAME, NAME), re.S)
CONN = re.compile(r"\.\s*(%s)\s*\(\s*([^()]*?)\s*\)" % NAME, re.S)

def read_netlist(path, lib):
    text = strip_comments(open(path).read())
    if len(re.findall(r"^\s*module\b", text, re.M)) != 1:
        sys.exit("Netlist must be flat (one module). In DC: ungroup -all -flatten, then write it again.")
    insts, ports = {}, set()
    for stmt in text.split(";"):
        stmt = re.sub(r"^\s*(endmodule\s*)+", "", stmt)
        first = stmt.split(None, 1)[0] if stmt.split() else ""
        if first in ("output", "inout"):
            decl = re.sub(r"^\s*\w+\s*(\[[^\]]*\])?", "", stmt)
            ports.update(norm(x) for x in decl.split(",") if x.strip())
            continue
        if first == "assign":
            ports.update(norm(x) for x in re.split(r"[=\s{},]+", stmt)[1:] if x)
            continue
        m = INST.match(stmt)
        if not m or norm(m.group(1)) not in lib:
            continue
        cell, name = norm(m.group(1)), norm(m.group(2))
        insts[name] = {"cell": cell, "conn": {norm(p): norm(n) for p, n in CONN.findall(m.group(3))}}
    if not insts:
        sys.exit("No instances matched the library. Check that the .lib matches the netlist.")
    return insts, ports

def build_graph(insts, ports, lib):
    driver, loads = {}, defaultdict(set)
    for name, i in insts.items():
        for pin, net in i["conn"].items():
            direction = lib[i["cell"]]["pins"].get(pin, (None, None))[0]
            if direction == "output" and net:
                driver[net] = name
            elif direction == "input":
                loads[net].add(name)
    return driver, loads

def mergeable(name, insts, lib):
    c = lib[insts[name]["cell"]]
    outs = [p for p, (d, _) in c["pins"].items() if d == "output"]
    return not c["seq"] and len(outs) == 1 and c["pins"][outs[0]][1] is not None

def out_net(name, insts, lib):
    for p, n in insts[name]["conn"].items():
        if lib[insts[name]["cell"]]["pins"].get(p, (None,))[0] == "output":
            return n

def inputs_of(name, insts, lib):
    pins = lib[insts[name]["cell"]]["pins"]
    return [(p, n) for p, n in sorted(insts[name]["conn"].items()) if pins.get(p, (None,))[0] == "input"]

def enumerate_cones(insts, ports, lib, driver, loads, max_gates, max_inputs):
    """Single-output cones: every internal net is used only inside the cone."""
    ok = {n for n in insts if mergeable(n, insts, lib)}
    for root in ok:
        seen, stack = set(), [frozenset([root])]
        while stack:
            cone = stack.pop()
            for g in cone:
                for _, net in inputs_of(g, insts, lib):
                    d = driver.get(net)
                    if d not in ok or d in cone or re.sub(r"\[\d+\]$", "", net) in ports or not loads[net] <= cone:
                        continue
                    new = cone | {d}
                    if len(new) > max_gates or new in seen:
                        continue
                    seen.add(new)
                    stack.append(new)
        for cone in seen:
            ext = {n for g in cone for _, n in inputs_of(g, insts, lib) if driver.get(n) not in cone}
            if len(ext) <= max_inputs:
                yield root, cone

def signature(root, cone, insts, lib, driver):
    """Structural key. Pin order matters, so swapped-input twins are counted separately."""
    leaves, done = {}, {}
    def walk(g):
        if g in done:
            return "@%d" % done[g]
        done[g] = len(done)
        args = []
        for pin, net in inputs_of(g, insts, lib):
            d = driver.get(net)
            if d in cone:
                args.append("%s=%s" % (pin, walk(d)))
            else:
                args.append("%s=x%d" % (pin, leaves.setdefault(net, len(leaves))))
        return "%s(%s)" % (insts[g]["cell"], ",".join(args))
    return walk(root), len(leaves)

def expression(root, cone, insts, lib, driver):
    leaves = {}
    def walk(g):
        pins = lib[insts[g]["cell"]]["pins"]
        func = next(f for d, f in pins.values() if d == "output")
        sub = {}
        for pin, net in inputs_of(g, insts, lib):
            d = driver.get(net)
            sub[pin] = "(%s)" % walk(d) if d in cone else "i%d" % leaves.setdefault(net, len(leaves))
        return re.sub(r"[A-Za-z_]\w*", lambda m: sub.get(m.group(0), m.group(0)), func)
    return walk(root), list(leaves)

def read_paths(path):
    crit = {}
    for row in csv.DictReader(open(path)):
        name, slack = norm(row["instance"]), float(row["slack"])
        crit[name] = min(slack, crit.get(name, slack))
    return crit

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--netlist", required=True)
    ap.add_argument("--lib", required=True, nargs="+", help="Liberty text files (.lib, not .db)")
    ap.add_argument("--paths", required=True, help="critical_paths.csv")
    ap.add_argument("--slack-limit", type=float, default=0.0, help="slack <= this is critical (lib time unit)")
    ap.add_argument("--max-gates", type=int, default=4)
    ap.add_argument("--max-inputs", type=int, default=5)
    ap.add_argument("--min-count", type=int, default=3, help="keep rarer patterns only if critical")
    ap.add_argument("--w-crit", type=float, default=0.7, help="0 = area only, 1 = timing only")
    ap.add_argument("--top", type=int, default=20)
    a = ap.parse_args()

    lib = read_lib(a.lib)
    insts, ports = read_netlist(a.netlist, lib)
    driver, loads = build_graph(insts, ports, lib)
    crit = {n for n, s in read_paths(a.paths).items() if s <= a.slack_limit}
    unknown = crit - insts.keys()
    if unknown:
        print("Warning: %d critical instances not found in netlist" % len(unknown), file=sys.stderr)

    groups = defaultdict(list)
    for root, cone in enumerate_cones(insts, ports, lib, driver, loads, a.max_gates, a.max_inputs):
        key, n_in = signature(root, cone, insts, lib, driver)
        groups[key].append((root, cone, n_in))

    results = []
    for key, occ in groups.items():
        # keep non-overlapping copies, critical ones first
        occ.sort(key=lambda o: (-len(o[1] & crit), o[0]))
        used, keep = set(), []
        for o in occ:
            if not o[1] & used:
                keep.append(o)
                used |= o[1]
        n_crit = sum(1 for o in keep if len(o[1] & crit) >= 2)
        if len(keep) < a.min_count and not n_crit:
            continue
        root, cone, n_in = keep[0]
        area = sum(lib[insts[g]["cell"]]["area"] for g in cone)
        results.append({"signature": key, "gates": len(cone), "inputs": n_in,
                        "function": expression(root, cone, insts, lib, driver)[0],
                        "copies": [{"instances": sorted(c), "output": out_net(r, insts, lib),
                                    "inputs": expression(r, c, insts, lib, driver)[1]} for r, c, _ in keep],
                        "count": len(keep), "critical_count": n_crit, "area_each": round(area, 4),
                        "total_area": round(area * len(keep), 4),
                        "instances": [sorted(o[1]) for o in keep]})

    max_area = max((r["total_area"] for r in results), default=0) or 1
    max_crit = max((r["critical_count"] * (r["gates"] - 1) for r in results), default=0) or 1
    for r in results:
        r["score"] = round(a.w_crit * r["critical_count"] * (r["gates"] - 1) / max_crit
                           + (1 - a.w_crit) * r["total_area"] / max_area, 4)
    results.sort(key=lambda r: (-r["score"], r["signature"]))
    results = results[:a.top]

    cols = ["rank", "score", "count", "critical_count", "gates", "inputs", "area_each", "total_area", "function", "signature"]
    with open("clusters.csv", "w", newline="") as f:
        w = csv.DictWriter(f, cols, extrasaction="ignore")
        w.writeheader()
        for rank, r in enumerate(results, 1):
            r["rank"] = rank
            w.writerow(r)
    json.dump(results, open("clusters.json", "w"), indent=1)
    print("%d instances, %d critical, %d patterns written" % (len(insts), len(crit), len(results)))
    for r in results[:5]:
        print("#%(rank)d score=%(score)s count=%(count)d critical=%(critical_count)d  %(function)s" % r)

if __name__ == "__main__":
    main()
