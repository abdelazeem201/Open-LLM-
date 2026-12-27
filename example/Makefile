# Run from example/. LIB = text Liberty file of the same corner as the .db
LIB ?= /path/to/stdcell_ss.lib
SLACK ?= 0.05

all: synth pnr extract sta formal mine
synth:   ; dc_shell   -f scripts/01_synth.tcl  | tee synth.log
pnr:     ; icc2_shell -f scripts/02_pnr.tcl    | tee pnr.log
extract: ; sh scripts/03_extract.sh
sta:     ; pt_shell   -f scripts/04_sta.tcl    | tee sta.log
formal:  ; fm_shell   -f scripts/05_formal.tcl | tee formal.log
mine:
	cd out && python3 ../../miner/mine_clusters.py --netlist mac_lanes.routed.v \
	  --lib $(LIB) --paths critical_paths.csv --slack-limit $(SLACK)
.PHONY: all synth pnr extract sta formal mine
