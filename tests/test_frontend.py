from pathlib import Path

import pytest

from dwtc.frontend import CompileError, parse

EXAMPLES = Path(__file__).parent.parent / "examples"


def test_example():
    spec = parse((EXAMPLES / "haar_l2.py").read_text())
    assert (spec.top, spec.input_name, spec.wavelet, spec.level) == ("features", "x", "haar", 2)
    assert spec.outputs == ["ca2", "cd2", "cd1"]


@pytest.mark.parametrize("src, level", [
    ("import pywt\ndef f(x): return pywt.wavedec(x, 'haar', level=3)", 3),
    ("import pywt as pw\ndef f(x): return pw.wavedec(x, wavelet='db1', mode='zero', level=2)", 2),
    ("from pywt import wavedec\nL = 2\ndef f(x): return wavedec(x, 'haar', 'symmetric', L)", 2),
    ("from pywt import dwt as d\ndef f(sig): return d(sig, 'haar')", 1),
])
def test_accepted(src, level):
    assert parse(src).level == level


@pytest.mark.parametrize("src, msg", [
    ("import pywt\ndef f(x, n): return pywt.wavedec(x, 'haar', level=n)", "exactly one input"),
    ("import pywt\ndef f(x): return pywt.wavedec(x, 'db4', level=2)", "unsupported wavelet"),
    ("import pywt\ndef f(x): return pywt.wavedec(x, 'haar')", "level must be given"),
    ("import pywt\ndef f(x): return pywt.wavedec(x, 'haar', level=0)", "positive integer"),
    ("import pywt\ndef f(x): return pywt.wavedec(x + 1, 'haar', level=2)", "applied directly"),
    ("import pywt\ndef f(x):\n  w = 'haar'\n  return pywt.wavedec(x, w, level=2)", "compile time"),
    ("import pywt\ndef f(x): return pywt.wavedec(x, 'haar', mode='bogus', level=2)", "unknown mode"),
    ("def f(x): return x", "top function"),
])
def test_rejected(src, msg):
    with pytest.raises(CompileError, match=msg):
        parse(src)
