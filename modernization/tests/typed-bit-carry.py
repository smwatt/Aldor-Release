#!/usr/bin/env python3
# typed-bit-carry.py: Live-registry Bits carry adapters against independent
# Python integers.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Live-registry Bits carry adapters against independent Python integers.

The hosted scalar corpus exercises the same selectors through FOAM and AO.
This oracle exhausts the small widths and checks larger widths independently
of compiler constant folding, including the portable native implementation.
"""
from native_test_toolchain import SHARED_FLAGS
import argparse
import ctypes as C
import itertools
import json
import os
from pathlib import Path
import random
import shlex
import subprocess
import tempfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('source', type=Path)
    args = parser.parse_args()
    root, source = args.root.resolve(), args.source.resolve()
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out = Path(tempfile.mkdtemp(prefix='typed-bit-carry-', dir=scratch))
    cc = shlex.split(os.environ.get('HOST_CC', 'cc'))
    cxx = shlex.split(os.environ.get('HOST_CXX', 'c++'))
    commands, results = [], {}

    def run(label, argv):
        argv = list(map(str, argv))
        p = subprocess.run(argv, cwd=out, capture_output=True, text=True, timeout=180)
        commands.append(dict(argv=argv, returncode=p.returncode))
        (out/(label+'.out')).write_text(p.stdout)
        (out/(label+'.err')).write_text(p.stderr)
        return p

    def check(name, ok, count=1):
        results[name] = dict(passed=count if ok else 0, failed=int(not ok), skipped=0)

    registry = out/'registry'
    p = run('registry-build', cxx+['-std=c++20', '-I'+str(source/'aldor/src'),
        '-I'+str(root/'include'), source/'modernization/tests/foam-primitive-registry.cpp',
        root/'lib/libascomp.a', '-lm', '-lz', '-o', registry])
    check('registry/build', p.returncode == 0)
    if p.returncode:
        raise RuntimeError(p.stderr)
    p = run('registry', [registry])
    rows = [r for line in p.stdout.splitlines()
            if (r := json.loads(line))['namespace'] == 'scalar' and
            r['family'] == 1 and r['name'].endswith(('_AddCarry', '_SubBorrow'))]
    check('registry/signatures', len(rows) == 16 and all(
        [a['width'] for a in r['arguments']] == [1, r['width'], r['width']] and
        [a['width'] for a in r['results']] == [r['width'], 1] and
        all(s == 'implemented' for s in r['backends'].values()) for r in rows))
    # One uniform harness interface, without changing the production ABI.
    code = ['#include "foamc_adapter.h"',
            '#ifdef __cplusplus\nextern "C" {\n#endif']
    for i, row in enumerate(rows):
        w = row['width']
        carrier = 'FiBits'+str(w)
        inputs = ('FiBits128 a={al,ah},b={bl,bh};' if w == 128 else
                  carrier+' a=('+carrier+')al,b=('+carrier+')bl;(void)ah;(void)bh;')
        outputs = ('out[0]=lo.lo;out[1]=lo.hi;' if w == 128 else
                   'out[0]=lo;out[1]=0;')
        code.append(f'''void probe{i}(uint8_t c,uint64_t al,uint64_t ah,
            uint64_t bl,uint64_t bh,uint64_t *out){{
            {inputs}{carrier} lo;FiBits1 carry;
            foamc_{row['name']}(c,a,b,&lo,&carry);
            {outputs}out[2]=carry;
            /* Every unused-result combination must remain valid. */
            foamc_{row['name']}(c,a,b,&lo,0);
            foamc_{row['name']}(c,a,b,0,&carry);
            foamc_{row['name']}(c,a,b,0,0);
        }}''')
    code.append('#ifdef __cplusplus\n}\n#endif')
    (out/'wrappers.c').write_text('\n'.join(code)+'\n')
    rng = random.Random(0xb502100)
    vectors = {}
    for w in sorted({r['width'] for r in rows}):
        mask = (1 << w)-1
        if w <= 8:
            vectors[w] = [(c, a, b) for c in (0, 1)
                          for a, b in itertools.product(range(1 << w), repeat=2)]
        else:
            edges = sorted({0, 1, 2, mask, mask-1, mask >> 1, 1 << (w-1),
                            *[(1 << k)-1 for k in (8, 16, 32, 64) if k < w]})
            vectors[w] = [(c, a, b) for c in (0, 1) for a, b in itertools.product(edges, repeat=2)]
            vectors[w] += [(rng.randrange(2), rng.getrandbits(w), rng.getrandbits(w)) for _ in range(1000)]
    for profile, compiler, extra in [('native', cc, []),
            ('portable', cc, ['-DALDOR_MACHINEOPS_TEST_PORTABLE=1']),
            ('Cxx20', cxx, ['-x', 'c++'])]:
        library = out/(profile+'.dylib')
        p = run(profile+'-build', compiler+['-std='+('c++20' if profile == 'Cxx20' else 'c99'),
            '-O2', '-Wall', '-Wextra', '-Werror', '-pedantic-errors', *extra,
            '-I'+str(source/'aldor/src'), '-I'+str(root/'include'), *SHARED_FLAGS,
            'wrappers.c', '-o', library])
        check(profile+'/build', p.returncode == 0)
        if p.returncode:
            print('FAIL', profile, p.stderr[-1000:], flush=True)
            continue
        lib = C.CDLL(str(library))
        for i, row in enumerate(rows):
            w, name = row['width'], row['name']
            f = getattr(lib, 'probe'+str(i))
            f.argtypes = [C.c_uint8, *([C.c_uint64]*4), C.POINTER(C.c_uint64)]
            f.restype = None
            answer = (C.c_uint64*3)()
            count, ok, mask = 0, True, (1 << w)-1
            for c, a, b in vectors[w]:
                exact = a+b+c if name.endswith('_AddCarry') else a-b-c
                expected = (exact & mask, int(exact > mask if name.endswith('_AddCarry') else exact < 0))
                f(c, a & ((1 << 64)-1), a >> 64, b & ((1 << 64)-1), b >> 64, answer)
                actual = (answer[0] | (answer[1] << 64), answer[2])
                if actual != expected:
                    print('FAIL', profile, name, c, a, b, actual, expected, flush=True)
                    ok = False
                    break
                count += 1
            check(profile+'/'+name, ok, count)
    payload = dict(results=results, commands=commands, artifact_dir=str(out),
                   selected_operations=[r['name'] for r in rows])
    encoded = json.dumps(payload, indent=2)+'\n'
    (out/'results.json').write_text(encoded)
    if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'):
        Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(encoded)
    totals = {k: sum(r[k] for r in results.values()) for k in ('passed', 'failed', 'skipped')}
    print('Typed bit carry:', totals, 'artifacts='+str(out), flush=True)
    return int(totals['failed'] != 0)


if __name__ == '__main__':
    raise SystemExit(main())
