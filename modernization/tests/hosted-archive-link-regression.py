#!/usr/bin/env python3
# hosted-archive-link-regression.py: Build43.3: real AO graph resolution,
# deferred loading and failure controls.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Build43.3: real AO graph resolution, deferred loading and failure controls."""
import argparse
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


def unit(globals, programs, definitions):
    decls=' '.join(f'(GDecl {carrier} "{name}" -1 4 {direction} {protocol})'
                   for carrier,name,direction,protocol in globals)
    constants=' '.join(f'(Decl Prog "p{i}" -1 4)' for i in range(len(programs)))
    bodies=' '.join(f'(Def (Const {i}) (Prog 0 {labels} {ret} 0 8192 0 0 0 '
                   f'(DDecl Params) (DDecl Locals) (DFluid) (DEnv 4) (Seq {body})))'
                   for i,(ret,labels,body) in enumerate(programs))
    return f'(Unit (DFmt (DDecl Globals {decls}) (DDecl Consts {constants}) (DDecl LocalEnv) (DDecl Fluids) (DDecl LocalEnv)) (DDef {bodies} {definitions}))\n'


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('build_root',type=Path);parser.add_argument('source_root',type=Path)
    parser.add_argument('--execution',choices=['source','compiled'],action='append')
    args=parser.parse_args();root,src=args.build_root.resolve(),args.source_root.resolve();sys.dont_write_bytecode=True
    spec=importlib.util.spec_from_file_location('aldor_hosted_link',src/'hosted-link.py')
    hl=importlib.util.module_from_spec(spec);spec.loader.exec_module(hl)
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out=Path(tempfile.mkdtemp(prefix='hosted-archive-link-',dir=scratch))
    results={};commands=[]
    linker=hl.HostedLinker(root,src,cache=os.environ.get('ALDOR_HOSTED_LINK_CACHE', root/'testout/hosted-link-cache'))
    def check(name,ok,reason=''):
        results[name]=dict(passed=int(ok),failed=int(not ok),skipped=0,incomplete=0,reason=reason)
        if not ok:print('FAIL '+name,flush=True)
    def run(label,argv,work):
        p=subprocess.run(list(map(str,argv)),cwd=work,env=dict(os.environ,ALDORROOT=str(root)),capture_output=True,timeout=180)
        (work/(label+'.out')).write_bytes(p.stdout);(work/(label+'.err')).write_bytes(p.stderr)
        commands.append(dict(argv=list(map(str,argv)),cwd=str(work),exit=p.returncode));return p
    def reject(name,action,text):
        try:action()
        except hl.LinkError as error:check(name,text in str(error),str(error))
        else:check(name,False,'unexpected acceptance')
    def build(name,text):
        w=out/name;w.mkdir();(w/(name+'.fm')).write_text(text)
        p=run('AO',[root/'bin/aldor','-Q0','-Qno-scalar-emit','-Qno-cfold-new','-Qno-peep-new','-Fao',name+'.fm'],w)
        check(name+'/AO',p.returncode==0,p.stderr.decode('utf8','backslashreplace')[-1500:])
        return w/(name+'.ao')
    # Actual executable AO units form one three-member SCC: smoke <-> partner,
    # and dormant imports smoke's trace. Its initializer must remain lazy.
    a=[('Clos','smoke',0,'Init'),('SInt','cycleTrace',0,'Foam'),('Clos','cycleLeaf',0,'Foam'),
       ('Clos','partner',1,'Init'),('Clos','partnerValue',1,'Foam'),('Clos','dormant',1,'Init'),
       ('Clos','noOperation',1,'Foam'),('Clos','runtime',1,'Init')]
    smoke=build('smoke',unit(a,[('NOp',2,
        '(CCall NOp (Glo 7)) (Set (Glo 0) (Glo 6)) (Set (Glo 1) (SInt 1)) '
        '(CCall NOp (Glo 3)) (If (BCall SIntEQ (CCall SInt (Glo 4)) (SInt 42)) 0) '
        '(BCall Halt (SInt 104)) (Label 0) (If (BCall SIntEQ (Glo 1) (SInt 12)) 1) '
        '(BCall Halt (SInt 104)) (Label 1) (Return (Values))'),
        ('SInt',0,'(CCall NOp (Glo 0)) (Return (SInt 21))')],
        '(Def (Glo 0) (Clos (Env 0) (Const 0))) (Def (Glo 1) (SInt 0)) (Def (Glo 2) (Clos (Env 0) (Const 1)))'))
    b=[('Clos','partner',0,'Init'),('Clos','partnerValue',0,'Foam'),('Clos','smoke',1,'Init'),
       ('SInt','cycleTrace',1,'Foam'),('Clos','cycleLeaf',1,'Foam'),('Clos','noOperation',1,'Foam'),('Clos','runtime',1,'Init')]
    partner=build('partner',unit(b,[('NOp',0,
        '(CCall NOp (Glo 6)) (Set (Glo 0) (Glo 5)) (CCall NOp (Glo 2)) '
        '(Set (Glo 3) (BCall SIntPlus (BCall SIntTimes (Glo 3) (SInt 10)) (SInt 2))) (Return (Values))'),
        ('SInt',0,'(Return (BCall SIntPlus (CCall SInt (Glo 4)) (SInt 21)))')],
        '(Def (Glo 0) (Clos (Env 0) (Const 0))) (Def (Glo 1) (Clos (Env 0) (Const 1)))'))
    dormant=build('dormant',unit([('Clos','dormant',0,'Init'),('SInt','cycleTrace',1,'Foam')],
        [('NOp',0,'(Set (Glo 1) (BCall SIntPlus (BCall SIntTimes (Glo 1) (SInt 10)) (SInt 9))) '
                    '(BCall Halt (SInt 104)) (Return (Values))')],
        '(Def (Glo 0) (Clos (Env 0) (Const 0)))'))
    unused=build('unused',unit([('Clos','unused',0,'Init'),('Clos','notAvailable',1,'Init')],
        [('NOp',0,'(CCall NOp (Glo 1)) (BCall Halt (SInt 104)) (Return (Values))')],
        '(Def (Glo 0) (Clos (Env 0) (Const 0)))'))
    # A member's filename is provenance, not the exported unit identity.
    renamed=out/'renamed-provider.ao';shutil.copyfile(partner,renamed)
    # AO data archives use Aldor's archiver; Darwin native ranlib discards AO.
    archive=out/'cycle.al';p=run('archive',[root/'bin/uniar','r',archive,renamed,dormant,unused],out);check('cycle/archive',p.returncode==0)
    plan=linker.resolve(smoke,[archive]);hl.write_json(out/'dependency-plan.json',plan)
    check('cycle/actual-AO-SCC',any(set(group)=={plan['client'],str(archive)+'::renamed-provider.ao',str(archive)+'::dormant.ao'} for group in plan['components']))
    check('cycle/complete-closure',len(plan['selected'])==4)
    check('resolution/unrelated-member-excluded',str(archive)+'::unused.ao' not in plan['selected'])
    check('resolution/declared-identity-not-member-name',any(e['identity']==['Init','partner'] and
          e['provider']==str(archive)+'::renamed-provider.ao' for e in plan['edges']))
    check('resolution/deterministic',plan==linker.resolve(smoke,[archive]))
    reject('resolution/missing',lambda:linker.resolve(smoke,[]),'Missing provider')
    copy=out/'copy.al';shutil.copyfile(archive,copy)
    reject('resolution/ambiguous',lambda:linker.resolve(smoke,[archive,copy]),'Ambiguous provider')
    bad=out/'bad-profile';bad.mkdir();(bad/'.aldor-build-profile').write_text('format=1; incompatible\n');shutil.copyfile(archive,bad/'cycle.al');shutil.copyfile(smoke,bad/'smoke.ao')
    reject('profile/archive-mismatch',lambda:linker.resolve(smoke,[bad/'cycle.al']),'Incompatible archive build profile')
    reject('profile/client-mismatch',lambda:linker.resolve(bad/'smoke.ao',[archive]),'Incompatible archive build profile')
    invalid=build('invalid-init',unit([('Clos','wrong',0,'Init')],[('SInt',0,'(Return (SInt 1))')],
        '(Def (Glo 0) (Clos (Env 0) (Const 0)))'))
    reject('ABI/initializer-result',lambda:linker.resolve(invalid,[]),'return NOp')
    invalid_carrier=build('invalid-carrier',unit([('Word','wrong',0,'Init')],
        [('NOp',0,'(Return (Values))')],'(Def (Glo 0) (Clos (Env 0) (Const 0)))'))
    reject('ABI/initializer-carrier',lambda:linker.resolve(invalid_carrier,[]),'Clos carrier')
    bad_arity=unit([('Clos','wrong',0,'Init')],[('NOp',0,'(Return (Values))')],
        '(Def (Glo 0) (Clos (Env 0) (Const 0)))').replace('(DDecl Params)', '(DDecl Params (Decl SInt "unused" -1 4))')
    invalid_arity=build('invalid-arity',bad_arity)
    reject('ABI/initializer-arity',lambda:linker.resolve(invalid_arity,[]),'zero arguments')
    consumer=build('consumer',unit([('Clos','consumer',0,'Init'),('SInt','requiredValue',1,'Foam')],
        [('NOp',0,'(BCall SIntEQ (Glo 1) (SInt 42)) (Return (Values))')],
        '(Def (Glo 0) (Clos (Env 0) (Const 0)))'))
    for name,carrier,protocol in [('wrong-protocol','SInt','C'),('wrong-carrier','DFlo','Foam')]:
        rhs='(SInt 42)' if carrier=='SInt' else '(DFlo 42.0)'
        provider=build(name,unit([(carrier,'requiredValue',0,protocol)],[],f'(Def (Glo 0) {rhs})'))
        library=out/(name+'.al');p=run(name+'-archive',[root/'bin/uniar','r',library,provider],out)
        check(name+'/archive',p.returncode==0)
        # wrong-carrier.ao fills the 16-byte name field. Check that
        # the external reader sees the complete name before resolution.
        listing = run(name+'-members', [linker.archiver,'t',library], out)
        check(name+'/member-name', listing.returncode == 0 and
              listing.stdout.splitlines() == [provider.name.encode()],
              listing.stdout.decode(errors='replace'))
        reject('resolution/'+name,lambda:linker.resolve(consumer,[library]),
               'Missing provider' if protocol=='C' else 'Incompatible global carrier')
    selected_partner=next(m for m in plan['discovered'] if m['member']=='renamed-provider.ao')
    cached=Path(selected_partner['ao']);saved=cached.read_bytes();cached.write_bytes(saved+b'\0')
    try:reject('cache/changed-member',lambda:linker.resolve(smoke,[archive]),'differs from archive')
    finally:cached.write_bytes(saved)
    incompatible=json.loads(json.dumps(plan));incompatible['compiler']['sha256']='0'*64
    reject('profile/changed-compiler',lambda:linker.prepare(incompatible,'SBCL',out/'bad-compiler'),'Compiler/build profile')
    # No host code is evaluated by any of the negative resolution checks above.
    for host,binary in [('SBCL','sbcl'),('Guile','guile')]:
        if not shutil.which(binary):
            required=os.environ.get('ALDOR_PRIMITIVE_REQUIRE_'+('LISP' if host=='SBCL' else 'SCHEME'))=='1'
            results[host+'/available']=dict(passed=0,failed=int(required),skipped=int(not required),incomplete=0,reason='host missing');continue
        for execution in args.execution or ['source','compiled']:
            name=host+'/'+execution;w=out/(host+'-'+execution)
            try:
                prepared=linker.prepare(plan,host,w,execution=execution)
                # Repeated requests use the same declared unit identities, not
                # physical input paths. A copied archive has equivalent AO bytes.
                copied_plan=linker.resolve(smoke,[copy]);copied=linker.prepare(copied_plan,host,out/(host+'-'+execution+'-copy'),execution=execution)
                typed=linker.prepare(plan,host,out/(host+'-'+execution+'-typed'),record_mode='typed',execution=execution)
                typed_module=typed['modules'][0]
                conflict='(|FoamHostedLoad| '+' '.join(json.dumps(x) for x in [typed_module['loader_id'],typed_module['fingerprint'],typed_module['source'],execution,typed['profile']])+')'
                if host=='SBCL':
                    post='(assert (= |G-cycleTrace| 12))\n'
                    post+='(assert (handler-case (progn '+conflict+' nil) (error (c) (search "Incompatible hosted profile" (princ-to-string c)))))\n'
                    for module in copied['modules']:
                        post+='(|FoamHostedLoad| '+ ' '.join(json.dumps(x) for x in [module['loader_id'],module['fingerprint'],module['source'],execution,prepared['profile']])+')\n'
                    post+='(assert (= |G-cycleTrace| 12))\n'
                    post+='(|FoamHostedEntry| '+json.dumps(next(m['loader_id'] for m in prepared['modules'] if m['id']==plan['client']))+' (lambda () (error "entry repeated")))\n'
                    post+='(assert (= |G-cycleTrace| 12))\n'
                    did=next(m['loader_id'] for m in prepared['modules'] if 'dormant.ao' in m['id'])
                    post+='(let ((first nil) (second nil)) (handler-case (|FoamHostedEntry| '+json.dumps(did)+' (lambda () (|CCall| |G-dormant|))) (error (c) (setf first c))) (handler-case (|FoamHostedEntry| '+json.dumps(did)+' (lambda () (error "retried"))) (error (c) (setf second c))) (assert (and first (eq first second))) (assert (= |G-cycleTrace| 129)))\n'
                else:
                    post='(unless (= |G-cycleTrace| 12) (error "initialization order"))\n'
                    post+='(unless (catch #t (lambda () '+conflict+' #f) (lambda args #t)) (error "record profile accepted"))\n'
                    for module in copied['modules']:
                        post+='(|FoamHostedLoad| '+ ' '.join(json.dumps(x) for x in [module['loader_id'],module['fingerprint'],module['source'],execution,prepared['profile']])+')\n'
                    post+='(unless (= |G-cycleTrace| 12) (error "reloaded definitions"))\n'
                    cid=next(m['loader_id'] for m in prepared['modules'] if m['id']==plan['client'])
                    post+='(|FoamHostedEntry| '+json.dumps(cid)+' (lambda () (error "entry repeated")))\n'
                    did=next(m['loader_id'] for m in prepared['modules'] if 'dormant.ao' in m['id'])
                    post+='(let ((first #f) (second #f)) (catch #t (lambda () (|FoamHostedEntry| '+json.dumps(did)+' (lambda () (|CCall| |G-dormant|)))) (lambda args (set! first args))) (catch #t (lambda () (|FoamHostedEntry| '+json.dumps(did)+' (lambda () (error "retried")))) (lambda args (set! second args))) (unless (and first (equal? first second) (= |G-cycleTrace| 129)) (error "failure not preserved")))\n'
                driver=linker.driver(prepared,w,post);output=linker.execute(prepared,driver)
                check(name+'/cycle-laziness-repeat-failure',b'HOSTED INIT PASS' in output)
                # Prepared artifacts are checked before launching a new process.
                target=Path(prepared['modules'][-1]['source']);saved=target.read_bytes();target.write_bytes(saved+b'\n')
                try:reject(name+'/changed-source',lambda:linker.execute(prepared,driver),'source changed')
                finally:target.write_bytes(saved)
            except (hl.LinkError,OSError,subprocess.SubprocessError) as error:
                check(name+'/cycle-laziness-repeat-failure',False,str(error))
    commands.extend(linker.commands)
    counts={k:sum(v[k] for v in results.values()) for k in ('passed','failed','skipped','incomplete')}
    report=dict(results=results,counts=counts,commands=commands,artifact_dir=str(out),compiler_sha256=hl.digest(root/'bin/aldor'))
    hl.write_json(out/'results.json',report)
    if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'):hl.write_json(os.environ['ALDOR_PRIMITIVE_RESULT_FILE'],report)
    print('Hosted archive linking: '+ ' '.join(f'{k.upper()}={v}' for k,v in counts.items()));print('Artifacts: '+str(out))
    return int(bool(counts['failed'] or counts['incomplete']))


if __name__=='__main__':raise SystemExit(main())
