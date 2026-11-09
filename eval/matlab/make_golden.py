"""Write golden/ input and per-band outputs from dwtc's v1 model for check_golden.m."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent))
sys.path.insert(0, str(HERE.parent.parent / "tests"))

from dwtc import haar  # noqa: E402
from simutil import samples  # noqa: E402

x = samples(256)
out = HERE / "golden"
out.mkdir(exist_ok=True)
(out / "in.csv").write_text("\n".join(map(str, x)) + "\n")
for name, band in zip(["ca4", "cd4", "cd3", "cd2", "cd1"], haar.model(x, 4, 15)):
    (out / f"{name}.csv").write_text("\n".join(map(str, band)) + "\n")
