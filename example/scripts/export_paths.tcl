# Run inside pt_shell AFTER link_design and read_sdc (and read_parasitics if post-layout).
# Writes one row per (path, cell): path_id,slack,instance
set out [open critical_paths.csv w]
puts $out "path,slack,instance"
set i 0
set paths [get_timing_paths -delay_type max -max_paths 2000 -nworst 1]
foreach_in_collection p $paths {
    set slack [get_attribute $p slack]
    set seen [dict create]
    foreach_in_collection pt [get_attribute $p points] {
        set obj [get_attribute $pt object]
        if {[get_attribute $obj object_class] ne "pin"} continue
        set inst [get_attribute [get_cells -of_objects $obj] full_name]
        if {![dict exists $seen $inst]} {
            puts $out "$i,$slack,$inst"
            dict set seen $inst 1
        }
    }
    incr i
}
close $out
