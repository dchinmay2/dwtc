# Synthesis results (yosys synth_xilinx, 16-bit input)

## Level 4 wavedec, no DSP slices

| Architecture | LUT | FF | CARRY4 | Max error (LSB) | RMS error |
|---|---:|---:|---:|---:|---:|
| Direct translation (VeriPy-style baseline) | 1567 | 636 | 150 | 5.5 | 0.927 |
| Template, scaling every level (midterm) | 1273 | 172 | 111 | 5.5 | 0.927 |
| Template, deferred scaling | 485 | 170 | 60 | 1.62 | 0.432 |
| Template, deferred scaling, one shared add/sub | 334 | 343 | 39 | 1.62 | 0.432 |

## Level 4 wavedec, DSP inference on

| Architecture | LUT | FF | DSP |
|---|---:|---:|---:|
| Direct translation (VeriPy-style baseline) | 78 | 332 | 8 |
| Template, scaling every level (midterm) | 1279 | 172 | 0 |
| Template, deferred scaling | 485 | 170 | 0 |
| Template, deferred scaling, one shared add/sub | 334 | 343 | 0 |

## LUTs by level, no DSP slices

| Level | direct | v1 | deferred | serial |
|---|---:|---:|---:|---:|
| 1 | 498 / 159 | 305 / 52 | 305 / 52 | 195 / 105 |
| 2 | 754 / 310 | 605 / 90 | 198 / 90 | 216 / 181 |
| 3 | 1150 / 469 | 934 / 130 | 632 / 130 | 292 / 261 |
| 4 | 1567 / 636 | 1273 / 172 | 485 / 170 | 334 / 343 |
| 5 | 2003 / 811 | 1638 / 216 | 961 / 213 | 413 / 431 |

(LUT / FF)

## denoise_l4 example (general-arithmetic tier), no DSP

| Architecture | LUT | FF | CARRY4 |
|---|---:|---:|---:|
| Direct translation (VeriPy-style baseline) | 2873 | 782 | 203 |
| Template, scaling every level (midterm) | 2182 | 294 | 162 |
| Template, deferred scaling | 1371 | 291 | 108 |
| Template, deferred scaling, one shared add/sub | 1253 | 473 | 90 |
