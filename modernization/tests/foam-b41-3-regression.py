#!/usr/bin/env python3
# foam-b41-3-regression.py: B41.3 production branch/Select stages, edge
# audits and executed backend controls.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""B41.3 production branch/Select stages, edge audits and executed backend controls."""
import argparse
import importlib.util
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys
import tempfile


def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('build_root',type=Path);ap.add_argument('source_root',type=Path)
    ap.add_argument('--peep-new',action='store_true',help='B41.4: exercise the replacement in direct and normal passes');ap.add_argument('--quick',action='store_true');ap.add_argument('--prefix');a=ap.parse_args()
    root=a.build_root.resolve();src=a.source_root.resolve();tests=src/'modernization/tests'
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out=Path(tempfile.mkdtemp(prefix='B41.3-',dir=scratch))
    env=dict(os.environ,ALDORROOT=str(root),PYTHONDONTWRITEBYTECODE='1');
    if a.peep_new:env['ALDOR_B41_4_PEEP_NEW']='1'
    results={};commands=[];matrix=[]
    def check(name,ok,count=1,reason=''):
        results[name]=dict(passed=count if ok else 0,failed=int(not ok),skipped=0,reason=reason)
        if not ok:print('FAIL '+name,flush=True)
    def run(name,args,work=out):
        args=list(map(str,args))
        if a.peep_new and args[0]==str(root/'bin/aldor'):args[1:1]=['-Qpeep-new']
        try:
            p=subprocess.run(args,cwd=work,env=env,capture_output=True,text=True,timeout=120);rc,so,se=p.returncode,p.stdout,p.stderr
        except (OSError,subprocess.TimeoutExpired)as e:rc,so,se=125,'',repr(e)
        (work/(name+'.out')).write_text(so);(work/(name+'.err')).write_text(se);commands.append(dict(argv=args,cwd=str(work),exit=rc))
        return rc,so,se
    source_profile='-Qno-musttail' if os.getenv('ALDOR_CALLING_CONVENTION')=='legacy' else '-Qmusttail'
    cxx=shlex.split(os.getenv('HOST_CXX','/usr/bin/clang++'));driver=out/'driver'
    rc,_,_=run('build',cxx+['-std=c++20','-DB41_3_CONTROLS','-O2','-I'+str(src/'aldor/src'),'-I'+str(root/'include'),tests/'foam-b41-3.cpp',root/'lib/libascomp.a','-lm','-lz','-o',driver]);check('driver/build',rc==0)
    if rc:return 1
    rc,_,_=run('readers-build',cxx+['-std=c++20','-O2','-I'+str(src/'aldor/src'),'-I'+str(root/'include'),tests/'foam-b41-3-readers.cpp',root/'lib/libascomp.a','-lm','-lz','-o',out/'readers']);check('readers/build',rc==0)
    if rc==0:
        rc,so,_=run('readers',[out/'readers']);m=re.search(r'CONTROL_READERS (\d+) PASS (\d+) FAIL',so)
        check('readers/exhaustive-and-synthetic-widths',rc==0 and m is not None and m[2]=='0',int(m[1])if m else 1)
    f=load('b41_3_fixtures',tests/'foam-b41-3-cases.py');parse=load('reader',tests/'foam-nonassoc-backend-regression.py').read_foam
    def walk(t):
        if isinstance(t,list):
            yield t
            for x in t:yield from walk(x)
    def nodes(t,tag):return [x for x in walk(t)if x[:1]==[tag]]
    def mainbody(t):return nodes(t,'Prog')[0][13]
    def audit_labels(t):
        for p in nodes(t,'Prog'):
            labels={int(x[1])for x in nodes(p[13],'Label')};refs=[]
            for x in walk(p[13]):
                if x[:1]==['If']:refs.append(int(x[2]))
                elif x[:1]==['Goto']:refs.append(int(x[1]))
                elif x[:1]==['Select']:refs.extend(map(int,x[2:]))
            if len(labels)!=len(nodes(p[13],'Label')) or not set(refs)<=labels:return False
        return True
    def execute(name,text,mode,q=3):
        work=out/(name+'-'+mode+'-Q'+str(q));work.mkdir();(work/'input.fm').write_text(text)
        rc,so,se=run('execute',[driver,mode,'input.fm','output.fm',q],work);check(name+'/'+mode+f'/Q{q}/audit',rc==0 and 'AUDIT 1'in so)
        if rc:return None,work
        tree=parse((work/'output.fm').read_text());check(name+'/'+mode+f'/Q{q}/labels',audit_labels(tree))
        return tree,work
    for case in f.structural_cases():
        name=case['name']
        if a.prefix and not name.startswith(a.prefix):continue
        row=dict(case);row.pop('text');observed={};kind=case['kind']
        if case.get('effect') or case.get('flow_only'):
            modes=('flow-old','flow-new')
        elif case.get('pipeline_only'):modes=('pipeline-once-new',)
        else:modes=('fold-peep-old','fold-peep-new','peep-new')
        for mode in modes:
            q=0 if 'once'in mode else 3;t,work=execute(name,case['text'],mode,q)
            if t is None:continue
            b=mainbody(t);n=len(nodes(b,kind));observed[mode]=dict(remaining=n,first=b[1],artifact_dir=str(work))
            if case.get('effect'):
                check(name+'/'+mode+'/evaluate-exactly-once',len(nodes(b,'OCall'))==1)
            elif case.get('flow_only'):
                check(name+'/'+mode+'/invalid-control-fact-refused',n==1)
            elif mode=='fold-peep-new' and case['known']:
                check(name+'/new/branch-consumed',n==case.get('remaining',0))
                if 'target'in case:
                    first=b[1]
                    check(name+'/new/correct-successor',first==(['NOp']if case['target']is None else['Goto',str(case['target'])]))
                folded=parse((work/'output.fm.fold.fm').read_text());remaining=nodes(mainbody(folded),kind)
                check(name+'/fold/evaluation-separate',len(remaining)==1+case.get('remaining',0))
            elif mode=='pipeline-once-new':
                check(name+'/one-round/condition-consumed',n==0)
                assigned=[x[2]for x in nodes(b,'Set')if x[1][:2]==['Glo','1']]
                check(name+'/one-round/dead-successor-removed',assigned==[['SInt',str(case['expected'])]])
            elif mode.endswith('new') and not case.get('known'):
                check(name+'/'+mode+'/unsafe-retained',n==1)
        if case.get('known') and not case.get('pipeline_only'):
            t,work=execute(name,case['text'],'fold-peep-flow-new')
            if t:
                b=mainbody(t);assigned=[x[2]for x in nodes(b,'Set')if x[1][:2]==['Glo','1']]
                check(name+'/cleanup/selected-value',(['SInt','22']in assigned)if case.get('merge')else assigned==[['SInt',str(case['expected'])]])
                check(name+'/cleanup/no-conditional-edges',len(nodes(b,'If'))==case.get('remaining',0) and not nodes(b,'Select'))
                if case.get('adjacent'):check(name+'/cleanup/no-redundant-goto',not nodes(b,'Goto'))
                observed['cleanup']=dict(assignments=assigned,artifact_dir=str(work))
        old=observed.get('fold-peep-old',{}).get('remaining');new=observed.get('fold-peep-new',{}).get('remaining')
        if case.get('effect'):classification='shared correctness repair: condition evaluation preserved'
        elif case.get('flow_only'):classification='shared correctness repair: bounded control facts'
        elif old==0 and new==0:
            classification='correction of historical constant result' if observed['fold-peep-old']['first']!=observed['fold-peep-new']['first'] else 'equivalent control flow'
        elif old is not None and new is not None and old>new:classification='new constant '+kind+' simplification'
        elif case.get('known') and new is not None and new!=case.get('remaining',0):classification='missing optimization'
        elif not case.get('known'):classification='correct safety refusal'
        else:classification='scheduler/cleanup correction'
        row.update(observed=observed,classification=classification);matrix.append(row)
    if not a.prefix:
        # Symbolic Word works for Bool controls; width-dependent Select refuses.
        for name,text,kind,want in [('bool',f.branch('(Bool 1)'),'If',0),('bits1',f.branch('(Cast Bool (Bits1 0))'),'If',0),('select',f.select('(Cast SInt '+f.bits(64,1)+')'),'Select',1)]:
            t,_=execute('unknown-'+name,text,'peep-new-unknown');check('unknown/'+name,t is not None and len(nodes(mainbody(t),kind))==want)
        # Full production pipelines; Q0 deliberately does not enable optimizers.
        for name,expr,truth in f.conditions():
            for q in (0,1,3):
                t,_=execute('pipeline-'+name,f.branch(expr),'pipeline-new',q)
                if t:
                    count=len(nodes(mainbody(t),'If'))
                    # B41.4 can prove a finite literal's reflexive comparison without
                    # evaluating arbitrary floating arithmetic under no-ffold.
                    finite_reflexive=a.peep_new and name=='float-1'
                    want=1 if q==0 or(q==1 and name.startswith('float-')and not finite_reflexive)else 0
                    check('pipeline/'+name+f'/Q{q}/condition-coverage',count==want)
    if not a.prefix:
        text=f.unit('(If (Bool 1) 0) (BCall Int8_Add (Bits8 1) (Bits8 2)) (Label 0)',1)
        work=out/'unsupported';work.mkdir();(work/'input.fm').write_text(text)
        rc,so,se=run('reject',[driver,'pipeline-new','input.fm','output.fm','3'],work)
        # B41.7b removes this invalid descriptor: rejection may precede preflight.
        rejected=('Int8_Add' in so+se or 'This is not a Foam operator.' in so+se)
        check('invalid-selector/rejected-before-optimization',
              rc==1 and rejected and 'Program fault' not in so+se
              and not (work/'output.fm').exists())
    if not a.quick and not a.prefix:
        target=out/'backend-results.json';env['ALDOR_PRIMITIVE_RESULT_FILE']=str(target)
        rc,_,_=run('backends',[sys.executable,tests/'foam-b41-0-regression.py',root,src,'--case','control-flow','--cfold-new']+(['--peep-new']if a.peep_new else[]));check('backends/runner',rc==0)
        if target.exists():results.update({'backends/'+n:r for n,r in json.loads(target.read_text())['results'].items()})
        # Exception behavior is backend-specific and must be preserved, not
        # masked to force identical floating-point behavior.
        for case,text,error in [('strict-fp',f.strict_fixture(),None),
                                ('strict-fp-modern',f.strict_fixture(),None),
                                ('division-trap',f.unit('(If (Cast Bool (BCall Int32_Quo '+f.bits(32,1)+' '+f.bits(32,0)+')) 0) (Label 0) (Set (Glo 1) (SInt 42))',1),'FOAM-DIVISION-BY-ZERO')]:
            for q in (0,3):
                work=out/(case+'-Q'+str(q));work.mkdir();(work/'smoke.fm').write_text(text)
                flags=[f'-Q{q}','-Qcfold-new','-Qcfold','-Qffold',
                       '-Qscalar-emit' if case=='strict-fp-modern' else '-Qno-scalar-emit']
                rc,_,_=run(case+'-ao',[root/'bin/aldor',*flags,'-Fao','smoke.fm'],work);check(case+f'/Q{q}/AO29',rc==0)
                if rc:continue
                rc,so,se=run('interpreter',[root/'bin/aldor',*flags,'-laxllib','-Ginterp','smoke.ao'],work)
                check(case+f'/Q{q}/interpreter',rc==0 if error is None else rc not in (0,125) and error in so+se)
                for label,cc,profile in [('Clang21',['/usr/bin/clang'],source_profile),('GCC14',['/opt/local/bin/gcc-mp-14'],'-Qno-musttail')]:
                    rc,_,_=run(label+'-generate',[root/'bin/aldor',*flags,profile,'-Fc=generated.c','smoke.ao'],work);check(case+f'/Q{q}/'+label+'-generate',rc==0)
                    if rc:continue
                    code=(work/'generated.c').read_text();entry=re.search(r'extern FiClos (G_\w+_smoke);',code)
                    if not entry:check(case+f'/Q{q}/'+label+'-entry',False);continue
                    (work/'driver.c').write_text('#include "generated.c"\nint main(void){FiBool ok=0;FiWord exn=0;fiInitialiseFpu();INIT__0_smoke();fiVoidBlock(ok,exn,((void(*)(FiEnv))'+entry[1]+'->prog->fun)('+entry[1]+'->env));if(!ok){fiUnhandledException(exn);return 1;}return 0;}\n')
                    rc,_,_=run(label+'-compile',cc+['-std=c99','-pedantic-errors','-O2','-I'+str(root/'include'),'-c','driver.c','-o','driver.o'],work)
                    if rc==0:rc,_,_=run(label+'-link',cxx+['driver.o',root/'lib/libaxllib.a',root/'lib/libfoam.a',root/'lib/libfoamlib.a','-lm','-o','native'],work)
                    check(case+f'/Q{q}/'+label+'-build',rc==0)
                    if rc==0:
                        rc,so,se=run(label+'-execute',[work/'native'],work);check(case+f'/Q{q}/'+label+'-execute',rc==0 if error is None else rc not in (0,125) and error in so+se)
                for label,target,ext,runtime in [('SBCL','common','lsp','foam_l.lsp'),('Guile','scheme','scm','foam_s.scm')]:
                    rc,_,_=run(label+'-generate',[root/'bin/aldor',*flags,'-S'+target,'-Flsp=generated.'+ext,'smoke.ao'],work);check(case+f'/Q{q}/'+label+'-generate',rc==0)
                    if rc:continue
                    for mode in ('source','compiled'):
                        if label=='SBCL':
                            loadcode='(load (compile-file "generated.lsp"))'if mode=='compiled'else'(load "generated.lsp")'
                            call='(|CCall| |G-smoke|)'
                            if case=='strict-fp-modern':execute=call+' (format t "CONTROL-VALUE-PASS~%")'
                            elif error is None:execute='(handler-case (progn '+call+' (error "EXPECTED-INVALID-MISSING")) (floating-point-invalid-operation () (format t "CONTROL-ERROR-PASS~%")))'
                            else:execute='(handler-case (progn '+call+' (error "EXPECTED-DIVISION-MISSING")) (error (e) (if (search '+json.dumps(error)+' (princ-to-string e)) (format t "CONTROL-ERROR-PASS~%") (error e))))'
                            script='(load '+json.dumps(str(root/'lib'/runtime))+')\n'+loadcode+'\n(in-package "FOAM-USER")\n'+execute+'\n';argv=['sbcl','--noinform','--no-userinit','--no-sysinit','--script','driver.lsp']
                        else:
                            loadcode='(load-compiled (compile-file "generated.scm" #:env (current-module) #:output-file "generated.go"))'if mode=='compiled'else'(load "generated.scm")'
                            call='(|CCall| |G-smoke|)'
                            execute=call+'\n(display "CONTROL-VALUE-PASS\\n")'if error is None else '(catch #t (lambda () '+call+' (error "EXPECTED-DIVISION-MISSING")) (lambda (key . args) (if (string-contains (format #f "~s" args) '+json.dumps(error)+') (display "CONTROL-ERROR-PASS\\n") (apply throw key args))))'
                            script='(use-modules (system base compile))\n(load '+json.dumps(str(root/'lib'/runtime))+')\n'+loadcode+'\n'+execute+'\n';argv=['guile','--no-auto-compile','-s','driver.scm']
                        (work/('driver.'+ext)).write_text(script);rc,so,se=run(label+'-'+mode,argv,work)
                        sentinel='CONTROL-VALUE-PASS'if (label=='Guile'and error is None) or case=='strict-fp-modern' else'CONTROL-ERROR-PASS'
                        check(case+f'/Q{q}/'+label+'-'+mode,rc==0 and sentinel in so)
    from collections import Counter
    report=dict(step='B41.3',results=results,commands=commands,differential=matrix,classifications=dict(Counter(x['classification']for x in matrix)),artifact_dir=str(out))
    encoded=json.dumps(report,indent=2)+'\n';(out/'results.json').write_text(encoded)
    if os.getenv('ALDOR_PRIMITIVE_RESULT_FILE'):Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(encoded)
    total={k:sum(x.get(k,0)for x in results.values())for k in ('passed','failed','skipped')}
    print(json.dumps(total));print(json.dumps(report['classifications']));print('Artifacts: '+str(out));return int(total['failed']!=0)

if __name__=='__main__':raise SystemExit(main())
