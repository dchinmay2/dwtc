module top( input [31:0]x_0, input [31:0]x_1, input [31:0]x_2, input [31:0]x_3, input [31:0]x_4, input [31:0]x_5, input [31:0]x_6, input [31:0]x_7, input [31:0]x_8, input [31:0]x_9, input [31:0]x_10, input [31:0]x_11, input [31:0]x_12, input [31:0]x_13, input [31:0]x_14, input [31:0]x_15, output [31:0]cd1_0, output [31:0]cd1_1, output [31:0]cd1_2, output [31:0]cd1_3, output [31:0]cd1_4, output [31:0]cd1_5, output [31:0]cd1_6, output [31:0]cd1_7, output [31:0]cd2_0, output [31:0]cd2_1, output [31:0]cd2_2, output [31:0]cd2_3, output [31:0]cd3_0, output [31:0]cd3_1, output [31:0]cd4_0, output [31:0]ca4_0, input clk, input start, output valid, output busy, input reset); 



	// Generate the array c[1]
	reg [31:0] array_c_0 = 46341; 
	wire [31:0] array_c_wire_0;
	assign  array_c_wire_0 = array_c_0;
	// End the array c[1]




	wire [31:0]s1_0;
	//Proceed with s1_0 = x_0 + x_1
	wire start_addition_HDL_0;
	wire valid_addition_HDL_0;
	wire busy_addition_HDL_0;
	addition_always addition_HDL_0(x_0, x_1, s1_0, clk, start_addition_HDL_0, reset, valid_addition_HDL_0,busy_addition_HDL_0);
	assign start_addition_HDL_0 = start;


	wire [31:0]t1_0;
	//Proceed with t1_0 = x_0 - x_1
	wire start_subtraction_HDL_0;
	wire valid_subtraction_HDL_0;
	wire busy_subtraction_HDL_0;
	Subtraction_always subtraction_HDL_0(x_0, x_1, t1_0, clk, start_subtraction_HDL_0, reset, valid_subtraction_HDL_0,busy_subtraction_HDL_0);
	assign start_subtraction_HDL_0 = start;


	wire [31:0]cd1_0;
	//Proceed with cd1_0 = t1_0 * array_c_wire_0
	wire start_mul_HDL_0;
	wire valid_mul_HDL_0;
	wire busy_mul_HDL_0;
	mul_always mul_HDL_0(t1_0, array_c_wire_0, cd1_0, clk, start_mul_HDL_0, reset, valid_mul_HDL_0,busy_mul_HDL_0);
	assign start_mul_HDL_0 = start;


	wire [31:0]ca1_0;
	//Proceed with ca1_0 = s1_0 * array_c_wire_0
	wire start_mul_HDL_1;
	wire valid_mul_HDL_1;
	wire busy_mul_HDL_1;
	mul_always mul_HDL_1(s1_0, array_c_wire_0, ca1_0, clk, start_mul_HDL_1, reset, valid_mul_HDL_1,busy_mul_HDL_1);
	assign start_mul_HDL_1 = start;


	wire [31:0]s1_1;
	//Proceed with s1_1 = x_2 + x_3
	wire start_addition_HDL_1;
	wire valid_addition_HDL_1;
	wire busy_addition_HDL_1;
	addition_always addition_HDL_1(x_2, x_3, s1_1, clk, start_addition_HDL_1, reset, valid_addition_HDL_1,busy_addition_HDL_1);
	assign start_addition_HDL_1 = start;


	wire [31:0]t1_1;
	//Proceed with t1_1 = x_2 - x_3
	wire start_subtraction_HDL_1;
	wire valid_subtraction_HDL_1;
	wire busy_subtraction_HDL_1;
	Subtraction_always subtraction_HDL_1(x_2, x_3, t1_1, clk, start_subtraction_HDL_1, reset, valid_subtraction_HDL_1,busy_subtraction_HDL_1);
	assign start_subtraction_HDL_1 = start;


	wire [31:0]cd1_1;
	//Proceed with cd1_1 = t1_1 * array_c_wire_0
	wire start_mul_HDL_2;
	wire valid_mul_HDL_2;
	wire busy_mul_HDL_2;
	mul_always mul_HDL_2(t1_1, array_c_wire_0, cd1_1, clk, start_mul_HDL_2, reset, valid_mul_HDL_2,busy_mul_HDL_2);
	assign start_mul_HDL_2 = start;


	wire [31:0]ca1_1;
	//Proceed with ca1_1 = s1_1 * array_c_wire_0
	wire start_mul_HDL_3;
	wire valid_mul_HDL_3;
	wire busy_mul_HDL_3;
	mul_always mul_HDL_3(s1_1, array_c_wire_0, ca1_1, clk, start_mul_HDL_3, reset, valid_mul_HDL_3,busy_mul_HDL_3);
	assign start_mul_HDL_3 = start;


	wire [31:0]s1_2;
	//Proceed with s1_2 = x_4 + x_5
	wire start_addition_HDL_2;
	wire valid_addition_HDL_2;
	wire busy_addition_HDL_2;
	addition_always addition_HDL_2(x_4, x_5, s1_2, clk, start_addition_HDL_2, reset, valid_addition_HDL_2,busy_addition_HDL_2);
	assign start_addition_HDL_2 = start;


	wire [31:0]t1_2;
	//Proceed with t1_2 = x_4 - x_5
	wire start_subtraction_HDL_2;
	wire valid_subtraction_HDL_2;
	wire busy_subtraction_HDL_2;
	Subtraction_always subtraction_HDL_2(x_4, x_5, t1_2, clk, start_subtraction_HDL_2, reset, valid_subtraction_HDL_2,busy_subtraction_HDL_2);
	assign start_subtraction_HDL_2 = start;


	wire [31:0]cd1_2;
	//Proceed with cd1_2 = t1_2 * array_c_wire_0
	wire start_mul_HDL_4;
	wire valid_mul_HDL_4;
	wire busy_mul_HDL_4;
	mul_always mul_HDL_4(t1_2, array_c_wire_0, cd1_2, clk, start_mul_HDL_4, reset, valid_mul_HDL_4,busy_mul_HDL_4);
	assign start_mul_HDL_4 = start;


	wire [31:0]ca1_2;
	//Proceed with ca1_2 = s1_2 * array_c_wire_0
	wire start_mul_HDL_5;
	wire valid_mul_HDL_5;
	wire busy_mul_HDL_5;
	mul_always mul_HDL_5(s1_2, array_c_wire_0, ca1_2, clk, start_mul_HDL_5, reset, valid_mul_HDL_5,busy_mul_HDL_5);
	assign start_mul_HDL_5 = start;


	wire [31:0]s1_3;
	//Proceed with s1_3 = x_6 + x_7
	wire start_addition_HDL_3;
	wire valid_addition_HDL_3;
	wire busy_addition_HDL_3;
	addition_always addition_HDL_3(x_6, x_7, s1_3, clk, start_addition_HDL_3, reset, valid_addition_HDL_3,busy_addition_HDL_3);
	assign start_addition_HDL_3 = start;


	wire [31:0]t1_3;
	//Proceed with t1_3 = x_6 - x_7
	wire start_subtraction_HDL_3;
	wire valid_subtraction_HDL_3;
	wire busy_subtraction_HDL_3;
	Subtraction_always subtraction_HDL_3(x_6, x_7, t1_3, clk, start_subtraction_HDL_3, reset, valid_subtraction_HDL_3,busy_subtraction_HDL_3);
	assign start_subtraction_HDL_3 = start;


	wire [31:0]cd1_3;
	//Proceed with cd1_3 = t1_3 * array_c_wire_0
	wire start_mul_HDL_6;
	wire valid_mul_HDL_6;
	wire busy_mul_HDL_6;
	mul_always mul_HDL_6(t1_3, array_c_wire_0, cd1_3, clk, start_mul_HDL_6, reset, valid_mul_HDL_6,busy_mul_HDL_6);
	assign start_mul_HDL_6 = start;


	wire [31:0]ca1_3;
	//Proceed with ca1_3 = s1_3 * array_c_wire_0
	wire start_mul_HDL_7;
	wire valid_mul_HDL_7;
	wire busy_mul_HDL_7;
	mul_always mul_HDL_7(s1_3, array_c_wire_0, ca1_3, clk, start_mul_HDL_7, reset, valid_mul_HDL_7,busy_mul_HDL_7);
	assign start_mul_HDL_7 = start;


	wire [31:0]s1_4;
	//Proceed with s1_4 = x_8 + x_9
	wire start_addition_HDL_4;
	wire valid_addition_HDL_4;
	wire busy_addition_HDL_4;
	addition_always addition_HDL_4(x_8, x_9, s1_4, clk, start_addition_HDL_4, reset, valid_addition_HDL_4,busy_addition_HDL_4);
	assign start_addition_HDL_4 = start;


	wire [31:0]t1_4;
	//Proceed with t1_4 = x_8 - x_9
	wire start_subtraction_HDL_4;
	wire valid_subtraction_HDL_4;
	wire busy_subtraction_HDL_4;
	Subtraction_always subtraction_HDL_4(x_8, x_9, t1_4, clk, start_subtraction_HDL_4, reset, valid_subtraction_HDL_4,busy_subtraction_HDL_4);
	assign start_subtraction_HDL_4 = start;


	wire [31:0]cd1_4;
	//Proceed with cd1_4 = t1_4 * array_c_wire_0
	wire start_mul_HDL_8;
	wire valid_mul_HDL_8;
	wire busy_mul_HDL_8;
	mul_always mul_HDL_8(t1_4, array_c_wire_0, cd1_4, clk, start_mul_HDL_8, reset, valid_mul_HDL_8,busy_mul_HDL_8);
	assign start_mul_HDL_8 = start;


	wire [31:0]ca1_4;
	//Proceed with ca1_4 = s1_4 * array_c_wire_0
	wire start_mul_HDL_9;
	wire valid_mul_HDL_9;
	wire busy_mul_HDL_9;
	mul_always mul_HDL_9(s1_4, array_c_wire_0, ca1_4, clk, start_mul_HDL_9, reset, valid_mul_HDL_9,busy_mul_HDL_9);
	assign start_mul_HDL_9 = start;


	wire [31:0]s1_5;
	//Proceed with s1_5 = x_10 + x_11
	wire start_addition_HDL_5;
	wire valid_addition_HDL_5;
	wire busy_addition_HDL_5;
	addition_always addition_HDL_5(x_10, x_11, s1_5, clk, start_addition_HDL_5, reset, valid_addition_HDL_5,busy_addition_HDL_5);
	assign start_addition_HDL_5 = start;


	wire [31:0]t1_5;
	//Proceed with t1_5 = x_10 - x_11
	wire start_subtraction_HDL_5;
	wire valid_subtraction_HDL_5;
	wire busy_subtraction_HDL_5;
	Subtraction_always subtraction_HDL_5(x_10, x_11, t1_5, clk, start_subtraction_HDL_5, reset, valid_subtraction_HDL_5,busy_subtraction_HDL_5);
	assign start_subtraction_HDL_5 = start;


	wire [31:0]cd1_5;
	//Proceed with cd1_5 = t1_5 * array_c_wire_0
	wire start_mul_HDL_10;
	wire valid_mul_HDL_10;
	wire busy_mul_HDL_10;
	mul_always mul_HDL_10(t1_5, array_c_wire_0, cd1_5, clk, start_mul_HDL_10, reset, valid_mul_HDL_10,busy_mul_HDL_10);
	assign start_mul_HDL_10 = start;


	wire [31:0]ca1_5;
	//Proceed with ca1_5 = s1_5 * array_c_wire_0
	wire start_mul_HDL_11;
	wire valid_mul_HDL_11;
	wire busy_mul_HDL_11;
	mul_always mul_HDL_11(s1_5, array_c_wire_0, ca1_5, clk, start_mul_HDL_11, reset, valid_mul_HDL_11,busy_mul_HDL_11);
	assign start_mul_HDL_11 = start;


	wire [31:0]s1_6;
	//Proceed with s1_6 = x_12 + x_13
	wire start_addition_HDL_6;
	wire valid_addition_HDL_6;
	wire busy_addition_HDL_6;
	addition_always addition_HDL_6(x_12, x_13, s1_6, clk, start_addition_HDL_6, reset, valid_addition_HDL_6,busy_addition_HDL_6);
	assign start_addition_HDL_6 = start;


	wire [31:0]t1_6;
	//Proceed with t1_6 = x_12 - x_13
	wire start_subtraction_HDL_6;
	wire valid_subtraction_HDL_6;
	wire busy_subtraction_HDL_6;
	Subtraction_always subtraction_HDL_6(x_12, x_13, t1_6, clk, start_subtraction_HDL_6, reset, valid_subtraction_HDL_6,busy_subtraction_HDL_6);
	assign start_subtraction_HDL_6 = start;


	wire [31:0]cd1_6;
	//Proceed with cd1_6 = t1_6 * array_c_wire_0
	wire start_mul_HDL_12;
	wire valid_mul_HDL_12;
	wire busy_mul_HDL_12;
	mul_always mul_HDL_12(t1_6, array_c_wire_0, cd1_6, clk, start_mul_HDL_12, reset, valid_mul_HDL_12,busy_mul_HDL_12);
	assign start_mul_HDL_12 = start;


	wire [31:0]ca1_6;
	//Proceed with ca1_6 = s1_6 * array_c_wire_0
	wire start_mul_HDL_13;
	wire valid_mul_HDL_13;
	wire busy_mul_HDL_13;
	mul_always mul_HDL_13(s1_6, array_c_wire_0, ca1_6, clk, start_mul_HDL_13, reset, valid_mul_HDL_13,busy_mul_HDL_13);
	assign start_mul_HDL_13 = start;


	wire [31:0]s1_7;
	//Proceed with s1_7 = x_14 + x_15
	wire start_addition_HDL_7;
	wire valid_addition_HDL_7;
	wire busy_addition_HDL_7;
	addition_always addition_HDL_7(x_14, x_15, s1_7, clk, start_addition_HDL_7, reset, valid_addition_HDL_7,busy_addition_HDL_7);
	assign start_addition_HDL_7 = start;


	wire [31:0]t1_7;
	//Proceed with t1_7 = x_14 - x_15
	wire start_subtraction_HDL_7;
	wire valid_subtraction_HDL_7;
	wire busy_subtraction_HDL_7;
	Subtraction_always subtraction_HDL_7(x_14, x_15, t1_7, clk, start_subtraction_HDL_7, reset, valid_subtraction_HDL_7,busy_subtraction_HDL_7);
	assign start_subtraction_HDL_7 = start;


	wire [31:0]cd1_7;
	//Proceed with cd1_7 = t1_7 * array_c_wire_0
	wire start_mul_HDL_14;
	wire valid_mul_HDL_14;
	wire busy_mul_HDL_14;
	mul_always mul_HDL_14(t1_7, array_c_wire_0, cd1_7, clk, start_mul_HDL_14, reset, valid_mul_HDL_14,busy_mul_HDL_14);
	assign start_mul_HDL_14 = start;


	wire [31:0]ca1_7;
	//Proceed with ca1_7 = s1_7 * array_c_wire_0
	wire start_mul_HDL_15;
	wire valid_mul_HDL_15;
	wire busy_mul_HDL_15;
	mul_always mul_HDL_15(s1_7, array_c_wire_0, ca1_7, clk, start_mul_HDL_15, reset, valid_mul_HDL_15,busy_mul_HDL_15);
	assign start_mul_HDL_15 = start;


	wire [31:0]s2_0;
	//Proceed with s2_0 = ca1_0 + ca1_1
	wire start_addition_HDL_8;
	wire valid_addition_HDL_8;
	wire busy_addition_HDL_8;
	addition_always addition_HDL_8(ca1_0, ca1_1, s2_0, clk, start_addition_HDL_8, reset, valid_addition_HDL_8,busy_addition_HDL_8);
	assign start_addition_HDL_8 = start;


	wire [31:0]t2_0;
	//Proceed with t2_0 = ca1_0 - ca1_1
	wire start_subtraction_HDL_8;
	wire valid_subtraction_HDL_8;
	wire busy_subtraction_HDL_8;
	Subtraction_always subtraction_HDL_8(ca1_0, ca1_1, t2_0, clk, start_subtraction_HDL_8, reset, valid_subtraction_HDL_8,busy_subtraction_HDL_8);
	assign start_subtraction_HDL_8 = start;


	wire [31:0]cd2_0;
	//Proceed with cd2_0 = t2_0 * array_c_wire_0
	wire start_mul_HDL_16;
	wire valid_mul_HDL_16;
	wire busy_mul_HDL_16;
	mul_always mul_HDL_16(t2_0, array_c_wire_0, cd2_0, clk, start_mul_HDL_16, reset, valid_mul_HDL_16,busy_mul_HDL_16);
	assign start_mul_HDL_16 = start;


	wire [31:0]ca2_0;
	//Proceed with ca2_0 = s2_0 * array_c_wire_0
	wire start_mul_HDL_17;
	wire valid_mul_HDL_17;
	wire busy_mul_HDL_17;
	mul_always mul_HDL_17(s2_0, array_c_wire_0, ca2_0, clk, start_mul_HDL_17, reset, valid_mul_HDL_17,busy_mul_HDL_17);
	assign start_mul_HDL_17 = start;


	wire [31:0]s2_1;
	//Proceed with s2_1 = ca1_2 + ca1_3
	wire start_addition_HDL_9;
	wire valid_addition_HDL_9;
	wire busy_addition_HDL_9;
	addition_always addition_HDL_9(ca1_2, ca1_3, s2_1, clk, start_addition_HDL_9, reset, valid_addition_HDL_9,busy_addition_HDL_9);
	assign start_addition_HDL_9 = start;


	wire [31:0]t2_1;
	//Proceed with t2_1 = ca1_2 - ca1_3
	wire start_subtraction_HDL_9;
	wire valid_subtraction_HDL_9;
	wire busy_subtraction_HDL_9;
	Subtraction_always subtraction_HDL_9(ca1_2, ca1_3, t2_1, clk, start_subtraction_HDL_9, reset, valid_subtraction_HDL_9,busy_subtraction_HDL_9);
	assign start_subtraction_HDL_9 = start;


	wire [31:0]cd2_1;
	//Proceed with cd2_1 = t2_1 * array_c_wire_0
	wire start_mul_HDL_18;
	wire valid_mul_HDL_18;
	wire busy_mul_HDL_18;
	mul_always mul_HDL_18(t2_1, array_c_wire_0, cd2_1, clk, start_mul_HDL_18, reset, valid_mul_HDL_18,busy_mul_HDL_18);
	assign start_mul_HDL_18 = start;


	wire [31:0]ca2_1;
	//Proceed with ca2_1 = s2_1 * array_c_wire_0
	wire start_mul_HDL_19;
	wire valid_mul_HDL_19;
	wire busy_mul_HDL_19;
	mul_always mul_HDL_19(s2_1, array_c_wire_0, ca2_1, clk, start_mul_HDL_19, reset, valid_mul_HDL_19,busy_mul_HDL_19);
	assign start_mul_HDL_19 = start;


	wire [31:0]s2_2;
	//Proceed with s2_2 = ca1_4 + ca1_5
	wire start_addition_HDL_10;
	wire valid_addition_HDL_10;
	wire busy_addition_HDL_10;
	addition_always addition_HDL_10(ca1_4, ca1_5, s2_2, clk, start_addition_HDL_10, reset, valid_addition_HDL_10,busy_addition_HDL_10);
	assign start_addition_HDL_10 = start;


	wire [31:0]t2_2;
	//Proceed with t2_2 = ca1_4 - ca1_5
	wire start_subtraction_HDL_10;
	wire valid_subtraction_HDL_10;
	wire busy_subtraction_HDL_10;
	Subtraction_always subtraction_HDL_10(ca1_4, ca1_5, t2_2, clk, start_subtraction_HDL_10, reset, valid_subtraction_HDL_10,busy_subtraction_HDL_10);
	assign start_subtraction_HDL_10 = start;


	wire [31:0]cd2_2;
	//Proceed with cd2_2 = t2_2 * array_c_wire_0
	wire start_mul_HDL_20;
	wire valid_mul_HDL_20;
	wire busy_mul_HDL_20;
	mul_always mul_HDL_20(t2_2, array_c_wire_0, cd2_2, clk, start_mul_HDL_20, reset, valid_mul_HDL_20,busy_mul_HDL_20);
	assign start_mul_HDL_20 = start;


	wire [31:0]ca2_2;
	//Proceed with ca2_2 = s2_2 * array_c_wire_0
	wire start_mul_HDL_21;
	wire valid_mul_HDL_21;
	wire busy_mul_HDL_21;
	mul_always mul_HDL_21(s2_2, array_c_wire_0, ca2_2, clk, start_mul_HDL_21, reset, valid_mul_HDL_21,busy_mul_HDL_21);
	assign start_mul_HDL_21 = start;


	wire [31:0]s2_3;
	//Proceed with s2_3 = ca1_6 + ca1_7
	wire start_addition_HDL_11;
	wire valid_addition_HDL_11;
	wire busy_addition_HDL_11;
	addition_always addition_HDL_11(ca1_6, ca1_7, s2_3, clk, start_addition_HDL_11, reset, valid_addition_HDL_11,busy_addition_HDL_11);
	assign start_addition_HDL_11 = start;


	wire [31:0]t2_3;
	//Proceed with t2_3 = ca1_6 - ca1_7
	wire start_subtraction_HDL_11;
	wire valid_subtraction_HDL_11;
	wire busy_subtraction_HDL_11;
	Subtraction_always subtraction_HDL_11(ca1_6, ca1_7, t2_3, clk, start_subtraction_HDL_11, reset, valid_subtraction_HDL_11,busy_subtraction_HDL_11);
	assign start_subtraction_HDL_11 = start;


	wire [31:0]cd2_3;
	//Proceed with cd2_3 = t2_3 * array_c_wire_0
	wire start_mul_HDL_22;
	wire valid_mul_HDL_22;
	wire busy_mul_HDL_22;
	mul_always mul_HDL_22(t2_3, array_c_wire_0, cd2_3, clk, start_mul_HDL_22, reset, valid_mul_HDL_22,busy_mul_HDL_22);
	assign start_mul_HDL_22 = start;


	wire [31:0]ca2_3;
	//Proceed with ca2_3 = s2_3 * array_c_wire_0
	wire start_mul_HDL_23;
	wire valid_mul_HDL_23;
	wire busy_mul_HDL_23;
	mul_always mul_HDL_23(s2_3, array_c_wire_0, ca2_3, clk, start_mul_HDL_23, reset, valid_mul_HDL_23,busy_mul_HDL_23);
	assign start_mul_HDL_23 = start;


	wire [31:0]s3_0;
	//Proceed with s3_0 = ca2_0 + ca2_1
	wire start_addition_HDL_12;
	wire valid_addition_HDL_12;
	wire busy_addition_HDL_12;
	addition_always addition_HDL_12(ca2_0, ca2_1, s3_0, clk, start_addition_HDL_12, reset, valid_addition_HDL_12,busy_addition_HDL_12);
	assign start_addition_HDL_12 = start;


	wire [31:0]t3_0;
	//Proceed with t3_0 = ca2_0 - ca2_1
	wire start_subtraction_HDL_12;
	wire valid_subtraction_HDL_12;
	wire busy_subtraction_HDL_12;
	Subtraction_always subtraction_HDL_12(ca2_0, ca2_1, t3_0, clk, start_subtraction_HDL_12, reset, valid_subtraction_HDL_12,busy_subtraction_HDL_12);
	assign start_subtraction_HDL_12 = start;


	wire [31:0]cd3_0;
	//Proceed with cd3_0 = t3_0 * array_c_wire_0
	wire start_mul_HDL_24;
	wire valid_mul_HDL_24;
	wire busy_mul_HDL_24;
	mul_always mul_HDL_24(t3_0, array_c_wire_0, cd3_0, clk, start_mul_HDL_24, reset, valid_mul_HDL_24,busy_mul_HDL_24);
	assign start_mul_HDL_24 = start;


	wire [31:0]ca3_0;
	//Proceed with ca3_0 = s3_0 * array_c_wire_0
	wire start_mul_HDL_25;
	wire valid_mul_HDL_25;
	wire busy_mul_HDL_25;
	mul_always mul_HDL_25(s3_0, array_c_wire_0, ca3_0, clk, start_mul_HDL_25, reset, valid_mul_HDL_25,busy_mul_HDL_25);
	assign start_mul_HDL_25 = start;


	wire [31:0]s3_1;
	//Proceed with s3_1 = ca2_2 + ca2_3
	wire start_addition_HDL_13;
	wire valid_addition_HDL_13;
	wire busy_addition_HDL_13;
	addition_always addition_HDL_13(ca2_2, ca2_3, s3_1, clk, start_addition_HDL_13, reset, valid_addition_HDL_13,busy_addition_HDL_13);
	assign start_addition_HDL_13 = start;


	wire [31:0]t3_1;
	//Proceed with t3_1 = ca2_2 - ca2_3
	wire start_subtraction_HDL_13;
	wire valid_subtraction_HDL_13;
	wire busy_subtraction_HDL_13;
	Subtraction_always subtraction_HDL_13(ca2_2, ca2_3, t3_1, clk, start_subtraction_HDL_13, reset, valid_subtraction_HDL_13,busy_subtraction_HDL_13);
	assign start_subtraction_HDL_13 = start;


	wire [31:0]cd3_1;
	//Proceed with cd3_1 = t3_1 * array_c_wire_0
	wire start_mul_HDL_26;
	wire valid_mul_HDL_26;
	wire busy_mul_HDL_26;
	mul_always mul_HDL_26(t3_1, array_c_wire_0, cd3_1, clk, start_mul_HDL_26, reset, valid_mul_HDL_26,busy_mul_HDL_26);
	assign start_mul_HDL_26 = start;


	wire [31:0]ca3_1;
	//Proceed with ca3_1 = s3_1 * array_c_wire_0
	wire start_mul_HDL_27;
	wire valid_mul_HDL_27;
	wire busy_mul_HDL_27;
	mul_always mul_HDL_27(s3_1, array_c_wire_0, ca3_1, clk, start_mul_HDL_27, reset, valid_mul_HDL_27,busy_mul_HDL_27);
	assign start_mul_HDL_27 = start;


	wire [31:0]s4_0;
	//Proceed with s4_0 = ca3_0 + ca3_1
	wire start_addition_HDL_14;
	wire valid_addition_HDL_14;
	wire busy_addition_HDL_14;
	addition_always addition_HDL_14(ca3_0, ca3_1, s4_0, clk, start_addition_HDL_14, reset, valid_addition_HDL_14,busy_addition_HDL_14);
	assign start_addition_HDL_14 = start;


	wire [31:0]t4_0;
	//Proceed with t4_0 = ca3_0 - ca3_1
	wire start_subtraction_HDL_14;
	wire valid_subtraction_HDL_14;
	wire busy_subtraction_HDL_14;
	Subtraction_always subtraction_HDL_14(ca3_0, ca3_1, t4_0, clk, start_subtraction_HDL_14, reset, valid_subtraction_HDL_14,busy_subtraction_HDL_14);
	assign start_subtraction_HDL_14 = start;


	wire [31:0]cd4_0;
	//Proceed with cd4_0 = t4_0 * array_c_wire_0
	wire start_mul_HDL_28;
	wire valid_mul_HDL_28;
	wire busy_mul_HDL_28;
	mul_always mul_HDL_28(t4_0, array_c_wire_0, cd4_0, clk, start_mul_HDL_28, reset, valid_mul_HDL_28,busy_mul_HDL_28);
	assign start_mul_HDL_28 = start;


	wire [31:0]ca4_0;
	//Proceed with ca4_0 = s4_0 * array_c_wire_0
	wire start_mul_HDL_29;
	wire valid_mul_HDL_29;
	wire busy_mul_HDL_29;
	mul_always mul_HDL_29(s4_0, array_c_wire_0, ca4_0, clk, start_mul_HDL_29, reset, valid_mul_HDL_29,busy_mul_HDL_29);
	assign start_mul_HDL_29 = start;


	assign valid = valid_mul_HDL_29;
	assign busy = busy_mul_HDL_29;
endmodule