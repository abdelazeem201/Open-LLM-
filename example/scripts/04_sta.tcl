# pt_shell -f scripts/04_sta.tcl
source scripts/config.tcl
source scripts/common.tcl
set netlist $OUT/$DESIGN.routed.v
set spef $OUT/$DESIGN.spef
if {[info exists env(STA_NETLIST)]} { set netlist $env(STA_NETLIST) }
if {[info exists env(STA_SPEF)]} { set spef $env(STA_SPEF) }
if {[info exists env(EXTRA_DB)]} { set DB_FILES [concat $DB_FILES $env(EXTRA_DB)] }
set_app_var link_path [concat * $DB_FILES]
read_verilog $netlist
current_design $DESIGN
link_design
read_sdc $OUT/$DESIGN.syn.sdc
if {$spef ne ""} {
    set_propagated_clock [all_clocks]
    read_parasitics -format spef $spef
}
update_timing
report_global_timing                    > $RPT/sta_global.rpt
report_timing -max_paths 100 -nworst 1  > $RPT/sta_setup.rpt
report_timing -delay_type min -max_paths 100 > $RPT/sta_hold.rpt
source scripts/export_paths.tcl          ;# writes critical_paths.csv
file rename -force critical_paths.csv $OUT/critical_paths.csv
exit
