# Haar DWT, 4 levels, on a block of 16 samples, written for VeriPy's unrolled flow.
import math
import lib_para
lib_para.Address_counter = -1
from Addition_Gen import Addition_V
from Subtraction_Gen import Subtraction_V
from Multiplication_Gen import Multiplication_V
from number_to_hex_Input import number_to_hex
from output_define import output_define
from input_define import input_define
from array_define_content import array_define_content

N, LEVEL = 16, 4
for i in range(N):
    input_define(f"x_{i}")
array_define_content("c", [number_to_hex(1 / math.sqrt(2))])
cur = [f"x_{i}" for i in range(N)]
for j in range(1, LEVEL + 1):
    nxt = []
    for k in range(len(cur) // 2):
        a, b = cur[2 * k], cur[2 * k + 1]
        Addition_V(f"s{j}_{k}", a, b)
        Subtraction_V(f"t{j}_{k}", a, b)
        Multiplication_V(f"cd{j}_{k}", f"t{j}_{k}", "array_c_wire_0")
        Multiplication_V(f"ca{j}_{k}", f"s{j}_{k}", "array_c_wire_0")
        output_define(f"cd{j}_{k}")
        nxt.append(f"ca{j}_{k}")
    cur = nxt
output_define(cur[0])

from Verilog_Generation import PyToVer
PyToVer("top")
