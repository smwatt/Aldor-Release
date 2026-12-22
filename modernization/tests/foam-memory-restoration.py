#!/usr/bin/env python3
# foam-memory-restoration.py: Historical aggregate allocation, protected
# aliases and escape regression.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Historical aggregate allocation, protected aliases and escape regression."""
import argparse
import hashlib
import json
import os
from pathlib import Path
from musttail_support import native_profiles
from native_test_toolchain import cc_command, cxx_command
import re
import shlex
import subprocess
import tempfile


def unit(body, locals, extra=False):
    labels = [int(n) for n in re.findall(r'\(Label (\d+)\)', body)]
    helper = '''(Def (Const 1) (Prog 0 0 SInt 0 0 0 0 0
      (DDecl Params (Decl Rec "record" -1 5)) (DDecl Locals) (DFluid) (DEnv 4)
      (Seq (Set (RElt 5 (Par 0) 0) (SInt 42))
           (Return (RElt 5 (Par 0) 0)))))''' if extra else ''
    return f'''(Unit (DFmt
      (DDecl Globals (GDecl Clos "smoke" -1 4 0 Init))
      (DDecl Consts (Decl Prog "smoke" -1 4) {('(Decl Prog "escape" -1 4)' if extra else '')})
      (DDecl LocalEnv) (DDecl Fluids) (DDecl LocalEnv)
      (DDecl Records (Decl SInt "a" -1 4) (Decl SInt "b" -1 4)
                     (Decl SInt "c" -1 4) (Decl SInt "d" -1 4)))
      (DDef (Def (Const 0) (Prog 0 {max(labels)+1 if labels else 0} NOp 0 8192 0 0 0
        (DDecl Params) (DDecl Locals {locals}) (DFluid) (DEnv 4)
        (Seq {body} (Return (Values))))) {helper}
        (Def (Glo 0) (Clos (Env 0) (Const 0)))))'''


def guard(value, expected, label):
    return f'(If (BCall SIntEQ {value} (SInt {expected})) {label}) (BCall Halt (SInt 118)) (Label {label})'


def fixtures():
    record = '(Decl Rec "record" -1 5) (Decl Rec "alias" -1 5)'
    setup = '(Set (Loc 0) (RNew 5)) ' + ''.join(f'(Set (RElt 5 (Loc 0) {i}) (SInt {19+i})) ' for i in range(4))
    for wrapper in ('plain', 'protected', 'nested-casts'):
        value = {'plain':'(Loc 0)', 'protected':'(NonAssoc (Loc 0))',
                 'nested-casts':'(NonAssoc (Cast Rec (NonAssoc (Cast Rec (Loc 0)))))'}[wrapper]
        body = setup + f'(Set (Loc 1) {value}) (Set (RElt 5 (Loc 1) 0) (SInt 42)) '
        body += guard('(RElt 5 (Loc 0) 0)', 42, 0)
        body += '(Set (RElt 5 (Loc 0) 3) (SInt 43)) ' + guard('(RElt 5 (Loc 1) 3)',43,1)
        yield 'record-'+wrapper, unit(body, record), 0, 0
    for wrapper in ('plain','protected'):
        rhs='(Loc 0)' if wrapper=='plain' else '(NonAssoc (Loc 0))'
        body=setup+f'(Set (Loc 0) {rhs}) (Set (Loc 1) {rhs}) (Set (Loc 1) {rhs}) '
        body+='(Set (RElt 5 (Loc 1) 0) (SInt 42)) '
        yield 'repeated-identity-'+wrapper,unit(body+guard('(RElt 5 (Loc 0) 0)',42,0),record),0,0
    body = '(Set (Loc 1) (RNew 5)) ' + ''.join(f'(Set (RElt 5 (Loc 1) {i}) (SInt {19+i})) ' for i in range(4))
    body += '(Set (Loc 0) (NonAssoc (Loc 1))) (Set (RElt 5 (Loc 0) 0) (SInt 42)) '
    yield 'reverse-alias-order', unit(body+guard('(RElt 5 (Loc 1) 0)',42,0),record),0,0
    body = setup+'(Set (RElt 5 (NonAssoc (Loc 0)) 0) (SInt 42)) '
    yield 'protected-record-base',unit(body+guard('(RElt 5 (NonAssoc (Loc 0)) 0)',42,0),record),0,0
    body = '(Set (Loc 0) (NonAssoc (RNew 5))) (Set (RElt 5 (Loc 0) 0) (SInt 42)) '
    yield 'protected-allocation',unit(body+guard('(RElt 5 (Loc 0) 0)',42,0),record),0,0
    body=setup+guard('(RElt 5 (Loc 0) 0)',19,0)
    body+=' (Free (NonAssoc (Cast Ptr (Loc 0))))'
    yield 'protected-free',unit(body,record),0,0
    for protected in (False,True):
        value='(NonAssoc (Loc 0))' if protected else '(Loc 0)'
        body=setup+guard(f'(OCall SInt (Const 1) (Env 0) {value})',42,0)
        body+=guard('(RElt 5 (Loc 0) 0)',42,1)
        yield 'escape-'+str(protected),unit(body,record,True),1,32
    # A reassignable alias must not turn shared mutation into a value copy.
    for wrapper in ('plain','protected'):
        body=''
        for loc in (0,1):
            body+=f'(Set (Loc {loc}) (RNew 5)) '
            body+=''.join(f'(Set (RElt 5 (Loc {loc}) {i}) (SInt {19+loc+i})) ' for i in range(4))
        for loc in (0,1):
            rhs=f'(Loc {loc})'
            if wrapper=='protected':rhs=f'(NonAssoc {rhs})'
            body+=f'(Set (Loc 2) {rhs}) '
        body+='(Set (RElt 5 (Loc 2) 0) (SInt 42)) '
        body+=guard('(RElt 5 (Loc 0) 0)',19,0)+guard('(RElt 5 (Loc 1) 0)',42,1)
        yield 'reassigned-alias-'+wrapper,unit(body,record+' (Decl Rec "reassigned" -1 5)'),2,64
    array='(Decl Arr "array" -1 4) (Decl Arr "alias" -1 4)'
    body='(Set (Loc 0) (ANew Word (SInt 4))) ' + ''.join(f'(Set (AElt Word (SInt {i}) (Loc 0)) (Cast Word (SInt {i}))) ' for i in range(4)) + '(Set (Loc 1) (NonAssoc (Loc 0))) '
    body+='(Set (AElt Word (SInt 2) (NonAssoc (Loc 1))) (Cast Word (SInt 42))) '
    yield 'protected-word-array',unit(body+guard('(Cast SInt (AElt Word (SInt 2) (Loc 0)))',42,0),array),0,0

    # PushEnv aliases denote the same mutable cells just as record aliases do.
    # A copied scalar remap loses String writer cursor updates after inlining:
    # the final NUL then overwrites the digits, and Symbol.new loops forever.
    envs = '(Decl Env "position" -1 5) (Decl Env "alias" -1 5)'
    setup = '(Set (Loc 0) (PushEnv 5 (Env 0))) ' + ''.join(
        f'(Set (EElt 5 (Loc 0) 0 {i}) (SInt {19+i})) ' for i in range(4))
    for wrapper in ('plain', 'protected', 'nested-casts', 'repeated'):
        value = '(Loc 0)' if wrapper == 'plain' else '(NonAssoc (Loc 0))'
        if wrapper == 'nested-casts':
            value = '(NonAssoc (Cast Env (NonAssoc (Cast Env (Loc 0)))))'
        body = setup + f'(Set (Loc 1) {value}) '
        if wrapper == 'repeated':
            body += f'(Set (Loc 0) {value}) (Set (Loc 1) {value}) '
        body += '(Set (EElt 5 (Loc 1) 0 0) (SInt 42)) '
        body += guard('(EElt 5 (Loc 0) 0 0)', 42, 0)
        body += '(Set (EElt 5 (Loc 0) 0 3) (SInt 43)) '
        body += guard('(EElt 5 (Loc 1) 0 3)', 43, 1)
        yield 'environment-'+wrapper, unit(body, envs).replace(
            '(DDecl Records', '(DDecl LocalEnv'), 0, 0
    body = setup + '(Set (Loc 1) (PushEnv 4 (Loc 0))) '
    body += '(Set (Loc 2) (NonAssoc (Loc 1))) '
    body += guard('(EElt 5 (Loc 2) 1 0)', 19, 0)
    yield 'empty-environment-parent-alias', unit(
        body, envs+' (Decl Env "emptyAlias" -1 4)').replace(
            '(DDecl Records', '(DDecl LocalEnv'), 0, 0


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('build_root',type=Path);ap.add_argument('source_root',type=Path)
    a=ap.parse_args();root=a.build_root.resolve();src=a.source_root.resolve()
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out=Path(tempfile.mkdtemp(prefix='memory-restoration-',dir=scratch))
    env=dict(os.environ,ALDORROOT=str(root));results={};commands=[]
    cc=shlex.split(env.get('HOST_CC','cc'));cxx=cxx_command()
    profiles,capability=native_profiles(out)
    def check(name,ok,**detail):results[name]=dict(passed=int(ok),failed=int(not ok),skipped=0,**detail)
    def run(name,argv,work):
        argv=list(map(str,argv))
        try:
            p=subprocess.run(argv,cwd=work,env=env,capture_output=True,text=True,timeout=120)
            rc,so,se=p.returncode,p.stdout,p.stderr
        except (OSError,subprocess.TimeoutExpired) as e:rc,so,se=125,'',str(e)
        (work/(name+'.out')).write_text(so);(work/(name+'.err')).write_text(se)
        commands.append(dict(argv=argv,cwd=str(work),exit=rc))
        return rc,so,se
    driver=out/'optimizer'
    rc,_,_=run('optimizer-build',cxx+['-std=c++20','-I'+str(src/'aldor/src'),'-I'+str(root/'include'),src/'modernization/tests/foam-nonassoc-optimizer.cpp',root/'lib/libascomp.a','-lm','-lz','-o',driver],out)
    check('optimizer-build',rc==0)
    if rc==0:
        for name,text,count,bytes_per_call in fixtures():
            work=out/name;work.mkdir();(work/'input.fm').write_text(text)
            rc,so,_=run('emerg',[driver,'emerg','input.fm','optimized.fm','3'],work)
            check(name+'/audit',rc==0 and 'AUDIT 1' in so)
            if rc:continue
            optimized=(work/'optimized.fm').read_text()
            actual=len(re.findall(r'\((?:RNew|ANew|PushEnv)\b',optimized))
            check(name+'/allocation-sites',actual==count,expected=count,actual=actual)
            for profile,flag in profiles:
                native=work/profile;native.mkdir();(native/'smoke.fm').write_text(optimized)
                rc,_,_=run('generate',[root/'bin/aldor','-Q0',flag,'-Fc','smoke.fm'],native)
                check(name+'/'+profile+'/generate',rc==0)
                if rc:continue
                irc,_,_=run('interpret',[root/'bin/aldor','-Q0',flag,'-Ginterp','smoke.fm'],native)
                check(name+'/'+profile+'/interpreter-values',irc==0)
                code=(native/'smoke.c').read_text();g=re.search(r'extern FiClos (G_\w+_smoke);',code)
                if not g:check(name+'/'+profile+'/entry',False);continue
                (native/'driver.c').write_text(
                    '#include "foam_c.h"\n#include <stdio.h>\n'
                    'static unsigned long calls,bytes;\n'
                    'static double *countedAlloc(unsigned long n,int t){calls++;bytes+=n;return fi0Alloc(n,t); }\n'
                    'static double *countedRecAlloc(unsigned long n,int t){calls++;bytes+=n;return fi0RecAlloc(n,t); }\n'
                    'static FiWord *countedArray(FiSInt n){calls++;bytes+=(unsigned long)n*sizeof(FiWord);return fiArrNew_Word(n); }\n'
                    '#define fi0Alloc countedAlloc\n#define fi0RecAlloc countedRecAlloc\n#define fiArrNew_Word countedArray\n#include "smoke.c"\n'
                    '#undef fi0Alloc\n#undef fi0RecAlloc\n#undef fiArrNew_Word\nextern unsigned long stoBytesAlloc;\n'
                    'int main(void){unsigned long before,delta;int i;fiInitialiseFpu();INIT__0_smoke();calls=bytes=0;before=stoBytesAlloc;'
                    'for(i=0;i<64;i++)((void(*)(FiEnv))'+g[1]+'->prog->fun)('+g[1]+'->env);delta=stoBytesAlloc-before;'
                    'printf("ALLOCATIONS %lu BYTES %lu TOTAL %lu\\n",calls,bytes,delta);return calls!='+str(64*count)+'UL || bytes!='+str(64*bytes_per_call)+'UL;}\n')
                rc,_,_=run('C99',cc+['-std=c99','-pedantic-errors','-O2','-Werror=uninitialized','-I'+str(root/'include'),'-c','driver.c','-o','driver.o'],native)
                check(name+'/'+profile+'/strict-C99',rc==0)
                if rc:continue
                rc,_,_=run('link',cxx+['driver.o',root/'lib/libfoam.a',root/'lib/libfoamlib.a',root/'lib/libaxllib.a','-lm','-o','driver'],native)
                check(name+'/'+profile+'/link',rc==0)
                if rc:continue
                rc,so,_=run('execute',[native/'driver'],native)
                check(name+'/'+profile+'/values-and-allocated-bytes',rc==0 and f'ALLOCATIONS {64*count} BYTES {64*bytes_per_call} TOTAL ' in so,expected_calls=64*count,expected_bytes=64*bytes_per_call,observed=so.strip())
    # A structural identity contributes no emitted instruction to either
    # existing inliner size calculation. It must still retain its operand's
    # full cost and its grouping boundary.
    if driver.is_file():
        for passname in ('summary','inline'):
            costs={}
            for metadata in ('plain','grouped'):
                work=out/('size-'+passname+'-'+metadata);work.mkdir()
                value='(BCall SIntPlus (Loc 0) (Loc 1))'
                if metadata=='grouped':value='(NonAssoc '+value+')'
                body='(Set (Loc 0) (SInt 19)) (Set (Loc 1) (SInt 23)) (Set (Loc 2) '+value+') '+guard('(Loc 2)',42,0)
                (work/'input.fm').write_text(unit(body,'(Decl SInt "a" -1 4) (Decl SInt "b" -1 4) (Decl SInt "result" -1 4)'))
                rc,so,_=run('size',[driver,passname,'input.fm','output.fm','3'],work)
                found=re.findall(r'^PROG_COST (\d+) (\d+)$',so,re.M)
                check('inlining-cost/'+passname+'/'+metadata+'/analysis',rc==0 and bool(found))
                costs[metadata]=found
                if rc==0 and metadata=='grouped':
                    check('inlining-cost/'+passname+'/grouping-preserved','NonAssoc' in (work/'output.fm').read_text())
            check('inlining-cost/'+passname+'/identity-zero-overhead',costs['plain']==costs['grouped'])
    # A protected cast of an immediate nil must retain its constant-export
    # metadata. Losing it forces Record/Partial domains just to import nil.
    provider_source = '''#include "aldor"
import from Machine;
import { PtrNil: () -> Ptr } from Builtin;
ConstantNil: with { nil: %; } == add {
    nil: % == (PtrNil()@Ptr) pretend %;
}
'''
    consumer_source = '''#include "aldor"
#include "aldorio"
#library Provider "provider.ao"
import from Provider, MachineInteger;
p: ConstantNil := nil$ConstantNil;
stdout << (p pretend MachineInteger) << newline;
'''
    character_source = '#include "aldor"\nimport from Machine;\nimport { CharNum: SInt -> Char } from Builtin;\nConstantCharacter: with { zero: %; one: %; getZero: () -> %; getOne: () -> %; } == add {\n    getZero(): % == zero;\n    getOne(): % == one;\n    zero: % == (CharNum((0$MachineInteger) pretend SInt)) pretend %;\n    one: % == (CharNum((1$MachineInteger) pretend SInt)) pretend %;\n}\n'
    character_consumer = '#include "aldor"\n#include "aldorio"\n#library Provider "provider.ao"\nimport from Provider, MachineInteger, ConstantCharacter;\nstdout << (getZero() pretend MachineInteger) << newline;\nstdout << (getOne() pretend MachineInteger) << newline;\n'
    constant_cases=[('nil',provider_source,consumer_source,['nil'],'0\n'),
                    ('characters',character_source,character_consumer,['zero','one'],'0\n1\n')]
    for case,provider_source,consumer_source,constants,expected_output in constant_cases:
        for profile,flag in profiles:
            work=out/('constant-export-'+case+'-'+profile);work.mkdir()
            (work/'provider.as').write_text(provider_source)
            (work/'consumer.as').write_text(consumer_source)
            options=['-Q3',flag,'-laldor']
            rc,_,_=run('provider',[root/'bin/aldor',*options,'-Fao','-Ffm','-Fc','provider.as'],work)
            check(case+'/'+profile+'/constant-export/provider-build',rc==0)
            if rc:continue
            foam=(work/'provider.fm').read_text()
            for constant in constants:
                check(case+'/'+profile+'/constant-export/immediate-'+constant,bool(re.search(r'\(Def\s+\(Const\s+\d+\s+'+constant+r'\)',foam)))
            if case=='nil':
                check(case+'/'+profile+'/constant-export/association-preserved','(NonAssoc ' in foam)
            else:
                check(case+'/'+profile+'/constant-export/literal-conversion-folded','CharNum' not in foam)
            rc,so,_=run('constant-interpreter',[root/'bin/aldor',*options,'-ginterp','consumer.as'],work)
            check(case+'/'+profile+'/constant-export/interpreter-value',rc==0 and so==expected_output,observed=so)
            rc,_,_=run('consumer',[root/'bin/aldor',*options,'-Fc','consumer.as'],work)
            check(case+'/'+profile+'/constant-export/consumer-build',rc==0)
            if rc:continue
            globals=[];ready=True
            for stem in ['provider','consumer']:
                code=(work/(stem+'.c')).read_text()
                g=re.search(r'extern FiClos (G_\w+_'+stem+');',code)
                if not g:ready=False;continue
                globals.append((stem,g[1]))
                rc,_,_=run(stem+'-C99',cc+['-std=c99','-pedantic-errors','-O2','-I'+str(root/'include'),'-c',stem+'.c','-o',stem+'.o'],work)
                check(case+'/'+profile+'/constant-export/'+stem+'-C99',rc==0);ready &= rc==0
            if ready and len(globals)==2:
                driver='#include "foam_c.h"\n'
                for stem,g in globals:driver+=f'extern FiClos {g};extern int INIT__0_{stem}(void);\n'
                driver+='int main(void){fiInitialiseFpu();'
                for stem,g in globals:driver+=f'INIT__0_{stem}();((void(*)(FiEnv)){g}->prog->fun)({g}->env);fiStoForceGC();'
                driver+='return 0;}\n';(work/'driver.c').write_text(driver)
                rc,_,_=run('driver-C99',cc+['-std=c99','-pedantic-errors','-O2','-I'+str(root/'include'),'-c','driver.c','-o','driver.o'],work)
                check(case+'/'+profile+'/constant-export/driver-C99',rc==0)
                if rc==0:
                    rc,_,_=run('constant-link',cxx+['driver.o','provider.o','consumer.o',root/'lib/libaldor.a',root/'lib/libfoam.a','-lm','-o','constant'],work)
                    check(case+'/'+profile+'/constant-export/link',rc==0)
                    if rc==0:
                        rc,so,_=run('constant-execute',[work/'constant'],work)
                        check(case+'/'+profile+'/constant-export/separate-module-value-GC',rc==0 and so==expected_output,observed=so)
    # Allocation restoration changes which library definitions survive inlining.
    # Their lazy symbol metadata is not needed to invoke the existing typed
    # entry, and must not be forced after its type-checking context has ended.
    lazy_driver=out/'lazy-call-generator'
    rc,_,_=run('lazy-generator-build',cxx+['-std=c++20','-I'+str(src/'aldor/src'),'-I'+str(root/'include'),src/'modernization/tests/foam-lazy-call-metadata.cpp',root/'lib/libascomp.a','-lm','-lz','-o',lazy_driver],out)
    check('lazy-call/generator-build',rc==0)
    if rc==0:
        for profile in (('musttail','no-musttail') if capability['status']=='PASS' else ('no-musttail',)):
            for metadata in ('ordinary','lazy'):
                name='lazy-call/'+profile+'/'+metadata
                work=out/(profile+'-'+metadata);work.mkdir()
                rc,so,_=run('generate',[lazy_driver,src/'modernization/tests/sbcl-s2-closures.fm','smoke.c',metadata,profile],work)
                check(name+'/generate',rc==0 and ('MARKED 3' if metadata=='lazy' else 'MARKED 0') in so)
                if rc:continue
                code=(work/'smoke.c').read_text()
                uniform='fiCallUniform3' in code
                check(name+'/static-entry-selection',uniform==(profile=='musttail' and metadata=='ordinary'))
                g=re.search(r'extern FiClos (G_\w+_smoke);',code)
                answer=re.search(r'extern FiSInt (G_\w+_answer);',code)
                if not g or not answer:check(name+'/entry',False);continue
                (work/'driver.c').write_text('#include "foam_c.h"\n#include "smoke.c"\n'
                    'int main(void){int i;fiInitialiseFpu();INIT__0_smoke();'
                    'for(i=0;i<64;i++){'+answer[1]+'=-91;'
                    '((void(*)(FiEnv))'+g[1]+'->prog->fun)('+g[1]+'->env);'
                    'fiStoForceGC();if('+answer[1]+'!=42)return 1;}return 0;}\n')
                rc,_,_=run('C99',cc+['-std=c99','-pedantic-errors','-O2','-I'+str(root/'include'),'-c','driver.c','-o','driver.o'],work)
                check(name+'/strict-C99',rc==0)
                if rc:continue
                rc,_,_=run('link',cxx+['driver.o',root/'lib/libfoam.a',root/'lib/libfoamlib.a',root/'lib/libaxllib.a','-lm','-o','driver'],work)
                check(name+'/link',rc==0)
                if rc==0:
                    rc,_,_=run('execute',[work/'driver'],work)
                    check(name+'/captured-values-indirect-tail-GC',rc==0)
    data=dict(results=results,commands=commands,artifact_dir=str(out),compiler_sha256=hashlib.sha256((root/'bin/aldor').read_bytes()).hexdigest())
    encoded=json.dumps(data,indent=2)+'\n';(out/'results.json').write_text(encoded)
    if env.get('ALDOR_PRIMITIVE_RESULT_FILE'):Path(env['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(encoded)
    if capability['status']=='SKIP':results['native-musttail-availability']=dict(passed=0,failed=0,skipped=1,reason=capability['reason'])
    totals={k:sum(r[k] for r in results.values()) for k in ('passed','failed','skipped')}
    print('Memory restoration: '+str(totals));print('Artifacts:',out)
    return int(totals['failed']!=0)

if __name__=='__main__':raise SystemExit(main())
