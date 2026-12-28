# Copy to config.tcl and point every variable at YOUR PDK. Do not commit config.tcl.
set DESIGN     mac_lanes                                    ;# used when running a script by hand
set PDK        /path/to/pdk
set DB_FILES   [list $PDK/lib/stdcell_ss.db]                ;# logic libraries
set NDM_LIBS   [list $PDK/ndm/stdcell.ndm]                  ;# ICC II reference libs
set GDS_FILES  [list $PDK/gds/stdcell.gds]
set TECH_FILE  $PDK/tech/tech.tf
set TLUP_FILE  $PDK/tech/max.tluplus
set TLUP_MAP   $PDK/tech/tluplus.map
set GDS_MAP    $PDK/tech/gdsout.map
set NXTGRD     $PDK/tech/max.nxtgrd                         ;# StarRC
set STARRC_MAP $PDK/tech/starrc.map
set H_LAYERS   {M1 M3 M5 M7}                                ;# preferred directions
set V_LAYERS   {M2 M4 M6 M8}
set RAIL_LAYER M1
set RAIL_WIDTH 0.06
set MESH_H     {M7 0.4 12}                                  ;# layer width pitch
set MESH_V     {M8 0.4 12}
set FILLERS    {*/FILL*}
