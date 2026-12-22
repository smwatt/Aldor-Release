#!/usr/bin/env python3
# rep1-boxflo.py: BoxFlo shared numerical/codec core against exact rational
# IEEE oracles.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""BoxFlo shared numerical/codec core against exact rational IEEE oracles.

This qualifies the actual C99 implementation, not an Aldor public domain or
the later compiler transport. Compiler target evaluation uses explicit precision.
"""
import argparse
from fractions import Fraction
import hashlib
import json
import os
import platform
from pathlib import Path
import random
import re
import shlex
import shutil
import struct
import subprocess
import tempfile
import rep1_boxflo_environment
from native_test_toolchain import has_native_float_arithmetic

SIGN = 1 << 63
INF = 0x7ff0000000000000
NAN = 0x7ff8000000000000


def power(exponent):
    return Fraction(1 << exponent) if exponent >= 0 else Fraction(1, 1 << -exponent)


def decode(bits):
    exponent, fraction = (bits >> 52) & 2047, bits & ((1 << 52) - 1)
    if exponent == 2047:
        return 'nan' if fraction else 'inf', None
    significand = fraction + ((1 << 52) if exponent else 0)
    value = significand * power(exponent - 1075 if exponent else -1074)
    return 'finite', -value if bits & SIGN else value


def rounded(value, precision, negative_zero=False):
    """Exact rational quantization, using mathematical exponent and spacing."""
    negative = value < 0 or (not value and negative_zero)
    value = abs(value)
    if not value:
        return SIGN if negative else 0
    exponent = value.numerator.bit_length() - value.denominator.bit_length()
    if value < power(exponent):
        exponent -= 1
    if exponent > 1023:
        return INF | (SIGN if negative else 0)
    spacing = power(max(exponent - precision + 1, -1022 - precision + 1))
    quotient, remainder = divmod((value / spacing).numerator, (value / spacing).denominator)
    denominator = (value / spacing).denominator
    if 2 * remainder > denominator or (2 * remainder == denominator and quotient % 2):
        quotient += 1
    if not quotient:
        return SIGN if negative else 0
    try:
        bits = struct.unpack('>Q', struct.pack('>d', float(quotient * spacing)))[0]
    except OverflowError:
        bits = INF
    return bits | (SIGN if negative else 0)


def normalize(bits, precision):
    kind, value = decode(bits)
    if kind == 'nan':
        return NAN
    if kind == 'inf':
        return bits
    return rounded(value, precision, bool(bits & SIGN))


def operation(op, a, b, precision):
    if op in (5, 6):
        return normalize((a ^ SIGN) if op == 5 else (a & ~SIGN), precision)
    if op == 2:
        b ^= SIGN
    ka, va = decode(a)
    kb, vb = decode(b)
    sign = (a ^ b) & SIGN
    if 'nan' in (ka, kb):
        return NAN
    if op in (1, 2):
        if ka == kb == 'inf' and sign:
            return NAN
        if ka == 'inf':
            return a
        if kb == 'inf':
            return b
        exact = va + vb
        negative_zero = not exact and bool(a & b & SIGN)
    elif op == 3:
        if (ka == 'inf' and kb == 'finite' and not vb) or (kb == 'inf' and ka == 'finite' and not va):
            return NAN
        if 'inf' in (ka, kb):
            return INF | sign
        exact, negative_zero = va * vb, bool(sign)
    elif op == 4:
        if ka == kb == 'inf' or ka == kb == 'finite' and not va and not vb:
            return NAN
        if ka == 'inf' or kb == 'finite' and not vb:
            return INF | sign
        if kb == 'inf':
            return sign
        exact, negative_zero = va / vb, bool(sign)
    else:
        raise AssertionError(op)
    # Two distinct nearest-even stages. The first is actual binary64 arithmetic.
    return normalize(rounded(exact, 53, negative_zero), precision)


def vectors(precision):
    rng = random.Random(171201)
    values = {0, SIGN, INF, INF | SIGN, NAN, NAN | SIGN, INF + 1, (INF + 1) | SIGN}
    for exponent in (0, 1, 2, 3, 511, 1022, 1023, 1024, 1535, 2045, 2046, 2047):
        for fraction in (*range(17), (1 << 51) - 1, 1 << 51, (1 << 52) - 9,
                         (1 << 52) - 8, (1 << 52) - 5, (1 << 52) - 4,
                         (1 << 52) - 1):
            for sign in (0, SIGN):
                values.add(sign | exponent << 52 | fraction)
    values.update(rng.getrandbits(64) for _ in range(8000))
    rows = [(0, value, 0, normalize(value, precision)) for value in sorted(values)]
    canonical = [normalize(value, precision) for value in sorted(values)]
    pairs = [(a, b) for a in canonical[:48] for b in canonical[-16:]]
    pairs += [(rng.choice(canonical), rng.choice(canonical)) for _ in range(1200)]
    for a, b in pairs:
        for op in range(1, 7):
            rows.append((op, a, b, operation(op, a, b, precision)))
    # A real double-rounding witness with already admissible BoxFlo operands.
    # Under p=50, exact 1 + (2^-50 + 2^-99) rounds upward in one stage, while
    # binary64 first loses the last term and the final even tie rounds to 1.
    a = 0x3ff0000000000000
    b = struct.unpack('>Q', struct.pack('>d', 2.0**-50 + 2.0**-99))[0]
    assert normalize(b, 50) == b
    expected = operation(1, a, b, precision)
    if precision == 50:
        assert expected == a
        assert rounded(decode(a)[1] + decode(b)[1], 50) != expected
    rows.append((1, a, b, expected))
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('build_root', type=Path)
    parser.add_argument('source_root', type=Path)
    args = parser.parse_args()
    root, source = args.build_root.resolve(), args.source_root.resolve()
    (root / 'testout').mkdir(parents=True, exist_ok=True)
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root / 'testout')
    out = Path(tempfile.mkdtemp(prefix='rep1-boxflo-', dir=scratch))
    results, commands = {}, []

    def run(label, argv, data=None, rejected=False):
        result = subprocess.run(argv, input=data, text=True, capture_output=True, timeout=120)
        name = label.replace('/', '-')
        (out / (name + '.out')).write_text(result.stdout)
        (out / (name + '.err')).write_text(result.stderr)
        commands.append(dict(label=label, argv=argv, exit=result.returncode))
        if rejected:
            if result.returncode != 1 or 'FAIL line ' not in result.stderr:
                raise RuntimeError('Missing deliberate failure: ' + label + ': ' + result.stdout + result.stderr)
        elif result.returncode or result.stderr:
            raise RuntimeError(label + ': ' + result.stdout[-2000:] + result.stderr[-4000:])
        return result.stdout

    samples = {profile: vectors(precision) for profile, precision in [('LOBOX', 50), ('NANBOX', 53)]}
    for language, compiler, standard in [('C99', os.environ.get('HOST_CC', 'cc'), 'c99'),
                                          ('C++20', os.environ.get('HOST_CXX', 'c++'), 'c++20')]:
        for profile, precision in [('LOBOX', 50), ('NANBOX', 53)]:
            label = language + '/' + profile
            try:
                flags = shlex.split(compiler) + ['-x', 'c++' if language == 'C++20' else 'c',
                    '-std=' + standard, '-O2', '-ffp-contract=off', '-fno-fast-math',
                    '-pedantic-errors', '-Wall', '-Wextra', '-Werror',
                    '-DFOAM_BOX_REP=FOAM_BOX_' + profile, '-I' + str(source / 'aldor/src')]
                executable = out / (standard + '-' + profile)
                run(label + '/compile', flags + [str(source / 'modernization/tests/rep1-boxflo.c'), '-lm', '-o', str(executable)])
                rows = samples[profile]
                data = ''.join(f'{op} {a:016x} {b:016x} {expected:016x}\n' for op, a, b, expected in rows)
                output = run(label + '/values', [str(executable)], data)
                match = re.fullmatch(r'REP1 BoxFlo PASS=(\d+) FAIL=0 SKIP=0\n', output)
                if not match:
                    raise RuntimeError(output)
                probe = executable.with_suffix('.o')
                run(label + '/probe', flags + ['-c', str(source / 'modernization/tests/rep1-boxflo-probe.c'), '-o', str(probe)])
                undefined = run(label + '/undefined', ['nm', '-u', str(probe)])
                if re.search(r'(malloc|calloc|realloc|operator.new|fi0Alloc|stoAlloc)', undefined):
                    raise RuntimeError('Unexpected allocation dependency: ' + undefined)
                disassembler = ['otool', '-tvV'] if shutil.which('otool') else ['objdump', '-d']
                assembly = run(label + '/assembly', disassembler + [str(probe)])
                if re.search(r'\b(fmadd|fmsub|fnmadd|fnmsub|fmla|fmls|vfmadd\w*)\b', assembly):
                    raise RuntimeError('Unexpected fused contraction in ordinary operations')
                if re.search(r'(feget|feset|fetest|feraise|feclear)', undefined):
                    raise RuntimeError('Unexpected per-operation environment call: ' + undefined)
                environment = executable.with_name(executable.name + '-environment')
                run(label + '/environment-compile', flags + [
                    str(source / 'modernization/tests/rep1-boxflo-fenv.c'), '-lm', '-o', str(environment)])
                environment_rows = list(rep1_boxflo_environment.vectors(precision, decode, power, normalize))
                environment_data = ''.join(f'{mode} {op} {a:016x} {b:016x} {expected:016x} {mask}\n'
                    for mode, op, a, b, expected, mask in environment_rows)
                environment_output = run(label + '/environment', [str(environment)], environment_data)
                environment_match = re.fullmatch(r'REP1 BoxFlo environment PASS=(\d+) FAIL=0 SKIP=0\n', environment_output)
                if not environment_match or int(environment_match[1]) != len(environment_rows) * 10 + 2:
                    raise RuntimeError(environment_output)
                first = list(environment_rows[0])
                first[4] ^= 1
                bad_value = f'{first[0]} {first[1]} {first[2]:016x} {first[3]:016x} {first[4]:016x} {first[5]}\n'
                run(label + '/environment-false-value', [str(environment)], bad_value, rejected=True)
                first = list(environment_rows[0])
                first[5] ^= 16
                bad_flags = f'{first[0]} {first[1]} {first[2]:016x} {first[3]:016x} {first[4]:016x} {first[5]}\n'
                run(label + '/environment-false-flags', [str(environment)], bad_flags, rejected=True)
                # Darwin GCC places main in __text_startup. otool -t only
                # displays __text; objdump covers every executable section.
                linked_disassembler = ['objdump', '-d'] if shutil.which('objdump') else disassembler
                linked_assembly = run(label + '/environment-linked-code', linked_disassembler + [str(environment)])
                if not has_native_float_arithmetic(linked_assembly, platform.machine()):
                    raise RuntimeError('Missing linked native arithmetic instruction')
                results[label] = dict(passed=int(match[1]) + 3, failed=0, skipped=0,
                    vectors=len(rows), precision=precision, vector_sha256=hashlib.sha256(data.encode()).hexdigest(),
                    scope='Shared C numerical/codec core only; no public Aldor/Generic/BoxUnion or GC qualification',
                    detail='')
                results[label + '/environment'] = dict(passed=int(environment_match[1]) + 3, failed=0, skipped=0,
                    vectors=len(environment_rows), vector_sha256=hashlib.sha256(environment_data.encode()).hexdigest(),
                    scope='Native caller rounding, binary64 flags, discarded operations and flag-free reduction', detail='')
            except (OSError, subprocess.TimeoutExpired, RuntimeError) as error:
                results[label] = dict(passed=0, failed=1, skipped=0, detail=str(error))
    try:
        command = shlex.split(os.environ.get('HOST_CXX', 'c++')) + [
            '-std=c++20', '-fsyntax-only', '-I' + str(source / 'aldor/src'),
            str(source / 'modernization/tests/rep1-boxflo-compiler.cpp')]
        run('C++20/compiler-context', command)
        results['C++20/compiler-context'] = dict(passed=1, failed=0, skipped=0, detail='')
    except (OSError, subprocess.TimeoutExpired, RuntimeError) as error:
        results['C++20/compiler-context'] = dict(passed=0, failed=1, skipped=0, detail=str(error))
    report = dict(results=results, errors=[], commands=commands, artifact_dir=str(out))
    (out / 'results.json').write_text(json.dumps(report, indent=2) + '\n')
    if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'):
        Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(json.dumps(report, indent=2) + '\n')
    totals = {name: sum(row[name] for row in results.values()) for name in ('passed', 'failed', 'skipped')}
    print(f"REP1 BoxFlo: PASS={totals['passed']} FAIL={totals['failed']} SKIP={totals['skipped']}")
    print('Artifacts: ' + str(out))
    return int(totals['failed'] != 0)


if __name__ == '__main__':
    raise SystemExit(main())
