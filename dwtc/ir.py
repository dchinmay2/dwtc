"""Elementwise expression IR for code around the recognized pywt call.

Everything the general-arithmetic tier translates is a per-sample function of
one stream: either the input signal (before the transform) or one coefficient
band (after it). Nodes are frozen dataclasses, so structurally equal
subexpressions compare and hash equal, and the Verilog emitter shares them for
free.

Each node knows the exact integer interval its value can take, computed from
the input width by interval arithmetic. Wire widths come from those intervals,
so the generated hardware never overflows and matches unbounded Python
integers bit for bit.
"""

from dataclasses import dataclass, field

from .haar import csd


def signed_width(lo, hi):
    """Smallest two's complement width that holds every value in [lo, hi]."""
    w = 1
    while lo < -(1 << (w - 1)) or hi > (1 << (w - 1)) - 1:
        w += 1
    return w


class Expr:
    domain = None   # name of the stream this value belongs to
    lo = hi = 0
    is_bool = False

    @property
    def width(self):
        return 1 if self.is_bool else signed_width(self.lo, self.hi)


@dataclass(frozen=True)
class Src(Expr):
    """A stream entering the expression: the input port or a band."""
    signal: str     # Verilog signal carrying it
    domain: str
    lo: int
    hi: int


@dataclass(frozen=True)
class Const(Expr):
    value: int

    @property
    def lo(self):
        return self.value

    @property
    def hi(self):
        return self.value


def _interval(op, a, b):
    if op == "add":
        return a.lo + b.lo, a.hi + b.hi
    if op == "sub":
        return a.lo - b.hi, a.hi - b.lo
    if op == "mul" and a == b:
        sq = (a.lo * a.lo, a.hi * a.hi)
        return (0 if a.lo <= 0 <= a.hi else min(sq)), max(sq)
    if op == "mul":
        p = [x * y for x in (a.lo, a.hi) for y in (b.lo, b.hi)]
        return min(p), max(p)
    if op == "shl":
        return a.lo << b.value, a.hi << b.value
    if op == "shr":
        return a.lo >> b.value, a.hi >> b.value
    if op == "min":
        return min(a.lo, b.lo), min(a.hi, b.hi)
    if op == "max":
        return max(a.lo, b.lo), max(a.hi, b.hi)
    raise ValueError(op)


ARITH = {"add", "sub", "mul", "shl", "shr", "min", "max"}
COMPARE = {"lt": "<", "le": "<=", "gt": ">", "ge": ">=", "eq": "==", "ne": "!="}
LOGIC = {"and": "&", "or": "|"}


@dataclass(frozen=True)
class Bin(Expr):
    op: str
    a: Expr
    b: Expr
    domain: str = field(init=False, compare=False)
    lo: int = field(init=False, compare=False)
    hi: int = field(init=False, compare=False)
    is_bool: bool = field(init=False, compare=False)

    def __post_init__(self):
        set_ = object.__setattr__
        set_(self, "domain", self.a.domain or self.b.domain)
        set_(self, "is_bool", self.op in COMPARE or self.op in LOGIC)
        lo, hi = (0, 1) if self.is_bool else _interval(self.op, self.a, self.b)
        set_(self, "lo", lo)
        set_(self, "hi", hi)


@dataclass(frozen=True)
class Un(Expr):
    op: str     # neg, abs, not
    a: Expr
    domain: str = field(init=False, compare=False)
    lo: int = field(init=False, compare=False)
    hi: int = field(init=False, compare=False)
    is_bool: bool = field(init=False, compare=False)

    def __post_init__(self):
        a = self.a
        if self.op == "neg":
            lo, hi = -a.hi, -a.lo
        elif self.op == "abs":
            lo, hi = (a.lo, a.hi) if a.lo >= 0 else (-a.hi, -a.lo) if a.hi <= 0 \
                else (0, max(-a.lo, a.hi))
        else:
            lo, hi = 0, 1
        set_ = object.__setattr__
        set_(self, "domain", a.domain)
        set_(self, "is_bool", self.op == "not")
        set_(self, "lo", lo)
        set_(self, "hi", hi)


@dataclass(frozen=True)
class Where(Expr):
    c: Expr
    a: Expr
    b: Expr
    domain: str = field(init=False, compare=False)
    lo: int = field(init=False, compare=False)
    hi: int = field(init=False, compare=False)

    def __post_init__(self):
        set_ = object.__setattr__
        set_(self, "domain", self.c.domain or self.a.domain or self.b.domain)
        set_(self, "lo", min(self.a.lo, self.b.lo))
        set_(self, "hi", max(self.a.hi, self.b.hi))


def evaluate(e, env):
    """Integer reference semantics; ``env`` maps Src signals to values."""
    if isinstance(e, Src):
        return env[e.signal]
    if isinstance(e, Const):
        return e.value
    if isinstance(e, Un):
        v = evaluate(e.a, env)
        return {"neg": -v, "abs": abs(v), "not": int(not v)}[e.op]
    if isinstance(e, Where):
        return evaluate(e.a, env) if evaluate(e.c, env) else evaluate(e.b, env)
    a, b = evaluate(e.a, env), evaluate(e.b, env)
    return {
        "add": lambda: a + b, "sub": lambda: a - b, "mul": lambda: a * b,
        "shl": lambda: a << b, "shr": lambda: a >> b,
        "min": lambda: min(a, b), "max": lambda: max(a, b),
        "lt": lambda: int(a < b), "le": lambda: int(a <= b), "gt": lambda: int(a > b),
        "ge": lambda: int(a >= b), "eq": lambda: int(a == b), "ne": lambda: int(a != b),
        "and": lambda: a & b, "or": lambda: a | b,
    }[e.op]()


def op_count(e, seen=None):
    """Distinct operator nodes, by kind, for reporting."""
    seen = set() if seen is None else seen
    if isinstance(e, (Src, Const)) or e in seen:
        return seen
    seen.add(e)
    for child in (getattr(e, k) for k in ("a", "b", "c") if hasattr(e, k)):
        op_count(child, seen)
    return seen


class Emitter:
    """Turns IR into Verilog wire declarations, sharing equal subexpressions."""

    def __init__(self, prefix="t"):
        self.prefix = prefix
        self.lines = []
        self.names = {}

    def _literal(self, v):
        w = signed_width(-abs(v), abs(v))
        return f"-{w}'sd{-v}" if v < 0 else f"{w}'sd{v}"

    def _wire(self, e, expr):
        name = f"{self.prefix}{len(self.names)}"
        decl = "wire" if e.is_bool else f"wire signed [{e.width - 1}:0]"
        self.lines.append(f"  {decl} {name} = {expr};")
        self.names[e] = name
        return name

    def ref(self, e):
        if isinstance(e, Src):
            return e.signal
        if isinstance(e, Const):
            return self._literal(e.value)
        if e in self.names:
            return self.names[e]

        if isinstance(e, Un):
            a = self.ref(e.a)
            expr = {"neg": f"-{a}", "abs": f"({a} < 0) ? -{a} : {a}", "not": f"!{a}"}[e.op]
            return self._wire(e, expr)
        if isinstance(e, Where):
            return self._wire(e, f"{self.ref(e.c)} ? {self.ref(e.a)} : {self.ref(e.b)}")

        if e.op == "mul" and isinstance(e.b, Const):
            return self._const_mul(e, e.a, e.b.value)
        if e.op == "mul" and isinstance(e.a, Const):
            return self._const_mul(e, e.b, e.a.value)

        a, b = self.ref(e.a), self.ref(e.b)
        if e.op in COMPARE:
            return self._wire(e, f"{a} {COMPARE[e.op]} {b}")
        if e.op in LOGIC:
            return self._wire(e, f"{a} {LOGIC[e.op]} {b}")
        if e.op in ("shl", "shr"):
            return self._wire(e, f"{a} {'<<<' if e.op == 'shl' else '>>>'} {e.b.value}")
        if e.op in ("min", "max"):
            return self._wire(e, f"({a} {'<' if e.op == 'min' else '>'} {b}) ? {a} : {b}")
        return self._wire(e, f"{a} {'+' if e.op == 'add' else '-' if e.op == 'sub' else '*'} {b}")

    def _const_mul(self, e, operand, c):
        """Constant multiply as a CSD shift-add network, no multiplier."""
        a = self.ref(operand)
        digits = sorted((s if c > 0 else -s, k) for s, k in csd(abs(c)))
        digits.sort(key=lambda d: -d[1])
        terms = []
        for s, k in digits:
            t = f"({a} <<< {k})" if k else a
            terms.append(("- " if s < 0 else "+ ") + t)
        expr = " ".join(terms)
        expr = expr[2:] if expr.startswith("+ ") else "0 " + expr
        # Partial sums of the CSD form can exceed the final product, so they
        # get a wire wide enough for the top digit before narrowing.
        wide = operand.width + digits[0][1] + 2
        name = f"{self.prefix}{len(self.names)}w"
        self.lines.append(f"  wire signed [{wide - 1}:0] {name} = {expr};")
        return self._wire(e, name)
