# rep1_boxflo_environment.py: Independent exact-rational binary64 step and
# exception-flag oracle.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Independent exact-rational binary64 step and exception-flag oracle."""
import random
import struct

SIGN = 1 << 63
INF = 0x7ff0000000000000
NAN = 0x7ff8000000000000


def binary64_step(op, a, b, mode, decode, power):
    ka, va = decode(a)
    kb, vb = decode(b)
    sign = (a ^ b) & SIGN
    if 'nan' in (ka, kb):
        return NAN, 0
    if op == 2:
        b ^= SIGN
        if vb is not None:
            vb = -vb
        sign ^= SIGN
    if op in (1, 2):
        if ka == kb == 'inf' and sign:
            return NAN, 1
        if ka == 'inf':
            return a, 0
        if kb == 'inf':
            return b, 0
        exact = va + vb
        negative_zero = bool(a & b & SIGN) or (not exact and mode == 2 and bool((a ^ b) & SIGN))
    elif op == 3:
        if (ka == 'inf' and kb == 'finite' and not vb) or (kb == 'inf' and ka == 'finite' and not va):
            return NAN, 1
        if 'inf' in (ka, kb):
            return INF | sign, 0
        exact, negative_zero = va * vb, bool(sign)
    else:
        if ka == kb == 'inf' or ka == kb == 'finite' and not va and not vb:
            return NAN, 1
        if ka == 'inf':
            return INF | sign, 0
        if kb == 'finite' and not vb:
            return INF | sign, 2
        if kb == 'inf':
            return sign, 0
        exact, negative_zero = va / vb, bool(sign)
    negative = exact < 0 or (not exact and negative_zero)
    sign = SIGN if negative else 0
    value = abs(exact)
    if not value:
        return sign, 0
    exponent = value.numerator.bit_length() - value.denominator.bit_length()
    if value < power(exponent):
        exponent -= 1
    spacing = power(max(exponent - 52, -1074))
    scaled = value / spacing
    quotient, remainder = divmod(scaled.numerator, scaled.denominator)
    if mode == 0:
        increment = 2 * remainder > scaled.denominator or (2 * remainder == scaled.denominator and quotient % 2)
    else:
        increment = bool(remainder) and ((mode == 1 and not negative) or (mode == 2 and negative))
    quantized = (quotient + int(increment)) * spacing
    if quantized >= power(1024):
        outward = mode == 0 or (mode == 1 and not negative) or (mode == 2 and negative)
        return sign | (INF if outward else INF - 1), 4 | 16
    flags = 16 if remainder else 0
    if flags and quantized < power(-1022):
        flags |= 8
    bits = struct.unpack('>Q', struct.pack('>d', float(quantized)))[0]
    return bits | sign, flags


def vectors(precision, decode, power, normalize):
    rng = random.Random(20261214)
    constants = [(11, 0x3ff0000000000000, 0x3cd1000000000000),
                 (12, 0x3ff0000000000000, 0x3cd1000000000000),
                 (13, 0x3ff0000000000008, 0x3ff0000000000008),
                 (14, 0x3ff0000000000000, 0x4008000000000000)]
    # Exact raw encodings independently checked against the C literal calls.
    assert struct.unpack('>Q', struct.pack('>d', float.fromhex('0x1.1p-50')))[0] == constants[0][2]
    special = [0, SIGN, INF, INF | SIGN, NAN]
    finite = [8, 16, 0x000ffffffffffff8, 0x0010000000000000,
              0x3ca0000000000000, 0x3ff0000000000000, 0x4000000000000000,
              0x4008000000000000, 0x7feffffffffffff8]
    values = special + [x | s for x in finite for s in (0, SIGN)]
    pairs = [(a, b) for a in values for b in values]
    # Moderate exponents avoid ambiguous before/after-rounding tininess boundaries.
    pairs += [(normalize((rng.randrange(700, 1300) << 52) | rng.getrandbits(52) | rng.choice((0, SIGN)), precision),
               normalize((rng.randrange(700, 1300) << 52) | rng.getrandbits(52) | rng.choice((0, SIGN)), precision))
              for _ in range(180)]
    for mode in range(4):
        for op, a, b in constants + [(op, a, b) for a, b in pairs for op in range(1, 5)]:
            assert normalize(a, precision) == a and normalize(b, precision) == b
            step, flags = binary64_step(op % 10, a, b, mode, decode, power)
            yield mode, op, a, b, normalize(step, precision), flags
        # Construction can reduce to infinity/zero or canonicalize even a signaling
        # NaN. Its integer codec raises no floating flags in any caller mode.
        for a in [1, SIGN | 1, 0x7fefffffffffffff, 0xffefffffffffffff,
                  INF | 1, SIGN | INF | 1, NAN, SIGN | NAN]:
            yield mode, 0, a, 0, normalize(a, precision), 0
