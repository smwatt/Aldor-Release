#!/usr/bin/env python3
# foam-interpreter-result-format.py: D094M: assert result destinations,
# including scalar-tagged MFmt calls.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""D094M: assert result destinations, including scalar-tagged MFmt calls."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import struct
import sys
import tempfile


def fixture(types, values, tag, *, tuple_call=True, nested=False, identity=False, tail=False, external=False):
    """Keep the D094L zero-pair witness independent of Aldor library lowering."""
    count = len(types)
    def decl(t, name):
        return f'(Decl {t} "{name}" -1 4)'
    def literal(t, value):
        return f'({t} {int(value == "true") if t == "Bool" else value})'
    def equal(t, index, value):
        loc = f'(Loc {index})'
        if t == 'DFlo': return f'(BCall DFloEQ {loc} (DFlo {value}))'
        if t == 'Bool': return f'(BCall BoolNot {loc})'
        return f'(BCall SIntEQ (Cast SInt {loc}) (SInt {value}))'
    formats = ' '.join(decl(t, str(i)) for i, t in enumerate(types))
    locals_ = '(Decl Clos "callee" -1 4) ' + ' '.join(decl(t, str(i)) for i, t in enumerate(types))
    assignments = []
    for i, t in enumerate(types, 1):
        sentinel = '99.5' if t == 'DFlo' else 'true' if t == 'Bool' else str(100+i)
        assignments.append(f'(Set (Loc {i}) {literal(t, sentinel)})')
    arg = '(CCall Word (Clos (Env 0) (Const 3)) (Word 7))' if nested else ''
    call = f'(CCall {tag} (Loc 0) {arg})'
    if identity: call = f'(NonAssoc {call})'
    if tuple_call:
        operation = f'(Set (Values {" ".join(f"(Loc {i})" for i in range(1,count+1))}) (MFmt 5 {call}))'
    elif count:
        operation = f'(Set (Loc 1) {call})'
    else:
        operation = call
    checks = []
    for i, (t, v) in enumerate(zip(types, values), 1):
        checks += [f'(If {equal(t, i, v)} {i-1})', '(Return (Word 0))', f'(Label {i-1})']
    params = '(Decl Word "seed" -1 4)' if nested else ''
    results = ' '.join('(Par 0)' if nested and i == 0 else literal(t,v)
                       for i,(t,v) in enumerate(zip(types,values)))
    result = f'(Values {results})' if tuple_call else literal(types[0],values[0]) if count else '(Values)'
    ret_type = 'NOp' if tuple_call or not count else types[0]
    ret_fmt = 5 if tuple_call else 0
    forward = ''
    if tail:
        forward = f'''(Def (Const 4) (Prog 0 0 NOp 5 0 0 0 0 (DDecl Params)
         (DDecl Locals {" ".join(decl(t, str(i)) for i,t in enumerate(types))}) (DFluid) (DEnv 4)
         (Seq (Set (Values {" ".join(f"(Loc {i})" for i in range(count))}) (MFmt 5 (CCall {tag} (Clos (Env 0) (Const 2)))))
          (Return (Values {" ".join(f"(Loc {i})" for i in range(count))})))))'''
    target = 4 if tail else 2
    probe_params = '(Decl Clos "external" -1 4)' if external else ''
    target_expr = '(Par 0)' if external else f'(Clos (Env 0) (Const {target}))'
    return f'''(Unit (DFmt
      (DDecl Globals (GDecl Clos "smoke" -1 4 0 Init))
      (DDecl Consts {" ".join(decl('Prog',n) for n in ['smoke','probe','producer','scalar'] + (['forward'] if tail else []))})
      (DDecl LocalEnv) (DDecl Fluids) (DDecl LocalEnv)
      (DDecl Multis {formats}))
     (DDef
      (Def (Const 0) (Prog 0 1 NOp 0 0 0 0 0 (DDecl Params) (DDecl Locals) (DFluid) (DEnv 4)
       (Seq SMOKE_BODY (Return (Values)))))
      (Def (Const 1) (Prog 0 {count} Word 4 0 0 0 0 (DDecl Params {probe_params})
       (DDecl Locals {locals_}) (DFluid) (DEnv 4)
       (Seq (Set (Loc 0) {target_expr})
        {" ".join(assignments)} {operation} {" ".join(checks)} (Return (Word 1)))))
      (Def (Const 2) (Prog 0 0 {ret_type} {ret_fmt} 0 0 0 0 (DDecl Params {params})
       (DDecl Locals) (DFluid) (DEnv 4) (Seq (Return {result}))))
      (Def (Const 3) (Prog 0 0 Word 4 0 0 0 0 (DDecl Params (Decl Word "x" -1 4))
       (DDecl Locals) (DFluid) (DEnv 4) (Seq (Return (Par 0)))))
      {forward} (Def (Glo 0) (Clos (Env 0) (Const 0)))))\n'''


def stack_fixture(sizes):
    """Keep frame capacity, multi-segment unwinding and cache reuse observable."""
    def decl(name):
        return f'(Decl Word "{name}" -1 4)'
    formats = ['(DDecl LocalEnv '+decl('probeGuard')+')']
    producers = []
    for index, (locals_count, lexical_count) in enumerate(sizes):
        formats.append('(DDecl LocalEnv '+' '.join(decl('lex'+str(i)) for i in range(lexical_count))+')')
        locations = [('(Loc 0)',7), (f'(Loc {locals_count-1})',42)]
        if lexical_count:
            locations += [('(Lex 0 0)',9), (f'(Lex 0 {lexical_count-1})',13)]
        initialize = ' '.join(f'(Set {location} (Word {value}))' for location,value in locations)
        verify = ' '.join(f'(If (BCall SIntEQ (Cast SInt {location}) (SInt {value})) {i}) '
                          f'(Return (Word 0)) (Label {i})'
                          for i,(location,value) in enumerate(locations))
        producers.append(f'''(Def (Const {index+2})
          (Prog 0 {len(locations)} Word 4 0 0 0 0
            (DDecl Params)
            (DDecl Locals {" ".join(decl('local'+str(i)) for i in range(locals_count))})
            (DFluid) (DEnv {index+5})
            (Seq {initialize} {verify} (Return (Word 1)))))''')
    calls = []
    for index in range(len(sizes)):
        calls.append(f'''(Set (Loc 1) (CCall Word (Clos (Env 0) (Const {index+2}))))
          (If (BCall SIntEQ (Cast SInt (Loc 1)) (SInt 1)) {index*3})
          (Return (Word 0)) (Label {index*3})
          (If (BCall SIntEQ (Cast SInt (Loc 0)) (SInt 99)) {index*3+1})
          (Return (Word 0)) (Label {index*3+1})
          (If (BCall SIntEQ (Cast SInt (Lex 0 0)) (SInt 57)) {index*3+2})
          (Return (Word 0)) (Label {index*3+2})''')
    return f'''(Unit (DFmt
      (DDecl Globals (GDecl Clos "smoke" -1 4 0 Init) (GDecl Clos "stackProbe" -1 4 0 Foam))
      (DDecl Consts {" ".join('(Decl Prog "'+name+'" -1 4)' for name in ['smoke','probe']+['frame'+str(i) for i in range(len(sizes))])})
      (DDecl LocalEnv) (DDecl Fluids) {" ".join(formats)})
      (DDef
        (Def (Const 0) (Prog 0 1 NOp 0 0 0 0 0
          (DDecl Params) (DDecl Locals) (DFluid) (DEnv 4)
          (Seq (Set (Glo 1) (Clos (Env 0) (Const 1))) SMOKE_BODY (Return (Values)))))
        (Def (Const 1) (Prog 0 {3*len(sizes)} Word 4 0 0 0 0
          (DDecl Params) (DDecl Locals {decl('guard')} {decl('result')})
          (DFluid) (DEnv 4)
          (Seq (Set (Loc 0) (Word 99)) (Set (Lex 0 0) (Word 57))
            {" ".join(calls)} (Return (Word 1)))))
        {" ".join(producers)}
        (Def (Glo 0) (Clos (Env 0) (Const 0)))
        (Def (Glo 1) (Cast Clos (Nil))))))\n'''


HOST = r'''#include "axltop.h"
#include "fint.h"
#include "foam_c.h"
#include "archive.h"
#include "store.h"
#include <cstdio>
#include <cstdlib>
#include <string>
#include <vector>
extern String compRootDir;
static FiWord compiledEntry(FiEnv env,FiWord,FiWord,FiWord) {
  auto &words=*(std::vector<FiWord>*)env->level;
  for(size_t i=1;i<words.size();++i) fiThreadState.argBuffer[i-1]=words[i];
  return words.empty()?0:words[0];
}
int main(int argc,char **argv) {
  if(argc<2) return 64;
  osInit(); compRootDir=osGetEnv("ALDORROOT"); compInit();
  std::string root=compRootDir;
  arAddLibraryFile(strCopy((root+"/lib/libaxllib.al").c_str()));
  fintBridgePrepare(); fintFile(FileName::parse(argv[1]));
  FiClos probe=fintBridgeMakeClosure((char*)"probe");
  if(!probe || probe->prog->fun || !probe->prog->fcall) return 2;
  fintBridgeSetActive(1);
  using Entry=FiWord(*)(FiEnv,FiWord,FiWord,FiWord);
  std::vector<FiWord> words;
  for(int i=3;i<argc;++i) words.push_back(std::strtoull(argv[i],nullptr,10));
  struct _FiEnv compiledEnv={}; compiledEnv.level=(FiPtr)&words;
  struct _FiProg compiledProg={}; compiledProg.fcall=(FiFun)compiledEntry;
  struct _FiClos compiledClosure={}; compiledClosure.env=&compiledEnv; compiledClosure.prog=&compiledProg;
  FiWord argument=argc>2?(FiWord)&compiledClosure:0;
  for(int i=0;i<8;++i) {
    if(i==4) stoGc();
    FiWord result=((Entry)probe->prog->fcall)(probe->env,argument,0,0);
    if(result!=1) { std::printf("iteration=%d result=%lu\n",i,result); return 1; }
  }
  std::puts("destinations overwritten; repeated bridge and GC PASS");
}'''


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root',type=Path)
    parser.add_argument('distro',type=Path)
    parser.add_argument('--stack-only',action='store_true',help='run only segmented-stack controls')
    options=parser.parse_args()
    root, distro = options.root.resolve(), options.distro.resolve()
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out = Path(tempfile.mkdtemp(prefix='interpreter-result-format-', dir=scratch))
    env = dict(os.environ, ALDORROOT=str(root), PATH=str(root/'bin')+os.pathsep+str(root/'toolbin')+os.pathsep+os.environ['PATH'])
    results, commands = {}, []
    def run(work, name, argv):
        cmd=list(map(str,argv))
        try:
            p=subprocess.run(cmd,cwd=work,env=env,text=True,capture_output=True,timeout=180)
            rc, stdout, stderr=p.returncode,p.stdout,p.stderr
        except subprocess.TimeoutExpired as e:
            rc,stdout,stderr=124,(e.stdout or b'').decode() if isinstance(e.stdout,bytes) else e.stdout or '',(e.stderr or b'').decode() if isinstance(e.stderr,bytes) else e.stderr or ''
        (work/(name+'.out')).write_text(stdout); (work/(name+'.err')).write_text(stderr)
        commands.append(dict(argv=cmd,cwd=str(work),exit=rc))
        return rc,stdout,stderr
    def record(name,ok):
        results[name]=bool(ok); print(name+': '+('PASS' if ok else 'FAIL'),flush=True)
    (out/'host.cpp').write_text(HOST)
    rc,_,err=run(out,'host-build',[os.environ.get('HOST_CXX','/usr/bin/clang++'),'-std=c++20','-I'+str(root/'include'),'-I'+str(distro/'aldor/src'),'host.cpp',root/'lib/libascomp.a',root/'lib/libfoam.a','-lm','-lz','-o','host'])
    record('host-build',rc==0)
    cases=[('zero',[],[],'NOp',dict(tuple_call=False)),
           ('scalar-word',['Word'],['42'],'Word',dict(tuple_call=False)),
           ('scalar-dflo',['DFlo'],['3.5'],'DFlo',dict(tuple_call=False)),
           ('tuple-empty',[],[],'Word',{}),
           ('nested-scalar',['Word','Word'],['7','0'],'Word',dict(nested=True)),
           ('nonassoc',['Word','Word'],['0','0'],'Word',dict(identity=True))]
    for tag in ('Word','NOp'):
        for name,types,values in [('one',['Word'],['42']),('two-zero',['Word']*2,['0','0']),('two-nonzero',['Word']*2,['7','9']),('four',['Word']*4,['0','11','0','23']),('mixed',['Word','Bool','DFlo','SInt'],['0','false','3.5','-7'])]:
            cases.append((name+'-'+tag,types,values,tag,{}))
        for name,types,values in [('empty',[],[]),('one',['Word'],['42']),('two',['Word']*2,['0','0']),('mixed',['Word','Bool','DFlo','SInt'],['0','false','3.5','-7'])]:
            cases.append(('tail-'+name+'-'+tag,types,values,tag,dict(tail=True)))
    for name,types,values,tag,kwargs in ([] if options.stack_only else cases):
        work=out/name; work.mkdir(); fm=fixture(types,values,tag,**kwargs)
        # CLI asserts values; the embedding run reports the failed probe directly,
        # avoiding dependence on exception-handler imports for the pre-fix witness.
        cli=fm.replace('SMOKE_BODY','(If (CCall Word (Clos (Env 0) (Const 1))) 0) (BCall Halt (SInt 1)) (Label 0)')
        (work/'smoke.fm').write_text(cli)
        for label,opt in [('legacy','-Qno-musttail'),('n3v2','-Qmusttail')]:
            r,s,e=run(work,label,[root/'bin/aldor',opt,'-ginterp','smoke.fm'])
            record(name+'/'+label,r==0 and not e and not s)
        (work/'smoke.fm').write_text(fm.replace('SMOKE_BODY',''))
        r,_,_=run(work,'ao',[root/'bin/aldor','-Fao','smoke.fm'])
        if r==0 and rc==0:
            r,s,e=run(work,'bridge',[out/'host',work/'smoke.ao'])
            record(name+'/bridge-repeat-gc',r==0 and s=='destinations overwritten; repeated bridge and GC PASS\n' and not e)
        else: record(name+'/bridge-repeat-gc',False)
        if not kwargs.get('tail'):
            # The outer native call enters a genuine interpreted bridge;
            # this variant then calls a compiled uniform closure and decodes
            # the same logical result format, including typed components.
            (work/'smoke.fm').write_text(fixture(types,values,tag,external=True,**kwargs).replace('SMOKE_BODY',''))
            r,_,_=run(work,'compiled-callee-ao',[root/'bin/aldor','-Fao','smoke.fm'])
            words=[str(struct.unpack('<Q',struct.pack('<d',float(v)))[0] if t=='DFlo' else (int(v=='true') if t=='Bool' else int(v)) & ((1<<64)-1)) for t,v in zip(types,values)]
            if r==0 and rc==0:
                r,s,e=run(work,'compiled-callee',[out/'host',work/'smoke.ao','compiled',*words])
                record(name+'/interpreted-to-compiled-repeat-gc',r==0 and s=='destinations overwritten; repeated bridge and GC PASS\n' and not e)
            else: record(name+'/interpreted-to-compiled-repeat-gc',False)
    # Each generated frame touches both ends of its local/lexical storage.
    # Probe guards verify the caller's locals and lexical environment survive
    # return, and the existing bridge repeats every case across an actual GC.
    for name,sizes in [('stack-large-locals',[(4000,0)]),
                       ('stack-multiple-segments',[(4000,4000)]),
                       ('stack-cache-resize',[(3200,0),(6400,0),(3200,0)])]:
        work=out/name;work.mkdir();fm=stack_fixture(sizes)
        (work/'smoke.fm').write_text(fm.replace('SMOKE_BODY',
            '(If (CCall Word (Clos (Env 0) (Const 1))) 0) (BCall Halt (SInt 1)) (Label 0)'))
        for label,opt in [('legacy','-Qno-musttail'),('n3v2','-Qmusttail')]:
            r,s,e=run(work,label,[root/'bin/aldor',opt,'-ginterp','smoke.fm'])
            record(name+'/'+label,r==0 and not e and not s)
        (work/'smoke.fm').write_text(fm.replace('SMOKE_BODY',''))
        r,_,_=run(work,'ao',[root/'bin/aldor','-Fao','smoke.fm'])
        if r==0 and rc==0:
            r,s,e=run(work,'bridge',[out/'host',work/'smoke.ao'])
            record(name+'/bridge-repeat-gc',r==0 and s=='destinations overwritten; repeated bridge and GC PASS\n' and not e)
        else:record(name+'/bridge-repeat-gc',False)
    report=dict(results=results,commands=commands,artifact_dir=str(out))
    (out/'results.json').write_text(json.dumps(report,indent=2)+'\n')
    print(f'Interpreter result formats: {sum(results.values())} PASS / {sum(not v for v in results.values())} FAIL / 0 SKIP')
    print('Artifacts: '+str(out))
    return int(not all(results.values()))


if __name__=='__main__':
    raise SystemExit(main())
