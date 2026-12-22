#!/usr/bin/env python3
# installed-division.py: Prepared DivideAlgorithm clients using installed
# bodies and existing oracles.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Prepared DivideAlgorithm clients using installed bodies and existing oracles."""
from pathlib import Path
import argparse,hashlib,importlib.util,json,shutil,sys

BASE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('sum_regression',BASE/'sum-regression.py')
sums=importlib.util.module_from_spec(spec);spec.loader.exec_module(sums)


def check_results(algorithm,q,cases,lines):
    assert len(lines)==2*len(cases),(len(lines),2*len(cases))
    checks=0;maximum=[0,0]
    for i,c in enumerate(cases):
        for expectedPass in range(2):
            actualPass,nw,count,allocated,query,*rest=map(int,lines[2*i+expectedPass].split())
            assert actualPass==expectedPass,(algorithm,q,i,actualPass,expectedPass);checks+=1
            got=rest[3:]
            assert got==c[-1],(algorithm,q,expectedPass,c[:5],got,c[-1]);checks+=len(got)
            if algorithm=='classical':assert nw==(0 if c[0]==0 or c[1]<=1 else c[0]+1);checks+=1
            if q==3 and expectedPass==1:assert allocated==query==0,(algorithm,c[:5],allocated,query);checks+=2
            maximum[expectedPass]=max(maximum[expectedPass],allocated)
    return checks,maximum


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--root',type=Path,required=True)
    ap.add_argument('--output',type=Path,required=True)
    ap.add_argument('--cc')
    ap.add_argument('--library-root',type=Path,help='Exact paired archive control; compiler and matching headers remain from --root')
    ap.add_argument('--variants',nargs='+',choices=['Q0','Q3'],default=['Q0','Q3'])
    a=ap.parse_args();build=sums.Build(a.root,a.output,a.cc)
    library=(a.library_root or a.root).resolve()
    profile=dict(line.split('=',1)for line in(library/'.aldor-build-profile').read_text().splitlines()if'='in line)
    if profile!=build.profile:raise ValueError('Paired library profile differs from compiler/header root')
    sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    inputs={str(library/n):sha(library/n)for n in ['lib/libaldorstd.al','lib/libaldorstd.a','lib/libaxllib.al','lib/libaxllib.a','lib/libfoam.a']}
    oracleSource=(BASE/'reference/division-check.py').read_text()
    oracle={'__file__':str(BASE/'reference/division-check.py')}
    exec(compile(oracleSource[:oracleSource.index('commands=[];results=[]')],'existing-division-oracle','exec'),oracle)
    originalCases=oracle['cases'];rows=[]
    try:
        for algorithm in ['classical','reciprocal']:
            for variant in a.variants:
                q=int(variant[1:]);w=build.prepare(algorithm+'-'+variant)
                cases=originalCases if q==3 else [c for c in originalCases if max(c[:2])<=9]
                source=(BASE/'reference/division-code.as').read_text()
                if algorithm=='reciprocal':source=source.replace('classical-division.ao','reciprocal-division.ao').replace('ClassicalDivision(','ReciprocalDivision(')
                (w/'division-code.as').write_text(source)
                flags=build.flags(q);flags[1:1]=['-Y'+str(library/'lib')]
                build.run(w,'code',flags+['-Fao','-Fc','-Ffm','division-code.as'])
                code=(w/'division-code.c').read_text()
                import re
                init=re.search(r'\b(INIT__0_\w+)\(void\)',code)[1]
                glob=re.search(r'extern FiClos (G_\w+);',code)[1]
                driver=(BASE/'reference/division-driver.c').read_text().replace('TASK_INIT()',init+'()').replace('TASK_INITIALIZE','fiCall0(void,'+glob+')').replace('TRACE_DECLARATIONS','').replace('TRACE_READ','')
                (w/'driver.c').write_text(driver);shutil.copyfile(BASE/'reference/storage-count.c',w/'storage-count.c')
                build.run(w,'link',build.native()+['-DDIVISION_VALIDATE_BOTH','driver.c','storage-count.c','-L'+str(library/'lib'),'-laldorstd','-laxllib','-lfoam','-lm','-o','division-driver'])
                data=str(len(cases))+'\n'+''.join(' '.join(map(str,[*c[:5],*c[5],*c[6]]))+'\n'for c in cases)
                (w/'cases.txt').write_text(data);p=build.run(w,'oracle',[w/'division-driver'],input=data)
                assert not p.stderr,p.stderr
                checks,maximum=check_results(algorithm,q,cases,p.stdout.splitlines())
                row=dict(algorithm=algorithm,variant=variant,contracts=len(cases),poisonResults=2*len(cases),passCount=checks,
                         firstPassMaxRuntimeBytes=maximum[0],maxRuntimeBytes=maximum[1],
                         scope='Actual installed native mathematical archive plus ordinary generic/local clients; no provider source rebuild, no trace-coverage or object-counter claim')
                rows.append(row);print('PASS prepared division',row,flush=True)
        assert all(sha(Path(p))==h for p,h in inputs.items())
        result=dict(passCount=sum(r['passCount']for r in rows),failCount=0,skipCount=0,rows=rows,inputs=inputs,compilerInputs=build.inputs,
                    oracleSHA256=sha(BASE/'reference/division-check.py'),driverSHA256=sha(BASE/'reference/division-driver.c'),scope='Existing independent Python integer oracle; guards, read-only input overlap, padded extents, two workspace poison patterns, GC and zero steady runtime bytes atQ3. No throughput clock.')
    except Exception as error:
        result=dict(passCount=sum(r['passCount']for r in rows),failCount=1,skipCount=0,rows=rows,error=str(error),inputs=inputs);raise
    finally:(build.output/'results.json').write_text(json.dumps(result,indent=2)+'\n')
    print('Installed division: PASS',result['passCount'],'FAIL0 SKIP0',flush=True)


if __name__=='__main__':main()
