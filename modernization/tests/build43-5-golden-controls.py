#!/usr/bin/env python3
# build43-5-golden-controls.py: Execute actual generated C and split C for
# the historical subjects.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Execute actual generated C and split C for the historical subjects."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
from native_test_toolchain import cc_command, cxx_command


SUBJECTS = ('l00p', 'loop0', 'ratio0', 't1085', 'triv3', 'triv3ai', 'triv5', 'tuple2')


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('build_root', type=Path)
    ap.add_argument('source_root', type=Path)
    a = ap.parse_args()
    root, src = a.build_root.resolve(), a.source_root.resolve()
    tests, refs = src/'lib/axllib/test', src/'lib/axllib/testout'
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out = Path(tempfile.mkdtemp(prefix='build43-5-golden-controls-', dir=scratch))
    env = dict(os.environ, ALDORROOT=str(root), ALDORARGS='', LC_ALL='C',
               PATH=str(root/'bin')+os.pathsep+str(root/'toolbin')+os.pathsep+os.environ['PATH'])
    results, commands, products = {}, [], []
    def check(label, ok):
        results[label] = dict(passed=int(ok), failed=int(not ok), skipped=0, incomplete=0)
    def run(label, argv, work, cwd=None):
        argv = list(map(str, argv))
        p = subprocess.run(argv, cwd=cwd or work, env=env, capture_output=True, timeout=180)
        (work/(label+'.out')).write_bytes(p.stdout)
        (work/(label+'.err')).write_bytes(p.stderr)
        commands.append(dict(argv=argv, cwd=str(cwd or work), exit=p.returncode))
        return p
    def native(label, work, subject, split=False):
        sources = sorted(work.glob('*.c'))
        code = '\n'.join(path.read_text() for path in [*sources, *sorted(work.glob('*.h'))])
        closure = re.search(r'extern FiClos (G_\w+_'+subject+r');', code)
        init = re.search(r'\b(int|void)\s+INIT__0_'+subject+r'\(void\)', code)
        check(label+'/actual-entry', bool(closure and init))
        if not closure or not init: return
        if split:
            header = '#include "foam_c.h"\n#include "'+subject+'.h"\n'
            header += 'extern '+init[1]+' INIT__0_'+subject+'(void);\n'
            header += 'extern FiClos '+closure[1]+';\n'
        else:
            header = '#include "'+subject+'.c"\n'
        (work/'driver.c').write_text(header+'int main(void){fiInitialiseFpu();'
            'INIT__0_'+subject+'();fiCall0(void,'+closure[1]+');return 0;}\n')
        compile_sources = [*sources, work/'driver.c'] if split else [work/'driver.c']
        p = run('C99', [*cc_command(), '-std=c99', '-pedantic-errors',
            '-I'+str(root/'include'), '-c', *compile_sources], work)
        check(label+'/strict-C99', p.returncode == 0 and not p.stderr)
        if p.returncode or p.stderr: return
        objects = [work/(path.stem+'.o') for path in compile_sources]
        p = run('link', [*cxx_command(), *objects, root/'lib/libaxllib.a',
            root/'lib/libfoamlib.a', root/'lib/libfoam.a', '-lm', '-o', 'program'], work)
        check(label+'/link', p.returncode == 0 and not p.stderr)
        if p.returncode or p.stderr: return
        p = run('execute', [work/'program'], work)
        # t1085 is a generation regression: registering its closures is an
        # initializer control, not execution of a fabricated dependent record.
        expected = b'' if subject == 't1085' else (refs/(subject+'.out')).read_bytes().replace(b'\r\n', b'\n')
        check(label+('/initializer-only' if subject == 't1085' else '/original-executable-output'),
              p.returncode == 0 and p.stdout == expected and not p.stderr)
    for profile, flags in [('modern', ['-Qscalar-emit', '-Qcfold-new', '-Qpeep-new']),
            ('historical', ['-Qno-scalar-emit', '-Qno-cfold-new', '-Qno-peep-new'])]:
        env['ALDOR_TEST_OPTIMIZER_PROFILE'] = profile
        env['ALDORARGS'] = ' '.join(flags)
        for subject in SUBJECTS:
            label = profile+'/'+subject
            work = out/profile/subject; work.mkdir(parents=True)
            p = run('actual-directive', [root/'toolbin/testaldor', '-keep', '-only', 'testgen',
                '-outdir', work, '-refdir', refs, subject+'.as'], work, tests)
            # A later Lisp directive retains the earlier C product outside its
            # fresh output directory. Recover that invocation's actual product,
            # never a stale file from another run or the reference itself.
            retained = list(work.glob('retained-*/'+subject+'.c'))
            if not (work/(subject+'.c')).exists() and len(retained) == 1:
                import shutil
                shutil.copyfile(retained[0], work/(subject+'.c'))
            generated = (work/(subject+'.c')).is_file()
            # Comparisons are explicit failures until references are justified.
            check(label+'/original-directive-and-reference', p.returncode == 0 and generated and not p.stderr)
            if generated:
                products.append(dict(subject=subject, profile=profile,
                    sha256=hashlib.sha256((work/(subject+'.c')).read_bytes()).hexdigest()))
                native(label, work, subject)
        script = out/profile/'original-script'; script.mkdir()
        p = run('original-script', [root/'toolbin/testaldor', '-keep', '-only', 'testscript',
            '-outdir', script, '-refdir', refs, 'genc0.sh'], script, tests)
        check(profile+'/genc0/exact-original-script-reference', p.returncode == 0 and not p.stderr)
        signatures = []
        for copy in (1, 2):
            work = out/profile/('split-'+str(copy)); work.mkdir()
            p = run('generate', [root/'bin/aldor', *flags, '-Csmax=50', '-Fc', tests/'mandel.as'], work)
            check(profile+'/split/'+str(copy)+'/generate', p.returncode == 0 and not p.stdout and not p.stderr)
            paths = sorted([*work.glob('*.c'), *work.glob('*.h')])
            signatures.append({path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in paths})
            if copy == 1 and paths:
                native(profile+'/split', work, 'mandel', split=True)
        check(profile+'/split/exact-repeat-generation', signatures[0] == signatures[1] and
              'mandel.c' in signatures[0] and 'mandel.h' in signatures[0] and len(signatures[0]) > 2)
        products.append(dict(subject='genc0.sh', profile=profile, split_products=signatures))
    counts = {key: sum(row[key] for row in results.values()) for key in ('passed', 'failed', 'skipped', 'incomplete')}
    encoded = json.dumps(dict(results=results, counts=counts, commands=commands,
        products=products, artifact_dir=str(out)), indent=2)+'\n'
    (out/'results.json').write_text(encoded)
    if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'):
        Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(encoded)
    print('Build43.5 generated C/split controls: '+str(counts)+'; artifacts: '+str(out))
    return int(bool(counts['failed']))


if __name__ == '__main__':
    raise SystemExit(main())
