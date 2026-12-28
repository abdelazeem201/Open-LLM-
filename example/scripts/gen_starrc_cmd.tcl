source scripts/config.tcl
source scripts/common.tcl
file mkdir work
set f [open work/starrc.cmd w]
puts $f "BLOCK: routed
NDM_DATABASE: $WORK/$DESIGN.dlib
TCAD_GRD_FILE: $NXTGRD
MAPPING_FILE: $STARRC_MAP
EXTRACTION: RC
COUPLE_TO_GROUND: NO
NETLIST_FORMAT: SPEF
NETLIST_FILE: $OUT/$DESIGN.spef
STAR_DIRECTORY: $WORK/star"
close $f
