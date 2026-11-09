"""General-arithmetic tier: frontend, reference model, and simulation."""

import shutil
from pathlib import Path

import pytest

from dwtc import backend, ir
from dwtc.frontend import CompileError, OpStage, parse
from simutil import python_reference, samples, simulate

EXAMPLES = Path(__file__).parent.parent / "examples"
WIDTH = 16

PROGRAMS = {
    "example_l2": ((EXAMPLES / "haar_l2.py").read_text(), "features", [2], 0),
    "denoise_l4": ((EXAMPLES / "denoise_l4.py").read_text(), "features", [4], 6),
    "prescale": ("""
import pywt
import numpy as np
def f(x):
    y = (x - 512) * 3 // 4
    cA4, cD4, cD3, cD2, cD1 = pywt.wavedec(y, 'haar', level=4)
    return cA4, np.abs(cD4), -cD3, cD2 << 1, cD1
""", "f", [4], 4),
    "between_levels": ("""
import pywt
def f(x):
    a, d1 = pywt.dwt(x, 'haar')
    a = a >> 1
    c = pywt.wavedec(a, 'haar', level=3)
    return d1, c[0], c[-1]
""", "f", [1, 3], 1),
    "approx_reused": ("""
import pywt
def f(x):
    a1, d1 = pywt.dwt(x, 'haar')
    a2, d2 = pywt.dwt(a1, 'haar')
    return a1, a2, d2, d1
""", "f", [1, 1], 0),
    "static_control": ("""
import pywt
import numpy as np
RECTIFY = True
GAINS = [1, 2, 3, 4]
def f(x):
    coeffs = pywt.wavedec(x, 'haar', level=4)
    out = []
    for i in range(1, len(coeffs)):
        c = coeffs[i] * GAINS[i - 1]
        if RECTIFY:
            c = np.maximum(c, 0)
        else:
            c = abs(c)
        out.append(c)
    return tuple(out)
""", "f", [4], 4),
    "conditions": ("""
import pywt
import numpy as np
def f(sig):
    a, d = pywt.dwt(sig, 'db1', mode='periodization')
    in_band = (d > 10) & (d < 1000)
    spike = np.where(in_band | (a < -20000), 1, 0)
    return spike, np.minimum(a, d) + 7, d * d * d
""", "f", [1], 3),
}


@pytest.mark.parametrize("arch", ["v1", "deferred"])
@pytest.mark.parametrize("name", PROGRAMS)
def test_model_matches_python(name, arch):
    src, top, levels, n_ops = PROGRAMS[name]
    # With deferred scaling a fused chain rounds once instead of once per
    # level, so the unfused program is the one that matches Python exactly.
    prog = parse(src, in_width=WIDTH, arch=arch, fuse=(arch == "v1"))
    if arch == "v1":
        assert prog.dwt_levels == levels
    assert sum(isinstance(s, OpStage) for s in prog.stages) + \
        sum(not isinstance(e, ir.Src) for _, e in prog.outputs) == n_ops
    x = samples(256, WIDTH)
    got = backend.model(prog, x)
    assert [got[n] for n in prog.output_names] == python_reference(src, top, x, arch)


def test_unfused_loop_matches_fused():
    src = PROGRAMS["denoise_l4"][0]
    fused, unfused = parse(src), parse(src, fuse=False)
    assert unfused.dwt_levels == [1, 1, 1, 1]
    x = samples(256, WIDTH)
    assert backend.model(fused, x) == backend.model(unfused, x)


def test_widths_cover_ranges():
    prog = parse(PROGRAMS["conditions"][0])
    names = dict(prog.outputs)
    assert names["spike"].lo == 0 and names["spike"].hi == 1
    cube = names["out2"]
    assert ir.signed_width(cube.lo, cube.hi) == cube.width


@pytest.mark.skipif(shutil.which("iverilog") is None, reason="iverilog not on PATH")
@pytest.mark.parametrize("arch", ["v1", "deferred", "serial", "direct"])
@pytest.mark.parametrize("fuse", [True, False])
@pytest.mark.parametrize("name", PROGRAMS)
def test_simulation_matches_model(name, fuse, arch, tmp_path):
    src, top, _, _ = PROGRAMS[name]
    prog = parse(src, in_width=WIDTH, fuse=fuse, arch=arch)
    x = samples(256, WIDTH)
    verilog = backend.emit(prog, "dut")
    outputs = [(n, e.width) for n, e in prog.outputs]
    got = simulate(verilog, "dut", outputs, x, WIDTH, tmp_path, gap=1 if arch == "serial" else 0)
    want = backend.model(prog, x)
    assert got == want


@pytest.mark.parametrize("src, msg", [
    ("import pywt\ndef f(x):\n  a, d = pywt.dwt(x, 'haar')\n  return a + d, a",
     None),
    ("import pywt\ndef f(x):\n  a, d = pywt.dwt(x, 'haar')\n  c = pywt.wavedec(x, 'haar', level=2)\n"
     "  return a + c[1]", "different sample rates"),
    ("import pywt\ndef f(x): return pywt.wavedec(x * 0.5, 'haar', level=2)", "non-integer"),
    ("import pywt\ndef f(x): return pywt.wavedec(x // 3, 'haar', level=2)", "power of two"),
    ("import pywt\ndef f(x): return pywt.wavedec(x / 2, 'haar', level=2)", "true division"),
    ("import pywt\ndef f(x):\n  c = pywt.wavedec(x, 'haar', level=2)\n  if c[1] > 0:\n"
     "    return c\n  return c", "cannot depend on the signal"),
    ("import pywt\ndef f(x):\n  a, d = pywt.dwt(x, 'haar')\n  return a if d > 0 else d",
     "np.where"),
    ("import pywt\ndef f(x):\n  for v in x:\n    pass\n  return pywt.dwt(x, 'haar')",
     "compile-time range"),
    ("import pywt\ndef f(x):\n  a, d = pywt.dwt(x, 'haar')\n  return a, x + 1", "before the DWT"),
    ("import pywt\nimport numpy as np\ndef f(x):\n  a, d = pywt.dwt(x, 'haar')\n"
     "  return np.sum(d)", "unsupported call sum"),
    ("import pywt\ndef f(x):\n  a, d = pywt.dwt(x, 'haar')\n  return a >> d", "compile-time"),
    ("import pywt\ndef f(x):\n  while True:\n    pass\n  return pywt.dwt(x, 'haar')",
     "unsupported statement"),
])
def test_rejected(src, msg):
    if msg is None:
        parse(src)      # same-rate bands combine fine
        return
    with pytest.raises(CompileError, match=msg):
        parse(src)
