import random
import shutil
import subprocess

import numpy as np
import pytest
import pywt

from dwtc import haar

WIDTH, FRAC = 16, 15


def samples(n, seed=1):
    rng = random.Random(seed)
    lo, hi = -(1 << (WIDTH - 1)), (1 << (WIDTH - 1)) - 1
    return [rng.randint(lo, hi) for _ in range(n - 8)] + [lo] * 4 + [hi] * 4


def bands(level):
    return [f"ca{level}"] + [f"cd{j}" for j in range(level, 0, -1)]


def test_csd():
    for n in range(1, 5000):
        assert sum(s << k for s, k in haar.csd(n)) == n


@pytest.mark.parametrize("level", [1, 2, 3, 4, 5])
def test_model_matches_pywt(level):
    x = samples(256)
    ref = pywt.wavedec(np.array(x, float), "haar", level=level)
    got = haar.model(x, level, FRAC)
    for g, r in zip(got, ref):
        # Coefficient quantization error grows ~(1/sqrt 2 error) * |x| per level,
        # plus half an LSB of rounding per level.
        assert np.max(np.abs(np.array(g) - r)) <= 2 * level


TESTBENCH = """\
module tb;
  reg clk = 0, rst = 1, in_valid = 0;
  reg signed [{w1}:0] in_data;
{wires}
  dut d(.*);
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
      // Second half: stall with in_valid low between some samples.
      if (i >= {half} && i % 3 == 0) begin
        in_valid = 0; in_data = 'x; @(negedge clk); @(negedge clk);
      end
    end
    in_valid = 0; repeat (3) @(negedge clk);
    $fclose(fd); $finish;
  end
endmodule
"""


@pytest.mark.skipif(shutil.which("iverilog") is None, reason="iverilog not on PATH")
@pytest.mark.parametrize("level", [1, 2, 3, 4, 5])
def test_simulation_matches_model(level, tmp_path):
    outputs = bands(level)
    x = samples(256)
    (tmp_path / "dut.v").write_text(haar.emit(level, "dut", WIDTH, FRAC))
    (tmp_path / "in.hex").write_text("".join(f"{v & 0xffff:04x}\n" for v in x))
    widths = {f"ca{level}": WIDTH + level, **{f"cd{j}": WIDTH + j for j in range(1, level + 1)}}
    (tmp_path / "tb.v").write_text(TESTBENCH.format(
        w1=WIDTH - 1, n1=len(x) - 1, half=len(x) // 2,
        wires="\n".join(f"  wire {o}_valid;\n  wire signed [{widths[o] - 1}:0] {o}_data;"
                        for o in outputs),
        prints="\n".join(f'    if ({o}_valid) $fdisplay(fd, "{o} %0d", {o}_data);'
                         for o in outputs),
    ))
    subprocess.run(["iverilog", "-g2012", "-Wall", "-o", "sim", "tb.v", "dut.v"],
                   cwd=tmp_path, check=True)
    subprocess.run(["vvp", "-n", "sim"], cwd=tmp_path, check=True, capture_output=True)

    got = {o: [] for o in outputs}
    for line in (tmp_path / "out.txt").read_text().splitlines():
        name, value = line.split()
        got[name].append(int(value))
    assert [got[o] for o in outputs] == haar.model(x, level, FRAC)


@pytest.mark.parametrize("level", [1, 2, 3, 4, 5])
def test_deferred_model_matches_pywt(level):
    """Deferred scaling rounds once: error is half an LSB plus coefficient error."""
    x = samples(256)
    ref = pywt.wavedec(np.array(x, float), "haar", level=level)
    got = haar.model_deferred(x, level, FRAC)
    for g, r in zip(got, ref):
        assert np.max(np.abs(np.array(g) - r)) <= 2


@pytest.mark.skipif(shutil.which("iverilog") is None, reason="iverilog not on PATH")
@pytest.mark.parametrize("arch", ["deferred", "serial", "direct"])
@pytest.mark.parametrize("level", [1, 2, 3, 4, 5])
def test_optimized_simulation_matches_model(arch, level, tmp_path):
    from simutil import simulate
    outputs = bands(level)
    x = samples(256)
    emit, model, _ = haar.ARCHS[arch]
    got = simulate(emit(level, "dut", WIDTH, FRAC), "dut",
                   [(o, WIDTH + (level if o.startswith("ca") else int(o[2:]))) for o in outputs],
                   x, WIDTH, tmp_path, gap=1 if arch == "serial" else 0)
    assert [got[o] for o in outputs] == model(x, level, FRAC)
