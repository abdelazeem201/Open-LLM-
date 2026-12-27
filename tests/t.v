module top (clk, a, b, q);
input clk; input [3:0] a, b;
output [3:0] q;
wire n0,n1,n2,n3,m0,m1,m2,m3;
NAND2 U0a (.A(a[0]), .B(b[0]), .Y(n0));
INV U0b (.A(n0), .Y(m0));
DFF \q_reg[0]  (.D(m0), .CK(clk), .Q(q[0]));
NAND2 U1a (.A(a[1]), .B(b[1]), .Y(n1));
INV U1b (.A(n1), .Y(m1));
DFF \q_reg[1]  (.D(m1), .CK(clk), .Q(q[1]));
NAND2 U2a (.A(a[2]), .B(b[2]), .Y(n2));
INV U2b (.A(n2), .Y(m2));
DFF \q_reg[2]  (.D(m2), .CK(clk), .Q(q[2]));
NAND2 U3a (.A(a[3]), .B(b[3]), .Y(n3));
INV U3b (.A(n3), .Y(m3));
DFF \q_reg[3]  (.D(m3), .CK(clk), .Q(q[3]));
endmodule
