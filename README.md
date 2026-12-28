# PPAForge

**Design-specific merged cells for Synopsys flows.** PPAForge finds gate clusters that repeat in your synthesized
netlist, generates a transistor netlist for each, and swaps the proven ones back into the design.

> **Early stage.** The Python parts are tested on toy netlists. The Synopsys and HSPICE files have never been run.
> Cell layout and characterization are not included.

## How it works

```
RTL → synthesis → critical paths → mine clusters → transistor netlist + proof → rewrite netlist → equivalence check
                                                                                       ↓
                       final checks ← timing ← extraction ← place and route ← layout + characterization (yours)
```

| Step | What it does | Status |
|---|---|---|
| `synth` | Design Compiler, flat netlist | not run |
| `sta_pre` | PrimeTime, critical paths | not run |
| `mine` | rank repeated clusters by criticality and area | tested |
| `cells` | static CMOS netlist, switch-level proof, HSPICE deck, optional LLM shrink | proof tested, deck not run |
| `rewrite` | replace clusters with merged cells | tested |
| `lec` | Formality, RTL against merged netlist | not run |
| `layout`, `characterize` | your commands: layout, DRC/LVS, Liberty, db, NDM, GDS | not provided |
| `pnr`, `extract` | IC Compiler II, StarRC | not run |
| `sta_post`, `formal_final` | PrimeTime, Formality | not run |

## Requirements

- Python 3.11 or newer, no extra packages
- Design Compiler, PrimeTime, IC Compiler II, StarRC, Formality, and HSPICE for the decks
- A PDK with text `.lib`, `.db`, NDM, GDS and tech files

## Quick start

```bash
git clone https://github.com/abdelazeem201/Open-LLM-.git ppaforge-repo
cd ppaforge-repo
python3 -m unittest discover tests                        # no EDA tools needed

cp flow.example.toml flow.toml                            # liberty paths, cell models, hooks
cp example/scripts/config.example.tcl example/scripts/config.tcl   # PDK files

python3 -m ppaforge synth
python3 -m ppaforge sta_pre
python3 -m ppaforge mine
python3 -m ppaforge cells
```

Check the results in `example/out/` before going on to `rewrite` and `lec`.
`python3 -m ppaforge list` shows all steps.

## Before place and route

`layout` and `characterize` run the commands you set in `[hooks]`, once per cell. They must produce the files
listed under `[views]` and exit with an error if DRC or LVS fails.

## Optional LLM

`llm_command` in `flow.toml` can be any command that reads a prompt and prints MOSFET lines.
A proposal is kept only if it passes the proof and uses fewer transistors.
The prompt holds the cell function, netlist and model names. Check your foundry NDA before sending these to an outside service.

## Mining your own netlist

```bash
python3 miner/mine_clusters.py --netlist top.v --lib cells.lib --paths critical_paths.csv --slack-limit 0.05
```

The netlist must be flat. Source `example/scripts/export_paths.tcl` in PrimeTime to make `critical_paths.csv`.

## Limits

- The proof covers logic only, and only static CMOS. It says nothing about delay, power or noise.
- Fewer transistors does not guarantee better PPA.
- The transistor-count baseline is an estimate, not your library's actual cells.
- Swapped-input versions of a cluster may be listed separately.

## Layout

| Path | Contents |
|---|---|
| `ppaforge/` | flow driver, cell generation, proof, rewrite, LLM hook |
| `miner/` | cluster miner |
| `example/` | four-lane MAC design, SDC and tool scripts |
| `tests/` | unit tests and toy library |

Do not commit PDK or foundry files.

## Acknowledgment

The architecture follows the pattern-driven path of [AION](https://github.com/esl-epfl/aion_framework) (EPFL).
PPAForge is separate code and is not affiliated with EPFL or Synopsys.
