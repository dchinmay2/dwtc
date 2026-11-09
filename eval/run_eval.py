"""Resource and accuracy evaluation for the Dec 12 milestone.

For each DWT architecture and decomposition level, compile a plain
``pywt.wavedec(x, 'haar', level=L)`` program, synthesize it with yosys for
Xilinx 7-series (with DSP inference off and on), and measure the error of the
bit-accurate model against floating-point pywt. Also synthesize the examples
that exercise the general-arithmetic tier. Writes eval/results.csv and
eval/results.md.
"""

import csv
import sys
import tempfile
from pathlib import Path

import numpy as np
import pywt

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from dwtc import backend, haar  # noqa: E402
from dwtc.frontend import parse  # noqa: E402
from simutil import samples  # noqa: E402
from synth import synth  # noqa: E402

ARCHS = ["direct", "v1", "deferred", "serial"]
LEVELS = [1, 2, 3, 4, 5]
WIDTH, FRAC = 16, 15
LABEL = {
    "direct": "Direct translation (VeriPy-style baseline)",
    "v1": "Template, scaling every level (midterm)",
    "deferred": "Template, deferred scaling",
    "serial": "Template, deferred scaling, one shared add/sub",
}


def accuracy(arch, level):
    x = samples(4096, WIDTH)
    ref = pywt.wavedec(np.array(x, float), "haar", level=level)
    got = haar.ARCHS[arch][1](x, level, FRAC)
    err = np.concatenate([np.abs(np.array(g) - r) for g, r in zip(got, ref)])
    return float(err.max()), float(np.sqrt(np.mean(err ** 2)))


def compile_and_synth(src, arch, dsp):
    prog = parse(src, in_width=WIDTH, arch=arch, frac_bits=FRAC)
    with tempfile.TemporaryDirectory() as d:
        v = Path(d) / "dut.v"
        v.write_text(backend.emit(prog, "dut"))
        return synth([v], "dut", dsp=dsp)


def main():
    rows = []
    for level in LEVELS:
        src = f"import pywt\ndef f(x): return pywt.wavedec(x, 'haar', level={level})\n"
        for arch in ARCHS:
            mx, rms = accuracy(arch, level)
            for dsp in (False, True):
                r = compile_and_synth(src, arch, dsp)
                rows.append({"program": f"wavedec L{level}", "level": level, "arch": arch,
                             "dsp": dsp, **r, "max_err": round(mx, 2), "rms_err": round(rms, 3)})
                print(rows[-1], flush=True)
    for ex in ["denoise_l4"]:
        src = (ROOT / "examples" / f"{ex}.py").read_text()
        for arch in ARCHS:
            r = compile_and_synth(src, arch, False)
            rows.append({"program": ex, "level": 4, "arch": arch, "dsp": False, **r,
                         "max_err": "", "rms_err": ""})
            print(rows[-1], flush=True)

    out = Path(__file__).resolve().parent
    with open(out / "results.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    md = ["# Synthesis results (yosys synth_xilinx, 16-bit input)", ""]
    md += ["## Level 4 wavedec, no DSP slices", "",
           "| Architecture | LUT | FF | CARRY4 | Max error (LSB) | RMS error |",
           "|---|---:|---:|---:|---:|---:|"]
    for r in rows:
        if r["program"] == "wavedec L4" and not r["dsp"]:
            md.append(f"| {LABEL[r['arch']]} | {r['LUT']} | {r['FF']} | {r['CARRY4']} | "
                      f"{r['max_err']} | {r['rms_err']} |")
    md += ["", "## Level 4 wavedec, DSP inference on", "",
           "| Architecture | LUT | FF | DSP |", "|---|---:|---:|---:|"]
    for r in rows:
        if r["program"] == "wavedec L4" and r["dsp"]:
            md.append(f"| {LABEL[r['arch']]} | {r['LUT']} | {r['FF']} | {r['DSP']} |")
    md += ["", "## LUTs by level, no DSP slices", "",
           "| Level | " + " | ".join(ARCHS) + " |", "|---|" + "---:|" * len(ARCHS)]
    for level in LEVELS:
        cells = [next(r for r in rows if r["program"] == f"wavedec L{level}" and r["arch"] == a
                      and not r["dsp"]) for a in ARCHS]
        md.append(f"| {level} | " + " | ".join(f"{c['LUT']} / {c['FF']}" for c in cells) + " |")
    md += ["", "(LUT / FF)", "", "## denoise_l4 example (general-arithmetic tier), no DSP", "",
           "| Architecture | LUT | FF | CARRY4 |", "|---|---:|---:|---:|"]
    for r in rows:
        if r["program"] == "denoise_l4":
            md.append(f"| {LABEL[r['arch']]} | {r['LUT']} | {r['FF']} | {r['CARRY4']} |")
    (out / "results.md").write_text("\n".join(md) + "\n")


if __name__ == "__main__":
    main()
