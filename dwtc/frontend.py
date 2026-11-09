"""Recognize statically-parameterized pywt calls in a Python source file.

Only the "recognized call" tier of the compiler: the top function must take a
single input signal and pass it to ``pywt.wavedec`` (or ``pywt.dwt``) with a
wavelet name and decomposition level that are known at compile time.
"""

import ast
from dataclasses import dataclass

SUPPORTED_WAVELETS = {"haar": "haar", "db1": "haar"}
SUPPORTED_MODES = {"symmetric", "periodization", "zero", "constant", "periodic",
                   "smooth", "reflect", "antisymmetric", "antireflect"}


class CompileError(Exception):
    def __init__(self, msg, node=None):
        if node is not None and hasattr(node, "lineno"):
            msg = f"line {node.lineno}: {msg}"
        super().__init__(msg)


@dataclass
class DwtSpec:
    top: str          # name of the Python function being compiled
    input_name: str   # its input signal parameter
    wavelet: str      # canonical wavelet name
    level: int
    outputs: list     # band names in pywt return order: cA_n, cD_n, ..., cD_1


def _module_constants(tree):
    """Module-level ``NAME = <literal>`` assignments."""
    consts = {}
    for stmt in tree.body:
        if (isinstance(stmt, ast.Assign) and len(stmt.targets) == 1
                and isinstance(stmt.targets[0], ast.Name)):
            try:
                consts[stmt.targets[0].id] = ast.literal_eval(stmt.value)
            except ValueError:
                pass
    return consts


def _static(node, consts, what):
    if isinstance(node, ast.Name) and node.id in consts:
        return consts[node.id]
    try:
        return ast.literal_eval(node)
    except ValueError:
        raise CompileError(f"{what} must be known at compile time", node)


def _pywt_names(tree):
    """Map local names to the pywt functions they refer to.

    Returns (module_aliases, function_aliases), e.g. ({"pywt"}, {"wavedec": "wavedec"}).
    """
    modules, funcs = set(), {}
    for stmt in tree.body:
        if isinstance(stmt, ast.Import):
            for a in stmt.names:
                if a.name == "pywt":
                    modules.add(a.asname or "pywt")
        elif isinstance(stmt, ast.ImportFrom) and stmt.module == "pywt":
            for a in stmt.names:
                if a.name in ("wavedec", "dwt"):
                    funcs[a.asname or a.name] = a.name
    return modules, funcs


def _call_target(call, modules, funcs):
    f = call.func
    if isinstance(f, ast.Attribute) and isinstance(f.value, ast.Name) and f.value.id in modules:
        return f.attr if f.attr in ("wavedec", "dwt") else None
    if isinstance(f, ast.Name):
        return funcs.get(f.id)
    return None


def _call_args(call, kind):
    """Bind positional/keyword arguments of a wavedec/dwt call by name."""
    params = ["data", "wavelet", "mode", "level", "axis"] if kind == "wavedec" \
        else ["data", "wavelet", "mode", "axis"]
    if len(call.args) > len(params):
        raise CompileError(f"too many arguments to pywt.{kind}", call)
    bound = dict(zip(params, call.args))
    for kw in call.keywords:
        if kw.arg not in params or kw.arg in bound:
            raise CompileError(f"unsupported argument {kw.arg!r} to pywt.{kind}", call)
        bound[kw.arg] = kw.value
    return bound


def _find_call(fn, modules, funcs):
    calls = [n for n in ast.walk(fn)
             if isinstance(n, ast.Call) and _call_target(n, modules, funcs)]
    if len(calls) != 1:
        raise CompileError(f"function {fn.name!r} must contain exactly one pywt.wavedec/dwt call,"
                           f" found {len(calls)}", fn)
    return calls[0]


def parse(source, top=None):
    tree = ast.parse(source)
    consts = _module_constants(tree)
    modules, funcs = _pywt_names(tree)
    fns = {s.name: s for s in tree.body if isinstance(s, ast.FunctionDef)}

    if top is None:
        candidates = [f for f in fns.values()
                      if any(isinstance(n, ast.Call) and _call_target(n, modules, funcs)
                             for n in ast.walk(f))]
        if len(candidates) != 1:
            raise CompileError("could not pick a top function; pass --top")
        fn = candidates[0]
    elif top in fns:
        fn = fns[top]
    else:
        raise CompileError(f"no function named {top!r}")

    if len(fn.args.args) != 1 or fn.args.vararg or fn.args.kwarg or fn.args.kwonlyargs:
        raise CompileError(f"top function {fn.name!r} must take exactly one input signal", fn)
    input_name = fn.args.args[0].arg

    call = _find_call(fn, modules, funcs)
    kind = _call_target(call, modules, funcs)
    args = _call_args(call, kind)

    if not (isinstance(args.get("data"), ast.Name) and args["data"].id == input_name):
        raise CompileError(f"pywt.{kind} must be applied directly to {input_name!r}", call)

    if "wavelet" not in args:
        raise CompileError("wavelet argument is required", call)
    wavelet = _static(args["wavelet"], consts, "wavelet")
    if wavelet not in SUPPORTED_WAVELETS:
        raise CompileError(f"unsupported wavelet {wavelet!r} (supported: "
                           f"{', '.join(sorted(SUPPORTED_WAVELETS))})", call)

    # For Haar on even-length input every pywt extension mode gives the same
    # coefficients, since the filter never reaches past the signal boundary.
    if "mode" in args:
        mode = _static(args["mode"], consts, "mode")
        if mode not in SUPPORTED_MODES:
            raise CompileError(f"unknown mode {mode!r}", call)
    if "axis" in args and _static(args["axis"], consts, "axis") not in (-1, 0):
        raise CompileError("only 1-D input is supported", call)

    if kind == "dwt":
        level = 1
    else:
        if "level" not in args:
            raise CompileError("level must be given explicitly (pywt's default depends on the "
                               "input length, which is unknown for a stream)", call)
        level = _static(args["level"], consts, "level")
        if not isinstance(level, int) or isinstance(level, bool) or level < 1:
            raise CompileError(f"level must be a positive integer, got {level!r}", call)

    outputs = [f"ca{level}"] + [f"cd{j}" for j in range(level, 0, -1)]
    return DwtSpec(fn.name, input_name, SUPPORTED_WAVELETS[wavelet], level, outputs)
