import pathlib, re, unittest

DESIGNS = pathlib.Path(__file__).resolve().parent.parent / "example" / "designs"

class DesignTest(unittest.TestCase):
    def test_each_design_is_complete(self):
        for d in sorted(DESIGNS.iterdir()):
            with self.subTest(d.name):
                rtl = "\n".join(f.read_text() for f in (d / "rtl").glob("*.v"))
                sdc = (d / "design.sdc").read_text()
                self.assertRegex(rtl, r"(?m)^\s*module\s+%s\b" % d.name)
                for port in re.findall(r"get_ports (\w+)", sdc):
                    self.assertRegex(rtl, r"input\s+(wire\s+)?%s\b" % port)
                if (d / "SOURCE.md").exists():
                    self.assertTrue((d / "LICENSE").exists())

if __name__ == "__main__":
    unittest.main()
