source scripts/config.tcl
set f [open work/starrc.cmd w]
puts $f "BLOCK: routed
NDM_DATABASE: work/$DESIGN.dlib
TCAD_GRD_FILE: $NXTGRD
MAPPING_FILE: $STARRC_MAP
EXTRACTION: RC
COUPLE_TO_GROUND: NO
NETLIST_FORMAT: SPEF
NETLIST_FILE: out/$DESIGN.spef
STAR_DIRECTORY: work/star"
close $f
