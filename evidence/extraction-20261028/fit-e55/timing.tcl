project_open probe
create_timing_netlist
read_sdc
set fd [open internal-timing.txt w]
foreach_in_collection op [get_available_operating_conditions] {
 set_operating_conditions $op
 update_timing_netlist
 puts $fd "CORNER $op"
 foreach typ {setup hold} {
  foreach_in_collection path [get_timing_paths -$typ -from_clock service -to_clock service -npaths 1] {
   puts $fd "$typ [get_path_info -slack $path]"
  }
 }
}
close $fd
delete_timing_netlist
project_close
