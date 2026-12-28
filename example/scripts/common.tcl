# Sourced after config.tcl. The DESIGN environment variable overrides config.tcl.
if {[info exists env(DESIGN)]} { set DESIGN $env(DESIGN) }
set DDIR designs/$DESIGN
set OUT  out/$DESIGN
set RPT  reports/$DESIGN
set WORK work/$DESIGN
file mkdir $OUT $RPT $WORK
