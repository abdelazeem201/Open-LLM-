# Open-LLM: PPA cluster refinement

Find repeated gate clusters worth turning into custom cells, ranked by timing criticality and area.
Includes an example RTL-to-GDS flow for Synopsys tools.

## Status

- The miner passes its unit tests on toy netlists.
- **The Synopsys scripts and example RTL have not been run.** Treat them as a starting template.
- It generates transistor netlists and inserts cells logically. It does not draw layout or characterize.

## Full flow (AION-style, for Synopsys tools)

The architecture follows [AION](https://github.com/esl-epfl/aion_framework) (EPFL), which targets open-source tools.
This is separate code, and it covers only AION's pattern-driven path.

```bash
cp flow.example.toml flow.toml                  # and example/scripts/config.tcl, see Setup
python3 -m openllm synth -c flow.toml           # then each step below, in order
```

| Step | What it does | State |
|---|---|---|
| `synth`, `sta_pre` | Design Compiler, then PrimeTime critical paths | script, not run |
| `mine` | rank repeated clusters | tested on toy netlists |
| `cells` | static CMOS netlist per cluster, switch-level proof, optional LLM shrink, HSPICE deck | proof tested; deck not run |
| `rewrite` | substitute merged cells | tested on toy netlists |
| `lec` | Formality: RTL vs merged netlist | script, not run |
| `layout`, `characterize` | **your commands** (`[hooks]`): layout, DRC/LVS, extraction, Liberty/db/NDM | not provided |
| `pnr`, `extract`, `sta_post`, `formal_final` | IC Compiler II, StarRC, PrimeTime, Formality | script, not run |

Missing compared with AION: automatic layout drawing, characterization, function-driven library extension,
and an automatic baseline comparison. Run `python3 -m openllm list` to see the steps. Needs Python 3.11 or newer.

The LLM is optional. `llm_command` is any command that reads a prompt and prints MOSFET lines;
its answer is kept only if it passes the proof and uses fewer transistors.
It receives the cell function and netlist, not your library files.

## Layout

| Path | Contents |
|---|---|
| `miner/mine_clusters.py` | Cluster miner (Python 3, standard library only) |
| `example/rtl`, `example/constraints` | Four-lane MAC design and SDC |
| `example/scripts` | Tool scripts |
| `tests/` | Unit tests and toy library |

## Flow

| Step | Tool | Command | Output |
|---|---|---|---|
| 1 Synthesis | Design Compiler | `make synth` | flat netlist, SDC, SVF |
| 2 Floorplan, power, place, CTS, route | IC Compiler II | `make pnr` | routed netlist, GDS |
| 3 Extraction | StarRC | `make extract` | SPEF |
| 4 Timing | PrimeTime | `make sta` | reports, `critical_paths.csv` |
| 5 Equivalence | Formality | `make formal` | formal report |
| 6 Mining | Python | `make mine LIB=/path/cells.lib` | `clusters.csv`, `clusters.json` |

GDS is written in step 2, before signoff. DRC and LVS signoff (IC Validator or Calibre) is **not** included.

## Setup

1. `cd example`
2. `cp scripts/config.example.tcl scripts/config.tcl`
3. Edit `config.tcl` for your PDK: libraries, tech files, layers, filler cells.
4. Adjust the clock period in `constraints/mac_lanes.sdc`.
5. Run `make all LIB=/path/cells.lib`, or one step at a time and check each log.

## Using the miner on your own design

```bash
python3 miner/mine_clusters.py --netlist top.v --lib cells.lib \
  --paths critical_paths.csv --slack-limit 0.05
```

The netlist must be flat. Create `critical_paths.csv` by sourcing `example/scripts/export_paths.tcl` in PrimeTime.

Options: `--max-gates`, `--max-inputs`, `--min-count`, `--w-crit` (0 = area, 1 = timing), `--top`.

## Reading the results

`count` is the number of non-overlapping copies, `critical_count` the copies with at least two gates on critical paths,
and `area_each` the current area (not the saving). Swapped-input versions may be listed separately.

## Test

```bash
python3 -m unittest discover tests
```

## Note

Do not commit PDK or foundry files.
