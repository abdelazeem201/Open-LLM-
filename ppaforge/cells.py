"""Turn mined patterns into proven transistor netlists, Verilog models and SPICE decks."""
import itertools, json, pathlib
from . import agent, boolean, cmos, netlist

def cell_count(lib_cell):
    """Transistors of an existing library cell if built as static CMOS (an estimate)."""
    pins = lib_cell["pins"]
    func = next(f for d, f in pins.values() if d == "output")
    tree = boolean.parse(func)
    inputs = sorted(boolean.names(tree))
    return len(cmos.synthesize(boolean.table(tree, inputs), inputs))

def deck(name, inputs, tt, cfg):
    """HSPICE functional check: walk the truth table and measure Y in each step."""
    t, v = 1.0, cfg["vdd"]
    out = ["* %s functional check" % name, cfg["spice_include"], ".include '%s.sp'" % name,
           ".temp 25", "VDD VDD 0 %g" % v, "VSS VSS 0 0",
           "X1 %s Y VDD VSS %s" % (" ".join(inputs), name), "CL Y 0 2f"]
    vectors = list(itertools.product((0, 1), repeat=len(inputs)))
    for k, pin in enumerate(inputs):
        pts = []
        for i, vec in enumerate(vectors):
            pts += ["%gn %g" % (i * t + 0.01, vec[k] * v), "%gn %g" % ((i + 1) * t, vec[k] * v)]
        out.append("V%s %s 0 PWL(0 %g %s)" % (pin, pin, vectors[0][k] * v, " ".join(pts)))
    out.append(".tran 1p %gn" % (len(vectors) * t))
    out += [".measure tran y%d FIND V(Y) AT=%gn $ expect %d" % (i, (i + 0.9) * t, tt[i])
            for i in range(len(vectors))]
    return "\n".join(out + [".end"]) + "\n"

def generate(patterns, lib, outdir, cfg):
    outdir = pathlib.Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    chosen, models = [], []
    for p in patterns:
        if len(chosen) == cfg["max_cells"]:
            break
        inputs = ["i%d" % k for k in range(p["inputs"])]
        tt = boolean.table(boolean.parse(p["function"]), inputs)
        try:
            devs = cmos.synthesize(tt, inputs)
        except ValueError:
            continue
        error = cmos.prove(devs, inputs, tt)
        if error:
            raise RuntimeError("generator bug on %s: %s" % (p["function"], error))
        log = []
        if cfg.get("llm_command"):
            devs, log = agent.improve(cfg["llm_command"], devs, inputs, tt, p["function"],
                                      cfg["nmos"], cfg["pmos"], cfg.get("llm_rounds", 3))
        root_types = p["signature"].replace("(", " ( ").replace(",", " ").replace("=", " ").split()
        before = sum(cell_count(lib[w]) for w in root_types if w in lib)
        if len(devs) >= before and not cfg.get("keep_all"):
            continue
        name = "PPAF_%02d" % len(chosen)
        (outdir / (name + ".sp")).write_text(cmos.to_spice(
            name, inputs, devs, cfg["nmos"], cfg["pmos"], cfg["wn"], cfg["wp"], cfg["l"]))
        (outdir / (name + "_tb.sp")).write_text(deck(name, inputs, tt, cfg))
        models.append(netlist.model(name, inputs, p["function"]))
        chosen.append({"cell": name, "function": p["function"], "inputs": inputs,
                       "transistors_before": before, "transistors_after": len(devs),
                       "llm_log": log, "copies": p["copies"]})
    (outdir / "cells.v").write_text("\n".join(models))
    (outdir / "cells.json").write_text(json.dumps(chosen, indent=1))
    return chosen
