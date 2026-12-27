# dc_shell -f scripts/01_synth.tcl
source scripts/config.tcl
file mkdir out reports work
define_design_lib WORK -path work
set_app_var target_library $DB_FILES
set_app_var link_library   [concat * $DB_FILES]
set_svf out/$DESIGN.svf
analyze -format verilog rtl/$DESIGN.v
elaborate $DESIGN
current_design $DESIGN
link
source constraints/$DESIGN.sdc
check_design > reports/check_design.rpt
compile_ultra
ungroup -all -flatten            ;# the miner needs a flat netlist
change_names -rules verilog -hierarchy
report_qor                > reports/synth_qor.rpt
report_area               > reports/synth_area.rpt
report_timing -max_paths 50 > reports/synth_timing.rpt
write -format verilog -hierarchy -output out/$DESIGN.syn.v
write_sdc out/$DESIGN.syn.sdc
set_svf -off
exit
