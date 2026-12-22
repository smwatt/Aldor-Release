#!/usr/bin/env python3
# foam-b41-4-regression.py: B41.4 production peepholes: independently
# asserted structure and execution.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""B41.4 production peepholes: independently asserted structure and execution."""
from native_test_toolchain import native_c_compilers
import argparse
import importlib.util
import json
import os
from pathlib import Path
import re
import shlex
import struct
import subprocess
import sys
import tempfile


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('build_root',type=Path);ap.add_argument('source_root',type=Path);ap.add_argument('--quick',action='store_true');ap.add_argument('--prefix');a=ap.parse_args()
    root=a.build_root.resolve();src=a.source_root.resolve();tests=src/'modernization/tests'
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out=Path(tempfile.mkdtemp(prefix='B41.4 space-',dir=scratch))
    env=dict(os.environ,ALDORROOT=str(root),PYTHONDONTWRITEBYTECODE='1');results={};commands=[];matrix=[];cached={};known_reference_failures={}
    def check(name,ok,count=1,reason=''):
        results[name]=dict(passed=count if ok else 0,failed=int(not ok),skipped=0,reason=reason)
        if not ok:print('FAIL '+name+': '+reason,flush=True)
    def run(name,argv,work=out):
        argv=list(map(str,argv))
        key=tuple(argv[1:])+(str(work),)
        if key in cached:return cached[key]
        try:
            p=subprocess.run(argv,cwd=work,env=env,capture_output=True,text=True,timeout=180);rc,so,se=p.returncode,p.stdout,p.stderr
        except (OSError,subprocess.TimeoutExpired)as e:rc,so,se=125,'',repr(e)
        (work/(name+'.out')).write_text(so);(work/(name+'.err')).write_text(se);commands.append(dict(argv=argv,cwd=str(work),exit=rc));return rc,so,se
    cc=shlex.split(os.getenv('HOST_CXX','/usr/bin/clang++'));driver=out/'driver'
    rc,_,_=run('build',cc+['-std=c++20','-O2','-DB41_4_NEW','-I'+str(src/'aldor/src'),'-I'+str(root/'include'),tests/'foam-b41-4.cpp',root/'lib/libascomp.a','-lm','-lz','-o',driver]);check('driver/build',rc==0)
    if rc:return 1
    rc,so,se=run('options',[driver,'options','unused','unused','3','64','1']);check('options/selection-and-default',rc==0 and 'OPTIONS 1'in so)
    f=load('b414cases',tests/'foam-b41-4-cases.py');reader=load('foamreader',tests/'foam-nonassoc-backend-regression.py').read_foam
    def normalize(x):
        if not isinstance(x,list):return x
        if x and x[0]in ('Glo','Loc','Par','Const','Env'):return x[:2]
        if x and x[0]in ('SFlo','DFlo'):return [x[0],struct.pack('f'if x[0]=='SFlo'else'd',float(re.sub('[sSdD]', 'e', x[1]))).hex()]
        return [normalize(y)for y in x]
    def walk(x):
        if isinstance(x,list):
            yield x
            for y in x:yield from walk(y)
    def result_node(x,statement=False):
        p=next(y for y in walk(x)if y[:1]==['Prog'])
        if statement:return p[13][1]
        s=next(y for y in walk(p[13])if y[:1]==['Set']);r=s[2];return r[2]if r[:1]==['MFmt']else r
    selected=[c for c in list(f.cases())+list(f.control_cases())if not a.prefix or c['name'].startswith(a.prefix)]
    for c in selected:
        work=out/c['name'];work.mkdir();(work/'input.fm').write_text(c['text'])
    def batch(jobs,label):
        commands_for_jobs=[]
        for c,mode,again in jobs:
            work=out/c['name'];argv=[mode,str(work/('pnew.fm'if again else'input.fm')),str(work/('again.fm'if again else mode+'.fm')),'3','64','1'];commands_for_jobs.append((argv,work))
        file=out/(label+'.jobs');file.write_text(''.join(' '.join(json.dumps(arg,ensure_ascii=False) for arg in cmd)+'\n'for cmd,work in commands_for_jobs))
        rc,so,se=run(label,[driver,'batch',file]);chunks={int(m[1]):(int(m[3]),m[2],se)for m in re.finditer(r'CASE_BEGIN (\d+)\n(.*?)CASE_END \1 (\d+)\n',so,re.S)}
        for i,(argv,work)in enumerate(commands_for_jobs):
            code,stdout,stderr=chunks.get(i,(125,'','missing batch result: '+se));cached[tuple([argv[0],Path(argv[1]).name,Path(argv[2]).name,*argv[3:]])+(str(work),)]=(code,stdout,stderr)
            stem='again'if label=='repeat'else argv[0];(work/(stem+'.out')).write_text(stdout);(work/(stem+'.err')).write_text(stderr)
            commands.append(dict(argv=[str(driver),*argv],cwd=str(work),exit=code,batch=label))
    batch([(c,mode,False)for c in selected for mode in ('old','pnew')],'initial')
    batch([(c,'pnew',True)for c in selected if (out/c['name']/'pnew.fm').exists()],'repeat')
    max_root=0
    oracle_cases=[];integer_oracles=[]
    for c in selected:
        name=c['name']
        if a.prefix and not name.startswith(a.prefix):continue
        work=out/name;expected=normalize(reader(c['expected']));observed={}
        for mode in ('old','pnew'):
            rc,so,se=run(mode,[driver,mode,'input.fm',mode+'.fm','3','64','1'],work);check(name+'/'+mode+'/audit',rc==0 and 'AUDIT 1'in so,reason=se[-300:]if rc else'')
            if rc:continue
            ast=normalize(reader((work/(mode+'.fm')).read_text()));observed[mode]=result_node(ast,c.get('statement',False))
            if mode=='pnew':
                check(name+'/new/expected-structure',observed[mode]==expected,reason=''if observed[mode]==expected else repr(observed[mode])+' != '+repr(expected))
                m=re.search(r'STATS (\d+) (\d+) (\d+)',so);max_root=max(max_root,int(m[3])if m else 0)
                rc,so,se=run('again',[driver,'pnew','pnew.fm','again.fm','3','64','1'],work);check(name+'/new/second-audit',rc==0 and 'AUDIT 1'in so)
                if rc==0:check(name+'/new/idempotent',normalize(reader((work/'again.fm').read_text()))==ast)
        old,new=observed.get('old'),observed.get('pnew');
        if name.startswith(('Bits1-','Bits2-','Bits4-')) and c.get('family')=='logical':oracle_cases.append((c,new))
        if '-negative-fixed-'in name:integer_oracles.append((c,new))
        source=normalize(reader(c['expr']))if 'expr'in c else result_node(normalize(reader(c['text'])),True)
        if old==new:kind='equivalent optimization'if new!=source else'correct safety refusal'if c.get('reason')else'equivalent retained form'
        elif new==source:kind='correct safety refusal/correction'
        elif any(t.startswith('Bits')for t in c.get('tags',[]))or'Int16_'in c.get('expr',''):kind='new modern-scalar optimization'
        else:kind='corrected or equivalent legacy optimization'
        matrix.append(dict(name=name,family=c.get('family','control'),input=c.get('expr',source),expected=c['expected'],observed=observed,classification=kind,reason=c.get('reason','')))
    check('traversal/root-rewrite-bound',max_root<8)
    # Unknown representation facts decline numeric literal bridges, not Bool.
    if not a.prefix:
        for expr,tags,want in [('(BCall BIntToSInt (BInt 7))',['SInt'],True),('(BCall SIntToBInt (SInt 7))',['BInt'],True),('(BCall BIntTimes (Glo 2) (BInt 8))',['BInt-shift'],True)]:
            name='unknown-'+tags[0];work=out/name;work.mkdir();(work/'input.fm').write_text(f.unit(expr,['BInt']if tags==['BInt-shift']else tags,[('BInt','x','(BInt 7)')]if tags==['BInt-shift']else()))
            rc,so,se=run('execute',[driver,'pnew','input.fm','output.fm','3','0','1'],work);check(name+'/audit',rc==0 and 'AUDIT 1'in so)
            if rc==0:check(name+'/refuse',result_node(normalize(reader((work/'output.fm').read_text())))==normalize(reader(expr)))
    # Independent exact bitstring oracle: enumerate every value and operand pair.
    def bit_eval(node,values):
        tag=node[0]
        if tag=='Glo':return values[int(node[1])]
        if tag.startswith('Bits'):return sum(int(b)<<(8*i)for i,b in enumerate(node[1:]))
        if tag=='BCall':
            family,op=node[1].split('_');w=int(family[4:]);mask=(1<<w)-1;args=[bit_eval(v,values)for v in node[2:]];a=args[0];b=args[1]if len(args)>1 else 0
            result={'Not':lambda:~a,'And':lambda:a&b,'Or':lambda:a|b,'Xor':lambda:a^b,'AndNot':lambda:a&~b,'OrNot':lambda:a|~b,'Nand':lambda:~(a&b),'Nor':lambda:~(a|b),'Xnor':lambda:~(a^b)}[op]()
            return result&mask
        raise ValueError(node)
    for c,new in oracle_cases:
        width=int(c['name'].split('-')[0][4:]);original=reader(c['expr']);count=0;ok=True
        for x in range(1<<width):
            for y in range(1<<width):
                values={2:x,3:y};ok &= bit_eval(original,values)==bit_eval(new,values);count+=1
        check(c['name']+'/exhaustive-pairs',ok,count)
    # Independent Python signed arithmetic, including both checked results.
    def integer_eval(node,value):
        if node[0]=='Glo':return value
        if node[0].startswith('Bits'):return sum(int(x)<<(8*i)for i,x in enumerate(node[1:]))
        if node[0]=='BCall':
            m=re.fullmatch(r'Int(16|32|64|128)_(Add|Sub)(Sat|Chk)?',node[1]);w=int(m[1]);mask=(1<<w)-1;minimum=-(1<<(w-1));maximum=(1<<(w-1))-1
            def signed(x):return x-(1<<w)if x&(1<<(w-1))else x
            a,b=[signed(integer_eval(x,value))for x in node[2:]];result=a+b if m[2]=='Add'else a-b
            if m[3]=='Sat':return max(minimum,min(maximum,result))&mask
            if m[3]=='Chk':
                valid=minimum<=result<=maximum
                return(result&mask if valid else 0,int(valid))
            return result&mask
        raise ValueError(node)
    for c,new in integer_oracles:
        width=int(re.match(r'Int(\d+)',c['name'])[1]);mask=(1<<width)-1;minimum=1<<(width-1);original=reader(c['expr'])
        values=range(1<<width)if width==16 else[0,1,6,7,8,minimum-1,minimum,minimum+1,mask-6,mask]
        ok=True;count=0
        for x in values:ok &= integer_eval(original,x)==integer_eval(new,x);count+=1
        check(c['name']+'/independent-signed-oracle',ok,count)
    if not a.prefix:
        # The actual production pipeline selects each folder/peephole pair independently.
        fixture=next(c for c in selected if c['name']=='SInt-Plus-1-0')
        for mode in ('pipeline-old','pipeline-cfnew','pipeline-pnew','pipeline-cfnew-pnew'):
            work=out/('schedule-'+mode);work.mkdir();(work/'input.fm').write_text(fixture['text'])
            rc,so,se=run('pipeline',[driver,mode,'input.fm','output.fm','3','64','1'],work)
            check('schedule/'+mode,rc==0 and 'AUDIT 1'in so and ('ENTER peep-new'in so)==('pnew'in mode) and ('ENTER cfold-new'in so)==('cfnew'in mode),reason=se[-300:])
        # Dedicated printer regression executes generated C, not string matching alone.
        printer=out/'printer';rc,_,_=run('printer-build',cc+['-std=c++20','-O2','-I'+str(src/'aldor/src'),'-I'+str(root/'include'),tests/'foam-b41-4-printer.cpp',root/'lib/libascomp.a','-lm','-lz','-o',printer]);check('printer/build',rc==0)
        if rc==0:
            rc,so,se=run('printer',[printer]);expressions=[e for e in so.splitlines()if e.strip()];check('printer/five-expressions',rc==0 and len(expressions)==5)
            if len(expressions)==5:
                source='\n'.join('static int f%d(int x){return %s;}'%(i,e.strip().rstrip(';'))for i,e in enumerate(expressions))+'\nint main(void){return !(f0(7)==7 && f1(7)==7 && f2(0)==7 && f3(7)==-6 && f4(7)==8);}\n'
                (out/'printer-check.c').write_text(source)
                for compiler, label, _ in native_c_compilers():
                    rc,_,_=run(label+'-printer-build',[*compiler,'-std=c99','-pedantic-errors','-Wall','-Werror','-O2','printer-check.c','-o',label+'-printer']);check('printer/'+label+'/build',rc==0)
                    if rc==0:
                        rc,_,_=run(label+'-printer-execute',[out/(label+'-printer')]);check('printer/'+label+'/values',rc==0,5)
        # Shared proof caching must keep deeply nested trapping operands intact.
        for n in (16,64,256):
            work=out/('totality-'+str(n));work.mkdir();(work/'input.fm').write_text(f.totality_stress(n))
            rc,so,se=run('stress',[driver,'pnew','input.fm','output.fm','3','64','1'],work);check('proof-cache/'+str(n)+'/audit',rc==0 and 'AUDIT 1'in so)
            if rc==0:
                before=normalize(reader((work/'input.fm').read_text()));after=normalize(reader((work/'output.fm').read_text()));check('proof-cache/'+str(n)+'/traps-retained',before==after)
                facts=re.search(r'TOTAL_FACTS (\d+) (\d+)',so);check('proof-cache/'+str(n)+'/linear-queries',facts is not None and int(facts[1])<12*n)
    if not a.quick and not a.prefix:
        expected = {'peep-semantic/Q3/interpreter'}
        expected.update('peep-semantic/Q3/' + name + '-execute'
                        for _, name, _ in native_c_compilers())
        for folder in (False,True):
            for peep in (False,True):
                name='backends-'+str(int(folder))+str(int(peep));target=out/(name+'.json');env['ALDOR_PRIMITIVE_RESULT_FILE']=str(target)
                flags=['--historical-profile']+(['--cfold-new']if folder else[])+(['--peep-new']if peep else[])
                rc,_,_=run(name,[sys.executable,tests/'foam-b41-0-regression.py',root,src,'--case','peep-semantic',*flags])
                data=json.loads(target.read_text())['results']if target.exists()else{}
                failures={k:v for k,v in data.items()if v['failed']}
                reference=not peep and set(failures)==expected
                check(name+'/runner',rc==0 if peep else reference,reason='historical noncanonical-Bool double-negation defect, separate reference evidence'if reference else'')
                if reference:known_reference_failures[name]=failures
                results.update({name+'/'+k:v for k,v in data.items()if not reference or not v['failed']})
        # Do not leak a nested runner's result destination to the parent.
        env.pop('ALDOR_PRIMITIVE_RESULT_FILE',None)
    from collections import Counter
    report=dict(step='B41.4',results=results,commands=commands,differential=matrix,known_reference_failures=known_reference_failures,classifications=dict(Counter(x['classification']for x in matrix)),max_root_rewrites=max_root,artifact_dir=str(out))
    encoded=json.dumps(report,indent=2)+'\n';(out/'results.json').write_text(encoded)
    if os.getenv('ALDOR_PRIMITIVE_RESULT_FILE'):Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(encoded)
    totals={k:sum(r[k]for r in results.values())for k in ('passed','failed','skipped')};print(json.dumps(totals));print(json.dumps(report['classifications']));print('Artifacts: '+str(out));return int(totals['failed']!=0)

if __name__=='__main__':raise SystemExit(main())
