#!/usr/bin/env python3
# typed-bit-carry-source.py: Typed carry source imports, separate AO
# archives and unused results, Q0-Q3.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Typed carry source imports, separate AO archives and unused results, Q0-Q3."""
import argparse
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import tempfile
from native_test_toolchain import assembly_function


def empty_native_body(body):
    instructions = re.findall(r'^[ \t]+([a-z][a-z0-9.]*[^\n]*)$', body, re.M)
    if instructions and all(line.split()[0] in ('ret', 'retq', 'bti', 'endbr64')
                            for line in instructions):
        return True
    # Apple Clang retains the frame pointer even in an empty Intel leaf.
    # Match the entire frame and its operands, including the return.
    lines = [' '.join(line.split('#')[0].split()) for line in instructions]
    return lines == ['pushq %rbp', 'movq %rsp, %rbp', 'popq %rbp', 'retq']


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('root', type=Path)
    p.add_argument('source', type=Path)
    a = p.parse_args()
    root = a.root.resolve()
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out = Path(tempfile.mkdtemp(prefix='typed-carry-source-', dir=scratch))
    cc = shlex.split(os.environ.get('HOST_CC', 'cc'))
    env = dict(os.environ, ALDORROOT=str(root), CC=cc[0])
    commands, results = [], {}

    def run(w, label, argv):
        argv = list(map(str, argv))
        r = subprocess.run(argv, cwd=w, env=env, capture_output=True, text=True, timeout=180)
        commands.append(dict(argv=argv, cwd=str(w), returncode=r.returncode))
        (w/(label+'.out')).write_text(r.stdout)
        (w/(label+'.err')).write_text(r.stderr)
        results[w.name+'/'+label] = dict(passed=int(r.returncode == 0), failed=int(r.returncode != 0), skipped=0)
        if r.returncode:
            raise RuntimeError(label+': '+r.stdout+r.stderr)
        return r

    preamble = '#include "axllib"\nimport from MachineNew;\nimport MachineNewScalarOperations from Builtin;\n'
    provider, client = [preamble], [preamble, '#library Typed "libtyped.al"\nimport from Typed;\nimport from Boolean;\n']
    count = 0
    for w in (1, 2, 4, 8, 16, 32, 64, 128):
        t = 'Bits'+str(w)
        for name, operation in [('add', 'AddCarry'), ('sub', 'SubBorrow')]:
            provider.append(f'b50{name}{w}(c:Bits1,a:{t},b:{t}):({t},Bits1)=={t}__{operation}(c,a,b);\n')
        provider.append(f'b50discard{w}(c:Bits1,a:{t},b:{t}):()=={{(lo,hi):={t}__AddCarry(c,a,b);}}\n')
        provider.append(f'b50low{w}(c:Bits1,a:{t},b:{t}):{t}=={{(lo,hi):={t}__AddCarry(c,a,b);lo;}}\n')
        provider.append(f'b50high{w}(c:Bits1,a:{t},b:{t}):Bits1=={{(lo,hi):={t}__AddCarry(c,a,b);hi;}}\n')
        # Exact independent identities, including maximal propagation.
        for name, c, x, y, low, high in [('add', 'Zero', 'Zero', 'Zero', 'Zero', 'Zero'),
                ('add', 'Ones', 'Ones', 'Zero', 'Zero', 'Ones'),
                ('add', 'Ones', 'Ones', 'Ones', 'Ones', 'Ones'),
                ('sub', 'Zero', 'Ones', 'Ones', 'Zero', 'Zero'),
                ('sub', 'Ones', 'Zero', 'Ones', 'Zero', 'Ones')]:
            suffix = str(count)
            client.append(f'(lo{suffix},hi{suffix}):=b50{name}{w}(Bits1__{c}(),{t}__{x}(),{t}__{y}());\n')
            client.append(f'if not ({t}__EQ(lo{suffix},{t}__{low}()) pretend Boolean) then error "low {suffix}";\n')
            client.append(f'if not (Bits1__EQ(hi{suffix},Bits1__{high}()) pretend Boolean) then error "carry {suffix}";\n')
            count += 1
        client.append(f'b50discard{w}(Bits1__Ones(),{t}__Ones(),{t}__Ones());\n')
        client.append(f'if not ({t}__EQ(b50low{w}(Bits1__Ones(),{t}__Ones(),{t}__Zero()),{t}__Zero()) pretend Boolean) then error "unused carry";\n')
        client.append(f'if not (Bits1__EQ(b50high{w}(Bits1__Ones(),{t}__Ones(),{t}__Zero()),Bits1__Ones()) pretend Boolean) then error "unused low";\n')
    for q in range(4):
        w = out/('Q'+str(q))
        w.mkdir()
        (w/'provider.as').write_text(''.join(provider))
        (w/'client.as').write_text(''.join(client))
        common = [root/'bin/aldor', '-laxllib', '-Q'+str(q), '-Qno-musttail']
        try:
            run(w, 'provider-ao', [*common, '-Fao', 'provider.as'])
            run(w, 'provider-c-from-ao', [*common, '-Fc', '-Ffm', 'provider.ao'])
            run(w, 'provider-native', [*cc, '-std=c99', '-O2', '-I'+str(root/'include'), '-c', 'provider.c', '-o', 'provider.o'])
            run(w, 'ao-archive', [root/'bin/uniar', 'r', 'libtyped.al', 'provider.ao'])
            run(w, 'native-archive', ['ar', 'cr', 'libtyped.a', 'provider.o'])
            run(w, 'client', [*common, '-Qno-inline', '-Ccc='+cc[0], '-Clib=typed', '-Fx=client', 'client.as'])
            run(w, 'execute', [w/'client'])
            results[w.name+'/mathematical-assertions'] = dict(passed=2*count+16, failed=0, skipped=0)
            if q == 3:
                # Existing FOAM dead-assignment elimination conservatively
                # retains MFmt assignments. Check the actual native outcome,
                # rather than claiming that this pass was extended here.
                run(w, 'native-assembly', [*cc, '-std=c99', '-O2', '-I'+str(root/'include'), '-S', 'provider.c', '-o', 'provider.s'])
                code = (w/'provider.s').read_text()
                for width in (1, 2, 4, 8, 16, 32, 64, 128):
                    body = assembly_function(code, r'CFU?\d+_b50discard'+str(width))
                    ok = bool(body) and empty_native_body(body[0])
                    results[w.name+'/native-pure-unused-'+str(width)] = dict(passed=int(ok), failed=int(not ok), skipped=0)
        except RuntimeError as error:
            print('FAIL', str(error)[-2000:], flush=True)
    report = dict(commands=commands, results=results, artifact_dir=str(out))
    encoded = json.dumps(report, indent=2)+'\n'
    (out/'results.json').write_text(encoded)
    if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'):
        Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(encoded)
    totals = {k: sum(r[k] for r in results.values()) for k in ('passed', 'failed', 'skipped')}
    print('Typed carry source:', totals, 'artifacts='+str(out), flush=True)
    return int(totals['failed'] != 0)


if __name__ == '__main__':
    raise SystemExit(main())
