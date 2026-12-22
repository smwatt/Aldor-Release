#!/usr/bin/env python3
# datatype-hosted.py: Execute concrete DataTypes through the real AO
# dependency loader.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Execute concrete DataTypes through the real AO dependency loader."""
# Copyright (C) 2026 Stephen M. Watt. See legal/LICENSE.
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time


def main():
    root, src = (Path(x).resolve() for x in sys.argv[1:3])
    dependent = sys.argv[3:] == ['--dependent']
    if sys.argv[3:] and not dependent: raise ValueError('unknown hosted DataType selection')
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out = Path(tempfile.mkdtemp(prefix='datatype-hosted-', dir=scratch))
    spec = importlib.util.spec_from_file_location('hosted_link', src/'hosted-link.py')
    hl = importlib.util.module_from_spec(spec); spec.loader.exec_module(hl)
    linker = hl.HostedLinker(root, src, cache=os.environ.get('ALDOR_HOSTED_LINK_CACHE',out/'cache'))
    results, matrix = {}, []
    start = time.monotonic()

    def check(name, okay, reason='', skip=False):
        results[name] = dict(passed=int(okay), failed=int(not okay and not skip),
                             skipped=int(skip), incomplete=0, reason=reason)
        if not okay and not skip: print('FAIL: '+name+': '+reason, flush=True)

    def execute(plan, work, prefix, expected):
        for host, binary, required in [('SBCL','sbcl','LISP'),('Guile','guile','SCHEME')]:
            for mode in ('source','compiled'):
                name=prefix+'/'+host+'/'+mode
                if not shutil.which(binary):
                    check(name,False,binary+' unavailable',skip=os.environ.get('ALDOR_PRIMITIVE_REQUIRE_'+required)!='1')
                    continue
                began=time.monotonic(); directory=work/(host+'-'+mode)
                try:
                    prepared=linker.prepare(plan,host,directory,execution=mode)
                    observed=linker.execute(prepared,linker.driver(prepared,directory))
                    check(name,observed==expected,'see execute.stdout/stderr')
                except (hl.LinkError, OSError, subprocess.SubprocessError) as error:
                    check(name,False,str(error))
                matrix.append(dict(name=name,status='PASS' if results[name]['passed'] else 'FAIL',seconds=time.monotonic()-began))

    for q in (0, 3):
        work = out/('Q'+str(q)); work.mkdir()
        fixtures = [('provider','datatype-int128.as')]
        if dependent: fixtures += [('dependent','datatype-dependent.as'), ('client','datatype-dependent-client.as')]
        fixtures += [('execution','datatype-dependent-execution.as' if dependent else 'datatype-execution.as')]
        for stem, fixture in fixtures:
            shutil.copyfile(src/'modernization/tests'/fixture, work/(stem+'.as'))
        try:
            for stem,_ in fixtures:
                linker.run([root/'bin/aldor','-Q'+str(q),'-Qno-inline','-Wcheck','-Fao',stem+'.as'],work,stem+'-generate')
                check('Q%d/%s/generation'%(q,stem),True)
            # AO data use uniar. Darwin's native ranlib discards AO members.
            linker.run([root/'bin/uniar','r',work/'provider.al']+[work/(stem+'.ao') for stem,_ in fixtures if stem!='execution'],work,'archive')
            plan = linker.resolve(work/'execution.ao',archives=[root/'lib/libaxllib.al',work/'provider.al'])
            check('Q%d/dependency-closure'%q,True)
        except (hl.LinkError, OSError, subprocess.SubprocessError) as error:
            check('Q%d/preparation'%q,False,str(error)); continue
        expected=b'DATATYPE-DEPENDENT PASS\nHOSTED INIT PASS\n' if dependent else b'DATATYPE-CONTROL PASS\nHOSTED INIT PASS\n'
        execute(plan,work,'Q%d'%q,expected)
        if dependent:
            covariance=work/'covariance';covariance.mkdir()
            shutil.copyfile(src/'modernization/tests/datatype-covariant-layout.as',covariance/'covariance.as')
            try:
                linker.run([root/'bin/aldor','-Q'+str(q),'-Qno-inline','-Wcheck','-Fao','covariance.as'],covariance,'generate')
                check('Q%d/covariance/generation'%q,True)
                covariant_plan=linker.resolve(covariance/'covariance.ao')
                check('Q%d/covariance/dependency-closure'%q,True)
                execute(covariant_plan,covariance,'Q%d/covariance'%q,b'COVARIANT LAYOUT PASS\nHOSTED INIT PASS\n')
            except (hl.LinkError, OSError, subprocess.SubprocessError) as error:
                check('Q%d/covariance/preparation'%q,False,str(error))
        (out/'partial.json').write_text(json.dumps(dict(results=results,commands=linker.commands),indent=2)+'\n')
    totals={k:sum(r[f] for r in results.values()) for k,f in
            [('PASS','passed'),('FAIL','failed'),('SKIP','skipped'),('INCOMPLETE','incomplete')]}
    encoded=json.dumps(dict(results=results,totals=totals,matrix=matrix,commands=linker.commands,
                            seconds=time.monotonic()-start,artifact_dir=str(out)),indent=2)+'\n'
    (out/'results.json').write_text(encoded)
    if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'):
        Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(encoded)
    print('Hosted DataTypes: '+' '.join('%s=%d'%i for i in totals.items()))
    print('Artifacts: '+str(out))
    return int(totals['FAIL']!=0)


if __name__=='__main__': raise SystemExit(main())
