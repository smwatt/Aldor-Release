#!/usr/bin/env python3
# foam-b41-7b-regression.py: B41.7b — full IData, signed product and direct
# Aldor result construction.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""B41.7b — full IData, signed product and direct Aldor result construction."""
import argparse,csv,json,os,random,re,shlex,shutil,subprocess,tempfile
from pathlib import Path
from native_test_toolchain import source_calling_flag

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('build_root',type=Path);ap.add_argument('source_root',type=Path)
    a=ap.parse_args();root=a.build_root.resolve();src=a.source_root.resolve()
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out=Path(tempfile.mkdtemp(prefix='B41.7b-',dir=scratch))
    env=dict(os.environ,ALDORROOT=str(root),PYTHONDONTWRITEBYTECODE='1')
    cc=shlex.split(env.get('HOST_CC','/usr/bin/clang'));box='2'if env.get('ALDOR_BOX_REP')=='NanBox'else'1'
    call = source_calling_flag()
    results={};commands=[]
    def check(name,ok,count=1,reason=''):
        results[name]=dict(passed=count if ok else 0,failed=int(not ok),skipped=0,reason=reason)
        if not ok:print('FAIL',name,reason[-1200:],flush=True)
    def run(name,args,work=out,data=None):
        args=list(map(str,args));p=subprocess.run(args,cwd=work,env=env,text=True,input=data,capture_output=True,timeout=300)
        (work/(name+'.out')).write_text(p.stdout);(work/(name+'.err')).write_text(p.stderr)
        commands.append(dict(argv=args,cwd=str(work),exit=p.returncode));return p
    for name in ['foam_box.h','foamc_float128.h']:
        check('build/public-header/'+name,(root/'include'/name).read_bytes()==(src/'aldor/src'/name).read_bytes())
    cxx=shlex.split(env.get('HOST_CXX','/usr/bin/clang++'))
    (out/'box-header.cpp').write_text('#include "foam_box.h"\nint main(){return foamBoxTag(0)==FOAM_BOX_QNAN?0:1;}\n')
    p=run('strict-CXX-header',cxx+['-std=c++20','-Wall','-Wextra','-Werror','-DFOAM_BOX_REP='+box,
        '-I'+str(root/'include'),'box-header.cpp','-o','box-header'])
    check('build/strict-CXX-Box-header',not p.returncode,reason=p.stderr)
    if not p.returncode:
        p=run('strict-CXX-execute',[out/'box-header']);check('build/strict-CXX-Box-classification',not p.returncode)
    flags=['-std=c99','-O3','-DFOAM_BOX_REP='+box,'-I'+str(root/'include')]
    p=run('narrow-metadata-build',cxx+['-std=c++20','-I'+str(src/'aldor/src'),
        '-I'+str(root/'include'),src/'modernization/tests/foam-b41-7b-narrow.cpp',
        root/'lib/libascomp.a','-lm','-lz','-o','narrow-metadata'])
    check('narrow/types-and-descriptors/build',not p.returncode,reason=p.stderr)
    if not p.returncode:
        p=run('narrow-metadata',[out/'narrow-metadata'])
        m=re.fullmatch(r'(\d+) narrow type/operation checks passed; 40 invalid selectors rejected\n',p.stdout)
        check('narrow/types-and-descriptors/execute',not p.returncode and bool(m),
            int(m[1])if m else 1,p.stdout+p.stderr)
    invalid=list(csv.DictReader((src/'modernization/tests/foam-b41-7b-invalid-selectors.tsv').open(),delimiter='\t'))
    check('narrow/exact-invalid-inventory',len(invalid)==40 and len({r['selector']for r in invalid})==40)
    for row in invalid:
        work=out/('invalid-'+row['name']);work.mkdir()
        args=json.loads(row['arguments'])
        literals=' '.join('(Bits'+str(a['width'])+' '+' '.join(['0']*max(1,a['width']//8))+')'for a in args)
        expression='(BCall '+row['name']+' '+literals+')'
        (work/'smoke.fm').write_text('(Unit (DFmt (DDecl Globals (GDecl Clos "smoke" -1 4 0 Init)) '
            '(DDecl Consts (Decl Prog "smoke" -1 4)) (DDecl LocalEnv) (DDecl Fluids) (DDecl LocalEnv)) '
            '(DDef (Def (Const 0) (Prog 0 0 NOp 0 0 0 0 0 (DDecl Params) (DDecl Locals) (DFluid) '
            '(DEnv 4) (Seq '+expression+' (Return (Values))))) (Def (Glo 0) (Clos (Env 0) (Const 0)))))')
        for backend,opts in [('C99',['-Fc']),('interpreter',['-Ginterp']),
                             ('SBCL',['-Scommon','-Flsp=smoke.lsp']),('Guile',['-Sscheme','-Flsp=smoke.scm'])]:
            p=run('reject-'+backend,[root/'bin/aldor','-Q0',*opts,'smoke.fm'],work)
            diagnostic=p.stdout+p.stderr
            check('narrow/'+row['name']+'/'+backend+'/invalid-rejection',p.returncode==1 and
                row['name']in diagnostic and 'Program fault'not in diagnostic,reason=diagnostic)
    for q in [0,3]:
        work=out/('narrow-Q'+str(q));work.mkdir()
        shutil.copyfile(src/'modernization/tests/foam-b41-7b-narrow-types.as',work/'narrow.as')
        shutil.copyfile(src/'modernization/tests/foam-b41-7b-narrow-driver.c',work/'driver.c')
        p=run('generate',[root/'bin/aldor',call,'-laxllib','-Q'+str(q),'-Qscalar-emit',
            '-Qcfold-new','-Qpeep-new','-Fao','-Ffm','-Fc','narrow.as'],work)
        check('narrow/Aldor/Q'+str(q)+'/types-and-operations',not p.returncode,reason=p.stdout+p.stderr)
        if p.returncode:continue
        p=run('link',cc+flags+['narrow.c','driver.c',root/'lib/libaxllib.a',root/'lib/libfoam.a',
            '-lm','-o','narrow'],work)
        check('narrow/Aldor/Q'+str(q)+'/link',not p.returncode,reason=p.stderr)
        if not p.returncode:
            p=run('execute',[work/'narrow'],work);m=re.fullmatch(r'(\d+) narrow Aldor checks passed\n',p.stdout)
            check('narrow/Aldor/Q'+str(q)+'/values',not p.returncode and bool(m),int(m[1])if m else 1,p.stdout+p.stderr)
    for variant,extra in [('native',[]),('half-products',['-U__SIZEOF_INT128__'])]:
        p=run('header-'+variant,cc+flags+extra+[src/'modernization/tests/foam-b41-7b-immediate.c',root/'lib/libfoam.a','-lm','-o',variant])
        check('IData/'+variant+'/compile',not p.returncode,reason=p.stderr)
        if not p.returncode:
            p=run('header-'+variant+'-execute',[out/variant]);m=re.fullmatch(r'(\d+) immediate boundary checks passed\n',p.stdout)
            check('IData/'+variant+'/values',not p.returncode and bool(m),int(m[1])if m else 1,p.stdout+p.stderr)
            for tag in range(8):
                if tag==2:continue
                bits=tag if box=='1'else (0x7ff8+tag)<<48
                p=run('trap-'+variant+'-'+str(tag),[out/variant,format(bits,'x')])
                check('IData/'+variant+'/invalid-tag-'+str(tag),p.returncode not in[0,99]and'(Aldor error) Halt'in p.stdout+p.stderr,reason=p.stdout+p.stderr)
    rng=random.Random(41702);B=1<<64;mask=B-1;bound=1<<(60 if box=='1'else 47)
    values=[0,1,-1,(1<<31)-1,-(1<<31),1<<31,(1<<47)-1,-(1<<47),1<<47,-bound-1,-bound,-bound+1,bound-1,bound,bound+1,-(1<<63),(1<<63)-1,B,B+1,-B,B**2-1,-B**2+1]
    pairs=[(op,x,y)for op in[0,1]for x in values for y in values]
    for i in range(500):
        x=rng.randrange(-bound,bound);y=rng.randrange(-bound,bound);pairs.extend([(0,x,y),(1,x,y)])
    def digits(x):
        r=[];x=abs(x)
        while x:r.append(x&mask);x>>=64
        return r
    lines=[str(len(pairs))]
    for op,x,y in pairs:
        z=x*y if op else x+y;aa,bb,zz=map(digits,(x,y,z))
        lines.append(f'{op} {int(x<0)} {len(aa)} {int(y<0)} {len(bb)} {int(z<0)} {len(zz)} {int(-bound<=z<bound)}')
        lines.extend(' '.join('%x'%v for v in d)for d in[aa,bb,zz])
    words=[0,1,-1,-(1<<127),(1<<127)-1,-(1<<64),(1<<64)-1,-bound,bound-1,bound,-bound-1]
    words += [rng.randrange(-(1<<127),1<<127)for _ in range(200)]
    lines.append(str(len(words)))
    for v in words:
        bits=v% (1<<128);d=digits(v)
        lines.append(f'{bits>>64:x} {bits&mask:x} {int(v<0)} {len(d)} {int(-bound<=v<bound)}')
        lines.append(' '.join('%x'%n for n in d))
    data='\n'.join(lines)+'\n';(out/'oracle.txt').write_text(data)
    for q in[0,3]:
        work=out/('Q'+str(q));work.mkdir()
        for source,dest in [('machine-new/mini-core.as','mini-core.as'),('machine-new/mini-bigint.as','mini-bigint.as'),('machine-new/mini-b41-7a-client.as','client.as'),('foam-b41-7b-immediate-driver.c','driver.c')]:shutil.copyfile(src/'modernization/tests'/source,work/dest)
        good=True
        for stem in ['mini-core','mini-bigint','client']:
            p=run(stem+'-generate',[root/'bin/aldor',call,'-laxllib','-Q'+str(q),'-Qscalar-emit','-Qcfold-new','-Qpeep-new','-Fao','-Ffm','-Fc',stem+'.as'],work)
            check(f'Aldor/Q{q}/{stem}',not p.returncode,reason=p.stdout+p.stderr);good &= not p.returncode
        if not good:continue
        p=run('link',cc+flags+['mini-core.c','mini-bigint.c','client.c','driver.c',root/'lib/libaxllib.a',root/'lib/libfoam.a','-lm','-o','immediate'],work)
        check(f'Aldor/Q{q}/link',not p.returncode,reason=p.stderr)
        if p.returncode:continue
        p=run('execute',[work/'immediate'],work,data);m=re.fullmatch(r'(\d+) Aldor immediate checks passed\n',p.stdout)
        check(f'Aldor/Q{q}/Python-oracle-canonical-immutability-GC',not p.returncode and bool(m),int(m[1])if m else 1,p.stdout+p.stderr)
        if q==3:
            code=(work/'mini-bigint.c').read_text()
            add=re.search(r'\nCFU?\d+__PLUS_\([^;]*?\)\n\{.*?\n\}\n',code,re.S)
            mul=re.search(r'\nCFU?\d+__STAR_\([^;]*?\)\n\{.*?\n\}\n',code,re.S)
            check('structure/full-range-add-no-checked-overflow',bool(add)and'fiTryBoxIDataInline('in add[0]and'AddChk('not in add[0])
            check('structure/full-product-no-checked-recompute',bool(mul)and'foamc_Chain64_MulLoHI('in mul[0]and'MulChk('not in mul[0]and'fiTryBoxIDataInline('in mul[0])
    # Ordinary and optimized separate linkage of the actual Aldor binding.
    # These are normal C policies; optional dead-strip platform limitations
    # remain separately recorded, never converted into successful type errors.
    work=out/'IData-link';work.mkdir()
    shutil.copyfile(src/'modernization/tests/foam-b41-7b-idata-client.as',work/'probe.as')
    shutil.copyfile(src/'modernization/tests/foam-b41-7b-idata-client.c',work/'driver.c')
    p=run('generate',[root/'bin/aldor',call,'-laxllib','-Q3','-Qscalar-emit',
        '-Qcfold-new','-Qpeep-new','-Fao','-Ffm','-Fc','probe.as'],work)
    check('IData-link/Aldor-binding',not p.returncode,reason=p.stdout+p.stderr)
    if not p.returncode:
        (work/'lto.c').write_text('int main(void){return 0;}\n')
        p=run('LTO-prerequisite',cc+['-std=c99','-O3','-flto','lto.c','-o','lto'],work)
        profiles=[('ordinary',['-O0']),('optimized',['-O3'])]
        if not p.returncode:profiles.append(('LTO',['-O3','-flto']))
        else:results['IData-link/LTO-prerequisite']=dict(passed=0,failed=0,skipped=1,reason=p.stderr[-1200:])
        base=[x for x in flags if x!='-O3']
        opposite=Path(env['ALDOR_OPPOSITE_BOX_ROOT'])if env.get('ALDOR_OPPOSITE_BOX_ROOT')else None
        for label,opts in profiles:
            p=run(label+'-compile',cc+base+opts+['-c','driver.c','-o',label+'.o'],work)
            check('IData-link/'+label+'/compile',not p.returncode,reason=p.stderr)
            if p.returncode:continue
            link=['-flto']if label=='LTO'else[]
            p=run(label+'-link',cc+[label+'.o',root/'lib/libaxllib.a',root/'lib/libfoam.a',
                '-lm',*link,'-o',label],work)
            check('IData-link/'+label+'/link',not p.returncode,reason=p.stderr)
            if p.returncode:continue
            p=run(label+'-execute',[work/label],work)
            check('IData-link/'+label+'/valid-and-refused',not p.returncode and
                p.stdout=='IData linked boundaries PASS\n',reason=p.stdout+p.stderr)
            for tag in range(8):
                if tag==2:continue
                bits=tag if box=='1'else(0x7ff8+tag)<<48
                p=run(label+'-invalid-'+str(tag),[work/label,format(bits,'x')],work)
                check('IData-link/'+label+'/invalid-'+str(tag),p.returncode==2 and
                    p.stdout=='IData type error caught\n',reason=p.stdout+p.stderr)
            if opposite:
                p=run(label+'-opposite-runtime',cc+[label+'.o',opposite/'lib/libaxllib.a',
                    opposite/'lib/libfoam.a','-lm',*link,'-o','mismatch-'+label],work)
                check('IData-link/'+label+'/opposite-runtime',p.returncode!=0 and
                    'fiBoxInt32_'in p.stderr,reason=p.stderr[-1200:])
        wrong='2'if box=='1'else'1'
        p=run('opposite-header',cc+[x for x in base if not x.startswith('-DFOAM_BOX_REP=')]+
            ['-DFOAM_BOX_REP='+wrong,'-c','driver.c','-o','wrong.o'],work)
        check('IData-link/opposite-header',p.returncode!=0 and
            'Generated Box encoding does not match'in p.stderr,reason=p.stderr[-1200:])
    # Optimization witnesses are distinct from executable numerical tests.
    # Nonzero raw pointer arithmetic is outside hosted logical-field semantics.
    driver=out/'optimizer'
    p=run('optimizer-build',cxx+['-std=c++20','-I'+str(src/'aldor/src'),'-I'+str(root/'include'),
        src/'modernization/tests/foam-scalar-optimizer.cpp',root/'lib/libascomp.a','-lm','-lz','-o',driver])
    check('normalization/direct-production-driver',not p.returncode,reason=p.stderr)
    for stem,normalized in [('raw-typed-reference',True),('raw-type-mismatch',False),('raw-escape',False),('raw-nonzero-index',False)]:
        work=out/stem;work.mkdir()
        shutil.copyfile(src/'modernization/tests'/('foam-b41-7b-'+stem+'.fm'),work/'smoke.fm')
        p=run('optimize',[driver,'pipeline','smoke.fm','optimized.fm'],work)
        check('normalization/'+stem+'/generate',not p.returncode,reason=p.stdout+p.stderr)
        if not p.returncode:
            text=(work/'optimized.fm').read_text()
            check('normalization/'+stem+'/disposition',('RRNew'in text)!=normalized,
                  reason='normalize only exact typed nonescaping cells; retain incompatible/escaping/address arithmetic forms')
    # Causal allocation witness: folded Word literals must remain copies.
    # This does not grant numeric/Boolean or reference equivalence to Word.
    worddriver=out/'word-controls'
    p=run('word-driver-build',cxx+['-std=c++20','-DB41_3_CONTROLS',
        '-I'+str(src/'aldor/src'),'-I'+str(root/'include'),
        src/'modernization/tests/foam-b41-3.cpp',root/'lib/libascomp.a','-lm','-lz','-o',worddriver])
    check('word-constants/driver',not p.returncode,reason=p.stderr)
    if not p.returncode:
        work=out/'word-constants';work.mkdir()
        original=(src/'modernization/tests/foam-b41-7b-word-constant.fm').read_text()
        cases=[('constant-branch',original),
            ('noncanonical-Bool',original.replace('(BCall SIntEQ (Cast SInt (Loc 0)) (SInt 1))','(Cast Bool (Loc 0))')
                .replace('(Bits64 1 0 0 0 0 0 0 0)','(Bits64 2 0 0 0 0 0 0 0)')),
            ('trapping-expression',original.replace('(NonAssoc (Bits64 1 0 0 0 0 0 0 0))',
                '(ScalarOp Int64_Quo (Bits64 7 0 0 0 0 0 0 0) (Bits64 0 0 0 0 0 0 0 0))'))]
        for name,text in cases:
            (work/(name+'.fm')).write_text(text)
            p=run(name,[worddriver,'pipeline-new',name+'.fm',name+'-after.fm','3'],work)
            check('word-constants/'+name+'/audit',not p.returncode and 'AUDIT 1'in p.stdout,reason=p.stderr)
            if p.returncode:continue
            after=(work/(name+'-after.fm')).read_text()
            if name=='constant-branch':
                ok='(If'not in after and 'SIntEQ'not in after and '(SInt 99)'not in after and '(SInt 42)'in after
            elif name=='noncanonical-Bool':
                ok='(If'in after and '(Cast Bool'in after
            else:ok=after.count('Int64_Quo')==1
            check('word-constants/'+name+'/semantics',ok,reason=after[-1600:])
    report=dict(step='B41.7b',artifact=str(out),results=results,commands=commands,oracle=dict(binary_operations=len(pairs),signed_double_word_constructions=len(words)))
    (out/'results.json').write_text(json.dumps(report,indent=2))
    if env.get('ALDOR_PRIMITIVE_RESULT_FILE'):Path(env['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(json.dumps(report,indent=2))
    totals={k:sum(v[k]for v in results.values())for k in['passed','failed','skipped']}
    print('B41.7b:',totals,'Artifacts:',out,flush=True);return int(totals['failed']!=0)
if __name__=='__main__':raise SystemExit(main())
