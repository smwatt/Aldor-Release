#!/usr/bin/env python3
# datatype-box-hosted.py: Execute internal typed Box transport through the
# real AO dependency loader.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Execute internal typed Box transport through the real AO dependency loader."""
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
    if sys.argv[3:]: raise ValueError('unexpected Box hosted arguments')
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out = Path(tempfile.mkdtemp(prefix='datatype-box-hosted-', dir=scratch))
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
        fixtures = [('boxvalue',src/'modernization/tests/datatype-box/boxvalue.as'),
                    ('generic',src/'lib/aldorstd/src/base/generic-values.as'),
                    ('boxaccess',src/'modernization/tests/datatype-box/boxaccess.as'),
                    ('boxref',src/'modernization/tests/datatype-box/host-reference.as'),
                    ('execution',src/'modernization/tests/datatype-box/host-execution.as')]
        for stem, fixture in fixtures:
            text=fixture.read_text()
            if stem=='boxaccess':
                text=text.replace('Generic(T)', 'Adapt(T)')
                text=text.replace('#include "aldorstd"','#include "axllib"\n#library GP "generic.ao"\nmacro Adapt == Generic$GP;')
            (work/(stem+'.as')).write_text(text)
        try:
            for stem,_ in fixtures:
                linker.run([root/'bin/aldor','-Q'+str(q),'-Qno-del-assert','-Qno-inline','-Wcheck','-Fao',stem+'.as'],work,stem+'-generate')
                check('Q%d/%s/generation'%(q,stem),True)
            # AO data use uniar. Darwin's native ranlib discards AO members.
            linker.run([root/'bin/uniar','r',work/'provider.al']+[work/(stem+'.ao') for stem,_ in fixtures if stem!='execution'],work,'archive')
            plan = linker.resolve(work/'execution.ao',archives=[root/'lib/libaxllib.al',work/'provider.al'])
            check('Q%d/dependency-closure'%q,True)
        except (hl.LinkError, OSError, subprocess.SubprocessError) as error:
            check('Q%d/preparation'%q,False,str(error)); continue
        execute(plan,work,'Q%d'%q,b'BOX-HOSTED PASS 175 REF 20\nHOSTED INIT PASS\n')
        false=work/'false';false.mkdir()
        (false/'execution.as').write_text((work/'execution.as').read_text().replace('for n in -17..17 repeat {','verify(false);\nfor n in -17..17 repeat {'))
        for stem,_ in fixtures:
            if stem!='execution': shutil.copyfile(work/(stem+'.ao'),false/(stem+'.ao'))
        try:
            linker.run([root/'bin/aldor','-Q'+str(q),'-Wcheck','-Fao','execution.as'],false,'false-generation')
            bad_plan=linker.resolve(false/'execution.ao',archives=[root/'lib/libaxllib.al',work/'provider.al'])
            check('Q%d/false-preparation'%q,True)
        except (hl.LinkError,OSError,subprocess.SubprocessError) as error:
            check('Q%d/false-preparation'%q,False,str(error));continue
        for host,binary,required in [('SBCL','sbcl','LISP'),('Guile','guile','SCHEME')]:
            for mode in ('source','compiled'):
                name='Q%d/false/%s/%s'%(q,host,mode)
                if not shutil.which(binary):
                    check(name,False,binary+' unavailable',skip=os.environ.get('ALDOR_PRIMITIVE_REQUIRE_'+required)!='1');continue
                directory=false/(host+'-'+mode)
                try: prepared=linker.prepare(bad_plan,host,directory,execution=mode)
                except (hl.LinkError,OSError,subprocess.SubprocessError) as error:
                    check(name,False,'preparation failed: '+str(error));continue
                try:
                    observed=linker.execute(prepared,linker.driver(prepared,directory))
                    check(name,False,'false value check returned: '+repr(observed))
                except hl.LinkError as error:
                    # Exact runtime diagnostic; a build/dependency/crash error
                    # or timeout never establishes an executed value failure.
                    log=(directory/'execute.stdout').read_bytes() if (directory/'execute.stdout').exists() else b''
                    last=linker.commands[-1] if linker.commands else {}
                    check(name,str(error).startswith('execute failed (') and
                          last.get('cwd')==str(directory) and 0<last.get('exit',125)<124 and
                          'Box carrier value mismatch' in str(error) and b'BOX-HOSTED PASS' not in log,
                          'see exact failure diagnostics')
                except (OSError,subprocess.SubprocessError) as error: check(name,False,str(error))
        (out/'partial.json').write_text(json.dumps(dict(results=results,commands=linker.commands),indent=2)+'\n')
    totals={k:sum(r[f] for r in results.values()) for k,f in
            [('PASS','passed'),('FAIL','failed'),('SKIP','skipped'),('INCOMPLETE','incomplete')]}
    encoded=json.dumps(dict(results=results,totals=totals,matrix=matrix,commands=linker.commands,
                            seconds=time.monotonic()-start,artifact_dir=str(out)),indent=2)+'\n'
    (out/'results.json').write_text(encoded)
    if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'):
        Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(encoded)
    print('Hosted Box: '+' '.join('%s=%d'%i for i in totals.items()))
    print('Artifacts: '+str(out))
    return int(totals['FAIL']!=0 or totals['INCOMPLETE']!=0)


if __name__=='__main__': raise SystemExit(main())
