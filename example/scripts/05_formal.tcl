# fm_shell -f scripts/05_formal.tcl   (RTL versus routed netlist)
source scripts/config.tcl
set_svf out/$DESIGN.svf
read_db $DB_FILES
read_verilog -r rtl/$DESIGN.v
set_top r:/WORK/$DESIGN
read_verilog -i out/$DESIGN.routed.v
set_top i:/WORK/$DESIGN
match
if {![verify]} { report_failing_points > reports/formal_failing.rpt }
report_status > reports/formal.rpt
exit
