#!/usr/bin/env python3
# foam-b41-6d-regression.py: B41.6d — real Aldor bindings, separate
# AO/archive imports and MiniBigInt.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""B41.6d — real Aldor bindings, separate AO/archive imports and MiniBigInt.

The descriptor dumper supplies the operation inventory. This runner never
implements primitive arithmetic; Python integers independently generate the
MiniBigInt expected answers. Historical Machine and runtime policies are controls.
"""
import argparse, importlib.util, json, os, re, shlex, shutil, subprocess, sys, tempfile
from pathlib import Path
from scalar_annotations import REGISTRY_SIZE, LEGACY_REGISTRY_SIZE
from native_test_toolchain import source_calling_flag

sys.dont_write_bytecode=True


def load(name, path):
    spec=importlib.util.spec_from_file_location(name,path)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('build_root',type=Path);ap.add_argument('source_root',type=Path)
    ap.add_argument('--quick',action='store_true')
    a=ap.parse_args();root=a.build_root.resolve();src=a.source_root.resolve()
    tests=src/'modernization/tests';fixtures=tests/'machine-new'
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out=Path(tempfile.mkdtemp(prefix='B41.6d-',dir=scratch))
    env=dict(os.environ,ALDORROOT=str(root),PYTHONDONTWRITEBYTECODE='1')
    results={};commands=[];coverage=[]
    cc=shlex.split(env.get('HOST_CC','/usr/bin/clang'))
    cxx=shlex.split(env.get('HOST_CXX','/usr/bin/clang++'))
    cflags=shlex.split(env.get('B416D_CFLAGS',''))
    call = source_calling_flag()
    def check(name,ok,count=1,reason=''):
        results[name]=dict(passed=count if ok else 0,failed=int(not ok),skipped=0,reason=reason)
        if not ok: print('FAIL '+name+': '+reason,flush=True)
    def run(name,cmd,work=out):
        cmd=list(map(str,cmd))
        try:
            p=subprocess.run(cmd,cwd=work,env=env,capture_output=True,text=True,timeout=300)
            rc,so,se=p.returncode,p.stdout,p.stderr
        except (OSError,subprocess.TimeoutExpired) as e:rc,so,se=125,'',repr(e)
        (work/(name+'.out')).write_text(so);(work/(name+'.err')).write_text(se)
        commands.append(dict(name=name,argv=cmd,cwd=str(work),exit=rc));return rc,so,se
    def compile(work,stem,opts):
        rc,so,se=run(stem+'-compile',[root/'bin/aldor',call,'-laxllib','-Fao','-Fc','-Ffm',*opts,stem+'.as'],work)
        check(work.name+'/'+stem+'/compile',rc==0,reason=(so+se)[-1000:] if rc else '')
        return rc==0
    def native(work,name,files):
        rc,_,se=run(name+'-link',cc+['-std=c99','-O2',*cflags,'-I'+str(root/'include'),*files,
            '-L'+str(root/'lib'),'-laxllib','-lfoam','-lm','-o',name],work)
        check(work.name+'/'+name+'/link',rc==0,reason=se[-1200:] if rc else '')
        if rc:return
        rc,so,se=run(name+'-execute',[work/name],work)
        m=re.search(r'(\d+) .*checks passed',so)
        check(work.name+'/'+name+'/execute',rc==0,int(m[1]) if m and rc==0 else 1,se[-1200:] if rc else '')
    rc,_,_=run('metadata-build',cxx+['-std=c++20','-O2','-I'+str(src/'aldor/src'),'-I'+str(root/'include'),
        tests/'foam-b41-6d.cpp',root/'lib/libascomp.a','-lm','-lz','-o',out/'metadata'])
    check('metadata/build',rc==0)
    if rc==0:
        rc,so,_=run('metadata',[out/'metadata']);check('metadata/invariants',rc==0,int(so)if so.strip().isdigit()else 1)
    # Live inventory: valid narrow types remain;40 invalid arithmetic descriptors were removed.
    rc,_,_=run('registry-build',cxx+['-std=c++20','-O2','-I'+str(src/'aldor/src'),'-I'+str(root/'include'),
        tests/'foam-primitive-registry.cpp',root/'lib/libascomp.a','-lm','-lz','-o',out/'registry'])
    check('registry/build',rc==0)
    rows=[]
    if rc==0:
        rc,so,_=run('registry',[out/'registry']);check('registry/execute',rc==0)
        rows=[json.loads(l)for l in so.splitlines() if l.startswith('{')]
        check('registry/selectors',len(rows)==LEGACY_REGISTRY_SIZE+REGISTRY_SIZE)
    api=(src/'lib/axllib/src/machine-new.as').read_text()
    declarations={n.replace('__','_'):s for n,s in re.findall(r'^    (\w+): ([^;\n]+);',api,re.M)if '->'in s}
    scalar=[r for r in rows if r['namespace']=='scalar']
    check('inventory/admitted-exposure',all(r['name']in declarations for r in scalar if any(v=='implemented'for v in r['backends'].values())))
    # Construct callers from the actual declarations; no duplicate signature list.
    allcalls='#include "axllib"\n#library New "machine-new.ao"\nimport from New;\nimport from MachineNew;\nimport MachineNewScalarOperations from Builtin;\nimport MachineNewReferenceOperations from Builtin;\nimport MachineNewHostOperations from Builtin;\n'
    callable_names=[]
    canonical_names={r['name']for r in rows}
    for n,s in declarations.items():
        canonical=n.replace('IntW','Int64').replace('NatW','Nat64').replace('FloW','Flo64')
        if canonical not in canonical_names:continue
        if n.startswith(('Arr_','Het_','Gar_')):continue
        s=s.replace('$MachineNew','');arg,ret=s.split(' -> ')
        args=[x.strip()for x in arg.strip('()').split(',')if x.strip()]
        if any(':'in x or x=='Type'for x in args):continue
        allcalls+='check%d(%s): %s == %s(%s);\n'%(len(callable_names),', '.join('a%d: %s'%(i,t)for i,t in enumerate(args)),ret,n.replace('_','__'),','.join('a%d'%i for i in range(len(args))))
        callable_names.append(n)
    for row in rows:
        if True:
            coverage.append(dict(row,aldor=declarations.get(row['name']),binding='Builtin descriptor',
                status='exposed, execution not inferred'if row['name']in declarations else ('unsupported/incomplete'if row['namespace']=='scalar'else'compatibility-boundary or historical operation deliberately omitted'),
                caller_generated=row['name']in callable_names))
    for q in (0,3):
        work=out/('Q'+str(q));work.mkdir()
        opts=['-Q'+str(q),'-Qcfold-new','-Qpeep-new']+(['-Qinline-all','-Qscalar-emit']if q==3 else[])
        # Historical statement builtins can emit their instruction directly and
        # return no expression. Binding validation must preserve that path.
        historical_work=work/'historical';historical_work.mkdir()
        for historical in ('basic','axlcat','dfloat','sfloat'):
            if historical=='dfloat' and q==0:
                continue # This bootstrap source requires its prescribed Q3 policy.
            historical_opts=(['-Mno-ALDOR_E_GenImpNoRep'] if historical=='dfloat'
                             else [] if historical=='sfloat' else ['-laxllib'])
            rc,so,se=run('historical-'+historical+'-compile',[root/'bin/aldor',call,
                '-I'+str(src/'lib/axllib/src'),*historical_opts,
                '-Q'+str(3 if historical=='sfloat' else q),
                '-Qinline-all','-Wcheck','-Qno-del-assert','-Qinline-limit:18',
                '-Fao','-Ffm','-Fc',src/('lib/axllib/src/'+historical+'.as')],historical_work)
            check(work.name+'/historical-'+historical+'/compile',rc==0,
                  reason=(so+se)[-1200:] if rc else '')
        # Pre-Machine standalone bootstrap declarations are an explicit legacy
        # interface, not an unrelated domain accidentally named like a scalar.
        for standalone in ('triv1','triv4'):
            shutil.copyfile(src/('lib/axllib/test/'+standalone+'.as'),historical_work/(standalone+'.as'))
            if not compile(historical_work,standalone,opts):continue
            code=(historical_work/(standalone+'.c')).read_text()
            correct=bool(re.search(r'static FiPtr CF\d+_string\(',code))
            if standalone=='triv4':correct=correct and bool(re.search(r'static FiSInt CF\d+_integer\(',code))
            check(work.name+'/'+standalone+'/legacy-ABI',correct)
            init=re.search(r'\b(INIT__0_'+standalone+r')\(void\)',code)
            closure=re.search(r'extern FiClos (G_\w+_'+standalone+r');',code)
            check(work.name+'/'+standalone+'/initializer',bool(init and closure))
            if not(init and closure):continue
            driver=standalone+'-driver'
            (historical_work/(driver+'.c')).write_text('#include "'+standalone+'.c"\n'
                'int main(void){fiInitialiseFpu();'+init[1]+'();'
                '((void(*)(FiEnv))'+closure[1]+'->prog->fun)('+closure[1]+'->env);return 0;}\n')
            rc,_,se=run(driver+'-link',cc+['-std=c99','-O2',*cflags,
                '-I'+str(root/'include'),driver+'.c','-L'+str(root/'lib'),
                '-laxllib','-lfoam','-lm','-o',driver],historical_work)
            check(work.name+'/'+standalone+'/C99-link',rc==0,reason=se[-1200:]if rc else'')
            if rc:continue
            rc,so,se=run(driver+'-execute',[historical_work/driver],historical_work)
            check(work.name+'/'+standalone+'/execution',rc==0 and so.strip()=='42 Skidoo',reason=(so+se)[-1200:]if rc or so.strip()!='42 Skidoo'else'')
        shutil.copyfile(src/'lib/axllib/src/machine-new.as',work/'machine-new.as')
        if not compile(work,'machine-new',opts):continue
        shutil.copyfile(fixtures/'legacy-sfloat.as',work/'legacy-sfloat.as')
        if compile(work,'legacy-sfloat',opts):
            (work/'legacy-sfloat-driver.c').write_text('#include "legacy-sfloat.c"\n'
                '#include <assert.h>\n#include <stdio.h>\nint main(void){fiInitialiseFpu();'
                'float x=b416dLegacySFlo();assert(x>3.1f&&x<3.2f);'
                'puts("1 legacy SingleFloat checks passed");return 0;}\n')
            native(work,'legacy-sfloat-driver',['legacy-sfloat-driver.c','historical/sfloat.c'])
        for stem in ('aggregates','scalars','mini-core','mini-bigint','mini-client','selftest'):
            shutil.copyfile(fixtures/(stem+'.as'),work/(stem+'.as'))
        successful={stem:compile(work,stem,opts)for stem in ('aggregates','scalars','mini-core','mini-bigint','mini-client','selftest')}
        if successful['aggregates']:
            (work/'aggregate-driver.c').write_text('#include "aggregates.c"\n#include <assert.h>\n#include <stdio.h>\nint main(void){fiInitialiseFpu();assert(b416dArr(42)==42);assert(b416dHet(42)==42);assert(b416dGar(21)==42);assert(b416dPair(42)==42);assert(b416dMixed(1,42,15)==15);assert(b416dMixed(0,42,15)==0);assert(b416dGarMixed(1,15)==15);assert(b416dGarMixed(0,15)==0);assert(b416dGarCross(21,1,15)==42);assert(b416dGarCross(21,0,15)==0);assert(b416dGetGar(b416dUnboxOnly(b416dGarBox(42)))==42);puts("11 aggregate checks passed");return 0;}\n')
            native(work,'aggregate-driver',['aggregate-driver.c','machine-new.c'])
            fm=(work/'aggregates.fm').read_text()
            for tag in ('ANew','AElt','RRFmt','RRNew','RRElt','TRNew','TRElt','IRElt','Pair_New'):
                check(work.name+'/structure/'+tag,tag in fm or q==3)
        if successful['scalars']:
            shutil.copyfile(fixtures/'scalars-driver.c',work/'scalars-driver.c')
            native(work,'scalars-driver',['scalars-driver.c','machine-new.c'])
        if successful['mini-bigint'] and successful['mini-client']:
            oracle=load('b416d_oracle',fixtures/'oracle.py');counts=oracle.generate(work)
            (work/'oracle-counts.json').write_text(json.dumps(counts,indent=2))
            native(work,'mini-driver',['mini-driver.c','mini-client.c','mini-bigint.c','mini-core.c'])
            text=(work/'mini-bigint.fm').read_text()+(work/'mini-core.fm').read_text()
            for tag in ('Bits64_AddCarry','Bits64_SubBorrow','BoxGar','UnboxGar','TRNew'):
                check(work.name+'/mini-structure/'+tag,tag in text)
            check(work.name+'/mini-no-bigint-primitives',not re.search(r'BCall (BInt|bigInt)',text))
            if q==3:
                reader=load('b416d_reader',tests/'foam-nonassoc-backend-regression.py')
                def walk(x):
                    if isinstance(x,list):
                        yield x
                        for y in x:yield from walk(y)
                tree=reader.read_foam((work/'mini-client.fm').read_text())
                for label in ('b416dDigits','b416dRaw'):
                    bodies=[d[2][-1]for d in walk(tree) if len(d)==3 and d[0]=='Def' and isinstance(d[1],list)
                            and len(d[1])>2 and d[1][0]=='Const' and d[1][2]==label
                            and isinstance(d[2],list) and d[2][0]=='Prog']
                    forbidden={'CCall','OCall','PCall','ANew','TRNew','RRNew','RNew','Clos','PushEnv'}
                    check('abstraction/'+label+'/no-dispatch-or-allocation',len(bodies)==1 and
                          not any(n and n[0]in forbidden for n in walk(bodies[0])))
                shutil.copyfile(fixtures/'abstraction-driver.c',work/'abstraction-driver.c')
                native(work,'abstraction-driver',['abstraction-driver.c','mini-client.c','mini-bigint.c','mini-core.c'])

        if successful['selftest']:
            rc,so,se=run('selftest-interpreter',[root/'bin/aldor',call,'-laxllib',*opts,'-Ginterp','selftest.as'],work)
            check(work.name+'/selftest/interpreter',rc==0,reason=se[-1500:] if rc else '')
        if q==0:
            (work/'bindings.as').write_text(allcalls)
            if compile(work,'bindings',opts):
                fm=' '.join((work/'bindings.fm').read_text().split())
                # W names are selector aliases; actual nodes carry the canonical names.
                names={r['name']for r in rows}
                expected=[n if n in names else n.replace('IntW','Int64').replace('NatW','Nat64').replace('FloW','Flo64') for n in callable_names]
                reader=load('b416d_binding_reader',tests/'foam-nonassoc-backend-regression.py')
                def nodes(x):
                    if isinstance(x,list):
                        yield x
                        for y in x:yield from nodes(y)
                tree=reader.read_foam((work/'bindings.fm').read_text())
                bodies={d[1][2]:d[2][-1] for d in nodes(tree) if len(d)==3 and d[0]=='Def'
                        and isinstance(d[1],list) and len(d[1])>2 and d[1][0]=='Const'
                        and isinstance(d[2],list) and d[2][0]=='Prog'}
                proofs=[]
                for i,(spelling,canonical) in enumerate(zip(callable_names,expected)):
                    body=bodies.get('check'+str(i),[])
                    direct=any(n and n[0]=='BCall' and n[1]==canonical for n in nodes(body))
                    # Scalar emission deliberately lowers legacy BoolNot. Its
                    # Bool -> Bits1 cast tests the full logical payload for
                    # zero; it is not ordinary bitstring truncation.
                    modern_not=['Cast','Bool',['BCall','Bits1_Not',
                                ['Cast','Bits1',['Par','0','a0']]]]
                    lowered_not=canonical=='BoolNot' and any(n==modern_not for n in nodes(body))
                    proofs.append(dict(aldor=spelling,canonical=canonical,
                        correct=direct or lowered_not,
                        lowered_modern=lowered_not))
                (work/'binding-proof.json').write_text(json.dumps(proofs,indent=2))
                check('bindings/structural-coverage',all(p['correct']for p in proofs),len(proofs))
                rc,_,se=run('bindings-c',cc+['-std=c99','-O2',*cflags,'-I'+str(root/'include'),'-c','bindings.c','-o','bindings.o'],work)
                check('bindings/C99',rc==0,reason=se[-1500:] if rc else '')
        if q==3 and successful['aggregates']:
            legacy=work/'legacy-optimizers';legacy.mkdir()
            for file in ('aggregates.as','machine-new.ao','machine-new.c','aggregate-driver.c'):
                shutil.copyfile(work/file,legacy/file)
            if compile(legacy,'aggregates',['-Q3','-Qinline-all']):
                native(legacy,'aggregate-driver',['aggregate-driver.c','machine-new.c'])
        if q==3:
            # Packed results have their own ABI. A semantic Word context must
            # not inject boxing into the existing raw floating result path.
            shutil.copyfile(src/'lib/axllib/test/packdefs.as',work/'packdefs.as')
            for packed in ('pack1','pack2'):
                shutil.copyfile(src/('lib/axllib/test/'+packed+'.as'),work/(packed+'.as'))
                if not compile(work,packed,opts):continue
                code=(work/(packed+'.c')).read_text()
                init=re.search(r'\b(INIT__0_'+packed+r')\(void\)',code)
                closure=re.search(r'extern FiClos (G_\w+_'+packed+r');',code)
                check(packed+'/initializer',bool(init and closure))
                if not(init and closure):continue
                driver=packed+'-driver'
                (work/(driver+'.c')).write_text('#include "'+packed+'.c"\n'
                    'int main(void){fiInitialiseFpu();'+init[1]+'();'
                    '((void(*)(FiEnv))'+closure[1]+'->prog->fun)('+closure[1]+'->env);return 0;}\n')
                rc,_,se=run(driver+'-link',cc+['-std=c99','-O2',*cflags,
                    '-I'+str(root/'include'),driver+'.c','-L'+str(root/'lib'),
                    '-laxllib','-lfoam','-lm','-o',driver],work)
                check(packed+'/C99-link',rc==0,reason=se[-1200:]if rc else'')
                if rc:continue
                rc,so,se=run(driver+'-execute',[work/driver],work)
                try:correct=rc==0 and float(so.strip())==6.7200000000000006
                except ValueError:correct=False
                check(packed+'/raw-floating-result',correct,reason=(so+se)[-1200:]if not correct else'')
            # Build a private AxlLib derivative, preserving the supplied root.
            overlay=work/'archive';overlay.mkdir()
            for ext in ('a','al'):shutil.copyfile(root/('lib/libaxllib.'+ext),overlay/('libaxllib.'+ext))
            rc,_,_=run('archive-module-object',cc+['-std=c99','-O2',*cflags,'-I'+str(root/'include'),'-c','machine-new.c','-o','machine-new.o'],work)
            check('archive/module-object',rc==0)
            rc,_,_=run('archive-AO',[root/'bin/uniar','r',overlay/'libaxllib.al','machine-new.ao'],work)
            check('archive/AO-insert',rc==0)
            rc,_,_=run('archive-native',['ar','r',overlay/'libaxllib.a','machine-new.o'],work)
            check('archive/native-insert',rc==0)
            (work/'archive-client.as').write_text('#include "axllib"\nimport from MachineNew;\nexport {archiveDouble: NatW -> NatW;} to Foreign C;\narchiveDouble(a:NatW):NatW == a+a;\n')
            rc,so,se=run('archive-client-compile',[root/'bin/aldor','-Y'+str(overlay),'-laxllib',call,'-Q0','-Fao','-Fc','-Ffm','archive-client.as'],work)
            check('archive/client-compile',rc==0,reason=(so+se)[-1200:] if rc else '')
            if rc==0:
                (work/'archive-driver.c').write_text('#include "archive-client.c"\n#include <assert.h>\n#include <stdio.h>\nint main(void){fiInitialiseFpu();assert(archiveDouble(21)==42);puts("1 archive checks passed");return 0;}\n')
                native(work,'archive-driver',['-L'+str(overlay),'archive-driver.c'])
        # Deliberately wrong signatures and non-static structural immediates.
        negatives={
          'wrong-logical': 'import {Nat64__Add: (Nat64,Nat64)->Int64;} from Builtin; bad(a:Nat64):Int64==Nat64__Add(a,a);',
          'wrong-arity': 'import {Nat64__Add: Nat64->Nat64;} from Builtin; bad(a:Nat64):Nat64==Nat64__Add(a);',
          'wrong-bool-result': 'import {Bits32__EQ:(Bits32,Bits32)->Bool;} from Builtin; bad(a:Bits32):Bool==Bits32__EQ(a,a);',
          'unsupported': 'import {Int1__Add:(Int1,Int1)->Int1;} from Builtin; bad(a:Int1):Int1==Int1__Add(a,a);',
          'bad-extent-type': 'import {Arr__New:(T:Type,n:IntW)->Arr;} from Builtin; bad(n:IntW):Arr==Arr__New(NatW,n);',
          'bad-element-type': 'import {Arr__Elt:(T:Type,a:Arr,i:NatW)->IntW;} from Builtin; bad(a:Arr,i:NatW):IntW==Arr__Elt(NatW,a,i);',
          'dynamic-field': 'import MachineNewHetOperations from Builtin; bad(a:Het,f:Word,i:NatW):NatW==Het__Elt(NatW,a,f,i);',
          'wrong-owner': 'Fake:with{Int32:Type;}==add{Int32:Type==add;} import from Fake; import {Int32__Add:(Int32,Int32)->Int32;} from Builtin; bad(a:Int32):Int32==Int32__Add(a,a);',
          'wrong-historical-owner': 'Fake:with{Arr:Type;}==add{Arr:Type==add;} import {Arr__Dispose:Arr$Fake->();} from Builtin; bad(a:Arr$Fake):()==Arr__Dispose(a);',
          'digit-index': '#library MiniCore "mini-core.ao"\nimport from MiniCore;bad(i:Index):Digit==i;',
        }
        for name,body in negatives.items():
            p=work/(name+'.as');prefix=('#include "axllib"\n' if name=='digit-index' else
                '#include "axllib"\n#library New "machine-new.ao"\nimport from New;\n')
            if name!='wrong-owner':prefix+='import from MachineNew;\n'
            p.write_text(prefix+body+'\n')
            rc,so,se=run(name,[root/'bin/aldor',call,'-laxllib','-Q0','-Ffm',p.name],work)
            rejected=rc!=0 and ('Error)'in so+se or 'error'in(so+se).lower())
            if name=='digit-index':rejected=rejected and 'Index'in so+se and 'Digit'in so+se and 'newer than'not in so+se and 'Required interface missing'not in so+se and 'No meaning for identifier'not in so+se
            check(work.name+'/reject/'+name,rejected)
    (out/'coverage.json').write_text(json.dumps(coverage,indent=2))
    payload=dict(step='B41.6d',artifact=str(out),root=str(root),commands=commands,results=results,
        counts={k:sum(x[k]for x in results.values())for k in ('passed','failed','skipped')})
    (out/'results.json').write_text(json.dumps(payload,indent=2))
    if env.get('ALDOR_PRIMITIVE_RESULT_FILE'):Path(env['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(json.dumps(payload,indent=2))
    print('B41.6d '+str(payload['counts'])+' artifacts '+str(out),flush=True)
    return bool(payload['counts']['failed'])

if __name__=='__main__':sys.exit(main())
