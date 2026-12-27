# pt_shell -f scripts/04_sta.tcl
source scripts/config.tcl
set_app_var link_path [concat * $DB_FILES]
read_verilog out/$DESIGN.routed.v
current_design $DESIGN
link_design
read_sdc out/$DESIGN.syn.sdc
set_propagated_clock [all_clocks]
read_parasitics -format spef out/$DESIGN.spef
update_timing
report_global_timing                    > reports/sta_global.rpt
report_timing -max_paths 100 -nworst 1  > reports/sta_setup.rpt
report_timing -delay_type min -max_paths 100 > reports/sta_hold.rpt
source scripts/export_paths.tcl          ;# writes critical_paths.csv
file rename -force critical_paths.csv out/critical_paths.csv
exit
