"""Synthesize a Verilog design with yosys and report FPGA resource counts.

The target is yosys's generic Xilinx 7-series flow (synth_xilinx), the same
LUT6/flip-flop/CARRY4/DSP48 primitives Vivado maps to, so counts can be
compared against the Vivado HLS numbers in the VeriPy paper. DSP inference is
off by default, so every multiplier shows up as LUTs and the comparison
measures arithmetic, not how many DSP slices happened to be available.
"""

import argparse
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path


def synth(verilog_files, top, dsp=False):
    with tempfile.TemporaryDirectory() as d:
        stat = Path(d) / "stat.json"
        script = "; ".join([
            *(f"read_verilog -sv {f}" for f in verilog_files),
            f"synth_xilinx -top {top} -flatten" + ("" if dsp else " -nodsp"),
            f"tee -q -o {stat} stat -json",
        ])
        r = subprocess.run(["yosys", "-q", "-p", script], capture_output=True, text=True)
        if r.returncode:
            raise RuntimeError(r.stderr or r.stdout)
        text = stat.read_text()
        cells = json.loads(text[text.index("{"):])["design"]["num_cells_by_type"]
    luts = sum(n for c, n in cells.items() if re.fullmatch(r"LUT\d", c))
    ffs = sum(n for c, n in cells.items() if re.fullmatch(r"FD[A-Z]*", c))
    return {
        "LUT": luts,
        "FF": ffs,
        "CARRY4": cells.get("CARRY4", 0),
        "DSP": sum(n for c, n in cells.items() if c.startswith("DSP")),
        "MUXF": sum(n for c, n in cells.items() if c.startswith("MUXF")),
        "SRL": sum(n for c, n in cells.items() if c.startswith("SRL")),
    }


def main():
    p = argparse.ArgumentParser()
    p.add_argument("files", nargs="+")
    p.add_argument("--top", required=True)
    p.add_argument("--dsp", action="store_true")
    a = p.parse_args()
    print(json.dumps(synth(a.files, a.top, a.dsp)))


if __name__ == "__main__":
    sys.exit(main())
