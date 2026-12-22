#!/usr/bin/env python3
# foam-nonassoc-backend-regression.py: NonAssoc source grouping and
# structural identity on four real backends.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""NonAssoc source grouping and structural identity on four real backends."""
import argparse,concurrent.futures,hashlib,json,os,re,shlex,shutil,struct,subprocess,tempfile,time,zlib
from pathlib import Path
from optimizer_observers import enabled_passes
from historical_reader import resolve as historical_reader, environment as historical_environment

def read_foam(text):
    tokens=[t for t in re.findall(r';[^\n]*|"(?:\\.|[^"\\])*"|[()]|[^\s()]+',text) if not t.startswith(';')]
    pos=0
    def node():
        nonlocal pos
        token=tokens[pos];pos+=1
        if token!='(':return token
        result=[]
        while tokens[pos]!=')':result.append(node())
        pos+=1;return result
    tree=node()
    if pos!=len(tokens):raise ValueError('trailing FOAM tokens')
    return tree

def count(tree,tag):
    return int(isinstance(tree,list) and bool(tree) and tree[0]==tag)+sum(count(n,tag) for n in tree if isinstance(n,list)) if isinstance(tree,list) else 0

def program_bodies(tree):
    declarations=next(x for x in tree[1][1:] if isinstance(x,list) and x[:2]==['DDecl','Consts'])
    names={str(i):json.loads(x[2]) for i,x in enumerate(declarations[2:])}
    return {names[d[1][1]]:d[2] for d in tree[2][1:] if d[0]=='Def' and d[1][0]=='Const' and d[2][0]=='Prog'}

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('build_root',type=Path);ap.add_argument('source_root',type=Path)
    ap.add_argument('--case',action='append',choices=('source','transport'))
    ap.add_argument('--jobs',type=int,default=4)
    ap.add_argument('--level',type=int,action='append',choices=range(4),help='focused development selection; default all Q levels')
    a=ap.parse_args()
    if a.jobs<1:ap.error('--jobs must be positive')
    root=a.build_root.resolve();src=a.source_root.resolve();tests=src/'modernization/tests'
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out=Path(tempfile.mkdtemp(prefix='nonassoc-backends-',dir=scratch))
    env=dict(os.environ,ALDORROOT=str(root));results={};commands=[];started=time.monotonic()
    level=env.get('ALDOR_TEST_LEVEL','full')
    shared=level=='stress' or env.get('ALDOR_TEST_SHARED_HOST','1')=='1'
    old_root=old_record=old=None
    if level!='routine':
        old_root,old_record=historical_reader(src,root,'nonassoc',env.get('ALDOR_NONASSOC_OLD_COMPILER'))
        old=old_root/'bin/aldor'
    compiler_hash=hashlib.sha256((root/'bin/aldor').read_bytes()).hexdigest()
    available={k:shutil.which(v) for k,v in [('SBCL','sbcl'),('Guile','guile')]}
    def check(k,ok,n=1):results[k]=dict(passed=n if ok else 0,failed=0 if ok else 1,skipped=0)
    def run(k,args,work,override=None):
        tick=time.monotonic()
        try:p=subprocess.run(list(map(str,args)),cwd=work,env=override or env,input='',capture_output=True,text=True,timeout=180)
        except (OSError,subprocess.TimeoutExpired) as exc:p=subprocess.CompletedProcess(list(map(str,args)),125,'',repr(exc))
        (work/(k+'.out')).write_text(p.stdout);(work/(k+'.err')).write_text(p.stderr)
        commands.append(dict(label=k,argv=list(map(str,args)),cwd=str(work),returncode=p.returncode,seconds=time.monotonic()-tick))
        return p
    def clean(p):return p.returncode==0 and not any(v in p.stdout+p.stderr for v in ['(Error)','(Fatal Error)','Program fault','Unhandled Exception','(Aldor error)','(Warning)','warning:','caught WARNING','caught STYLE-WARNING'])
    def missing(backend,key):
        if available[backend]:return False
        required=env.get('ALDOR_PRIMITIVE_REQUIRE_'+('LISP' if backend=='SBCL' else 'SCHEME'))=='1'
        results[key]=dict(passed=0,failed=int(required),skipped=int(not required),reason='runtime unavailable: '+backend)
        return True
    bootstrap=out/'bootstrap';bootstrap.mkdir();boot={}
    if not a.case or 'source' in a.case:
        for backend,target,ext in [('SBCL','common','lsp'),('Guile','scheme','scm')]:
            if not shared:continue
            if missing(backend,'bootstrap/'+backend+'/availability'):continue
            p=run(backend+'-generate',[root/'bin/aldor','-Q3','-Wruntime','-S'+target,'-Flsp=runtime.'+ext,src/'aldor/lib/libfoam/runtime.as'],bootstrap)
            check('bootstrap/'+backend+'/generation',clean(p))
            if clean(p):boot[backend]=bootstrap/('runtime.'+ext)
    def execute(case):
        kind,q,emit=case;name=kind+('-scalar' if emit else '')+'-Q'+str(q);work=out/name;work.mkdir()
        if kind=='source':shutil.copyfile(tests/'foam-nonassoc-source.as',work/'smoke.as');input='smoke.as';n=15
        else:shutil.copyfile(tests/'foam-nonassoc-transport.fm',work/'smoke.fm');input='smoke.fm';n=17
        flags=[f'-Q{q}']+(['-Qscalar-emit'] if emit else [])
        p=run('generate',[root/'bin/aldor',*flags,'-Ffm=source.fm','-Fao',input],work);check(name+'/FOAM-generation',clean(p))
        if not clean(p):return
        text=(work/'source.fm').read_text();tree=read_foam(text);barriers=count(tree,'NonAssoc')
        check(name+'/barrier-present',barriers>0)
        check(name+'/canonical-builtins',not re.search(r'\((?:ScalarOp|BitsOp)(?:\s|\))',text))
        if kind=='source' and q==0:
            bodies=program_bodies(tree)
            check(name+'/implicit-no-barrier',count(bodies.get('implicit',[]),'NonAssoc')==0 and 'implicit' in bodies)
            for fn in ['leftGrouped','rightGrouped','nestedGrouped','parenCall','parenReference','integerGrouped','integerReference','booleanGrouped','divPair']:
                check(name+'/explicit-'+fn,count(bodies.get(fn,[]),'NonAssoc')>0)
        shutil.copyfile(work/'smoke.ao', work/'execution.ao')
        p=run('roundtrip',[root/'bin/aldor','-Q0','-Ffm=roundtrip.fm','execution.ao'],work)
        rt=(work/'roundtrip.fm').read_text() if clean(p) else ''
        check(name+'/archive-barrier-preserved',clean(p) and count(read_foam(rt),'NonAssoc')==barriers)
        p=run('interpreter',[root/'bin/aldor',f'-Q{q}','-Ginterp','execution.ao'],work);check(name+'/interpreter',clean(p),n)
        p=run('C-generate',[root/'bin/aldor',f'-Q{q}','-Fc=smoke.c','execution.ao'],work);check(name+'/C99-generation',clean(p))
        if clean(p):
            code=(work/'smoke.c').read_text();closure=re.search(r'extern FiClos (G_\w+_smoke);',code);init=re.search(r'\b(INIT__0_\w+)\(void\)',code)
            check(name+'/C99-driver-symbols',bool(closure and init))
            check(name+'/C99-policy','clang fp reassociate(off)' in code and 'clang fp contract(off)' in code and '#ifdef __FAST_MATH__' in code)
            check(name+'/C99-policy-before-runtime-header',code.find('clang fp contract(off)')<code.find('#include "foam_c.h"'))
            if closure and init:
                driver='#include "smoke.c"\nint main(void){FiBool ok=0;FiWord exn=0;fiInitialiseFpu();'+init[1]+'();fiVoidBlock(ok,exn,((void (*)(FiEnv))'+closure[1]+'->prog->fun)('+closure[1]+'->env));if(!ok){fiUnhandledException(exn);return 1;}return 0;}\n'
                (work/'driver.c').write_text(driver)
                for label,opt,archive,extra in [('normal-O0','-O0','libfoam.a',[]),('normal-O3','-O3','libfoam.a',['-ffp-contract=fast']),('debug-O3','-O3','libfoam-debug.a',[])]:
                    p=run(label+'-compile',shlex.split(env.get('HOST_CC','cc'))+['-std=c99','-pedantic-errors',opt,*extra,'-I'+str(root/'include'),'-c','driver.c','-o',label+'.o'],work);ok=clean(p)
                    if ok:p=run(label+'-link',shlex.split(env.get('HOST_CXX','c++'))+[label+'.o',root/'lib/libaxllib.a',root/'lib'/archive,root/'lib/libfoamlib.a','-lm','-o',label],work);ok=clean(p)
                    if ok:p=run(label+'-run',[work/label],work);ok=clean(p)
                    check(name+'/C99-'+label,ok,n)
                p=run('unsafe-fastmath',shlex.split(env.get('HOST_CC','cc'))+['-std=c99','-O3','-ffast-math','-I'+str(root/'include'),'-c','driver.c','-o','unsafe.o'],work)
                check(name+'/unsafe-fastmath-rejected',p.returncode!=0 and 'NonAssoc requires host floating association semantics' in p.stdout+p.stderr)
        for backend,target,ext in [('SBCL','common','lsp'),('Guile','scheme','scm')]:
            p=run(backend+'-generate',[root/'bin/aldor',f'-Q{q}','-S'+target,'-Flsp=smoke.'+ext,'execution.ao'],work);check(name+'/'+backend+'/generation',clean(p))
            if not shared:continue
            if missing(backend,name+'/'+backend+'/availability'):continue
            if kind=='source' and backend not in boot:check(name+'/'+backend+'/bootstrap',False);continue
            if not clean(p):continue
            for mode in ['source','compiled']:
                runtime=root/'lib'/('foam_l.lsp' if backend=='SBCL' else 'foam_s.scm')
                script='(load '+json.dumps(str(runtime))+')\n'
                if kind=='source':script+='(load '+json.dumps(str(boot[backend]))+')\n'
                if backend=='SBCL':
                    script='(declaim (optimize (safety 3)))\n'+script
                    script+='(multiple-value-bind (f warnings failure) (compile-file "smoke.lsp") (declare (ignore warnings)) (when failure (error "compile failure")) (load f))\n' if mode=='compiled' else '(load "smoke.lsp")\n'
                    script+='(in-package "FOAM-USER")\n(assert (null (multiple-value-list (|CCall| |G-smoke|))))\n(format t "NONASSOC EXECUTED~%")\n'
                    (work/'driver.lsp').write_text(script);args=[available[backend],'--dynamic-space-size','4096','--noinform','--no-userinit','--no-sysinit','--script','driver.lsp']
                else:
                    script='(use-modules (system base compile))\n'+script
                    script+='(load-compiled (compile-file "smoke.scm" #:env (current-module) #:output-file "smoke.go"))\n' if mode=='compiled' else '(load "smoke.scm")\n'
                    script+='(if (not (null? (call-with-values (lambda () (|CCall| |G-smoke|)) list))) (error "result arity"))\n(display "NONASSOC EXECUTED\\n")\n'
                    (work/'driver.scm').write_text(script);args=[available[backend],'--no-auto-compile','-s','driver.scm']
                p=run(backend+'-'+mode,args,work);check(name+'/'+backend+'/'+mode,clean(p) and 'NONASSOC EXECUTED' in p.stdout,n)
        if old is not None and kind=='transport' and q==0:
            p=run('old-reader',[old,'-Q0','-Ffm=old-reader.fm','smoke.ao'],work,override=historical_environment(old_root,env))
            check('old-reader/controlled-rejection',p.returncode==1 and 'unsupported FOAM wire tag 249' in p.stdout+p.stderr and 'Program fault' not in p.stdout+p.stderr)
    cases=[(kind,q,emit) for kind in ['source','transport'] if not a.case or kind in a.case for q in (a.level or range(4)) for emit in ([False,True] if kind=='source' else [False])]
    with concurrent.futures.ThreadPoolExecutor(max_workers=a.jobs) as pool:
        for _ in pool.map(execute,cases):pass
    def bad_unit(expr):
        return '(Unit (DFmt (DDecl Globals (GDecl Clos "smoke" -1 4 0 Init)) (DDecl Consts (Decl Prog "smoke" -1 4)) (DDecl LocalEnv) (DDecl Fluids) (DDecl LocalEnv)) (DDef (Def (Const 0) (Prog 0 0 NOp 0 0 0 0 0 (DDecl Params) (DDecl Locals) (DFluid) (DEnv 4) (Seq '+expr+' (Return (Values))))) (Def (Glo 0) (Clos (Env 0) (Const 0)))))'
    for label,expr in [('empty','(NonAssoc)'),('extra','(NonAssoc (SInt 1) (SInt 2))')]:
        work=out/('bad-'+label);work.mkdir();(work/'smoke.fm').write_text(bad_unit(expr))
        p=run('reject',[root/'bin/aldor','-Q0','-Ffm=invalid.fm','smoke.fm'],work)
        check('malformed/'+label,p.returncode==1 and 'NonAssoc' in p.stdout+p.stderr and 'Program fault' not in p.stdout+p.stderr)
    for q in (a.level or range(4)):
        for backend,flags in [('C99',['-Fc']),('interpreter',['-Ginterp']),('SBCL',['-Scommon','-Flsp=smoke.lsp']),('Guile',['-Sscheme','-Flsp=smoke.scm'])]:
            work=out/f'unsupported-{backend}-Q{q}';work.mkdir()
            (work/'smoke.fm').write_text(bad_unit('(NonAssoc (BCall Int8_Add (Bits8 1) (Bits8 2)))'))
            p=run('reject',[root/'bin/aldor',f'-Q{q}',*flags,'smoke.fm'],work)
            check(work.name,p.returncode==1 and 'Int8_Add' in p.stdout+p.stderr and 'Program fault' not in p.stdout+p.stderr)
    # Format checking must inspect through nested identity barriers too.
    wrong=(tests/'foam-nonassoc-transport.fm').read_text().replace('(DDecl Multis (Decl Bits128 "q" -1 4) (Decl Bits128 "r" -1 4))','(DDecl Multis (Decl Bits128 "q" -1 4))')
    for backend,flags in [('C99',['-Fc']),('interpreter',['-Ginterp']),('SBCL',['-Scommon','-Flsp=smoke.lsp']),('Guile',['-Sscheme','-Flsp=smoke.scm'])]:
        work=out/('bad-format-'+backend);work.mkdir();(work/'smoke.fm').write_text(wrong)
        p=run('reject',[root/'bin/aldor','-Q0',*flags,'smoke.fm'],work)
        check(work.name,p.returncode==1 and 'format' in (p.stdout+p.stderr).lower() and 'Program fault' not in p.stdout+p.stderr)

    human_base=(tests/'backend-smoke-arithmetic-human.fm').read_text()
    for label,expr in [('literal','NonAssoc(SInt(42))'),('compound','NonAssoc(bcall.SIntPlus[SInt](SInt(19), SInt(23)))')]:
        human=human_base.replace('SIntTimes(SInt(6), SInt(7))',expr)
        for q in range(4):
            work=out/f'human-{label}-Q{q}';work.mkdir();(work/'smoke.fm').write_text(human)
            p=run('human-read',[root/'bin/aldor',f'-Q{q}','-Ffm=canonical.fm','-Fao','smoke.fm'],work)
            text=(work/'canonical.fm').read_text() if clean(p) else ''
            check(work.name+'/canonical-parse',clean(p) and (q!=0 or '(NonAssoc' in text))
            shutil.copyfile(work/'smoke.ao', work/'execution.ao')
            p=run('execute',[root/'bin/aldor',f'-Q{q}','-Ginterp','execution.ao'],work)
            check(work.name+'/identity-result-42',clean(p))
    work=out/'human-not-builtin';work.mkdir();(work/'smoke.fm').write_text(human_base.replace('SIntTimes(SInt(6), SInt(7))','bcall.NonAssoc[SInt](SInt(42))'))
    p=run('reject',[root/'bin/aldor','-Q0','-Ffm=invalid.fm','smoke.fm'],work)
    check('human/structural-not-builtin',p.returncode==1 and 'unknown FOAM builtin' in p.stdout+p.stderr and 'Program fault' not in p.stdout+p.stderr)

    original=out/'transport-Q0'/'smoke.ao'
    if original.exists():
        archived=original.read_bytes();work=out/'archive-controls';work.mkdir()
        shutil.copyfile(tests/'foam-nonassoc-transport.fm',work/'smoke.fm')
        p=run('deterministic',[root/'bin/aldor','-Q0','-Fao=repeat.ao','smoke.fm'],work)
        check('archive/deterministic-bytes',clean(p) and (work/'repeat.ao').read_bytes()==archived)
        (work/'truncated.ao').write_bytes(archived[:-7])
        p=run('truncated-container',[root/'bin/aldor','-Q0','-Ffm=invalid.fm','truncated.ao'],work)
        check('archive/truncated-container',p.returncode==1 and 'invalid or incompatible .ao library' in p.stdout+p.stderr and 'Program fault' not in p.stdout+p.stderr)
        # Preserve a valid directory and CRC while truncating the actual FOAM
        # section immediately after a NonAssoc tag, so its child is missing.
        header=bytearray(archived[8:536]);entries=[];found=False
        for i in range(struct.unpack_from('<H',header,6)[0]):
            pos=16+32*i;offset,size,decoded,crc=struct.unpack_from('<QQQI',header,pos+4)
            payload=archived[8+offset:8+offset+size]
            payload=zlib.decompress(payload) if header[pos+1] else payload
            if len(payload)!=decoded or zlib.crc32(payload)!=crc:raise ValueError('invalid positive archive control')
            if header[pos]==1:
                marker=payload.find(bytes([249]));found=marker>=0
                if found:payload=payload[:marker+1]
            entries.append(payload)
        check('archive/NonAssoc-wire-present',found)
        if found:
            offset=528
            for i,payload in enumerate(entries):
                pos=16+32*i;header[pos+1]=0
                struct.pack_into('<QQQI',header,pos+4,offset,len(payload),len(payload),zlib.crc32(payload))
                offset+=len(payload)
            (work/'missing-child.ao').write_bytes(archived[:8]+header+b''.join(entries))
            p=run('missing-child',[root/'bin/aldor','-Q0','-Ffm=invalid.fm','missing-child.ao'],work)
            check('archive/truncated-NonAssoc-child',p.returncode==1 and 'truncated NonAssoc operand' in p.stdout+p.stderr and 'Program fault' not in p.stdout+p.stderr)
        split=out/'split-C';split.mkdir();shutil.copyfile(original,split/'smoke.ao')
        p=run('split-generate',[root/'bin/aldor','-Q0','-Csmax=10','-Fc','smoke.ao'],split)
        files=sorted(split.glob('*.c'));check('split-C/generated-multiple-modules',clean(p) and len(files)>1)
        cc=shlex.split(env.get('HOST_CC','cc'))
        for file in files:
            args=cc+['-std=c99','-pedantic-errors','-O3','-I'+str(root/'include')]
            p=run(file.stem+'-preprocess',args+['-E',file.name],split)
            check('split-C/'+file.name+'/policy-inherited',clean(p) and (('clang fp reassociate(off)' in p.stdout and 'clang fp contract(off)' in p.stdout) or ('GCC optimize' in p.stdout and 'no-associative-math' in p.stdout and 'fp-contract=off' in p.stdout)))
            p=run(file.stem+'-compile',args+['-c',file.name,'-o',file.stem+'.o'],split)
            check('split-C/'+file.name+'/strict-compile',clean(p))
            p=run(file.stem+'-unsafe',args+['-ffast-math','-c',file.name,'-o',file.stem+'-unsafe.o'],split)
            check('split-C/'+file.name+'/unsafe-rejected',p.returncode!=0 and 'NonAssoc requires host floating association semantics' in p.stdout+p.stderr)

    # Direct production observers on actual source-generated FOAM establish
    # traversal independently of numerical equality and saved-file driver policy.
    observer=out/'optimizer'
    p=run('observer-build',shlex.split(env.get('HOST_CXX','c++'))+['-std=c++20','-I'+str(src/'aldor/src'),'-I'+str(root/'include'),tests/'foam-nonassoc-optimizer.cpp',root/'lib/libascomp.a','-lm','-lz','-o',observer],out)
    check('actual-source-observers/build',clean(p))
    if clean(p):
        for kind,q0,emit in cases:
            if q0:continue
            prefix=kind+('-scalar' if emit else '')
            original=out/(prefix+'-Q0')/'source.fm'
            if not original.exists():continue
            for q in (a.level or range(4)):
                p=run(prefix+'-observer-Q'+str(q),[observer,'pipeline',original,out/(prefix+'-observed-Q'+str(q)+'.fm'),str(q)],out)
                seen={line.split()[1] for line in p.stdout.splitlines() if line.startswith('PASS ')}
                check('actual-source-observers/'+prefix+'/Q'+str(q),clean(p) and seen==enabled_passes(q),len(enabled_passes(q)))
    check('compiler-stable',hashlib.sha256((root/'bin/aldor').read_bytes()).hexdigest()==compiler_hash)
    historical=dict(root=str(old_root),revision=old_record['revision'],archive_sha256=old_record['archive_sha256'],manifest_sha256=hashlib.sha256((old_root/'.aldor-instruction-compiler.json').read_bytes()).hexdigest()) if old_root else None
    deferred=[]
    if level=='routine':deferred.append('full/stress: pinned predecessor construction and old-reader rejection; current wire roundtrip and rejection controls execute here')
    if not shared:deferred.append('SBCL/Guile execution belongs to shared matrix world; generated declarations, C99, interpreter and optimizer controls execute here')
    report=dict(results=results,commands=commands,historical_reader=historical,deferred=deferred,compiler_sha256=compiler_hash,seconds=time.monotonic()-started,artifact_dir=str(out))
    encoded=json.dumps(report,indent=2)+'\n';(out/'results.json').write_text(encoded)
    if env.get('ALDOR_PRIMITIVE_RESULT_FILE'):Path(env['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(encoded)
    totals={k:sum(x[k] for x in results.values()) for k in ['passed','failed','skipped']}
    print('NonAssoc backends: PASS={passed} FAIL={failed} SKIP={skipped}'.format(**totals));print('Artifacts:',out)
    return int(bool(totals['failed']))
if __name__=='__main__':raise SystemExit(main())
