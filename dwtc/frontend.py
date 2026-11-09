"""Translate a Python DWT function into a dataflow of streams and stages.

The top function takes one input signal. Its body is evaluated symbolically:
values known at compile time (numbers, strings, Python lists, loop counters)
are computed outright, and values that depend on the signal become IR
expressions over a stream. Two kinds of stage come out of that:

- Recognized calls. ``pywt.wavedec`` and ``pywt.dwt`` become a DwtStage,
  which the backend maps to the parameterized Haar template.
- General arithmetic. Elementwise code around those calls (offsets, scaling,
  ``abs``, ``np.where`` thresholds, ``np.clip``, comparisons, static ``if``
  and ``for``) becomes an OpStage, an expression tree over one stream.

After evaluation, chains of DWT stages connected by an unmodified
approximation band are fused into one multi-level stage, so a level-by-level
``for`` loop over ``pywt.dwt`` gets the same shared-counter hardware as
``pywt.wavedec``.
"""

import ast
from dataclasses import dataclass, field

from . import haar, ir

SUPPORTED_WAVELETS = {"haar": "haar", "db1": "haar"}
SUPPORTED_MODES = {"symmetric", "periodization", "zero", "constant", "periodic",
                   "smooth", "reflect", "antisymmetric", "antireflect"}
MAX_UNROLL = 64


class CompileError(Exception):
    def __init__(self, msg, node=None):
        if node is not None and hasattr(node, "lineno"):
            msg = f"line {node.lineno}: {msg}"
        super().__init__(msg)


@dataclass
class Stream:
    name: str
    lo: int
    hi: int
    label: str = ""
    group: str = ""     # streams in one group share valid timing and may be combined

    @property
    def width(self):
        return ir.signed_width(self.lo, self.hi)

    def src(self):
        return ir.Src(f"{self.name}_data", self.name, self.lo, self.hi)


@dataclass
class OpStage:
    out: str
    expr: ir.Expr


@dataclass
class DwtStage:
    inp: str
    level: int
    outs: list      # stream names in pywt order: cA_n, cD_n, ..., cD_1


@dataclass
class Program:
    top: str
    input_name: str
    wavelet: str
    in_width: int
    arch: str
    frac_bits: int
    streams: dict
    stages: list
    outputs: list = field(default_factory=list)   # [(port name, ir.Expr)]

    @property
    def dwt_levels(self):
        return [s.level for s in self.stages if isinstance(s, DwtStage)]

    @property
    def output_names(self):
        return [n for n, _ in self.outputs]


class BandList(list):
    """The list pywt.wavedec returns, holding one Expr per band."""


def _module_constants(tree):
    consts = {}
    for stmt in tree.body:
        if (isinstance(stmt, ast.Assign) and len(stmt.targets) == 1
                and isinstance(stmt.targets[0], ast.Name)):
            try:
                consts[stmt.targets[0].id] = ast.literal_eval(stmt.value)
            except ValueError:
                pass
    return consts


def _imports(tree):
    """Local names for pywt and numpy modules and functions."""
    mods = {"pywt": set(), "numpy": set()}
    funcs = {}
    for stmt in tree.body:
        if isinstance(stmt, ast.Import):
            for a in stmt.names:
                if a.name in mods:
                    mods[a.name].add(a.asname or a.name)
        elif isinstance(stmt, ast.ImportFrom) and stmt.module in mods:
            for a in stmt.names:
                funcs[a.asname or a.name] = (stmt.module, a.name)
    return mods, funcs


def _resolve(func, mods, funcs):
    """Map a call target to ("pywt"|"numpy"|"builtin", name), or None."""
    if isinstance(func, ast.Attribute) and isinstance(func.value, ast.Name):
        for mod, aliases in mods.items():
            if func.value.id in aliases:
                return mod, func.attr
    if isinstance(func, ast.Name):
        if func.id in funcs:
            return funcs[func.id]
        if func.id in ("abs", "range", "len", "min", "max", "int", "tuple", "list"):
            return "builtin", func.id
    return None


def _has_pywt_call(fn, mods, funcs):
    return any(isinstance(n, ast.Call) and (_resolve(n.func, mods, funcs) or ("",))[0] == "pywt"
               for n in ast.walk(fn))


def _bind(call, params, name):
    if len(call.args) > len(params):
        raise CompileError(f"too many arguments to {name}", call)
    bound = dict(zip(params, call.args))
    for kw in call.keywords:
        if kw.arg not in params or kw.arg in bound:
            raise CompileError(f"unsupported argument {kw.arg!r} to {name}", call)
        bound[kw.arg] = kw.value
    return bound


class _Return(Exception):
    def __init__(self, value):
        self.value = value


BINOPS = {ast.Add: "add", ast.Sub: "sub", ast.Mult: "mul", ast.LShift: "shl",
          ast.RShift: "shr", ast.FloorDiv: "floordiv", ast.Pow: "pow",
          ast.BitAnd: "and", ast.BitOr: "or", ast.Mod: "mod", ast.Div: "div"}
CMPOPS = {ast.Lt: "lt", ast.LtE: "le", ast.Gt: "gt", ast.GtE: "ge", ast.Eq: "eq", ast.NotEq: "ne"}
PYOPS = {"add": lambda a, b: a + b, "sub": lambda a, b: a - b, "mul": lambda a, b: a * b,
         "shl": lambda a, b: a << b, "shr": lambda a, b: a >> b,
         "floordiv": lambda a, b: a // b, "pow": lambda a, b: a ** b,
         "and": lambda a, b: a & b, "or": lambda a, b: a | b, "mod": lambda a, b: a % b,
         "div": lambda a, b: a / b,
         "lt": lambda a, b: a < b, "le": lambda a, b: a <= b, "gt": lambda a, b: a > b,
         "ge": lambda a, b: a >= b, "eq": lambda a, b: a == b, "ne": lambda a, b: a != b}


def _is_stream(v):
    return isinstance(v, ir.Expr) and not isinstance(v, ir.Const)


class Translator:
    def __init__(self, consts, mods, funcs, in_width, arch, frac_bits):
        self.consts, self.mods, self.funcs = consts, mods, funcs
        self.arch, self.frac_bits = arch, frac_bits
        self.streams, self.stages = {}, []
        lim = 1 << (in_width - 1)
        self.streams["in"] = Stream("in", -lim, lim - 1, "in")

    # -- values --------------------------------------------------------------

    def _expr(self, v, node):
        """Coerce a value to an IR node (signal or integer constant)."""
        if isinstance(v, ir.Expr):
            return v
        if isinstance(v, bool):
            return ir.Const(int(v))
        if isinstance(v, int):
            return ir.Const(v)
        if isinstance(v, float):
            raise CompileError(f"non-integer constant {v!r} in signal arithmetic; only integer "
                               "arithmetic is supported outside the DWT template", node)
        raise CompileError(f"cannot use a {type(v).__name__} in signal arithmetic", node)

    def _same_domain(self, node, *vals):
        doms = {v.domain for v in vals if _is_stream(v)}
        if len({self.streams[d].group or d for d in doms}) > 1:
            names = ", ".join(sorted(self.streams[d].label or d for d in doms))
            raise CompileError(f"cannot combine signals at different sample rates ({names})", node)

    def _binop(self, op, a, b, node):
        if not _is_stream(a) and not _is_stream(b):
            a = a.value if isinstance(a, ir.Const) else a
            b = b.value if isinstance(b, ir.Const) else b
            try:
                return PYOPS[op](a, b)
            except Exception as e:
                raise CompileError(f"error evaluating constant expression: {e}", node)
        self._same_domain(node, a, b)
        a, b = self._expr(a, node), self._expr(b, node)
        if op in ("add", "sub", "mul"):
            if op == "mul" and (a == ir.Const(0) or b == ir.Const(0)):
                return ir.Const(0)
            if op == "mul" and isinstance(a, ir.Const):
                a, b = b, a
            return ir.Bin(op, a, b)
        if op in ("shl", "shr", "floordiv", "pow"):
            if not isinstance(b, ir.Const):
                raise CompileError(f"the right operand of {op} must be a compile-time constant",
                                   node)
            k = b.value
            if op == "floordiv":
                if k <= 0 or k & (k - 1):
                    raise CompileError("division is only supported by a positive power of two "
                                       "(it becomes an arithmetic shift)", node)
                return ir.Bin("shr", a, ir.Const(k.bit_length() - 1))
            if op == "pow":
                if not 1 <= k <= 4:
                    raise CompileError("only small positive integer powers (1 to 4) are supported",
                                       node)
                r = a
                for _ in range(k - 1):
                    r = ir.Bin("mul", r, a)
                return r
            if k < 0:
                raise CompileError("shift amount must be non-negative", node)
            return ir.Bin(op, a, b)
        if op in ("and", "or"):
            if not (a.is_bool and b.is_bool):
                raise CompileError("& and | are only supported between conditions", node)
            return ir.Bin(op, a, b)
        if op in ir.COMPARE:
            return ir.Bin(op, a, b)
        if op == "div":
            raise CompileError("true division gives floats; use // by a power of two", node)
        raise CompileError(f"unsupported operator {op!r} on signals", node)

    # -- expressions ---------------------------------------------------------

    def eval(self, node):
        m = getattr(self, "_e_" + type(node).__name__, None)
        if m is None:
            raise CompileError(f"unsupported expression ({type(node).__name__})", node)
        return m(node)

    def _e_Constant(self, n):
        return n.value

    def _e_Name(self, n):
        if n.id in self.env:
            return self.env[n.id]
        if n.id in self.consts:
            return self.consts[n.id]
        raise CompileError(f"name {n.id!r} is not defined (or not known at compile time)", n)

    def _e_Tuple(self, n):
        out = []
        for e in n.elts:
            if isinstance(e, ast.Starred):
                out.extend(self.eval(e.value))
            else:
                out.append(self.eval(e))
        return tuple(out)

    def _e_List(self, n):
        return list(self._e_Tuple(n))

    def _e_BinOp(self, n):
        op = BINOPS.get(type(n.op))
        if op is None:
            raise CompileError(f"unsupported operator {type(n.op).__name__}", n)
        return self._binop(op, self.eval(n.left), self.eval(n.right), n)

    def _e_UnaryOp(self, n):
        v = self.eval(n.operand)
        if not _is_stream(v):
            v = v.value if isinstance(v, ir.Const) else v
            return {ast.USub: lambda: -v, ast.UAdd: lambda: +v, ast.Not: lambda: not v,
                    ast.Invert: lambda: ~v}[type(n.op)]()
        if isinstance(n.op, ast.USub):
            return ir.Un("neg", v)
        if isinstance(n.op, ast.UAdd):
            return v
        if isinstance(n.op, ast.Invert) and v.is_bool:
            return ir.Un("not", v)
        raise CompileError("unsupported unary operator on a signal", n)

    def _e_Compare(self, n):
        if len(n.ops) != 1:
            raise CompileError("chained comparisons are not supported", n)
        return self._binop(CMPOPS[type(n.ops[0])], self.eval(n.left),
                           self.eval(n.comparators[0]), n)

    def _e_IfExp(self, n):
        c = self.eval(n.test)
        if _is_stream(c):
            raise CompileError("a conditional that depends on the signal must be written "
                               "np.where(cond, a, b)", n)
        return self.eval(n.body if c else n.orelse)

    def _e_Subscript(self, n):
        base = self.eval(n.value)
        idx = self.eval(n.slice)
        if _is_stream(idx) or not isinstance(base, (list, tuple)):
            raise CompileError("only compile-time indexing into lists and tuples is supported", n)
        try:
            return base[idx]
        except (IndexError, TypeError) as e:
            raise CompileError(str(e), n)

    def _e_Call(self, n):
        target = _resolve(n.func, self.mods, self.funcs)
        if target is None:
            if (isinstance(n.func, ast.Attribute) and n.func.attr == "append"
                    and isinstance(n.func.value, ast.Name)):
                lst = self.eval(n.func.value)
                if isinstance(lst, list) and len(n.args) == 1:
                    lst.append(self.eval(n.args[0]))
                    return None
            raise CompileError(f"unsupported call {ast.unparse(n.func)}()", n)
        mod, name = target
        if mod == "pywt":
            return self._pywt(name, n)
        args = [self.eval(a) for a in n.args]
        if n.keywords:
            raise CompileError(f"keyword arguments to {name}() are not supported", n)
        if mod == "builtin" and name == "range":
            return range(*args)
        if mod == "builtin" and name in ("tuple", "list") and len(args) == 1 \
                and isinstance(args[0], (list, tuple, range)):
            return (tuple if name == "tuple" else list)(args[0])
        if mod == "builtin" and name == "len":
            return len(args[0])
        if mod == "builtin" and name == "int" and not _is_stream(args[0]):
            return int(args[0])
        if not any(_is_stream(a) for a in args):
            fn = {"abs": abs, "min": min, "max": max, "maximum": max, "minimum": min}.get(name)
            if fn is None:
                raise CompileError(f"unsupported call {name}() on constants", n)
            return fn(*args)
        self._same_domain(n, *args)
        e = [self._expr(a, n) for a in args]
        if name in ("abs", "absolute") and len(e) == 1:
            return ir.Un("abs", e[0])
        if name in ("maximum", "minimum") and mod == "numpy" and len(e) == 2:
            return ir.Bin("max" if name == "maximum" else "min", e[0], e[1])
        if name == "clip" and mod == "numpy" and len(e) == 3:
            return ir.Bin("min", ir.Bin("max", e[0], e[1]), e[2])
        if name == "where" and mod == "numpy" and len(e) == 3:
            if not e[0].is_bool:
                raise CompileError("np.where condition must be a comparison", n)
            return ir.Where(e[0], e[1], e[2])
        raise CompileError(f"unsupported call {name}() on a signal", n)

    # -- recognized calls ----------------------------------------------------

    def _static(self, node, what):
        v = self.eval(node)
        if _is_stream(v):
            raise CompileError(f"{what} must be known at compile time", node)
        return v

    def _stream_of(self, v, node):
        """Name of the stream carrying v, adding an OpStage if v is computed."""
        if not _is_stream(v):
            raise CompileError("the DWT must be applied to the input signal or a value "
                               "computed from it", node)
        if v.is_bool:
            raise CompileError("the DWT input cannot be a condition", node)
        if isinstance(v, ir.Src):
            return v.domain
        name = f"s{len(self.streams)}"
        self.streams[name] = Stream(name, v.lo, v.hi, name)
        self.stages.append(OpStage(name, v))
        return name

    def _pywt(self, kind, call):
        if kind not in ("wavedec", "dwt"):
            raise CompileError(f"pywt.{kind} is not supported (only wavedec and dwt)", call)
        params = ["data", "wavelet", "mode", "level", "axis"] if kind == "wavedec" \
            else ["data", "wavelet", "mode", "axis"]
        args = _bind(call, params, f"pywt.{kind}")
        if "wavelet" not in args:
            raise CompileError("wavelet argument is required", call)
        wavelet = self._static(args["wavelet"], "wavelet")
        if wavelet not in SUPPORTED_WAVELETS:
            raise CompileError(f"unsupported wavelet {wavelet!r} (supported: "
                               f"{', '.join(sorted(SUPPORTED_WAVELETS))})", call)
        # For Haar on even-length blocks every pywt extension mode gives the
        # same coefficients, since the filter never reaches past the boundary.
        if "mode" in args and self._static(args["mode"], "mode") not in SUPPORTED_MODES:
            raise CompileError(f"unknown mode {self._static(args['mode'], 'mode')!r}", call)
        if "axis" in args and self._static(args["axis"], "axis") not in (-1, 0):
            raise CompileError("only 1-D input is supported", call)
        if kind == "dwt":
            level = 1
        else:
            if "level" not in args:
                raise CompileError("level must be given explicitly (pywt's default depends on "
                                   "the input length, which is unknown for a stream)", call)
            level = self._static(args["level"], "level")
            if not isinstance(level, int) or isinstance(level, bool) or level < 1:
                raise CompileError(f"level must be a positive integer, got {level!r}", call)

        inp = self._stream_of(self.eval(args["data"]), call)
        w = self.streams[inp].width
        k = len([s for s in self.stages if isinstance(s, DwtStage)])
        outs = []
        widths = band_widths(self.arch, level, w, self.frac_bits)
        for j, label in [(level, f"ca{level}")] + [(j, f"cd{j}") for j in range(level, 0, -1)]:
            name = f"d{k}_{label}"
            lim = 1 << (widths[label] - 1)
            # cA_n and cD_n come out of the template in the same cycle.
            group = f"d{k}_top" if j == level else name
            self.streams[name] = Stream(name, -lim, lim - 1, label, group)
            outs.append(name)
        self.stages.append(DwtStage(inp, level, outs))
        bands = [self.streams[o].src() for o in outs]
        return tuple(bands) if kind == "dwt" else BandList(bands)

    # -- statements ----------------------------------------------------------

    def _assign(self, target, value, node):
        if isinstance(target, ast.Name):
            self.env[target.id] = value
        elif isinstance(target, (ast.Tuple, ast.List)):
            if not isinstance(value, (list, tuple)) or len(value) != len(target.elts):
                raise CompileError("cannot unpack this value into "
                                   f"{len(target.elts)} names", node)
            for t, v in zip(target.elts, value):
                self._assign(t, v, node)
        else:
            raise CompileError("only assignment to names and tuples of names is supported", node)

    def run(self, stmts):
        for s in stmts:
            if isinstance(s, ast.Assign):
                v = self.eval(s.value)
                for t in s.targets:
                    self._assign(t, v, s)
            elif isinstance(s, ast.AugAssign):
                if not isinstance(s.target, ast.Name):
                    raise CompileError("only augmented assignment to names is supported", s)
                op = BINOPS.get(type(s.op))
                self.env[s.target.id] = self._binop(op, self.eval(s.target), self.eval(s.value), s)
            elif isinstance(s, ast.If):
                c = self.eval(s.test)
                if _is_stream(c):
                    raise CompileError("an if statement cannot depend on the signal; write "
                                       "np.where(cond, a, b) for a per-sample choice", s)
                self.run(s.body if c else s.orelse)
            elif isinstance(s, ast.For):
                it = self.eval(s.iter)
                if _is_stream(it) or not isinstance(it, (range, list, tuple)):
                    raise CompileError("for loops must iterate over a compile-time range, "
                                       "list or tuple", s)
                if len(it) > MAX_UNROLL:
                    raise CompileError(f"loop unrolls to {len(it)} iterations "
                                       f"(limit {MAX_UNROLL})", s)
                if s.orelse:
                    raise CompileError("for/else is not supported", s)
                for v in list(it):
                    self._assign(s.target, v, s)
                    self.run(s.body)
            elif isinstance(s, ast.Return):
                raise _Return(self.eval(s.value) if s.value else None)
            elif isinstance(s, ast.Expr):
                if not (isinstance(s.value, ast.Constant) and isinstance(s.value.value, str)):
                    self.eval(s.value)
            elif isinstance(s, ast.Pass):
                pass
            else:
                raise CompileError(f"unsupported statement ({type(s).__name__})", s)


def band_widths(arch, level, in_width, frac_bits):
    """Band port widths. Every architecture uses the same (v1) widths, which
    bound all of them, so chained stages and fused stages agree on ranges."""
    return {**{f"cd{j}": in_width + j for j in range(1, level + 1)}, f"ca{level}": in_width + level}


def domains(e):
    """Streams an expression reads."""
    if isinstance(e, ir.Src):
        return {e.domain}
    out = set()
    for k in ("a", "b", "c"):
        if hasattr(e, k):
            out |= domains(getattr(e, k))
    return out


def _fuse(prog):
    """Merge DWT stages chained through an approximation band used only once."""
    def uses(name):
        n = sum(1 for _, e in prog.outputs if name in domains(e))
        for st in prog.stages:
            if isinstance(st, OpStage) and name in domains(st.expr):
                n += 1
            elif isinstance(st, DwtStage) and st.inp == name:
                n += 1
        return n

    changed = True
    while changed:
        changed = False
        for b in prog.stages:
            if not isinstance(b, DwtStage):
                continue
            a = next((s for s in prog.stages
                      if isinstance(s, DwtStage) and s.outs[0] == b.inp), None)
            if a is not None and uses(b.inp) == 1:
                a.outs = b.outs + a.outs[1:]
                a.level += b.level
                labels = [f"ca{a.level}"] + [f"cd{j}" for j in range(a.level, 0, -1)]
                for o, lab in zip(a.outs, labels):
                    prog.streams[o].label = lab
                prog.stages.remove(b)
                del prog.streams[b.inp]
                changed = True
                break


def parse(source, top=None, in_width=16, fuse=True, arch="v1", frac_bits=15):
    tree = ast.parse(source)
    consts = _module_constants(tree)
    mods, funcs = _imports(tree)
    fns = {s.name: s for s in tree.body if isinstance(s, ast.FunctionDef)}

    if top is None:
        candidates = [f for f in fns.values() if _has_pywt_call(f, mods, funcs)]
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

    if arch not in haar.ARCHS:
        raise CompileError(f"unknown DWT architecture {arch!r}")
    t = Translator(consts, mods, funcs, in_width, arch, frac_bits)
    t.env = {input_name: t.streams["in"].src()}
    try:
        t.run(fn.body)
        raise CompileError(f"function {fn.name!r} must end with a return statement", fn)
    except _Return as r:
        result = r.value

    if not any(isinstance(s, DwtStage) for s in t.stages):
        raise CompileError(f"function {fn.name!r} contains no pywt.wavedec/dwt call", fn)

    ret = fn.body[-1].value if isinstance(fn.body[-1], ast.Return) else None
    if isinstance(result, (list, tuple)):
        values = list(result)
        names = []
        for e in (ret.elts if isinstance(ret, ast.Tuple) else []):
            if isinstance(e, ast.Starred) and isinstance(e.value, ast.Name):
                base = e.value.id.lower()
                names += [f"{base}{i}" for i in range(len(t.env[e.value.id]))]
            elif isinstance(e, ast.Starred):
                names = []
                break
            else:
                names.append(e.id.lower() if isinstance(e, ast.Name) else None)
        if len(names) != len(values):
            names = [None] * len(values)
    else:
        values = [result]
        names = [ret.id.lower() if isinstance(ret, ast.Name) else None]

    outputs = []
    for i, v in enumerate(values):
        if not _is_stream(v):
            raise CompileError(f"return value {i} does not depend on the signal", ret)
        if v.domain == "in":
            raise CompileError(f"return value {i} is computed before the DWT; only band-rate "
                               "values can be outputs", ret)
        outputs.append([names[i], v])

    prog = Program(fn.name, input_name, "haar", in_width, arch, frac_bits, t.streams, t.stages, outputs)
    if fuse:
        _fuse(prog)

    # Unnamed outputs take their band's label (after fusion fixed the labels).
    taken = set()
    for i, o in enumerate(outputs):
        nm = o[0] or (t.streams[o[1].domain].label if isinstance(o[1], ir.Src) else f"out{i}")
        base, k = nm, 2
        while nm in taken:
            nm, k = f"{base}_{k}", k + 1
        taken.add(nm)
        outputs[i] = (nm, o[1])
    return prog
