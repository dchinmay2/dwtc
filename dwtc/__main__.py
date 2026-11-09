import argparse
import sys
from pathlib import Path

from . import backend
from .frontend import CompileError, parse


def main(argv=None):
    p = argparse.ArgumentParser(prog="dwtc", description="Compile a Python DWT function to Verilog")
    p.add_argument("source", type=Path)
    p.add_argument("-o", "--output", type=Path, help="output .v file (default: stdout)")
    p.add_argument("--top", help="Python function to compile (default: the one calling pywt)")
    p.add_argument("--module", help="Verilog module name (default: <top>_dwt)")
    p.add_argument("--width", type=int, default=16, help="input sample width in bits")
    p.add_argument("--frac-bits", type=int, default=15,
                   help="fractional bits for the 1/sqrt(2) coefficient")
    p.add_argument("--no-fuse", action="store_true",
                   help="keep chained pywt.dwt calls as separate one-level stages")
    p.add_argument("--arch", default="deferred", choices=["v1", "deferred", "serial", "direct"],
                   help="DWT template: v1 (scale every level), deferred (scale once at the "
                        "outputs), serial (deferred, one shared add/sub unit; input at most "
                        "every other cycle)")
    args = p.parse_args(argv)

    try:
        prog = parse(args.source.read_text(), args.top, args.width, fuse=not args.no_fuse,
                     arch=args.arch, frac_bits=args.frac_bits)
    except (CompileError, SyntaxError) as e:
        print(f"{args.source}: {e}", file=sys.stderr)
        return 1

    verilog = backend.emit(prog, args.module or f"{prog.top}_dwt")
    if args.output:
        args.output.write_text(verilog)
    else:
        sys.stdout.write(verilog)
    return 0


if __name__ == "__main__":
    sys.exit(main())
