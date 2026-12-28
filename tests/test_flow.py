import itertools, json, pathlib, random, subprocess, sys, tempfile, unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from miner.mine_clusters import CONN, INST, norm, read_lib
from ppaforge import agent, boolean, cells, cmos, netlist

LIB = read_lib([ROOT / "tests" / "t.lib"])

class CmosTest(unittest.TestCase):
    def test_every_3_input_function_and_random_5_input(self):
        rng = random.Random(1)
        tables = [(3, [(f >> i) & 1 for i in range(8)]) for f in range(1, 255)]
        tables += [(5, [rng.randint(0, 1) for _ in range(32)]) for _ in range(50)]
        for n, tt in tables:
            inputs = ["i%d" % k for k in range(n)]
            self.assertIsNone(cmos.prove(cmos.synthesize(tt, inputs), inputs, tt))

    def test_proof_rejects_broken_netlists(self):
        inputs, tt = ["a", "b"], [1, 1, 1, 0]
        good = cmos.synthesize(tt, inputs)
        self.assertEqual(len(good), 4)
        for k in range(len(good)):
            self.assertIsNotNone(cmos.prove(good[:k] + good[k + 1:], inputs, tt))

    def test_llm_answer_must_prove_and_shrink(self):
        inputs, tt = ["a", "b"], [1, 1, 1, 0]
        good = cmos.synthesize(tt, inputs)
        bloated = good + good
        answers = iter(["garbage", cmos.to_spice("c", inputs, good[1:]), cmos.to_spice("c", inputs, good)])
        best, log = agent.improve("", bloated, inputs, tt, "!(a&b)", "nch", "pch", run=lambda p: next(answers))
        self.assertEqual(len(best), 4)
        self.assertEqual(log[-1], "accepted 4 transistors")

def simulate(text, funcs, values):
    pending = []
    for stmt in text.split(";"):
        m = INST.match(stmt)
        if m and m.group(1) in funcs:
            pending.append((funcs[m.group(1)], {p: norm(n) for p, n in CONN.findall(m.group(3))}))
    while pending:
        ready = [(f, c) for f, c in pending if all(c[p] in values for p in boolean.names(f))]
        assert ready, "unresolved nets"
        for f, c in ready:
            values[c["Y"]] = boolean.evaluate(f, {p: values[c[p]] for p in boolean.names(f)})
        pending = [x for x in pending if x not in ready]
    return values

class EndToEndTest(unittest.TestCase):
    def test_mine_generate_rewrite_is_equivalent(self):
        lines = ["module top (a, b, c, y);", "input [3:0] a, b, c;", "output [3:0] y;", "wire n0,n1,n2,n3;"]
        for i in range(4):
            lines += ["INV U%da (.A(a[%d]), .Y(n%d));" % (i, i, i),
                      "NAND2 U%db (.A(n%d), .B(b[%d]), .Y(y[%d]));" % (i, i, i, i)]
        source = "\n".join(lines + ["endmodule"]) + "\n"
        with tempfile.TemporaryDirectory() as d:
            d = pathlib.Path(d)
            (d / "v.v").write_text(source)
            (d / "p.csv").write_text("path,slack,instance\n")
            subprocess.run([sys.executable, str(ROOT / "miner" / "mine_clusters.py"), "--netlist", "v.v",
                            "--lib", str(ROOT / "tests" / "t.lib"), "--paths", "p.csv"],
                           cwd=d, check=True, capture_output=True)
            cfg = dict(max_cells=3, keep_all=True, nmos="nch", pmos="pch", wn=.2, wp=.3, l=.03,
                       vdd=.75, spice_include="", llm_command="")
            made = cells.generate(json.loads((d / "clusters.json").read_text()), LIB, d / "c", cfg)
        merged, counts = netlist.rewrite(source, made)
        self.assertEqual(sum(counts.values()), 4)
        funcs = {n: boolean.parse(next(f for k, f in c["pins"].values() if k == "output"))
                 for n, c in LIB.items() if not c["seq"]}
        new = dict(funcs, **{m["cell"]: boolean.parse(m["function"]) for m in made})
        nets = ["%s[%d]" % (p, i) for p in "abc" for i in range(4)]
        rng = random.Random(2)
        for _ in range(200):
            values = {n: rng.randint(0, 1) for n in nets}
            a, b = simulate(source, funcs, dict(values)), simulate(merged, new, dict(values))
            self.assertEqual([a["y[%d]" % i] for i in range(4)], [b["y[%d]" % i] for i in range(4)])

if __name__ == "__main__":
    unittest.main()
