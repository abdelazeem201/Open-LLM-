#!/bin/sh
# StarRC parasitic extraction. Run from example/.
set -e
tclsh scripts/gen_starrc_cmd.tcl
StarXtract -clean work/starrc.cmd
