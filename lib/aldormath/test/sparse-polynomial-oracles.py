#!/usr/bin/env python3
# sparse-polynomial-oracles.py: Exact dictionary oracles for the
# unregistered finite-support polynomial domain.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Exact dictionary oracles for the unregistered finite-support polynomial domain."""
from fractions import Fraction
from pathlib import Path
from math_test_source import public_source, copy_client
import argparse,hashlib,json,os,random,re,shlex,shutil,subprocess


def add(a,b):
    keys=set(a)|set(b)
    return {e:c for e in keys if (c:=a.get(e,Fraction())+b.get(e,Fraction()))}


def multiply(a,b):
    result={}
    for e,c in a.items():
        for f,d in b.items():
            result[e+f]=result.get(e+f,Fraction())+c*d
    return {e:c for e,c in result.items() if c}


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--root',type=Path,required=True)
    ap.add_argument('--output',type=Path,required=True)
    ap.add_argument("--installed",action="store_true",help="Use only public installed Math archives")
    args=ap.parse_args();root,out=args.root.resolve(),args.output.resolve()
    base=Path(__file__).resolve().parent.parent
    out.mkdir(parents=True,exist_ok=True)
    source_files=[base/'src/categories/polynomial-type.as',base/'src/polynomials/univariate-values.as',
                  base/'src/polynomials/polynomial-builder-body.as',
                    base/'src/polynomials/polynomial-euclidean.as',Path(__file__), base/"test/math_test_source.py",
                  *[base/'test'/name for name in ('sparse-polynomials.as','polynomial-generic.as',
                    'sparse-polynomial-gc.as','negative-sparse-builder.as')]]
    hashes={str(p.relative_to(base)):hashlib.sha256(p.read_bytes()).hexdigest() for p in source_files}
    env=dict(os.environ,ALDORROOT=str(root),ALDORARGS='',PATH=str(root/'bin')+':'+str(root/'toolbin')+':'+os.environ['PATH'])
    commands,rows=[],[];body=[];expected=0;rng=random.Random(961214)
    def scalar(c):
        c=Fraction(c)
        return f'fraction(({c.numerator})@Integer,({c.denominator})@Integer)'
    def polynomial(a):
        return ' + '.join(f'monom({scalar(c)},{e}@Natural)' for e,c in sorted(a.items())) or '0@P'
    def expect(expression,a):
        nonlocal expected
        body.append(f'actual := {expression};')
        if not a:
            body.append('check(zero? actual);');expected+=1
        else:
            lo,hi=min(a),max(a)
            body.append(f'check(not zero? actual); check(degree(actual)={hi}@Natural); check(tdegree(actual)={lo}@Natural);');expected+=3
            for e,c in a.items():
                body.append(f'check(coeff(actual,{e}@Natural)={scalar(c)});');expected+=1
        body.append(f'count:=0; for term in terms actual repeat count:=count+1; check(count={len(a)});');expected+=1
        body.append('check(sorted?(actual)$PolynomialClient(Q,Natural,P));');expected+=1
        body.append('check(termsAgree?(actual)$PolynomialClient(Q,Natural,P));');expected+=1
    for case in range(18):
        def sample():
            a={}
            for _ in range(case%5+1):
                e=rng.randrange(12)+(1<<(1,64,129)[case%3] if rng.randrange(2) else 0)
                c=Fraction(rng.getrandbits((7,31,127)[case%3])*rng.choice((-1,0,1)),rng.randrange(1,20))
                a[e]=a.get(e,Fraction())+c
            return {e:c for e,c in a.items() if c}
        a,b=sample(),sample();factor=Fraction(rng.randrange(-7,8),rng.randrange(1,9))
        body += [f'oracleCase{case}():() == {{','actual:P:=0; count:SingleInteger:=0;',f'p:P:={polynomial(a)};q:P:={polynomial(b)};']
        expect('p',a);expect('p+q',add(a,b));expect('p-q',add(a,{e:-c for e,c in b.items()}))
        expect('p*q',multiply(a,b));expect(f'{scalar(factor)}*p',{e:factor*c for e,c in a.items() if factor*c})
        expect(f'p*{scalar(factor)}',{e:c*factor for e,c in a.items() if c*factor})
        body.append('builder:B:=new(p)$B; published:P:=build! builder;')
        expect('published',a);body.append(f'setCoeff!(builder,0@Natural,{scalar(factor)});')
        expect('published',a);expect('build! builder',{0:factor} if factor else {});expect('build! builder',{})
        body += ['}',f'oracleCase{case}();']
    driver='''#include "aldormath"
#library PolynomialValues "univariate-values.ao"
#library PolynomialGeneric "polynomial-generic.ao"
import from PolynomialValues,PolynomialGeneric,SingleInteger,Natural,Integer;
Q==QuotientField Integer;
P==SparseUnivariatePolynomial(Q,Natural);
B==Builder$P;
import from Q,P;
checks:SingleInteger:=0;
check(ok:Bool):()=={free checks;if not ok then error "Independent sparse oracle mismatch";checks:=checks+1;}
'''+ '\n'.join(body)+'\nprint << "Sparse oracles PASS=" << checks << " FAIL=0 SKIP=0" << newline;\n'
    def run(w,name,argv,negative=False):
        argv=list(map(str,argv));r=subprocess.run(argv,cwd=w,env=env,text=True,capture_output=True,timeout=180)
        (w/(name+'.out')).write_text(r.stdout);(w/(name+'.err')).write_text(r.stderr)
        commands.append(dict(cwd=str(w),argv=argv,exit=r.returncode))
        if negative:
            if not r.returncode or '(Error)' not in r.stdout or any(x in r.stdout+r.stderr for x in ('Compiler bug','Program fault','(Fatal Error)')):
                raise RuntimeError(name+': missing ordinary type rejection')
        elif r.returncode or r.stderr or any(x in r.stdout for x in ('(Error)','(Fatal Error)','Compiler bug','Program fault')):
            raise RuntimeError(name+': '+(r.stdout+r.stderr)[-3000:])
        return r.stdout
    try:
        for q in (0,3):
            w=out/('Q'+str(q));w.mkdir(exist_ok=True)
            flags=[root/'bin/aldor','-laldormath','-laldorstd','-laxllib','-Q'+str(q)]
            provider_objects=[] if args.installed else ['polynomial-type.o','univariate-values.o']
            providers=[] if args.installed else [('category',base/'src/categories/polynomial-type.as'),('provider',base/'src/polynomials/univariate-values.as')]
            for label,p in [*providers,*[(n,base/'test'/(n+'.as')) for n in ('generic','matrix-fixture','polynomial-generic')]]:
                if args.installed:
                    copy_client(p,w/p.name,True);p=w/p.name
                run(w,label,[*flags,'-Fao','-Fo',p])
            for name in ('sparse-polynomials','sparse-polynomial-gc','negative-sparse-builder'):
                copy_client(base/'test'/(name+'.as'),w/(name+'.as'),args.installed)
            if args.installed: driver=public_source(driver)
            (w/'oracle-client.as').write_text(driver)
            objects=[*provider_objects,'generic.o','matrix-fixture.o','polynomial-generic.o']
            for name in ('oracle-client','sparse-polynomials'):
                run(w,name+'-compile',[*flags,'-Fao','-Fx='+name,name+'.as',*objects])
            run(w,'negative-builder',[*flags,'-Fao','negative-sparse-builder.as'],negative=True)
            rows.append(dict(q=q,case='wrong-builder',passed=1,failed=0))
            for i,(expression,message) in enumerate((
                ('degree(0@P)','SparseUnivariatePolynomial: degree of zero'),
                ('tdegree(0@P)','SparseUnivariatePolynomial: trailing degree of zero'))):
                prefix=driver[:driver.index('checks:SingleInteger')]
                (w/'error-client.as').write_text(prefix+expression+';\n')
                run(w,'error-compile-'+str(i),[*flags,'-Fx=error-client','error-client.as',*objects])
                text=run(w,'error-native-'+str(i),[w/'error-client'])
                if not text.splitlines() or text.splitlines()[0]!=message or 'Unhandled Exception: RuntimeError' not in text:
                    raise RuntimeError('Sparse invalid-input diagnostic: '+text)
                rows.append(dict(q=q,case='error-'+str(i),passed=1,failed=0))
            interp=w/'interpreter';interp.mkdir(exist_ok=True)
            for p in w.glob('*.ao'):shutil.copyfile(p,interp/p.name)
            for mode,cwd in [('native',w),('interpreter',interp)]:
                for name,label,count in [('oracle-client','Sparse oracles',expected),('sparse-polynomials','AldorMath sparse',39)]:
                    argv=[w/name] if mode=='native' else [*flags,'-Ginterp',name+'.ao']
                    text=run(cwd,name+'-'+mode,argv)
                    if text!=f'{label} PASS={count} FAIL=0 SKIP=0\n':raise RuntimeError(name+': unexpected execution result '+text[-500:])
                    rows.append(dict(q=q,mode=mode,case=name,passed=count,failed=0))
            (w/'gc-control.c').write_text('#include "foam_c.h"\nvoid as1Collect(void){fiStoForceGC();}\n')
            box='2' if 'boxing=2' in (root/'.aldor-build-profile').read_text() else '1'
            run(w,'gc-control',[*shlex.split(env.get('HOST_CC','cc')),'-std=c99','-DFOAM_BOX_REP='+box,'-I'+str(root/'include'),'-c','gc-control.c','-o','gc-control.o'])
            run(w,'gc-compile',[*flags,'-Fx=sparse-polynomial-gc','sparse-polynomial-gc.as',*objects,'gc-control.o'])
            text=run(w,'gc-native',[w/'sparse-polynomial-gc'])
            if text!='Sparse polynomial GC PASS=20 FAIL=0 SKIP=0\n':raise RuntimeError('Sparse GC/reuse failed '+text)
            rows.append(dict(q=q,case='native-GC',passed=20,failed=0))
    except (RuntimeError,OSError,subprocess.TimeoutExpired) as e:
        rows.append(dict(passed=0,failed=1,reason=str(e)))
    if any(hashlib.sha256(p.read_bytes()).hexdigest()!=hashes[str(p.relative_to(base))] for p in source_files):
        rows.append(dict(passed=0,failed=1,reason='Source changed during qualification'))
    payload=dict(status='INSTALLED public archives; generic exponent Ring contract' if args.installed else 'SOURCE providers',rows=rows,commands=commands,
                 passed=sum(x['passed'] for x in rows),failed=sum(x['failed'] for x in rows),oracleAssertions=expected,sourceHashes=hashes,
                 compilerSha256=hashlib.sha256((root/'bin/aldor').read_bytes()).hexdigest())
    (out/'results.json').write_text(json.dumps(payload,indent=2)+'\n')
    print(f"Sparse candidate PASS={payload['passed']} FAIL={payload['failed']}; {out}")
    if payload['failed']:print(rows[-1].get('reason',''))
    return int(payload['failed']!=0)


if __name__=='__main__':raise SystemExit(main())
