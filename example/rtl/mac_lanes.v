// Four 8x8 multiply-accumulate lanes: repeated logic with long carry paths.
module mac_lane (
    input             clk,
    input             rst_n,
    input      [7:0]  a,
    input      [7:0]  b,
    output reg [19:0] acc
);
    reg [7:0] a_q, b_q;
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            a_q <= 8'd0;
            b_q <= 8'd0;
            acc <= 20'd0;
        end else begin
            a_q <= a;
            b_q <= b;
            acc <= acc + a_q * b_q;
        end
    end
endmodule

module mac_lanes (
    input         clk,
    input         rst_n,
    input  [31:0] a,
    input  [31:0] b,
    output [79:0] acc
);
    genvar i;
    generate
        for (i = 0; i < 4; i = i + 1) begin : lane
            mac_lane u_mac (
                .clk(clk), .rst_n(rst_n),
                .a(a[8*i +: 8]), .b(b[8*i +: 8]),
                .acc(acc[20*i +: 20])
            );
        end
    endgenerate
endmodule
