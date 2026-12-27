import csv, pathlib, subprocess, sys, tempfile, unittest

HERE = pathlib.Path(__file__).resolve().parent
MINER = HERE.parent / "miner" / "mine_clusters.py"

def run(netlist, paths):
    with tempfile.TemporaryDirectory() as d:
        subprocess.run([sys.executable, str(MINER), "--netlist", str(netlist),
                        "--lib", str(HERE / "t.lib"), "--paths", str(paths)],
                       cwd=d, check=True, capture_output=True)
        with open(pathlib.Path(d) / "clusters.csv") as f:
            return list(csv.DictReader(f))

class MinerTest(unittest.TestCase):
    def test_repeated_pair(self):
        rows = run(HERE / "t.v", HERE / "p.csv")
        self.assertEqual((rows[0]["count"], rows[0]["critical_count"]), ("4", "1"))

    def test_output_bus_bit_is_not_merged_away(self):
        with tempfile.TemporaryDirectory() as d:
            d = pathlib.Path(d)
            lines = ["module top (a, b, n, y);", "input [3:0] a, b;", "output [3:0] n, y;"]
            for i in range(4):
                lines += [f"NAND2 U{i}a (.A(a[{i}]), .B(b[{i}]), .Y(n[{i}]));",
                          f"INV U{i}b (.A(n[{i}]), .Y(y[{i}]));"]
            (d / "v.v").write_text("\n".join(lines + ["endmodule"]))
            (d / "p.csv").write_text("path,slack,instance\n")
            self.assertEqual(run(d / "v.v", d / "p.csv"), [])

if __name__ == "__main__":
    unittest.main()
