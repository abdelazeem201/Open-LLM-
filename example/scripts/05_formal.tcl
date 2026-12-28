# fm_shell -f scripts/05_formal.tcl   (RTL versus routed netlist)
source scripts/config.tcl
source scripts/common.tcl
set impl $OUT/$DESIGN.routed.v
set models ""
set tag final
if {[info exists env(FM_IMPL)]}   { set impl $env(FM_IMPL) }
if {[info exists env(FM_MODELS)]} { set models $env(FM_MODELS) }
if {[info exists env(FM_TAG)]}    { set tag $env(FM_TAG) }
set_svf $OUT/$DESIGN.svf
read_db $DB_FILES
read_verilog -r [glob $DDIR/rtl/*.v]
set_top r:/WORK/$DESIGN
read_verilog -i [concat $impl $models]
set_top i:/WORK/$DESIGN
match
if {![verify]} { report_failing_points > $RPT/formal_${tag}_failing.rpt }
report_status > $RPT/formal_${tag}.rpt
exit
