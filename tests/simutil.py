"""Helpers shared by the end-to-end tests: a Python reference and a simulator."""

import random
import subprocess
import sys
import types

import numpy as np

from dwtc import haar

FRAC = 15


def samples(n, width=16, seed=1):
    rng = random.Random(seed)
    lo, hi = -(1 << (width - 1)), (1 << (width - 1)) - 1
    return [rng.randint(lo, hi) for _ in range(n - 8)] + [lo] * 4 + [hi] * 4


def _shim(arch="v1"):
    """A pywt stand-in whose transforms are the template's integer model.

    Running the user's own function against it gives the exact integers the
    hardware must produce, so the general-arithmetic tier is checked against
    Python's semantics rather than against the compiler's own IR.
    """
    m = types.ModuleType("pywt")

    def wavedec(data, wavelet, mode="symmetric", level=None, axis=-1):
        model = haar.ARCHS[arch][1]
        return [np.array(b, dtype=np.int64) for b in model(list(data), level, FRAC)]

    def dwt(data, wavelet, mode="symmetric", axis=-1):
        a, d = haar.ARCHS[arch][1](list(data), 1, FRAC)
        return np.array(a, dtype=np.int64), np.array(d, dtype=np.int64)

    m.wavedec, m.dwt = wavedec, dwt
    return m


def python_reference(source, top, x, arch="v1"):
    saved = sys.modules.get("pywt")
    sys.modules["pywt"] = _shim(arch)
    try:
        ns = {}
        exec(compile(source, "<program>", "exec"), ns)
        out = ns[top](np.array(x, dtype=np.int64))
    finally:
        if saved is None:
            del sys.modules["pywt"]
        else:
            sys.modules["pywt"] = saved
    out = out if isinstance(out, (tuple, list)) else [out]
    return [[int(v) for v in np.asarray(o)] for o in out]


TESTBENCH = """\
module tb;
  reg clk = 0, rst = 1, in_valid = 0;
  reg signed [{w1}:0] in_data;
{wires}
  {top} d(.*);
  reg [{w1}:0] mem [0:{n1}];
  integer i, fd;
  always #5 clk = ~clk;
  always @(posedge clk) begin
{prints}
  end
  initial begin
    $readmemh("in.hex", mem);
    fd = $fopen("out.txt");
    @(negedge clk) rst = 0;
    for (i = 0; i <= {n1}; i = i + 1) begin
      in_valid = 1; in_data = mem[i]; @(negedge clk);
      repeat ({gap}) begin in_valid = 0; in_data = 'x; @(negedge clk); end
      // Second half: stall with in_valid low between some samples.
      if (i >= {half} && i % 3 == 0) begin
        in_valid = 0; in_data = 'x; @(negedge clk); @(negedge clk);
      end
    end
    in_valid = 0; repeat (64) @(negedge clk);
    $fclose(fd); $finish;
  end
endmodule
"""


def simulate(verilog, top, outputs, x, width, tmp_path, gap=0):
    """Run the design on x; ``outputs`` is [(name, data width)]."""
    (tmp_path / "dut.v").write_text(verilog)
    mask = (1 << width) - 1
    digits = (width + 3) // 4
    (tmp_path / "in.hex").write_text("".join(f"{v & mask:0{digits}x}\n" for v in x))
    (tmp_path / "tb.v").write_text(TESTBENCH.format(
        top=top, gap=gap, w1=width - 1, n1=len(x) - 1, half=len(x) // 2,
        wires="\n".join(f"  wire {o}_valid;\n  wire signed [{w - 1}:0] {o}_data;"
                        for o, w in outputs),
        prints="\n".join(f'    if ({o}_valid) $fdisplay(fd, "{o} %0d", {o}_data);'
                         for o, _ in outputs),
    ))
    subprocess.run(["iverilog", "-g2012", "-Wall", "-o", "sim", "tb.v", "dut.v"],
                   cwd=tmp_path, check=True, capture_output=True)
    r = subprocess.run(["vvp", "-n", "sim"], cwd=tmp_path, check=True, capture_output=True,
                       text=True)
    assert "OVERRUN" not in r.stdout, r.stdout
    got = {o: [] for o, _ in outputs}
    for line in (tmp_path / "out.txt").read_text().splitlines():
        name, value = line.split()
        got[name].append(int(value))
    return got
