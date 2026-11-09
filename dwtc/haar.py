"""Streaming Haar wavedec template.

Hardware structure for decomposition level n, input width W:

- One shared sample counter ``cnt`` of n bits. Level j sees a new input sample
  when ``in_valid`` is high and the low j-1 bits of ``cnt`` are all ones; it
  stores that sample when bit j-1 is 0 and emits an (approx, detail) pair when
  it is 1. No per-level state machine exists.
- Each level computes ``(a + b) * c`` and ``(a - b) * c`` with c = 1/sqrt(2)
  quantized to F fractional bits; the constant multiply is a shift-add network
  built from the canonical signed digit form of c.
- Levels are chained combinationally within the cycle the last sample of a
  block arrives, so all outputs are registered once (one cycle latency) and a
  new sample can be accepted every cycle.
- Level j outputs are W+j bits wide: |a+b| < 2^(W+j-1) and c < 1, so the
  scaled result always fits without saturation.
"""

import math


def quantize(frac_bits):
    return round(2 ** frac_bits / math.sqrt(2))


def csd(n):
    """Canonical signed digit form of n as [(sign, shift), ...]."""
    digits, shift = [], 0
    while n:
        if n & 1:
            d = 2 - (n & 3)  # +1 if n % 4 == 1, -1 if n % 4 == 3
            digits.append((d, shift))
            n -= d
        n >>= 1
        shift += 1
    return digits


def scale(v, coef, frac_bits):
    """Bit-accurate model of the shift-add multiply with round-half-up."""
    return (v * coef + (1 << (frac_bits - 1))) >> frac_bits


def model(samples, level, frac_bits):
    """Integer reference for the generated hardware, in pywt.wavedec order.

    ``samples`` must have a length divisible by 2**level; the hardware has no
    notion of signal end, so a partial trailing block produces no output.
    """
    coef = quantize(frac_bits)
    details = []
    a = list(samples)
    for _ in range(level):
        pairs = list(zip(a[0::2], a[1::2]))
        details.append([scale(x0 - x1, coef, frac_bits) for x0, x1 in pairs])
        a = [scale(x0 + x1, coef, frac_bits) for x0, x1 in pairs]
    return [a] + details[::-1]


def _shift_add(name, operand, width, coef, frac_bits):
    terms = []
    for sign, shift in sorted(csd(coef), key=lambda d: -d[1]):
        t = f"({operand} <<< {shift})" if shift else operand
        terms.append(("- " if sign < 0 else "+ ") + t)
    expr = " ".join(terms).removeprefix("+ ")
    return [
        f"  wire signed [{width - 1}:0] {name}_p = {expr};",
        f"  wire signed [{width - 1}:0] {name}_r = {name}_p + {width}'sd{1 << (frac_bits - 1)};",
    ]


def emit(level, module_name, in_width, frac_bits, comment=None):
    """Verilog for one Haar wavedec of ``level`` levels.

    Ports are ``in_valid``/``in_data`` and ``<band>_valid``/``<band>_data``
    for each band in pywt order (ca<n>, cd<n>, ..., cd1).
    """
    n, w = level, in_width
    bands = [f"ca{n}"] + [f"cd{j}" for j in range(n, 0, -1)]
    coef = quantize(frac_bits)
    # (a +/- b) is w_in+1 bits; CSD terms reach at most coef's top bit + 1.
    def prod_width(w_in):
        return w_in + 1 + coef.bit_length() + 1

    out_w = {f"ca{n}": w + n, **{f"cd{j}": w + j for j in range(1, n + 1)}}

    lines = [
        f"// {comment or f'Haar wavedec, level={n}'}",
        f"// Fixed point: {w}-bit signed input, 1/sqrt(2) ~= {coef}/2^{frac_bits}, "
        f"round-half-up.",
        f"// Shift-add constant: {' '.join(('+' if s > 0 else '-') + f'2^{k}' for s, k in sorted(csd(coef), key=lambda d: -d[1]))}",
        f"module {module_name} (",
        "  input  wire clk,",
        "  input  wire rst,",
        "  input  wire in_valid,",
        f"  input  wire signed [{w - 1}:0] in_data,",
    ]
    ports = []
    for o in bands:
        ports += [f"  output reg  {o}_valid,", f"  output reg  signed [{out_w[o] - 1}:0] {o}_data,"]
    ports[-1] = ports[-1].rstrip(",")
    lines += ports + [");", ""]

    lines.append(f"  reg [{n - 1}:0] cnt;")
    lines.append("")

    seq = []
    src, src_w = "in_data", w
    for j in range(1, n + 1):
        w_in, w_out, pw = src_w, src_w + 1, prod_width(src_w)
        event = "in_valid" if j == 1 else f"in_valid && (&cnt[{j - 2}:0])"
        lines += [
            f"  // Level {j}: input {src} ({w_in} bits), outputs {w_out} bits",
            f"  reg  signed [{w_in - 1}:0] hold{j};",
            f"  wire signed [{pw - 1}:0] sum{j} = hold{j} + {src};",
            f"  wire signed [{pw - 1}:0] dif{j} = hold{j} - {src};",
        ]
        lines += _shift_add(f"lo{j}", f"sum{j}", pw, coef, frac_bits)
        lines += _shift_add(f"hi{j}", f"dif{j}", pw, coef, frac_bits)
        lines += [
            f"  wire signed [{w_out - 1}:0] lo{j} = lo{j}_r >>> {frac_bits};",
            f"  wire signed [{w_out - 1}:0] hi{j} = hi{j}_r >>> {frac_bits};",
            "",
        ]
        seq += [
            f"      if ({event} && !cnt[{j - 1}]) hold{j} <= {src};",
            f"      if ({event} && cnt[{j - 1}]) begin",
            f"        cd{j}_valid <= 1'b1;",
            f"        cd{j}_data  <= hi{j};",
        ]
        if j == n:
            seq += [f"        ca{n}_valid <= 1'b1;", f"        ca{n}_data  <= lo{n};"]
        seq.append("      end")
        src, src_w = f"lo{j}", w_out

    valids = [f"{o}_valid" for o in bands]
    lines += [
        "  always @(posedge clk) begin",
        "    if (rst) begin",
        "      cnt <= 0;",
        *[f"      {v} <= 1'b0;" for v in valids],
        "    end else begin",
        *[f"      {v} <= 1'b0;" for v in valids],
        "      if (in_valid) cnt <= cnt + 1'b1;",
        *seq,
        "    end",
        "  end",
        "endmodule",
        "",
    ]
    return "\n".join(lines)


# --- Deferred scaling -------------------------------------------------------
#
# Every Haar level multiplies by 1/sqrt(2), so a band at level j carries a
# total factor of 2^(-j/2). The template above applies the factor at every
# level, which costs two constant multipliers per level and rounds once per
# level. Since the factor is known at compile time, it can instead be applied
# once, at each output: the inner levels become pure adders and subtractors on
# unscaled values, even levels scale by an exact shift, and odd levels need a
# single multiply by 1/sqrt(2). That removes most of the multipliers and also
# rounds only once, so the result is closer to pywt.


def scale_deferred(v, j, frac_bits):
    """Round-half-up v * 2^(-j/2), with 1/sqrt(2) quantized for odd j."""
    k = j // 2
    if j % 2 == 0:
        return (v + (1 << (k - 1))) >> k
    s = frac_bits + k
    return (v * quantize(frac_bits) + (1 << (s - 1))) >> s


def model_deferred(samples, level, frac_bits):
    """Integer reference for the deferred-scaling templates, in wavedec order."""
    details = []
    a = list(samples)
    for j in range(1, level + 1):
        pairs = list(zip(a[0::2], a[1::2]))
        details.append([scale_deferred(x0 - x1, j, frac_bits) for x0, x1 in pairs])
        a = [x0 + x1 for x0, x1 in pairs]
    return [[scale_deferred(v, level, frac_bits) for v in a]] + details[::-1]


def deferred_widths(level, in_width, frac_bits):
    """Output data widths per band, from the exact range of each scaled band."""
    from .ir import signed_width
    lim = 1 << (in_width - 1)
    out = {}
    for j in range(1, level + 1):
        # Unscaled values at level j lie in [-2^j * lim, 2^j * (lim - 1)] for
        # sums; differences span [-(2^j - 1)... ] but the sum bound covers both.
        lo, hi = -(lim << j), (lim << j)
        w = signed_width(scale_deferred(lo, j, frac_bits), scale_deferred(hi, j, frac_bits))
        out[f"cd{j}"] = w
        if j == level:
            out[f"ca{j}"] = w
    return out


def _scaled_expr(name, src, src_w, j, frac_bits, lines):
    """Append wires computing round(src * 2^(-j/2)); return the result wire."""
    k = j // 2
    if j % 2 == 0:
        lines.append(f"  wire signed [{src_w}:0] {name} = ({src} + {src_w + 1}'sd{1 << (k - 1)})"
                     f" >>> {k};")
        return name
    coef = quantize(frac_bits)
    pw = src_w + coef.bit_length() + 1
    lines += [l.replace(f"{name}_p = ", f"{name}_p = ")
              for l in _shift_add(name, src, pw, coef, frac_bits + k)]
    lines.append(f"  wire signed [{pw - 1}:0] {name} = {name}_r >>> {frac_bits + k};")
    return name


def _ports(module_name, comment, w, bands, widths):
    lines = [
        f"// {comment}",
        f"module {module_name} (",
        "  input  wire clk,",
        "  input  wire rst,",
        "  input  wire in_valid,",
        f"  input  wire signed [{w - 1}:0] in_data,",
    ]
    ports = []
    for o in bands:
        ports += [f"  output reg  {o}_valid,", f"  output reg  signed [{widths[o] - 1}:0] {o}_data,"]
    ports[-1] = ports[-1].rstrip(",")
    return lines + ports + [");", ""]


def emit_deferred(level, module_name, in_width, frac_bits, comment=None):
    """Parallel template with deferred scaling: one add and one subtract per level."""
    n, w = level, in_width
    bands = [f"ca{n}"] + [f"cd{j}" for j in range(n, 0, -1)]
    widths = {**{f"cd{j}": w + j for j in range(1, n + 1)}, f"ca{n}": w + n}
    lines = _ports(module_name, comment or f"Haar wavedec, level={n}, deferred scaling",
                   w, bands, widths)
    lines += [f"  reg [{n - 1}:0] cnt;", ""]
    seq = []
    src, src_w = "in_data", w
    for j in range(1, n + 1):
        w_out = src_w + 1
        event = "in_valid" if j == 1 else f"in_valid && (&cnt[{j - 2}:0])"
        lines += [
            f"  // Level {j}: unscaled, input {src_w} bits, output {w_out} bits",
            f"  reg  signed [{src_w - 1}:0] hold{j};",
            f"  wire signed [{w_out - 1}:0] sum{j} = hold{j} + {src};",
            f"  wire signed [{w_out - 1}:0] dif{j} = hold{j} - {src};",
        ]
        hi = _scaled_expr(f"hi{j}", f"dif{j}", w_out, j, frac_bits, lines)
        seq += [
            f"      if ({event} && !cnt[{j - 1}]) hold{j} <= {src};",
            f"      if ({event} && cnt[{j - 1}]) begin",
            f"        cd{j}_valid <= 1'b1;",
            f"        cd{j}_data  <= {hi};",
        ]
        if j == n:
            lo = _scaled_expr(f"lo{j}", f"sum{j}", w_out, j, frac_bits, lines)
            seq += [f"        ca{n}_valid <= 1'b1;", f"        ca{n}_data  <= {lo};"]
        seq.append("      end")
        lines.append("")
        src, src_w = f"sum{j}", w_out

    valids = [f"{o}_valid" for o in bands]
    lines += [
        "  always @(posedge clk) begin",
        "    if (rst) begin",
        "      cnt <= 0;",
        *[f"      {v} <= 1'b0;" for v in valids],
        "    end else begin",
        *[f"      {v} <= 1'b0;" for v in valids],
        "      if (in_valid) cnt <= cnt + 1'b1;",
        *seq,
        "    end",
        "  end",
        "endmodule",
        "",
    ]
    return "\n".join(lines)


def emit_serial(level, module_name, in_width, frac_bits, comment=None):
    """Folded template: one add/subtract unit and one scaler shared by all levels.

    Each pair needs a sum and a difference, so a level-j pair costs two
    cycles, and the whole transform needs 2 * (1/2 + 1/4 + ...) < 2 cycles per
    input sample. The design therefore accepts a new sample at most every
    other cycle, which is far faster than any neural sampling rate at
    FPGA or ASIC clock speeds.

    Scheduling is static priority: each cycle the shared unit serves the
    lowest level with work pending. Level 1 is never kept waiting, and a
    level j pair waits for at most the lower-level work issued in the
    2^j samples before its next pair can complete, which is fewer than 2^j
    cycles, so one pending pair per level is enough. A simulation-only
    check reports any overrun.
    """
    n, w = level, in_width
    bands = [f"ca{n}"] + [f"cd{j}" for j in range(n, 0, -1)]
    widths = {**{f"cd{j}": w + j for j in range(1, n + 1)}, f"ca{n}": w + n}
    lines = _ports(module_name, comment or f"Haar wavedec, level={n}, folded onto one "
                   "add/sub unit (input at most every other cycle)", w, bands, widths)
    opw = w + n - 1           # widest operand (level n input)
    rw = w + n                # widest result
    for j in range(1, n + 1):
        iw = w + j - 1
        lines += [
            f"  reg  signed [{iw - 1}:0] hold{j}, pa{j}, pb{j};",
            f"  reg         have{j};",
            f"  reg  [1:0]  ph{j};          // 0 idle, 1 sum pending, 2 difference pending",
        ]
    lines.append("")
    # Priority select: lowest pending level.
    sel_terms = []
    for j in range(1, n + 1):
        cond = " && ".join([f"ph{i} == 2'd0" for i in range(1, j)] + [f"ph{j} != 2'd0"])
        sel_terms.append((j, cond))
    lines.append(f"  reg  [{max(1, (n).bit_length()) - 1}:0] sel;   // 0 = idle")
    lines.append(f"  reg  signed [{opw - 1}:0] opa, opb;")
    lines.append("  reg         is_dif;")
    lines.append("  always @* begin")
    lines.append("    sel = 0; opa = 0; opb = 0; is_dif = 1'b0;")
    for k, (j, cond) in enumerate(sel_terms):
        kw = "if" if k == 0 else "else if"
        lines.append(f"    {kw} ({cond}) begin sel = {j}; opa = pa{j}; opb = pb{j}; "
                     f"is_dif = ph{j}[1]; end")
    lines.append("  end")
    lines += [
        f"  wire signed [{rw - 1}:0] r = is_dif ? opa - opb : opa + opb;",
        "",
        "  // Shared output scaling: one constant multiplier for all odd levels,",
        "  // one register after the add/sub unit so the two do not form one long path.",
        f"  reg  signed [{rw - 1}:0] rq;",
        "  reg  [3:0] selq;",
        "  reg         difq;",
    ]
    coef = quantize(frac_bits)
    pw = rw + coef.bit_length() + 1
    lines += _shift_add("prod", "rq", pw, coef, frac_bits)
    lines.pop()   # keep only the product; rounding differs per level
    for j in range(1, n + 1):
        k = j // 2
        if j % 2 == 0:
            lines.append(f"  wire signed [{rw}:0] sc{j} = (rq + {rw + 1}'sd{1 << (k - 1)}) >>> {k};")
        else:
            s = frac_bits + k
            lines.append(f"  wire signed [{pw - 1}:0] sc{j} = (prod_p + {pw}'sd{1 << (s - 1)})"
                         f" >>> {s};")
    lines.append("")

    seq = ["      rq <= r; selq <= sel; difq <= is_dif;"]
    for j in range(1, n + 1):
        seq += [
            f"      if (sel == {j}) ph{j} <= is_dif ? 2'd0 : 2'd2;",
            f"      if (selq == {j}) begin",
            f"        if (difq) begin cd{j}_valid <= 1'b1; cd{j}_data <= sc{j}; end",
        ]
        if j == n:
            # Hold cA_n until the difference is done, so cA_n and cD_n leave
            # in the same cycle, as in the parallel templates.
            seq.append(f"        if (!difq) ca{n}_data <= sc{n};")
            seq.append(f"        if (difq) ca{n}_valid <= 1'b1;")
        seq.append("      end")
    # Arrivals after service, so a new pair overrides the idle state written above.
    for j in range(1, n + 1):
        if j == 1:
            ev, val = "in_valid", "in_data"
        else:
            ev, val = f"sel == {j - 1} && !is_dif", "r"
        seq += [
            f"      if ({ev}) begin",
            f"        if (!have{j}) begin hold{j} <= {val}; have{j} <= 1'b1; end",
            f"        else begin pa{j} <= hold{j}; pb{j} <= {val}; have{j} <= 1'b0; "
            f"ph{j} <= 2'd1; end",
            "      end",
        ]
    checks = []
    for j in range(1, n + 1):
        ev = "in_valid" if j == 1 else f"sel == {j - 1} && !is_dif"
        checks.append(f"    if (!rst && ({ev}) && have{j} && ph{j} != 2'd0 && "
                      f"!(sel == {j} && is_dif)) $display(\"OVERRUN level {j}\");")
    valids = [f"{o}_valid" for o in bands]
    lines += [
        "  always @(posedge clk) begin",
        "    if (rst) begin",
        *[f"      {v} <= 1'b0;" for v in valids],
        *[f"      have{j} <= 1'b0; ph{j} <= 2'd0;" for j in range(1, n + 1)],
        "      selq <= 0;",
        "    end else begin",
        *[f"      {v} <= 1'b0;" for v in valids],
        *seq,
        "    end",
        "  end",
        "",
        "`ifndef SYNTHESIS",
        "  always @(posedge clk) begin",
        *checks,
        "  end",
        "`endif",
        "endmodule",
        "",
    ]
    return "\n".join(lines)


# --- Direct-translation baseline -------------------------------------------
#
# What a general-purpose Python-to-Verilog tool produces for the same
# arithmetic, following the mapping the VeriPy paper describes: every
# operation gets its own hardware and a register after it, the coefficient is
# a general multiplier operand rather than a known constant, and each level
# tracks its own progress with per-stage valid registers instead of a shared
# counter. It computes exactly what ``model`` computes, so only the hardware
# differs. This is an emulation for comparison, not VeriPy's own output.


def emit_direct(level, module_name, in_width, frac_bits, comment=None):
    n, w = level, in_width
    bands = [f"ca{n}"] + [f"cd{j}" for j in range(n, 0, -1)]
    widths = {**{f"cd{j}": w + j for j in range(1, n + 1)}, f"ca{n}": w + n}
    lines = _ports(module_name, comment or f"Haar wavedec, level={n}, direct translation "
                   "baseline (general multipliers, register per operation)", w, bands, widths)
    coef = quantize(frac_bits)
    cw = coef.bit_length() + 1
    lines += [f"  // Coefficient held in a register, as a tool without constant folding would.",
              f"  reg signed [{cw - 1}:0] coef;", ""]
    seq = ["      coef <= {}'sd{};".format(cw, coef)]
    resets = []
    src_v, src_d, src_w = "in_valid", "in_data", w
    for j in range(1, n + 1):
        wo = src_w + 1
        pw = wo + cw
        lines += [
            f"  // Level {j}",
            f"  reg               phase{j};",
            f"  reg signed [{src_w - 1}:0] hold{j};",
            f"  reg               v{j}_s1, v{j}_s2, v{j}_s3;",
            f"  reg signed [{wo - 1}:0] sum{j}_s1, dif{j}_s1;",
            f"  reg signed [{pw - 1}:0] lo{j}_s2, hi{j}_s2;",
            f"  reg signed [{wo - 1}:0] lo{j}_s3, hi{j}_s3;",
            "",
        ]
        resets += [f"      phase{j} <= 1'b0;", f"      v{j}_s1 <= 1'b0;",
                   f"      v{j}_s2 <= 1'b0;", f"      v{j}_s3 <= 1'b0;"]
        seq += [
            f"      v{j}_s1 <= {src_v} && phase{j};",
            f"      if ({src_v}) begin",
            f"        phase{j} <= !phase{j};",
            f"        if (!phase{j}) hold{j} <= {src_d};",
            f"        sum{j}_s1 <= hold{j} + {src_d};",
            f"        dif{j}_s1 <= hold{j} - {src_d};",
            "      end",
            f"      v{j}_s2 <= v{j}_s1;",
            f"      lo{j}_s2 <= sum{j}_s1 * coef;",
            f"      hi{j}_s2 <= dif{j}_s1 * coef;",
            f"      v{j}_s3 <= v{j}_s2;",
            f"      lo{j}_s3 <= (lo{j}_s2 + {pw}'sd{1 << (frac_bits - 1)}) >>> {frac_bits};",
            f"      hi{j}_s3 <= (hi{j}_s2 + {pw}'sd{1 << (frac_bits - 1)}) >>> {frac_bits};",
        ]
        src_v, src_d, src_w = f"v{j}_s3", f"lo{j}_s3", wo
    valids = [f"{o}_valid" for o in bands]
    outs = [f"      cd{j}_valid <= v{j}_s3; cd{j}_data <= hi{j}_s3;" for j in range(1, n + 1)]
    outs.append(f"      ca{n}_valid <= v{n}_s3; ca{n}_data <= lo{n}_s3;")
    lines += [
        "  always @(posedge clk) begin",
        *seq,
        *outs,
        "    if (rst) begin",
        *resets,
        *[f"      {v} <= 1'b0;" for v in valids],
        "    end",
        "  end",
        "endmodule",
        "",
    ]
    return "\n".join(lines)


ARCHS = {
    "v1": (emit, model, None),
    "deferred": (emit_deferred, model_deferred, deferred_widths),
    "serial": (emit_serial, model_deferred, deferred_widths),
    "direct": (emit_direct, model, None),
}
