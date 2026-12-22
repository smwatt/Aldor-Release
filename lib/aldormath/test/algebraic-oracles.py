#!/usr/bin/env python3
# algebraic-oracles.py: Unregistered algebraic-extension source:
# independent oracles and ownership.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Unregistered algebraic-extension source: independent oracles and ownership."""
import argparse,hashlib,itertools,json,os,re,shlex,shutil,subprocess
from pathlib import Path
from math_test_source import public_source, copy_client


def irreducible(poly,p):
    # Exhaustive monic proper factors, independent of production Frobenius/GCD.
    for d in range(1,(len(poly)-1)//2+1):
        for cs in itertools.product(range(p),repeat=d):
            divisor=[*cs,1];r=poly[:]
            while len(r)>=len(divisor):
                c=r[-1];shift=len(r)-len(divisor)
                for j,v in enumerate(divisor):r[j+shift]=(r[j+shift]-c*v)%p
                while r and r[-1]==0:r.pop()
            if not r:return False
    return True


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--root',type=Path,required=True)
    ap.add_argument('--output',type=Path,required=True)
    ap.add_argument('--producers',type=Path,help='Completed polynomial-oracles output, with Q0/Q3 producers')
    ap.add_argument("--installed",action="store_true",help="Use only public installed Math archives")
    a=ap.parse_args();root,out,producers=a.root.resolve(),a.output.resolve(),(a.producers.resolve() if a.producers else None);out.mkdir(parents=True,exist_ok=True)
    base=Path(__file__).resolve().parent.parent;sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    if not a.installed:
        if producers is None: raise RuntimeError('--producers is required for source-provider qualification')
        upstream=json.loads((producers/'results.json').read_text())
        if upstream['failed'] or upstream['compilerSha256']!=sha(root/'bin/aldor'):raise RuntimeError('Source-matched polynomial producer qualification required')
        for n,h in upstream['sourceHashes'].items():
            if sha(base/n)!=h:raise RuntimeError('Polynomial producer source changed: '+n)
    inputs=[Path(__file__).resolve(),base/"test/math_test_source.py",base/'src/fields/algebraic-values.as',base/'src/polynomials/polynomial-euclidean.as',
            *[base/'test'/n for n in ('algebraic-laws.as','algebraic-check.as','extension-gc.as','algebraic-enumeration.as','field-client.as')]]
    hashes={str(p.relative_to(base)):sha(p)for p in inputs};compiler=sha(root/'bin/aldor')
    env=dict(os.environ,ALDORROOT=str(root),ALDORARGS='',PATH=str(root/'bin')+':'+str(root/'toolbin')+':'+os.environ['PATH']);rows=[];commands=[]
    def run(w,name,args,extra=None):
        # The interpreter evaluates all 80 rational observations in one process.
        timeout = 180
        if name == 'arithmetic-interpreter':
            timeout = 1200 if os.sys.platform == 'cygwin' else 360
        args = list(map(str, args))
        r = subprocess.run(args, cwd=w, env=dict(env, **(extra or {})),
                           text=True, capture_output=True, timeout=timeout)
        (w/(name+'.out')).write_text(r.stdout);(w/(name+'.err')).write_text(r.stderr);commands.append(dict(cwd=str(w),argv=args,exit=r.returncode,environment=extra or {}))
        if r.returncode or r.stderr or any(s in r.stdout for s in ('(Error)','(Fatal Error)','Compiler bug','Program fault')):raise RuntimeError(name+': '+r.stdout+r.stderr)
        return r.stdout
    from fractions import Fraction
    import random
    rng=random.Random(17019)
    arithmetic_body=[];arithmetic_expected=[]
    def scalar(v):return f'fraction(({v.numerator})@Integer,({v.denominator})@Integer)'
    for case in range(16):
        width=(1,7,31,127)[case%4]
        aa,bb,cc,dd=[Fraction(rng.getrandbits(width)*rng.choice((-1,1)),rng.randrange(1,20)) for _ in range(4)]
        if not cc and not dd:cc=Fraction(1)
        norm=cc*cc+dd*dd
        values=[(aa+cc,bb+dd),(aa-cc,bb-dd),(aa*cc-bb*dd,aa*dd+bb*cc),((aa*cc+bb*dd)/norm,(bb*cc-aa*dd)/norm),(cc/norm,-dd/norm)]
        arithmetic_body += [f'case{case}():()=={{',f'x:Ext:=coerce({scalar(aa)})+coerce({scalar(bb)})*root;',f'y:Ext:=coerce({scalar(cc)})+coerce({scalar(dd)})*root;', '(quotient,reciprocal):=evaluate(x,y)$FieldClient(Ext);','emit(x+y);emit(x-y);emit(x*y);emit(quotient);emit(reciprocal);','}',f'case{case}();']
        arithmetic_expected += [f'G {r.numerator} {r.denominator} {i.numerator} {i.denominator}'for r,i in values]
    arithmetic_driver='''#include "aldormath"
#library PolynomialValues "univariate-values.ao"
#library ExtensionValues "algebraic-values.ao"
#library FieldClients "field-client.ao"
import from PolynomialValues,ExtensionValues,FieldClients,Integer,Natural;
F==QuotientField Integer;P==UnivariatePolynomial F;import from F,P;
p:P==monom(1@F,2@Natural)+1@P;
Ext==SimpleAlgebraicExtension(F,P,p);import from Ext;
emit(x:Ext):()=={
    a:F:=coeff(lift x,0);b:F:=coeff(lift x,1);
    print<<"G "<<numerator(a)<<" "<<denominator(a)<<" "<<numerator(b)<<" "<<denominator(b)<<newline;
}
'''+ '\n'.join(arithmetic_body)+'\n'

    errors=[('zero','PrimeField(2@Nat)','0','check!()$Ext','zero defining polynomial'),
            ('constant','PrimeField(2@Nat)','1','check!()$Ext','constant defining polynomial'),
            ('reducible','PrimeField(2@Nat)','monom(1@F,2@Natural)+1@P','check!()$Ext','reducible defining polynomial'),
            ('unsupported','QuotientField Integer','monom(1@F,2@Natural)+1@P','check!()$Ext','irreducibility check unsupported for this field'),
            ('inverse-zero','PrimeField(2@Nat)','monom(1@F,3@Natural)+monom(1@F,1@Natural)+1@P','inverse(0@Ext)$Ext','inverse of zero'),
            ('noninvertible','PrimeField(2@Nat)','monom(1@F,2@Natural)+monom(1@F,1@Natural)','inverse(root$Ext)$Ext','noninvertible element')]
    try:
        for q in (0,3):
            w=out/('Q'+str(q));w.mkdir(exist_ok=True)
            if not a.installed:
                for n in ('polynomial-type.ao','polynomial-type.o','univariate-values.ao','univariate-values.o'):shutil.copyfile(producers/('Q'+str(q))/n,w/n)
            flags=[root/'bin/aldor','-laldormath','-laldorstd','-laxllib','-Q'+str(q)]
            objects=[] if a.installed else ['polynomial-type.o','univariate-values.o','algebraic-values.o']
            if not a.installed:run(w,'provider',[*flags,'-Fao','-Fo',base/'src/fields/algebraic-values.as'])
            for name in ('algebraic-laws','algebraic-enumeration','algebraic-check','extension-gc'):copy_client(base/'test'/(name+'.as'),w/(name+'.as'),a.installed)
            copy_client(base/'test/field-client.as',w/'field-client.as',a.installed)
            run(w,'field-client-provider',[*flags,'-Fao','-Fo','field-client.as'])
            objects += ['field-client.o']
            text=public_source(arithmetic_driver) if a.installed else arithmetic_driver
            (w/'arithmetic-client.as').write_text(text)
            run(w,'arithmetic-compile',[*flags,'-Fao','-Fx=arithmetic-client','arithmetic-client.as',*objects])
            iw=w/'interpreter';iw.mkdir(exist_ok=True)
            for n in (*([] if a.installed else ['polynomial-type.ao','univariate-values.ao','algebraic-values.ao']),'field-client.ao','arithmetic-client.ao'):shutil.copyfile(w/n,iw/n)
            for mode,cwd,argv in [('native',w,[w/'arithmetic-client']),('interpreter',iw,[*flags,'-Ginterp','arithmetic-client.ao'])]:
                text=run(cwd,'arithmetic-'+mode,argv).splitlines()
                if text!=arithmetic_expected:raise RuntimeError('Independent rational extension arithmetic mismatch: '+repr(text[:3]))
                rows.append(dict(q=q,case='independent-rational-arithmetic',mode=mode,passed=len(arithmetic_expected),failed=0))
            for name in ('algebraic-laws','algebraic-enumeration'):
                run(w,name+'-compile',[*flags,'-Fao','-Fx='+name,name+'.as',*objects])
                for n in (*([] if a.installed else ['polynomial-type.ao','univariate-values.ao','algebraic-values.ao']),name+'.ao'):shutil.copyfile(w/n,iw/n)
                for mode,cwd,args in [('native',w,[w/name]),('interpreter',iw,[*flags,'-Ginterp',name+'.ao'])]:
                    text=run(cwd,name+'-'+mode,args)
                    if name=='algebraic-laws':
                        if text!='Simple extension PASS=49 FAIL=0 SKIP=0\n':raise RuntimeError('Missing extension observations: '+text)
                        count=49
                    else:
                        groups={'E2':[],'E3':[]}
                        for line in text.splitlines():
                            parts=line.split();groups[parts[0]].append(tuple(map(int,parts[1:])))
                        for key,p,n in [('E2',2,3),('E3',3,2)]:
                            want=set(itertools.product(range(p),repeat=n));got=groups[key]
                            if len(got)!=len(want) or set(got)!=want:raise RuntimeError('Duplicate/missing finite representative '+key)
                        count=17
                    rows.append(dict(q=q,case=name,mode=mode,passed=count,failed=0))
            box='2' if 'boxing=2' in (root/'.aldor-build-profile').read_text() else '1';cc=shlex.split(env.get('HOST_CC','cc'))
            (w/'controls.c').write_text('#include "foam_c.h"\n#include <stdlib.h>\nvoid extensionCollect(void){fiStoForceGC();}\nFiSInt caseCode(void){return (FiSInt)strtol(getenv("EXT_CODE"),0,10);}\nFiSInt caseDegree(void){return (FiSInt)strtol(getenv("EXT_DEGREE"),0,10);}\nFiSInt casePrime(void){return (FiSInt)strtol(getenv("EXT_PRIME"),0,10);}\n')
            run(w,'controls', [*cc,'-std=c99','-DFOAM_BOX_REP='+box,'-I'+str(root/'include'),'-c','controls.c','-o','controls.o'])
            run(w,'gc-compile',[*flags,'-Fx=extension-gc','extension-gc.as','controls.o',*objects])
            text=run(w,'gc',[w/'extension-gc'])
            if text!='Algebraic GC PASS=106 FAIL=0 SKIP=0\n':raise RuntimeError('Missing GC observations: '+text)
            rows.append(dict(q=q,case='native-GC',passed=106,failed=0))
            run(w,'check-compile',[*flags,'-Fx=algebraic-check','algebraic-check.as','controls.o',*objects])
            for p,limit in ((2,4),(3,3)):
                for n in range(1,limit+1):
                    for code in range(p**n):
                        v=code;poly=[]
                        for _ in range(n):poly.append(v%p);v//=p
                        poly.append(1);want=irreducible(poly,p)
                        text=run(w,f'irreducible-{p}-{n}-{code}',[w/'algebraic-check'],dict(EXT_PRIME=str(p),EXT_DEGREE=str(n),EXT_CODE=str(code)))
                        expected='IRREDUCIBLE\n' if want else 'SimpleAlgebraicExtension: reducible defining polynomial\nUnhandled Exception: RuntimeError(??)\n(Aldor error) Halt\n'
                        if text!=expected:raise RuntimeError('Independent factor oracle mismatch: '+str((p,poly,text)))
                        rows.append(dict(q=q,case='finite-irreducibility',prime=p,coefficients=poly,irreducible=want,passed=1,failed=0))
            for name,field,poly,action,message in errors:
                source='#include "aldormath"\n#library PolynomialValues "univariate-values.ao"\n#library ExtensionValues "algebraic-values.ao"\nimport from PolynomialValues,ExtensionValues,Natural,Nat,Integer;\nF=='+field+';P==UnivariatePolynomial F;import from F,P;\np:P=='+poly+';\nExt==SimpleAlgebraicExtension(F,P,p);import from Ext;\n'+action+';\n'
                (w/'error-case.as').write_text(public_source(source) if a.installed else source);run(w,name+'-compile',[*flags,'-Fao','-Fx=error-case','error-case.as',*objects]);shutil.copyfile(w/'error-case.ao',iw/'error-case.ao')
                for mode,cwd,args in [('native',w,[w/'error-case']),('interpreter',iw,[*flags,'-Ginterp','error-case.ao'])]:
                    text=run(cwd,name+'-'+mode,args);expected='SimpleAlgebraicExtension: '+message+'\nUnhandled Exception: RuntimeError(??)\n(Aldor error) Halt\n'
                    if text!=expected:raise RuntimeError('Wrong invalid-input diagnostic '+name+': '+text)
                    rows.append(dict(q=q,case=name,mode=mode,passed=1,failed=0))
        if hashes!={str(p.relative_to(base)):sha(p)for p in inputs}or compiler!=sha(root/'bin/aldor'):raise RuntimeError('Qualification input changed')
    except (RuntimeError,OSError,subprocess.TimeoutExpired,ValueError,KeyError) as e:rows.append(dict(passed=0,failed=1,error=str(e)))
    data=dict(passed=sum(r['passed']for r in rows),failed=sum(r['failed']for r in rows),skipped=0,rows=rows,commands=commands,sourceHashes=hashes,compilerSha256=compiler,polynomialProducerReceiptSha256=sha(producers/'results.json') if producers else None,scope='INSTALLED public archives' if a.installed else 'SOURCE providers')
    (out/'results.json').write_text(json.dumps(data,indent=2)+'\n');print('Algebraic extension PASS='+str(data['passed'])+' FAIL='+str(data['failed'])+'; '+str(out))
    if data['failed']:print(rows[-1]['error'])
    return int(data['failed']!=0)


if __name__=='__main__':raise SystemExit(main())
