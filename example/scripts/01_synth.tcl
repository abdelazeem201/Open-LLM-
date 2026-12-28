# dc_shell -f scripts/01_synth.tcl
source scripts/config.tcl
source scripts/common.tcl
define_design_lib WORK -path $WORK
set_app_var target_library $DB_FILES
set_app_var link_library   [concat * $DB_FILES]
set_svf $OUT/$DESIGN.svf
analyze -format verilog [glob $DDIR/rtl/*.v]
elaborate $DESIGN
current_design $DESIGN
link
source $DDIR/design.sdc
check_design > $RPT/check_design.rpt
compile_ultra
ungroup -all -flatten            ;# the miner needs a flat netlist
change_names -rules verilog -hierarchy
report_qor                > $RPT/synth_qor.rpt
report_area               > $RPT/synth_area.rpt
report_timing -max_paths 50 > $RPT/synth_timing.rpt
write -format verilog -hierarchy -output $OUT/$DESIGN.syn.v
write_sdc $OUT/$DESIGN.syn.sdc
set_svf -off
exit
