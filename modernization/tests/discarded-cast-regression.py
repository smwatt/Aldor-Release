#!/usr/bin/env python3
# discarded-cast-regression.py: C99 discard syntax must retain actual calls
# and their side effects.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""C99 discard syntax must retain actual calls and their side effects."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from native_test_toolchain import cc_command, cxx_command


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('build_root', type=Path)
    ap.add_argument('source_root', type=Path)
    a = ap.parse_args()
    root, src = a.build_root.resolve(), a.source_root.resolve()
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out = Path(tempfile.mkdtemp(prefix='discarded-cast-', dir=scratch))
    env = dict(os.environ, ALDORROOT=str(root), ALDORARGS='')
    results, commands = {}, []
    def run(label, argv, work):
        argv = list(map(str, argv))
        p = subprocess.run(argv, cwd=work, env=env, capture_output=True, timeout=120)
        (work/(label+'.out')).write_bytes(p.stdout)
        (work/(label+'.err')).write_bytes(p.stderr)
        commands.append(dict(argv=argv, cwd=str(work), exit=p.returncode))
        return p
    def check(label, p):
        ok = p.returncode == 0 and not p.stdout and not p.stderr
        results[label] = dict(passed=int(ok), failed=int(not ok), skipped=0, incomplete=0)
        return ok
    for q in (0, 3):
        for profile, flags in [('modern', []), ('historical',
                ['-Qno-scalar-emit', '-Qno-cfold-new', '-Qno-peep-new'])]:
            for fixture in (src/"modernization/tests/discarded-cast.fm",
                            src/"modernization/tests/discarded-mulsub.fm"):
                label = fixture.stem+'/'+profile+'/Q'+str(q)
                work = out/fixture.stem/profile/('Q'+str(q)); work.mkdir(parents=True)
                shutil.copy2(fixture, work/'smoke.fm')
                p = run('generate', [root/'bin/aldor', '-Q'+str(q), *flags,
                        '-Qno-musttail', '-Fc', 'smoke.fm'], work)
                if not check(label+'/generate', p): continue
                code = (work/'smoke.c').read_text()
                closure = re.search(r'extern FiClos (G_\w+_smoke);', code)
                if not closure: raise RuntimeError('missing actual initializer export')
                (work/'driver.c').write_text('#include "smoke.c"\nint main(void){'
                    'fiInitialiseFpu();INIT__0_smoke();fiCall0(void,'+closure[1]+');return 0;}\n')
                p = run('compile', [*cc_command(), '-std=c99', '-pedantic-errors',
                        '-Werror=unused-value', '-I'+str(root/'include'), '-c',
                        'driver.c', '-o', 'driver.o'], work)
                if not check(label+'/C99', p): continue
                p = run('link', [*cxx_command(), 'driver.o', root/'lib/libaxllib.a', root/'lib/libfoamlib.a', root/'lib/libfoam.a',
                        '-lm', '-o', 'program'], work)
                if check(label+'/link', p):
                    check(label+'/exactly-once-effect', run('execute', [work/'program'], work))
                if fixture.name == "discarded-mulsub.fm":
                    interpreted = work/"interpreter"
                    interpreted.mkdir()
                    shutil.copy2(fixture, interpreted/"smoke.fm")
                    check(label+"/interpreter-effects", run("interpreter",
                        [root/"bin/aldor", "-Q"+str(q), *flags, "-Ginterp", "smoke.fm"], interpreted))
    encoded = json.dumps(dict(results=results, commands=commands, artifact_dir=str(out)), indent=2)+'\n'
    (out/'results.json').write_text(encoded)
    if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'):
        Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(encoded)
    failed = sum(row['failed'] for row in results.values())
    print('Discarded scalar calls: '+str(sum(row['passed'] for row in results.values()))+
          ' PASS / '+str(failed)+' FAIL; artifacts: '+str(out))
    return int(bool(failed))


if __name__ == '__main__':
    raise SystemExit(main())
