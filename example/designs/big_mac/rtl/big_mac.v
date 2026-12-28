// Scalable stress design: a systolic array of 32x32 multiply-accumulate lanes.
// Each lane has at least 1024 partial-product bits plus about 1000 adder cells,
// so the default 256 lanes exceed 1 million gate equivalents (not yet synthesized).
// Every lane sees differently delayed operands and drives the output chain,
// so synthesis cannot merge or remove lanes.
module big_mac_lane (
    input             clk,
    input             rst_n,
    input      [31:0] a_in,
    input      [31:0] b_in,
    input      [63:0] chain_in,
    output reg [31:0] a_out,
    output reg [31:0] b_out,
    output reg [63:0] chain_out
);
    reg [31:0] b_mid;
    reg [63:0] prod;
    reg [63:0] acc;
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            a_out     <= 32'd0;
            b_mid     <= 32'd0;
            b_out     <= 32'd0;
            prod      <= 64'd0;
            acc       <= 64'd0;
            chain_out <= 64'd0;
        end else begin
            a_out     <= a_in;
            b_mid     <= b_in;
            b_out     <= b_mid;
            prod      <= a_out * b_out;
            acc       <= acc + prod;
            chain_out <= chain_in ^ acc;
        end
    end
endmodule

module big_mac #(
    parameter LANES = 256
) (
    input         clk,
    input         rst_n,
    input  [31:0] a,
    input  [31:0] b,
    output [63:0] result
);
    wire [31:0] a_bus [0:LANES];
    wire [31:0] b_bus [0:LANES];
    wire [63:0] c_bus [0:LANES];

    assign a_bus[0] = a;
    assign b_bus[0] = b;
    assign c_bus[0] = 64'd0;
    assign result   = c_bus[LANES];

    genvar i;
    generate
        for (i = 0; i < LANES; i = i + 1) begin : lane
            big_mac_lane u_lane (
                .clk(clk), .rst_n(rst_n),
                .a_in(a_bus[i]), .b_in(b_bus[i]), .chain_in(c_bus[i]),
                .a_out(a_bus[i+1]), .b_out(b_bus[i+1]), .chain_out(c_bus[i+1])
            );
        end
    endgenerate
endmodule
