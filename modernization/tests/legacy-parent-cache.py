#!/usr/bin/env python3
# legacy-parent-cache.py: Curried Algebra imports retain declaration-kind
# category parents.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Curried Algebra imports retain declaration-kind category parents."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('source', type=Path)
    args = parser.parse_args()
    root, source = args.root.resolve(), args.source.resolve()
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out = Path(tempfile.mkdtemp(prefix='legacy-parent-cache-', dir=scratch))
    env = dict(os.environ, ALDORROOT=str(root), ALDORARGS='',
               PATH=str(root/'bin')+os.pathsep+str(root/'toolbin')+os.pathsep+os.environ['PATH'])
    fixture = source/'modernization/tests/legacy-parent-cache.as'
    original = source/'lib/algebra/src/mat/linalg/sit_linalg.as'
    spread = source/'lib/algebra/src/univpoly/sit_spread.as'
    hensel = source/'lib/algebra/src/polyfactor0/sit_fhensel.as'
    factor = source/'lib/algebra/src/polyfactor0/sit_zfactor.as'
    recursive = source/'lib/algebra/src/multpoly/multpolydom/sm_rmp.as'
    sparse = source/'lib/algebra/src/multpoly/multpolydom/alg_smp.as'
    pins = [root/'bin/aldor', root/'lib/libalgebra.al',
            root/'lib/libaldor.al', fixture, original, spread, hensel, factor,
            recursive, sparse]
    hashes = {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in pins}
    results, commands = {}, []

    def run(name, argv):
        work = out/name
        work.mkdir()
        argv = list(map(str, argv))
        try:
            p = subprocess.run(argv, cwd=work, env=env, capture_output=True,
                               text=True, timeout=120)
        except (OSError, subprocess.TimeoutExpired) as error:
            p = subprocess.CompletedProcess(argv, 125, '', str(error))
        (work/'stdout').write_text(p.stdout)
        (work/'stderr').write_text(p.stderr)
        commands.append(dict(argv=argv, cwd=str(work), exit=p.returncode))
        ok = p.returncode == 0 and not p.stderr and not any(text in p.stdout for text in
              ('Compiler bug', 'Program fault', '(Error)', '(Fatal Error)'))
        results[name] = dict(passed=int(ok), failed=int(not ok), skipped=0)

    for q in (0, 3, 5):
        run('reduced-Q'+str(q), [root/'bin/aldor', '-Q'+str(q), '-Qinline-all',
                                '-laldor', '-lalgebra', '-Fao', '-Fc', fixture])
    # Use the real library source and its normal optimization setting. Outputs
    # stay isolated: do not append an object to the build root's partial archive.
    run('sit_linalg-Q5', [root/'bin/aldor', '-Q5', '-Qinline-all', '-Mno-mactext',
                          '-Mno-ALDOR_W_CantUseArchive', '-M2', '-laldor', '-lalgebra',
                          '-I'+str(original.parent), '-Fao', '-Fo', original])
    # Keep the separately qualified List constructor in the release gate too.
    # A visible Partial constructor otherwise owns this singleton argument list.
    run('sit_spread-Q5', [root/'bin/aldor', '-Q5', '-Qinline-all',
                          '-laldor', '-lalgebra', '-I'+str(spread.parent),
                          '-Fao', '-Fo', spread])
    run('sit_fhensel-Q5', [root/'bin/aldor', '-Q5', '-Qinline-all',
                           '-laldor', '-lalgebra', '-I'+str(hensel.parent),
                           '-Fao', '-Fo', hensel])
    run('sit_zfactor-Q5', [root/'bin/aldor', '-Q5', '-Qinline-all',
                           '-laldor', '-lalgebra', '-I'+str(factor.parent),
                           '-Fao', '-Fo', factor])
    run('sm_rmp-Q5', [root/'bin/aldor', '-Q5', '-Qinline-all',
                       '-laldor', '-lalgebra', '-I'+str(recursive.parent),
                       '-Fao', '-Fo', recursive])
    run('alg_smp-Q5', [root/'bin/aldor', '-Q5', '-Qinline-all',
                        '-laldor', '-lalgebra', '-I'+str(sparse.parent),
                        '-Fao', '-Fo', sparse])
    stable = all(hashlib.sha256(Path(p).read_bytes()).hexdigest() == value
                 for p, value in hashes.items())
    results['inputs-preserved'] = dict(passed=int(stable), failed=int(not stable), skipped=0)
    report = dict(results=results, commands=commands, inputSha256=hashes, artifacts=str(out))
    encoded = json.dumps(report, indent=2)+'\n'
    (out/'results.json').write_text(encoded)
    if env.get('ALDOR_PRIMITIVE_RESULT_FILE'):
        Path(env['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(encoded)
    totals = {key: sum(row[key] for row in results.values())
              for key in ('passed', 'failed', 'skipped')}
    print(f'Legacy parent cache: {totals}; artifacts: {out}')
    return int(totals['failed'] != 0)


if __name__ == '__main__':
    raise SystemExit(main())
