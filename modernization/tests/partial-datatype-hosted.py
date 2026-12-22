#!/usr/bin/env python3
# partial-datatype-hosted.py: Execute the single Partial(DataType) through
# the real hosted AO dependency loader.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Execute the single Partial(DataType) through the real hosted AO dependency loader."""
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
    if sys.argv[3:]: raise ValueError('unexpected Partial hosted arguments')
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out = Path(tempfile.mkdtemp(prefix='partial-datatype-hosted-', dir=scratch))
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
        fixtures = [('provider',src/'modernization/tests/datatype-int128.as'),
                    ('access',src/'modernization/tests/partial-datatype/access.as'),
                    ('execution',src/'modernization/tests/partial-datatype/execution.as')]
        for stem, fixture in fixtures:
            shutil.copyfile(fixture, work/(stem+'.as'))
        try:
            # Copy the installed canonical interface for explicit #library PC.
            # The native/hosted archive remains the single matching producer.
            linker.run([root/'bin/uniar','x',root/'lib/libaxllib.al','partial.ao'],work,'canonical-interface')
            for stem,_ in fixtures:
                linker.run([root/'bin/aldor','-Q'+str(q),'-Qno-del-assert','-Qno-inline','-Wcheck','-Mno-ALDOR_W_OverRideLibraryFile','-Fao',stem+'.as'],work,stem+'-generate')
                check('Q%d/%s/generation'%(q,stem),True)
            # Only new helper providers go in the small test archive.
            linker.run([root/'bin/uniar','r',work/'provider.al']+[work/(stem+'.ao') for stem,_ in fixtures if stem!='execution'],work,'archive')
            plan = linker.resolve(work/'execution.ao',archives=[root/'lib/libaxllib.al',work/'provider.al'])
            check('Q%d/dependency-closure'%q,True)
        except (hl.LinkError, OSError, subprocess.SubprocessError) as error:
            check('Q%d/preparation'%q,False,str(error)); continue
        execute(plan,work,'Q%d'%q,b'PARTIAL-DATATYPE PASS=37\nHOSTED INIT PASS\n')
        legacy = work/'legacy'; legacy.mkdir()
        shutil.copyfile(src/'modernization/tests/partial-datatype/legacy-partial.as.in', legacy/'partial.as')
        (legacy/'oldclient.as').write_text('''#include "axllib"
#library PC "partial.ao"
inline from PC;
P == (Partial$PC)(SingleInteger);
import from P, SingleInteger, Boolean;
inline from P;
p:P := coerce(-17);
if failed? p or retract(p) ~= -17 then error "PARTIAL-LEGACY-HOSTED bad value";
if not failed?(failed$P) then error "PARTIAL-LEGACY-HOSTED bad failure";
import from TextWriter, String, Character;
print << "PARTIAL-LEGACY-HOSTED PASS" << newline;
''')
        try:
            for stem in ('partial', 'oldclient'):
                linker.run([root/'bin/aldor','-Q'+str(q),'-Qinline-all','-Wcheck',
                            '-Mno-ALDOR_W_OverRideLibraryFile','-Fao',stem+'.as'],legacy,stem+'-generation')
                check('Q%d/legacy/%s/generation'%(q,stem),True)
            # Resolve the old client against only the canonical new provider.
            old_plan=linker.resolve(legacy/'oldclient.ao',archives=[root/'lib/libaxllib.al'])
            check('Q%d/legacy/dependency-closure'%q,True)
            execute(old_plan,legacy,'Q%d/old-AO-new-provider'%q,
                    b'PARTIAL-LEGACY-HOSTED PASS\nHOSTED INIT PASS\n')
        except (hl.LinkError, OSError, subprocess.SubprocessError) as error:
            check('Q%d/legacy/preparation'%q,False,str(error))
        (work/'falsecase.as').write_text((work/'execution.as').read_text().replace(
            'print << "PARTIAL-DATATYPE PASS="',
            'verify(false);\nprint << "PARTIAL-DATATYPE PASS="'))
        try:
            linker.run([root/'bin/aldor','-Q'+str(q),'-Qno-inline','-Wcheck',
                        '-Fao','falsecase.as'],work,'false-generation')
            bad_plan=linker.resolve(work/'falsecase.ao',archives=[root/'lib/libaxllib.al',work/'provider.al'])
            check('Q%d/false-preparation'%q,True)
        except (hl.LinkError, OSError, subprocess.SubprocessError) as error:
            check('Q%d/false-preparation'%q,False,str(error)); continue
        for host,binary,required in [('SBCL','sbcl','LISP'),('Guile','guile','SCHEME')]:
            for mode in ('source','compiled'):
                name='Q%d/false/%s/%s'%(q,host,mode)
                if not shutil.which(binary):
                    check(name,False,binary+' unavailable',skip=os.environ.get('ALDOR_PRIMITIVE_REQUIRE_'+required)!='1')
                    continue
                directory=work/('false-'+host+'-'+mode)
                try:
                    prepared=linker.prepare(bad_plan,host,directory,execution=mode)
                except (hl.LinkError, OSError, subprocess.SubprocessError) as error:
                    check(name,False,'preparation failed: '+str(error)); continue
                try:
                    observed=linker.execute(prepared,linker.driver(prepared,directory))
                    check(name,False,'false value check unexpectedly returned: '+repr(observed))
                except hl.LinkError as error:
                    check(name,'PARTIAL-DATATYPE value failure' in str(error),'see exact failure diagnostics')
                except (OSError, subprocess.SubprocessError) as error:
                    check(name,False,str(error))
        (out/'partial.json').write_text(json.dumps(dict(results=results,commands=linker.commands),indent=2)+'\n')
    totals={k:sum(r[f] for r in results.values()) for k,f in
            [('PASS','passed'),('FAIL','failed'),('SKIP','skipped'),('INCOMPLETE','incomplete')]}
    encoded=json.dumps(dict(results=results,totals=totals,matrix=matrix,commands=linker.commands,
                            seconds=time.monotonic()-start,artifact_dir=str(out)),indent=2)+'\n'
    (out/'results.json').write_text(encoded)
    if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'):
        Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(encoded)
    print('Hosted Partial: '+' '.join('%s=%d'%i for i in totals.items()))
    print('Artifacts: '+str(out))
    return int(totals['FAIL']!=0)


if __name__=='__main__': raise SystemExit(main())
