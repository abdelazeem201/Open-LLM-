"""python3 -m ppaforge <step> -c flow.toml     (python3 -m ppaforge list)"""
import argparse, json, os, pathlib, subprocess, sys
try:
    import tomllib
except ImportError:
    sys.exit("Python 3.11 or newer is required.")
from miner.mine_clusters import read_lib
from . import cells, netlist

ROOT = pathlib.Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "example" / "scripts"
STEPS = ["synth", "sta_pre", "mine", "cells", "rewrite", "lec", "layout", "characterize",
         "pnr", "extract", "sta_post", "formal_final"]

class Flow:
    def __init__(self, cfg_path, design=None):
        self.cfg = tomllib.loads(pathlib.Path(cfg_path).read_text())
        self.run = ROOT / "example"
        if design:
            self.cfg["design"] = design
        if not (self.run / "designs" / self.cfg["design"]).is_dir():
            sys.exit("Unknown design: " + self.cfg["design"])
        self.out = self.run / "out" / self.cfg["design"]
        self.cells_dir = self.out / "cells"

    def need(self, *paths):
        for p in paths:
            if not pathlib.Path(p).exists():
                sys.exit("Missing %s. Run the earlier steps first." % p)

    def tool(self, cmd, **env):
        print("+", " ".join(cmd))
        self.out.mkdir(parents=True, exist_ok=True)
        subprocess.run(cmd, cwd=self.run, check=True, env={**os.environ, "DESIGN": self.design(), **env})

    def design(self):
        return self.cfg["design"]

    def synth(self):
        self.tool(["dc_shell", "-f", "scripts/01_synth.tcl"])

    def sta_pre(self):
        self.tool(["pt_shell", "-f", "scripts/04_sta.tcl"],
                  STA_NETLIST="out/{0}/{0}.syn.v".format(self.design()), STA_SPEF="")

    def mine(self):
        v = self.out / (self.design() + ".syn.v")
        self.need(v, self.out / "critical_paths.csv")
        self.tool([sys.executable, str(ROOT / "miner" / "mine_clusters.py"), "--netlist", str(v),
                   "--lib", *self.cfg["liberty"], "--paths", str(self.out / "critical_paths.csv"),
                   "--slack-limit", str(self.cfg["slack_limit"]), "--top", "50"])
        os.replace(self.run / "clusters.json", self.out / "clusters.json")
        os.replace(self.run / "clusters.csv", self.out / "clusters.csv")

    def cells(self):
        self.need(self.out / "clusters.json")
        made = cells.generate(json.loads((self.out / "clusters.json").read_text()),
                              read_lib(self.cfg["liberty"]), self.cells_dir, self.cfg["cells"])
        for c in made:
            print("%(cell)s %(transistors_before)d -> %(transistors_after)d transistors: %(function)s" % c)
        if not made:
            print("No pattern saves transistors. Set keep_all = true to merge them anyway.")

    def made(self):
        self.need(self.cells_dir / "cells.json")
        return json.loads((self.cells_dir / "cells.json").read_text())

    def rewrite(self):
        v = self.out / (self.design() + ".syn.v")
        self.need(v)
        text, counts = netlist.rewrite(v.read_text(), self.made())
        (self.out / (self.design() + ".merged.v")).write_text(text)
        print("replaced:", counts or "nothing")

    def lec(self):
        d = self.design()
        self.tool(["fm_shell", "-f", "scripts/05_formal.tcl"], FM_IMPL="out/{0}/{0}.merged.v".format(d),
                  FM_MODELS="out/%s/cells/cells.v" % d, FM_TAG="merged")

    def hook(self, key):
        """Site-specific step (layout tool, DRC/LVS deck, PrimeLib setup): one command per cell."""
        template = self.cfg["hooks"].get(key)
        if not template:
            sys.exit("No [hooks] %s command in the config. This step depends on your PDK." % key)
        for c in self.made():
            cmd = template.format(cell=c["cell"], dir=self.cells_dir)
            print("+", cmd)
            subprocess.run(cmd, shell=True, check=True)

    def layout(self):
        self.hook("layout")

    def characterize(self):
        self.hook("characterize")

    def views(self):
        e = self.cfg["views"]
        self.need(*e["db"], *e["ndm"], *e["gds"])
        return {"EXTRA_DB": " ".join(e["db"]), "EXTRA_NDM": " ".join(e["ndm"]),
                "EXTRA_GDS": " ".join(e["gds"])}

    def pnr(self):
        self.tool(["icc2_shell", "-f", "scripts/02_pnr.tcl"],
                  PNR_NETLIST="out/{0}/{0}.merged.v".format(self.design()), **self.views())

    def extract(self):
        self.tool(["sh", "scripts/03_extract.sh"])

    def sta_post(self):
        d = self.design()
        self.tool(["pt_shell", "-f", "scripts/04_sta.tcl"], STA_NETLIST="out/{0}/{0}.routed.v".format(d),
                  STA_SPEF="out/{0}/{0}.spef".format(d), **self.views())

    def formal_final(self):
        d = self.design()
        self.tool(["fm_shell", "-f", "scripts/05_formal.tcl"], FM_IMPL="out/{0}/{0}.routed.v".format(d),
                  FM_MODELS="out/%s/cells/cells.v" % d, FM_TAG="routed")

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("step", choices=STEPS + ["list"])
    ap.add_argument("-c", "--config", default="flow.toml")
    ap.add_argument("-d", "--design", help="folder name under example/designs")
    a = ap.parse_args()
    if a.step == "list":
        print("\n".join(STEPS))
    else:
        getattr(Flow(a.config, a.design), a.step)()

if __name__ == "__main__":
    main()
