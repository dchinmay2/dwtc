import argparse
import sys
from pathlib import Path

from . import haar
from .frontend import CompileError, parse


def main(argv=None):
    p = argparse.ArgumentParser(prog="dwtc", description="Compile a pywt DWT call to Verilog")
    p.add_argument("source", type=Path)
    p.add_argument("-o", "--output", type=Path, help="output .v file (default: stdout)")
    p.add_argument("--top", help="Python function to compile (default: the one calling pywt)")
    p.add_argument("--module", help="Verilog module name (default: <top>_dwt)")
    p.add_argument("--width", type=int, default=16, help="input sample width in bits")
    p.add_argument("--frac-bits", type=int, default=15,
                   help="fractional bits for the 1/sqrt(2) coefficient")
    args = p.parse_args(argv)

    try:
        spec = parse(args.source.read_text(), args.top)
    except (CompileError, SyntaxError) as e:
        print(f"{args.source}: {e}", file=sys.stderr)
        return 1

    verilog = haar.emit(spec, args.module or f"{spec.top}_dwt", args.width, args.frac_bits)
    if args.output:
        args.output.write_text(verilog)
    else:
        sys.stdout.write(verilog)
    return 0


if __name__ == "__main__":
    sys.exit(main())
