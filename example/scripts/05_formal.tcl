# fm_shell -f scripts/05_formal.tcl   (RTL versus routed netlist)
source scripts/config.tcl
set impl out/$DESIGN.routed.v
set models ""
set tag final
if {[info exists env(FM_IMPL)]}   { set impl $env(FM_IMPL) }
if {[info exists env(FM_MODELS)]} { set models $env(FM_MODELS) }
if {[info exists env(FM_TAG)]}    { set tag $env(FM_TAG) }
set_svf out/$DESIGN.svf
read_db $DB_FILES
read_verilog -r rtl/$DESIGN.v
set_top r:/WORK/$DESIGN
read_verilog -i [concat $impl $models]
set_top i:/WORK/$DESIGN
match
if {![verify]} { report_failing_points > reports/formal_${tag}_failing.rpt }
report_status > reports/formal_${tag}.rpt
exit
