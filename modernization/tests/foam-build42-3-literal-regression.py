#!/usr/bin/env python3
# foam-build42-3-literal-regression.py: Build42.3 exact literal folding:
# numerical/state oracle and source controls.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Build42.3 exact literal folding: numerical/state oracle and source controls."""
import argparse,json,os,re,shlex,shutil,subprocess,tempfile
from pathlib import Path

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('build_root',type=Path);p.add_argument('source_root',type=Path);a=p.parse_args();root=a.build_root.resolve();src=a.source_root.resolve()
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out=Path(tempfile.mkdtemp(prefix='build42-3-literals-',dir=scratch))
    env=dict(os.environ,ALDORROOT=str(root),ALDORARGS='',PYTHONDONTWRITEBYTECODE='1',PATH=str(root/'bin')+os.pathsep+str(root/'toolbin')+os.pathsep+os.environ['PATH']);results={};commands=[]
    def check(key,ok,n=1,reason=''):results[key]=dict(passed=n if ok else 0,failed=int(not ok),skipped=0,reason=reason)
    def run(name,argv,cwd=out):
        argv=list(map(str,argv));p=subprocess.run(argv,cwd=cwd,env=env,text=True,capture_output=True,timeout=120);(cwd/(name+'.out')).write_text(p.stdout);(cwd/(name+'.err')).write_text(p.stderr);commands.append(dict(argv=argv,cwd=str(cwd),exit=p.returncode));return p
    cxx=shlex.split(env.get('HOST_CXX',env.get('ALDOR_CXX','c++')))+shlex.split(env.get('ALDOR_MACOS_CXX_COMPAT_FLAG',''))
    tests=src/'modernization/tests'
    p=run('unit-build',cxx+['-std=c++20','-I'+str(src/'aldor/src'),'-I'+str(root/'include'),tests/'build42-3-literal-folding.cpp',root/'lib/libascomp.a','-lm','-lz','-o',out/'unit']);check('unit/build',p.returncode==0,reason=p.stderr[-1200:])
    if not p.returncode:
        p=run('unit',[out/'unit']);m=re.search(r'LITERAL CHECKS (\d+) PASS 0 FAIL',p.stdout);check('unit/semantics-and-state',p.returncode==0 and bool(m),int(m[1]) if m else 1,reason=p.stdout+p.stderr)
    # The production folder may observe an adjacent literal definition, but
    # must retain conversion of an unknown or overwritten reference.
    p = run('copy-driver-build', cxx + ['-std=c++20',
        '-I'+str(src/'aldor/src'), '-I'+str(root/'include'),
        tests/'foam-b41-3.cpp', root/'lib/libascomp.a', '-lm', '-lz',
        '-o', out/'copy-driver'])
    check('literal-copy/driver-build', p.returncode == 0, reason=p.stderr)
    if p.returncode == 0:
        template = (tests/'foam-b41-7b-word-constant.fm').read_text()
        begin = template.index('   (Seq')
        end = template.index('(Return (Values))') + len('(Return (Values))')
        literal = '(Set (Loc 0) (Cast Word (Arr Char 52 50))) '
        conversion = '(Set (Glo 1) (BCall ArrToSInt (Cast Arr (Loc 0)))) '
        cases = {
            'adjacent': (literal+conversion, True),
            'unknown': ('(Set (Loc 0) (Par 0)) '+conversion, False),
            'overwritten': (literal+'(Set (Loc 0) (Par 0)) '+conversion, False),
            'effectful-store': (literal+
                '(Set (AElt SInt (SInt 0) (CCall Arr (Glo 2) (Loc 0))) '
                '(BCall ArrToSInt (Cast Arr (Loc 0)))) ', False),
        }
        for name, (body, folded) in cases.items():
            work = out/('literal-copy-'+name)
            work.mkdir()
            text = template[:begin]+'   (Seq '+body+'(Return (Values))'+template[end:]
            text = text.replace('(DDecl Params)', '(DDecl Params (Decl Word "text" -1 4))')
            text = text.replace('(GDecl Clos "smoke" -1 4 0 Init)',
                                '(GDecl Clos "smoke" -1 4 0 Foam)')
            if name == 'effectful-store':
                text = text.replace('(GDecl SInt "answer" -1 4 0 Foam)',
                    '(GDecl SInt "answer" -1 4 0 Foam) '
                    '(GDecl Clos "opaque_address" -1 4 1 Foam)')
            (work/'input.fm').write_text(text)
            proc = run('fold', [out/'copy-driver', 'fold-new-once',
                work/'input.fm', work/'output.fm', '3'], work)
            actual = (work/'output.fm').read_text() if proc.returncode == 0 else ''
            check('literal-copy/'+name, proc.returncode == 0 and
                  'AUDIT 1' in proc.stdout and bool(actual) and
                  ('ArrToSInt' not in actual) == folded,
                  reason=proc.stdout+proc.stderr)
            if name == 'effectful-store':
                check('literal-copy/opaque-store-call-retained',
                      proc.returncode == 0 and 'CCall' in actual)
    # All application profiles use the same runtime and explicit historical
    # rollback flags. Compiler-dependent musttail behavior is not this test.
    expected='11|-32768\n1.5|-2.5\n1234567890123456789012345678901234567890\n'
    profiles=[('Q0',['-Q0']),('Q2',['-Q2']),('Q3',['-Q3']),('historical',['-Q3','-Qno-scalar-emit','-Qno-cfold-new','-Qno-peep-new'])]
    for name,flags in profiles:
        w=out/name;w.mkdir();shutil.copy2(tests/'build42-3-literal-client.as',w/'client.as')
        p=run('compile',[root/'bin/aldor',*flags,'-Qno-musttail','-laxllib','-Ffm','-Fc','-Fx=client','client.as'],w);check(name+'/compile',p.returncode==0,reason=(p.stdout+p.stderr)[-1200:])
        if p.returncode:continue
        p=run('execute',[w/'client'],w);check(name+'/numerical-text',p.returncode==0 and p.stdout==expected and not p.stderr,reason=p.stdout+p.stderr)
        if name in ['Q2','Q3']:
            code=(w/'client.c').read_text();check(name+'/no-literal-parser-calls',not re.search(r'fiARR_TO_(?:SINT|BINT|SFLO|DFLO)\(',code))
    counts={k:sum(r[k] for r in results.values()) for k in ['passed','failed','skipped']};data=dict(step='Build42.3',counts=counts,results=results,commands=commands,artifact_dir=str(out));encoded=json.dumps(data,indent=2)+'\n';(out/'results.json').write_text(encoded)
    if env.get('ALDOR_PRIMITIVE_RESULT_FILE'):Path(env['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(encoded)
    print('Build42.3 literal folding',counts,'artifacts',out);return int(bool(counts['failed']))
if __name__=='__main__':raise SystemExit(main())
