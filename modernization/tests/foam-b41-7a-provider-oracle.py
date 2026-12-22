# foam-b41-7a-provider-oracle.py: B41.7a: deterministic expression DAG;
# only Python computes expected values.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""B41.7a: deterministic expression DAG; only Python computes expected values."""
import random


def cases():
    rng = random.Random(417071)
    seeds = [0, 1, -1, -(1 << 63), (1 << 63)-1, -(1 << 31), (1 << 31)-1]
    seeds += [rng.randrange(-(1 << 63), 1 << 63) for _ in range(25)]
    rows = [dict(op=0, a=x % (1 << 64), b=0, value=x) for x in seeds]
    # Long products and cancellation, then a randomized bounded expression DAG.
    for a, b, op in [(3, 2, 2), (32, 32, 1), (32, 32, 2), (34, 34, 2), (35, 35, 2)]:
        x, y = rows[a]['value'], rows[b]['value']
        rows.append(dict(op=op, a=a, b=b, value=x+y if op == 1 else x*y))
    for i in range(240):
        eligible = [i for i, r in enumerate(rows) if r['value'].bit_length() <= 512]
        a, b = rng.choice(eligible), rng.choice(eligible)
        op = rng.choice([1, 2])
        x, y = rows[a]['value'], rows[b]['value']
        rows.append(dict(op=op, a=a, b=b, value=x+y if op == 1 else x*y))
    return rows


def c_input(rows):
    lines = [str(len(rows))]
    for row in rows:
        v = abs(row['value'])
        digits = []
        while v:
            digits.append(v & ((1 << 64)-1))
            v >>= 64
        lines.append('%d %x %x %d %d %s %s' % (row['op'], row['a'], row['b'],
            int(row['value'] < 0), len(digits), ' '.join('%x' % d for d in digits), row['value']))
    return '\n'.join(lines)+'\n'
