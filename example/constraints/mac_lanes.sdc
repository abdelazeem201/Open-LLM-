# Values are in ns. Tune the period until you have some critical paths.
set CLK_PERIOD 2.0
create_clock -name clk -period $CLK_PERIOD [get_ports clk]
set_clock_uncertainty 0.10 [get_clocks clk]
set_input_delay  0.20 -clock clk [remove_from_collection [all_inputs] [get_ports clk]]
set_output_delay 0.20 -clock clk [all_outputs]
set_false_path -from [get_ports rst_n]
