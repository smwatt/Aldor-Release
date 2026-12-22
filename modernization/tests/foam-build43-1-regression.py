#!/usr/bin/env python3
# foam-build43-1-regression.py: Build43.1: bounded diagnostics, byte
# evidence, gate order and float masks.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Build43.1: bounded diagnostics, byte evidence, gate order and float masks."""
import argparse
from fractions import Fraction
import importlib.util
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys
import tempfile


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('build_root',type=Path)
    parser.add_argument('source_root',type=Path)
    args=parser.parse_args();root=args.build_root.resolve();src=args.source_root.resolve()
    tests=src/'modernization/tests'
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out=Path(tempfile.mkdtemp(prefix='build43-1-',dir=scratch))
    results={};commands=[]
    def check(name,ok,reason=''):
        results[name]=dict(passed=int(ok),failed=int(not ok),skipped=0,reason=reason)
    def load(stem):
        spec=importlib.util.spec_from_file_location(stem,tests/(stem+'.py'))
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        return module
    def run(label,argv,work=out):
        argv=list(map(str,argv))
        try:
            p=subprocess.run(argv,cwd=work,env=dict(os.environ,ALDORROOT=str(root)),capture_output=True,timeout=120)
            rc=p.returncode;so=p.stdout;se=p.stderr
        except (OSError,subprocess.TimeoutExpired) as error:
            rc=125;so=b'';se=repr(error).encode()
        (work/(label+'.out')).write_bytes(so);(work/(label+'.err')).write_bytes(se)
        commands.append(dict(label=label,argv=argv,cwd=str(work),exit=rc))
        return rc
    diagnostic=load('foam-hosted-scalar-regression').rational_diagnostic
    limit=sys.get_int_max_str_digits() if hasattr(sys,'get_int_max_str_digits') else None
    for label,value in [('zero',Fraction(0)),('small',Fraction(-7,3)),
                        ('tiny',Fraction(1,1<<16494)),('large',Fraction(-(1<<16494),3))]:
        text=diagnostic(value)
        check('fraction/'+label,len(text)<200 and
              (text==str(value.numerator)+'/'+str(value.denominator) if label in ('zero','small') else 'bits)' in text))
    check('fraction/string-limit-preserved',limit==(sys.get_int_max_str_digits() if limit is not None else None))
    capture=load('foam-b41-1-regression').save_text_evidence
    for label,data in [('valid',b'ArrToSFlo\tTextConversion\n'),('invalid',b'ArrToSFlo\t\xff\xd9\n')]:
        text,error=capture(out,label,'stdout',data)
        check('capture/'+label+'/bytes',(out/(label+'.stdout.bin')).read_bytes()==data)
        check('capture/'+label+'/status',(error is None)==(label=='valid'))
        if label=='invalid':check('capture/invalid/informative','byte 10' in error and '\\xff' in text and 'ffd9' in error)
    # Exercise the exact canonical-order assertion, including deliberate failures.
    harness=(tests/'test-harness-regression.sh').read_text()
    assertion=harness.split("<<'PYORDER'\n",1)[1].split('\nPYORDER',1)[0]
    canonical=(src/'modernization/validate.sh').read_text()
    variants={'canonical':canonical,
              'missing':canonical.replace('run_core_gate hosted-float-parser','not_a_gate hosted-float-parser',1),
              'duplicate':canonical+'\nrun_core_gate hosted-float-parser\n',
              'reordered':canonical.replace('run_core_gate calling-capability-acceptance','run_core_gate TEMPORARY',1).replace('run_core_gate hosted-float-parser','run_core_gate calling-capability-acceptance',1).replace('run_core_gate TEMPORARY','run_core_gate hosted-float-parser',1)}
    for label,value in variants.items():
        path=out/(label+'.sh');path.write_text(value)
        rc=run('gate-order-'+label,[sys.executable,'-c',assertion,path])
        check('gate-order/'+label,(rc==0)==(label=='canonical'))
    # Compile the actual authoritative Aldor sources, under default and rollback.
    # Exercise the emitted mask expression separately; this is not a full library rebuild.
    clang=shutil.which('clang')
    if not clang:
        results['float-mask/Clang']=dict(passed=0,failed=0,skipped=1,reason='Clang unavailable for strict C99 diagnostic control')
    else:
        # Use Clang's trapping checks without a standalone UBSan DLL on Cygwin.
        sanitize = ['-fsanitize=undefined', '-fno-sanitize-recover=undefined']
        if sys.platform == 'cygwin':
            sanitize.append('-fsanitize-trap=undefined')
        for stem in ('sal_sfloat','sal_dfloat'):
            for profile,flags in [('default',[]),('historical',['-Qno-scalar-emit','-Qno-cfold-new','-Qno-peep-new'])]:
                work=out/(stem+'-'+profile);work.mkdir()
                shutil.copyfile(src/'lib/aldor/src/arith'/(stem+'.as'),work/(stem+'.as'))
                argv=[root/'bin/aldor','-Q5','-Qinline-all','-Csmax=0','-laldor','-Fao','-Ffm','-Fc',*flags,stem+'.as']
                rc=run('aldor',argv,work);check(stem+'/'+profile+'/generate',rc==0)
                if rc:continue
                rc=run('strict-c99',[clang,'-std=c99','-pedantic-errors','-Werror=shift-negative-value','-I'+str(root/'include'),'-fsyntax-only',stem+'.c'],work)
                check(stem+'/'+profile+'/strict-c99',rc==0)
                code=(work/(stem+'.c')).read_text()
                matches=re.findall(r'l0->X\d+_maskneg = (.*);',code)
                check(stem+'/'+profile+'/emitted-mask',len(matches)==1)
                if len(matches)!=1:continue
                expr=re.sub(r'l0->X\d+_maskpos','low',matches[0])
                for temporary in re.findall(r'\bT\d+\b',expr):
                    if re.search(r'\b'+temporary+r' = l0->X\d+_maskpos;',code):
                        expr=re.sub(r'\b'+temporary+r'\b','low',expr)
                # Independent expected constants and two signed-32 extraction boundaries.
                (work/'mask.c').write_text('#include "foam_c.h"\n#include <stdint.h>\n#include <assert.h>\nint main(void) {\nFiWord low=UINT64_C(0xffffffff);\nFiWord high='+expr+';\nassert((uint64_t)high==UINT64_C(0xffffffff00000000));\nassert((int64_t)(high|UINT64_C(0x80000000))==INT64_C(-2147483648));\nassert((int64_t)(high|UINT64_C(0xffffffff))==INT64_C(-1));\nassert((UINT64_C(0x1234567887654321)&low)==UINT64_C(0x87654321));\nreturn 0; }\n')
                rc=run('mask-build',[clang,'-std=c99','-pedantic-errors','-Werror=shift-negative-value',*sanitize,'-I'+str(root/'include'),'mask.c','-o','mask'],work)
                check(stem+'/'+profile+'/mask-build',rc==0)
                if rc==0:check(stem+'/'+profile+'/mask-execute',run('mask-execute',[work/'mask'],work)==0)
    counts={k:sum(r[k] for r in results.values()) for k in ('passed','failed','skipped')}
    data=dict(results=results,counts=counts,commands=commands,artifact_dir=str(out))
    text=json.dumps(data,indent=2)+'\n';(out/'results.json').write_text(text)
    if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'):Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(text)
    print('Build43.1 diagnostics',counts,'artifacts',out)
    return int(bool(counts['failed']))

if __name__=='__main__':raise SystemExit(main())
