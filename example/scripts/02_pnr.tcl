# icc2_shell -f scripts/02_pnr.tcl
source scripts/config.tcl
file mkdir out reports
set netlist out/$DESIGN.syn.v
if {[info exists env(PNR_NETLIST)]} { set netlist $env(PNR_NETLIST) }
if {[info exists env(EXTRA_NDM)]} { set NDM_LIBS [concat $NDM_LIBS $env(EXTRA_NDM)] }
if {[info exists env(EXTRA_GDS)]} { set GDS_FILES [concat $GDS_FILES $env(EXTRA_GDS)] }
file delete -force work/$DESIGN.dlib
create_lib work/$DESIGN.dlib -technology $TECH_FILE -ref_libs $NDM_LIBS
read_verilog -top $DESIGN $netlist
link_block

read_parasitic_tech -tlup $TLUP_FILE -layermap $TLUP_MAP -name tlu
remove_modes -all; remove_corners -all; remove_scenarios -all
create_mode func
create_corner slow
create_scenario -name func_slow -mode func -corner slow
set_parasitic_parameters -early_spec tlu -late_spec tlu
read_sdc out/$DESIGN.syn.sdc

foreach l $H_LAYERS { set_attribute [get_layers $l] routing_direction horizontal }
foreach l $V_LAYERS { set_attribute [get_layers $l] routing_direction vertical }

# Floorplan
initialize_floorplan -core_utilization 0.60 -core_offset 5
place_pins -self

# Power grid
create_net -power VDD
create_net -ground VSS
connect_pg_net -automatic
create_pg_std_cell_conn_pattern rail -layers $RAIL_LAYER -rail_width $RAIL_WIDTH
set_pg_strategy rail_s -core -pattern {{name: rail} {nets: {VDD VSS}}}
lassign $MESH_H hl hw hp
lassign $MESH_V vl vw vp
create_pg_mesh_pattern mesh -layers [list \
    [list [list horizontal_layer: $hl] [list width: $hw] [list pitch: $hp]] \
    [list [list vertical_layer: $vl] [list width: $vw] [list pitch: $vp]]]
set_pg_strategy mesh_s -core -pattern {{name: mesh} {nets: {VDD VSS}}}
compile_pg -strategies {mesh_s rail_s}

# Placement, CTS, routing
place_opt
save_block -as placed
clock_opt
save_block -as cts
route_auto
route_opt
create_stdcell_fillers -lib_cells [get_lib_cells $FILLERS]
connect_pg_net -automatic
save_block -as routed

check_routes > reports/check_routes.rpt
check_lvs    > reports/check_lvs.rpt
report_qor   > reports/pnr_qor.rpt
report_power > reports/pnr_power.rpt
write_verilog out/$DESIGN.routed.v
write_gds -hierarchy all -long_names -layer_map $GDS_MAP \
    -merge_files $GDS_FILES out/$DESIGN.gds
save_lib
exit
