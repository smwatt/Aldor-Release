#!/usr/bin/env python3
# foam-b41-2-regression.py: B41.2: actual old/new constant-folder
# computation and structural differential.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""B41.2: actual old/new constant-folder computation and structural differential."""
import argparse
import collections
import importlib.util
import json
import math
import os
from pathlib import Path
import re
import resource
import shlex
import struct
import subprocess
import sys
import tempfile
import time


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('build_root',type=Path);ap.add_argument('source_root',type=Path)
    ap.add_argument('--prefix');ap.add_argument('--quick',action='store_true')
    a=ap.parse_args();root=a.build_root.resolve();src=a.source_root.resolve();tests=src/'modernization/tests'
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out=Path(tempfile.mkdtemp(prefix='B41.2-',dir=scratch))
    env=dict(os.environ,ALDORROOT=str(root),PYTHONDONTWRITEBYTECODE='1')
    results={};commands=[];matrix=[]
    def check(name,ok,count=1,reason=''):
        results[name]=dict(passed=count if ok else 0,failed=int(not ok),skipped=0,reason=reason)
        if not ok:print('FAIL '+name,flush=True)
    def run(name,args,work=out):
        args=list(map(str,args));before=resource.getrusage(resource.RUSAGE_CHILDREN);tick=time.monotonic()
        try:
            r=subprocess.run(args,cwd=work,env=env,capture_output=True,text=True,timeout=180);rc,so,se=r.returncode,r.stdout,r.stderr
        except (OSError,subprocess.TimeoutExpired)as e:rc,so,se=125,'',repr(e)
        after=resource.getrusage(resource.RUSAGE_CHILDREN)
        (work/(name+'.out')).write_text(so);(work/(name+'.err')).write_text(se)
        commands.append(dict(name=name,argv=args,cwd=str(work),returncode=rc,cpu=after.ru_utime+after.ru_stime-before.ru_utime-before.ru_stime,wall=time.monotonic()-tick))
        return rc,so,se
    cxx=shlex.split(os.getenv('HOST_CXX','/usr/bin/clang++'));driver=out/'folder'
    rc,_,_=run('driver-build',cxx+['-std=c++20','-O2','-I'+str(src/'aldor/src'),'-I'+str(root/'include'),tests/'foam-b41-2.cpp',root/'lib/libascomp.a','-lm','-lz','-o',driver]);check('driver/build',rc==0)
    if rc:return 1
    rc,_,_=run('literal-build',cxx+['-std=c++20','-O2','-I'+str(src/'aldor/src'),'-I'+str(root/'include'),tests/'foam-b41-2-literal.cpp',root/'lib/libascomp.a','-lm','-lz','-o',out/'literal'])
    check('literal/build',rc==0)
    if rc==0:
        rc,so,_=run('literal',[out/'literal']);m=re.search(r'TOTAL (\d+) (\d+)',so)
        check('literal/exact-roundtrips',rc==0 and m is not None and m[2]=='0',int(m[1])if m else 1)
    fixtures=load('b41_2_cases',tests/'foam-b41-2-cases.py');parser=load('foam_reader',tests/'foam-nonassoc-backend-regression.py').read_foam
    def walk(tree):
        if isinstance(tree,list):
            yield tree
            for t in tree:yield from walk(t)
    def rhs(text):
        matches=[n[2]for n in walk(parser(text))if n and n[0]=='Set'and (n[1][:2]==['Glo','1']or n[1][:1]==['Values'])]
        if len(matches)!=1:raise ValueError('one assignment expected, found '+str(len(matches)))
        n=matches[0]
        return n[2]if n[:1]==['MFmt']else n
    def values(node):
        if not isinstance(node,list)or not node:return None
        tag=node[0]
        if tag=='Values':
            rs=[values(n)for n in node[1:]]
            return [v[0]for v in rs]if all(r is not None and len(r)==1 for r in rs)else None
        if tag.startswith('Bits')or re.fullmatch(r'Int(?:8|16|32|64|128)',tag):
            return [[tag,sum(int(v)<<(8*i)for i,v in enumerate(node[1:]))]]
        if tag in ('SInt','HInt','Byte','Char','Bool','BInt'):return [[tag,int(node[1])]]
        if tag in ('SFlo','DFlo'):return [[tag,float(node[1].replace('s','e'))]]
        if tag=='Nil':return [['Nil',0]]
        return None
    def equal(actual,expected):
        if actual is None or expected is None or len(actual)!=len(expected):return False
        for (ta,va),(te,ve)in zip(actual,expected):
            if ta!=te:return False
            if ta in ('SFlo','DFlo'):
                if struct.pack('>f'if ta=='SFlo'else'>d',va)!=struct.pack('>f'if ta=='SFlo'else'>d',ve):return False
            elif va!=ve:return False
        return True
    all_cases=list(fixtures.historical(src))+list(fixtures.modern())+list(fixtures.float_oracle_cases(load('float_oracle',tests/'flo128-addsub-oracle.py')))
    bit_batches=collections.defaultdict(list)
    for c in all_cases:
        if re.match(r'bits[124]-',c['name']) and (not a.prefix or c['name'].startswith(a.prefix)):
            bit_batches[c['name'].split('-')[0]].append(c)
    for label,cases in bit_batches.items():
        work=out/(label+'-exhaustive');work.mkdir();(work/'input.fm').write_text(fixtures.batch(cases));outputs={}
        for mode in ('new','old'):
            rc,so,_=run(mode,[driver,mode,'input.fm',mode+'.fm'],work);check(label+'/'+mode+'-batch-audit',rc==0 and 'AUDIT 1'in so)
            if rc==0:
                outputs[mode]={int(n[1][1]):dict(tree=n[2],values=values(n[2]))for n in walk(parser((work/(mode+'.fm')).read_text()))if n[:1]==['Set']and n[1][:1]==['Glo']}
        for i,c in enumerate(cases,1):
            new=outputs.get('new',{}).get(i);old=outputs.get('old',{}).get(i)
            check(c['name']+'/folded-and-value',new is not None and equal(new['values'],c['expected']))
            matrix.append(dict(c,observed=dict(new=new,old=old),artifacts=str(work),global_index=i,classification='new optimization'if new and equal(new['values'],c['expected'])else'unresolved discrepancy'))
    for case in all_cases:
        name=case['name']
        if re.match(r'bits[124]-',name):continue
        if a.prefix and not name.startswith(a.prefix):continue
        work=out/name;work.mkdir();text=fixtures.unit(case['expr'],case['tags']);(work/'input.fm').write_text(text)
        row=dict(case,artifacts=str(work));outputs={}
        modes=['new']+(['old']if case.get('run_old',True)else[])
        for mode in modes:
            rc,so,se=run(mode,[driver,mode,'input.fm',mode+'.fm'],work)
            check(name+'/'+mode+'-audit',rc==0 and 'AUDIT 1'in so)
            if rc:outputs[mode]=None;continue
            raw=(work/(mode+'.fm')).read_text()
            try:tree=rhs(raw);actual=values(tree)
            except (ValueError,IndexError)as e:check(name+'/'+mode+'-parse',False,reason=str(e));outputs[mode]=None;continue
            outputs[mode]=dict(tree=tree,values=actual)
        new=outputs.get('new');old=outputs.get('old');row['observed']=outputs
        if new is None:row['classification']='unresolved discrepancy';matrix.append(row);continue
        folded=new['values']is not None
        if case['want_fold']:
            check(name+'/folded',folded)
            if case.get('expected')is not None:check(name+'/semantic-value',equal(new['values'],case['expected']))
        elif case.get('context_refusal')or not case.get('historical_active',True):
            check(name+'/retained',not folded)
        else:check(name+'/safe-refusal',not folded)
        if case.get('expected')is not None and folded and not equal(new['values'],case['expected']):classification='unresolved discrepancy'
        elif old and folded and old['values']is not None:
            classification='semantically equivalent'if equal(new['values'],old['values'])else'deliberate correction'
        elif folded:classification='new optimization'
        elif case.get('context_refusal')or not case['want_fold']:
            classification='correct refusal'if old and old['values']is not None or not case.get('run_old',True)else'explicitly retained'
        else:classification='missing optimization'
        row['classification']=classification;matrix.append(row)
    # Configuration and phase boundary assertions use the same production driver.
    if not a.prefix:
        work=out/'phase-boundaries';work.mkdir();(work/'input.fm').write_text(fixtures.unit('(BCall SIntPlus (SInt 2) (SInt 4))',['SInt']))
        rc,so,_=run('options',[driver,'options','input.fm','options.fm'],work);check('selection/default-all-Q-order',rc==0 and 'OPTIONS 1'in so)
        for mode in ('pipeline-old','pipeline-new','unknown'):
            rc,so,_=run(mode,[driver,mode,'input.fm',mode+'.fm'],work);check('selection/'+mode,rc==0)
            if mode.startswith('pipeline'):check('selection/'+mode+'-observer',('ENTER cfold-new'in so)==(mode=='pipeline-new'))
            if mode=='unknown'and rc==0:check('unknown/SInt-preserved',values(rhs((work/(mode+'.fm')).read_text()))is None)
        for truth in (0,1):
            work=out/f'condition-{truth}';work.mkdir();cond=f'(Cast Bool (BCall Int32_EQ {fixtures.bits(32,5)} {fixtures.bits(32,5 if truth else 6)}))'
            text=fixtures.unit('(SInt 42)',['SInt']).replace('(Seq (Set','(Seq (If '+cond+' 0) (Label 0) (Set',1).replace('(Prog 0 0 NOp','(Prog 0 1 NOp',1);(work/'input.fm').write_text(text)
            rc,so,_=run('new',[driver,'new','input.fm','new.fm'],work);check('condition/'+str(truth)+'/audit',rc==0)
            if rc==0:
                tree=parser((work/'new.fm').read_text());ifs=[n for n in walk(tree)if n[:1]==['If']]
                check('condition/'+str(truth)+'/typed-not-CFG-rewritten',len(ifs)==1 and values(ifs[0][1])==[['Bool',truth]])
    if not a.prefix:
        # Reference parser switch accounting; live registry cross-check executed below.
        historic=[c for c in all_cases if c.get('source','').startswith('of_cfold.cpp')]
        check('inventory/historical-164-cases',len(historic)==164)
        check('inventory/historical-112-active',sum(c['historical_active'] for c in historic)==112)
        for mode in ('no-float','float-only'):
            for family,expression,tag in [('integer','(BCall SIntPlus (SInt 2) (SInt 4))','SInt'),('float','(BCall DFloPlus (DFlo 2.0) (DFlo 4.0))','DFlo')]:
                work=out/(mode+'-'+family);work.mkdir();(work/'input.fm').write_text(fixtures.unit(expression,[tag]))
                rc,_,_=run('new',[driver,mode,'input.fm','new.fm'],work)
                check('flags/'+mode+'/'+family,rc==0 and (values(rhs((work/'new.fm').read_text())) is not None)==((mode=='no-float')==(family=='integer')))
        for label,expr,tag in [('effectful','(BCall SIntPlus (OCall SInt (Const 1) (Env 0)) (SInt 0))','SInt'),
                               ('trap','(BCall SIntQuo (SInt 1) (SInt 0))','SInt')]:
            text=fixtures.unit(expr,[tag])
            if label=='effectful':
                text=text.replace('(Decl Prog "smoke" -1 4)','(Decl Prog "smoke" -1 4) (Decl Prog "effect" -1 4)')
                text=text.replace('(Def (Glo 0)', '(Def (Const 1) (Prog 0 0 SInt 4 256 0 0 0 (DDecl Params) (DDecl Locals) (DFluid) (DEnv 4) (Seq (Return (SInt 3))))) (Def (Glo 0)')
            work=out/label;work.mkdir();(work/'input.fm').write_text(text)
            rc,_,_=run('new',[driver,'new','input.fm','new.fm'],work);check('safety/'+label,rc==0 and values(rhs((work/'new.fm').read_text())) is None)
        for typ in ('Nil','Char','Bool','Byte','HInt','SInt','BInt','SFlo','DFlo','Word','Clos','Ptr','Rec','Arr','TR'):
            work=out/('raw-size-'+typ);work.mkdir();(work/'input.fm').write_text(fixtures.unit('(BCall RawRepSize (BCall Type'+typ+'))',['SInt']))
            rc,_,_=run('new',[driver,'new','input.fm','new.fm'],work)
            check('layout-query/'+typ,rc==0 and rhs((work/'new.fm').read_text())==['BCall','SizeOf'+typ])
        for index in (0,1,2):
            work=out/('select-'+str(index));work.mkdir();text=fixtures.unit('(SInt 42)',['SInt'])
            text=text.replace('(Seq (Set',f'(Seq (Select (Cast SInt {fixtures.bits(64,index)}) 0 1 2) (Label 0) (Label 1) (Label 2) (Set',1).replace('(Prog 0 0 NOp','(Prog 0 3 NOp',1)
            (work/'input.fm').write_text(text);rc,_,_=run('new',[driver,'new','input.fm','new.fm'],work)
            selects=[n for n in walk(parser((work/'new.fm').read_text())) if n[:1]==['Select']]if rc==0 else []
            check('select/'+str(index)+'/typed-not-CFG-rewritten',len(selects)==1 and values(selects[0][1])==[['SInt',index]])
    # Backend controls use the established fixtures/measurement apparatus.
    if not a.quick and not a.prefix:
        for case in ('bool-word','small-bits','transport','folder-numeric','negative-execution','separate-source'):
            target=out/(case+'-backend-results.json');old_env=env.get('ALDOR_PRIMITIVE_RESULT_FILE');env['ALDOR_PRIMITIVE_RESULT_FILE']=str(target)
            rc,_,_=run('backends-'+case,[sys.executable,tests/'foam-b41-0-regression.py',root,src,'--case',case,'--cfold-new'])
            check('backends/'+case+'/runner',rc==0)
            if target.exists():
                for n,r in json.loads(target.read_text())['results'].items():results['backends/'+case+'/'+n]=r
            if old_env is None:env.pop('ALDOR_PRIMITIVE_RESULT_FILE',None)
            else:env['ALDOR_PRIMITIVE_RESULT_FILE']=old_env
    report=dict(step='B41.2',results=results,commands=commands,differential=matrix,classification_counts=dict(collections.Counter(r['classification']for r in matrix)),artifact_dir=str(out))
    text=json.dumps(report,indent=2)+'\n';(out/'results.json').write_text(text)
    if os.getenv('ALDOR_PRIMITIVE_RESULT_FILE'):Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(text)
    total={k:sum(r[k]for r in results.values())for k in ('passed','failed','skipped')}
    print(json.dumps(total));print(json.dumps(report['classification_counts']));print('Artifacts: '+str(out));return int(total['failed']!=0)

if __name__=='__main__':raise SystemExit(main())
