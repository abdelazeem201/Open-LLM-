# PPAForge

**Design-specific merged cells for Synopsys flows.** PPAForge finds gate clusters that repeat in your synthesized
netlist, generates a transistor netlist for each, and swaps the proven ones back into the design.

> **Early stage.** The Python parts are tested on toy netlists. The Synopsys scripts, HSPICE decks and example
> designs have never been run through the tools. Cell layout and characterization are not included.

## What it does

A synthesis tool can only use the cells in your library. PPAForge looks for groups of gates that appear many times,
and builds each group as one cell at transistor level.

```mermaid
flowchart LR
    subgraph before["Before: library cells, repeated many times"]
        direction LR
        a1["gate 1"] --> a2["gate 2"] --> a3["gate 3"]
    end
    subgraph after["After: one merged cell"]
        m["PPAF_00<br/>same logic,<br/>own transistor netlist"]
    end
    before -->|"mine, prove, rewrite"| after
```

The goal is fewer transistors and internal nets. Whether PPA improves is only known after layout and timing.

## Contents

1. [Flow overview](#flow-overview) (with diagrams)
2. [Requirements](#requirements)
3. [Setup](#setup)
4. [Example designs](#example-designs)
5. [Step by step](#step-by-step)
6. [Configuration](#configuration)
7. [Outputs](#outputs)
8. [Adding your own design](#adding-your-own-design)
9. [Troubleshooting](#troubleshooting)
10. [Limits](#limits)

## Flow overview

```mermaid
flowchart TD
    rtl["RTL + SDC"] --> synth["1 synth<br/>Design Compiler"]
    synth --> sta["2 sta_pre<br/>PrimeTime"]
    sta --> mine["3 mine<br/>repeated clusters"]
    mine --> cells["4 cells<br/>transistor netlist + proof"]
    llm["LLM (optional)"] -.-> cells
    cells --> rewrite["5 rewrite<br/>merged netlist"]
    rewrite --> lec["6 lec<br/>Formality"]
    lec --> layout["7, 8 layout and characterize<br/>your commands"]
    layout --> pnr["9 pnr<br/>IC Compiler II"]
    pnr --> ext["10 extract<br/>StarRC"]
    ext --> post["11 sta_post<br/>PrimeTime"]
    post --> final["12 formal_final<br/>Formality"]
```

| # | Step | Tool | What it does | Status |
|---|---|---|---|---|
| 1 | `synth` | Design Compiler | RTL to flat netlist | not run |
| 2 | `sta_pre` | PrimeTime | critical paths before layout | not run |
| 3 | `mine` | Python | rank repeated clusters | tested |
| 4 | `cells` | Python | transistor netlist, proof, HSPICE deck | proof tested, deck not run |
| 5 | `rewrite` | Python | replace clusters with merged cells | tested |
| 6 | `lec` | Formality | RTL against merged netlist | not run |
| 7 | `layout` | yours | layout, DRC, LVS | not provided |
| 8 | `characterize` | yours | Liberty, db, NDM | not provided |
| 9 | `pnr` | IC Compiler II | floorplan, power, place, CTS, route, GDS | not run |
| 10 | `extract` | StarRC | parasitics (SPEF) | not run |
| 11 | `sta_post` | PrimeTime | timing after layout | not run |
| 12 | `formal_final` | Formality | RTL against routed netlist | not run |

## Requirements

- Python 3.11 or newer, no extra packages
- Design Compiler, PrimeTime, IC Compiler II, StarRC (with `tclsh`), Formality, and HSPICE
- A PDK: text `.lib` and `.db` of the same corner, NDM, GDS, technology file, TLU+, nxtgrd, map files, SPICE models

Without EDA tools you can still run the tests and the miner.

## Setup

```bash
git clone https://github.com/abdelazeem201/PPAForge.git
cd PPAForge
python3 -m unittest discover tests
cp flow.example.toml flow.toml
cp example/scripts/config.example.tcl example/scripts/config.tcl
```

Then edit both copies (see [Configuration](#configuration)). Git ignores them, so your PDK paths are not committed.

Run every command from the repository root: `python3 -m ppaforge <step> [-d design] [-c flow.toml]`.
`python3 -m ppaforge list` prints the step names.

## Example designs

| Design | What it is | Source | License |
|---|---|---|---|
| `mac_lanes` | four multiply-accumulate lanes | this repo | none yet |
| `picorv32` | small RISC-V core | [YosysHQ/picorv32](https://github.com/YosysHQ/picorv32) | ISC |
| `sha256` | SHA-224/256 core | [secworks/sha256](https://github.com/secworks/sha256) | BSD-2-Clause |
| `aes` | AES-128/256 core | [secworks/aes](https://github.com/secworks/aes) | BSD-2-Clause |
| `big_mac` | 256-lane systolic MAC, stress test, estimated above 1M gate equivalents | this repo | none yet |

The third-party RTL is unmodified, with its license and source commit in each folder.
Clock periods in each `design.sdc` are starting points; tune them for your library.

### Large design test

`big_mac` has not been synthesized, so its gate count is an estimate. Start with a small run by changing `LANES = 256`
in `big_mac.v` to 4, then scale up. Expect long tool runtimes and high memory use at full size.

The miner and rewrite were timed on a separate, synthetic netlist of 1,000,000 cell instances (2-core machine):

| Step | Time | Peak memory | Note |
|---|---|---|---|
| `mine` | 233 s | about 4 GB | `clusters.json` was 749 MB |
| `rewrite` | 17 s | about 4 GB | 250,000 copies replaced |

Real netlists are less regular and will probably need more memory and time.

## Step by step

The commands use `aes`. `<d>` below means the design name.

### 1. Synthesis

```bash
python3 -m ppaforge synth -d aes
```

Runs `compile_ultra`, then flattens the netlist, which the miner needs.
**Check:** `example/reports/<d>/check_design.rpt` and `synth_qor.rpt`.
**Produces:** `<d>.syn.v`, `<d>.syn.sdc`, `<d>.svf`.

### 2. Critical paths

```bash
python3 -m ppaforge sta_pre -d aes
```

**Produces:** `critical_paths.csv` (path, slack, instance) for up to 2000 setup paths, and `sta_*.rpt`.
These rankings have no wire parasitics, so they can change after layout.

### 3. Mine clusters

```bash
python3 -m ppaforge mine -d aes
```

Finds groups of up to 4 combinational gates with one output and no outside use of their internal nets.
**Produces:** `clusters.csv` and `clusters.json`.

| Column | Meaning |
|---|---|
| `score` | ranking: 0.7 timing, 0.3 area |
| `count` | non-overlapping copies |
| `critical_count` | copies with at least two gates on critical paths |
| `area_each`, `total_area` | current area, not the saving |
| `function` | logic of the cluster |

If nothing is marked critical, raise `slack_limit` or tighten the clock period.

### 4. Generate cells

```bash
python3 -m ppaforge cells -d aes
```

Builds a static CMOS netlist for each cluster and checks every input combination at switch level.
A cell is kept if it uses fewer transistors than the estimate for the gates it replaces (or `keep_all = true`).

**Produces** in `example/out/<d>/cells/`: `PPAF_NN.sp`, `PPAF_NN_tb.sp`, `cells.v`, `cells.json`.

Simulate a cell before going further, and check each measured value against its `expect` comment:

```bash
cd example/out/aes/cells && hspice PPAF_00_tb.sp
```

### 5. Rewrite the netlist

```bash
python3 -m ppaforge rewrite -d aes
```

Replaces the clusters with the new cells, in ranking order, skipping overlaps. **Produces:** `<d>.merged.v`.

### 6. Equivalence check

```bash
python3 -m ppaforge lec -d aes
```

**Check:** `example/reports/<d>/formal_merged.rpt`. Stop if verification fails.

### 7 and 8. Layout and characterization

These depend on your PDK, so you supply the commands in `[hooks]`. Each runs once per cell, with `{cell}` and `{dir}`
replaced.

```toml
[hooks]
layout       = "/your/scripts/layout.sh {cell} {dir}"
characterize = "/your/scripts/characterize.sh {cell} {dir}"
```

- `layout` must produce the GDS and exit with an error if DRC or LVS fails.
- `characterize` must produce Liberty/db and NDM views.
- List the results under `[views]`.

```bash
python3 -m ppaforge layout -d aes
python3 -m ppaforge characterize -d aes
```

### 9 to 12. Implementation and signoff checks

```bash
python3 -m ppaforge pnr -d aes
python3 -m ppaforge extract -d aes
python3 -m ppaforge sta_post -d aes
python3 -m ppaforge formal_final -d aes
```

**Produces:** `<d>.routed.v`, `<d>.gds`, `<d>.spef`, and reports.
**Check:** `check_routes.rpt`, `check_lvs.rpt`, `pnr_qor.rpt`, `pnr_power.rpt`, `sta_global.rpt`, `formal_routed.rpt`.
`sta_post` overwrites the `sta_*.rpt` and `critical_paths.csv` from step 2.
DRC and signoff LVS of the full chip are not included.

### Measuring the gain

There is no automatic comparison. For a baseline, run steps 1, 2, 3, 4 and 5 with `max_cells = 0`, then 9 to 11.
Save `example/reports/<d>/`, repeat with merged cells, and compare timing, area and power.

## Configuration

### `flow.toml`

| Key | Meaning |
|---|---|
| `design` | default design, overridden by `-d` |
| `liberty` | list of text `.lib` files (absolute paths) |
| `slack_limit` | slack at or below this is critical, in the library time unit |
| `[cells] max_cells` | most cells to generate |
| `[cells] keep_all` | keep cells that save no transistors |
| `nmos`, `pmos` | model names in your SPICE library |
| `wn`, `wp`, `l` | device sizes in µm, the same for every device |
| `vdd`, `spice_include` | supply and model include line for the HSPICE deck |
| `llm_command`, `llm_rounds` | optional LLM, see below |
| `[hooks]` | your layout and characterization commands |
| `[views]` | `db`, `ndm`, `gds` files of the new cells |

### `example/scripts/config.tcl`

PDK files, routing directions, power grid layers and filler cells. The values in the example file are placeholders.

### Optional LLM

`llm_command` can be any command that reads a prompt on stdin and prints MOSFET lines. A proposal is kept only if it
passes the proof and uses fewer transistors. The prompt holds the cell function, netlist and model names.
Check your foundry NDA before sending these to an outside service.

### Using the miner alone

```bash
python3 miner/mine_clusters.py --netlist top.v --lib cells.lib --paths critical_paths.csv --slack-limit 0.05
```

Options: `--max-gates`, `--max-inputs`, `--min-count`, `--w-crit` (0 = area, 1 = timing), `--top`.
Source `example/scripts/export_paths.tcl` in PrimeTime to make `critical_paths.csv`.

## Outputs

```
example/out/<d>/       netlists, SDC, SPEF, GDS, clusters, cells/
example/reports/<d>/   tool reports
example/work/<d>/      tool databases
```

## Adding your own design

1. Create `example/designs/<name>/rtl/` with plain Verilog files (`.v`).
2. Add `example/designs/<name>/design.sdc`.
3. Make the top module name equal to `<name>`.
4. Run `python3 -m ppaforge synth -d <name>`.

SystemVerilog, VHDL and include directories need changes to `01_synth.tcl` and `05_formal.tcl`.

## Troubleshooting

| Message | Fix |
|---|---|
| `Unknown design` | the folder is missing under `example/designs/` |
| `Netlist must be flat` | check that `ungroup -all -flatten` ran |
| `No instances matched the library` | `liberty` does not match the netlist |
| `Missing ... Run the earlier steps first` | run the previous steps for the same `-d` |
| `No pattern saves transistors` | set `keep_all = true`, or keep the library cells |
| `No [hooks] ... command` | set the command in `flow.toml` |

## Limits

- The proof covers logic only, and only static CMOS. It says nothing about delay, power or noise.
- Fewer transistors does not guarantee better PPA.
- The transistor baseline is an estimate, not your library's actual cells.
- Swapped-input versions of a cluster may be listed separately.

## Repository layout

| Path | Contents |
|---|---|
| `ppaforge/` | flow driver, cell generation, proof, rewrite, LLM hook |
| `miner/` | cluster miner |
| `example/` | designs and tool scripts |
| `tests/` | unit tests and toy library |

Do not commit PDK or foundry files.

## Acknowledgments

The architecture follows the pattern-driven path of [AION](https://github.com/esl-epfl/aion_framework) (EPFL).
PPAForge is separate code and is not affiliated with EPFL or Synopsys.
Example RTL is by the authors of picorv32 and the secworks cores.
