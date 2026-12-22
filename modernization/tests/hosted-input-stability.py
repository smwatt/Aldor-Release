#!/usr/bin/env python3
# hosted-input-stability.py: A real producer update must not publish a
# hosted cache receipt for old inputs.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""A real producer update must not publish a hosted cache receipt for old inputs."""
import argparse,importlib.util,json,os,shlex,shutil,subprocess,tempfile
from pathlib import Path
from native_test_toolchain import CYGWIN, sbcl_path


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('build_root',type=Path);ap.add_argument('source_root',type=Path);a=ap.parse_args();root,src=a.build_root.resolve(),a.source_root.resolve()
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out=Path(tempfile.mkdtemp(prefix='hosted-input-stability-',dir=scratch))
    private=out/'root';private.mkdir();results={};commands=[]
    for directory in ('bin','lib','include','share'):
        if directory=='include':shutil.copytree(root/directory,private/directory)
        elif directory=='bin':(private/directory).mkdir()
        else:(private/directory).symlink_to(root/directory,target_is_directory=True)
    shutil.copyfile(root/'.aldor-build-profile',private/'.aldor-build-profile')
    # The wrapper always invokes the actual compiler. It changes only its own
    # private producer identity, deterministically simulating a concurrent update.
    actual=shlex.quote(str(root/'bin/aldor'));wrapper=private/'bin/aldor';marker=out/'changed'
    original='#!/bin/bash\nset -e\n'+actual+' "$@"\n'+'''for arg in "$@"; do
 case "$arg" in -Flsp=*)
  if [ ! -e '''+shlex.quote(str(marker))+''' ]; then
   printf '\\n# producer changed\\n' >> "${BASH_SOURCE[0]}"
   touch '''+shlex.quote(str(marker))+'''
  fi ;;
 esac
done
'''
    wrapper.write_text(original);wrapper.chmod(0o755)
    spec=importlib.util.spec_from_file_location('hosted_link',src/'hosted-link.py');hl=importlib.util.module_from_spec(spec);spec.loader.exec_module(hl)
    (out/'smoke.fm').write_text('''(Unit (DFmt (DDecl Globals (GDecl Clos "smoke" -1 4 0 Init) (GDecl SInt "value" -1 4 0 Foam))
(DDecl Consts (Decl Prog "smoke" -1 4)) (DDecl LocalEnv) (DDecl Fluids) (DDecl LocalEnv))
(DDef (Def (Const 0) (Prog 0 0 NOp 0 0 0 0 0 (DDecl Params) (DDecl Locals) (DFluid) (DEnv 4)
(Seq (Set (Glo 1) (SInt 42)) (Return (Values))))) (Def (Glo 0) (Clos (Env 0) (Const 0))) (Def (Glo 1) (SInt 0))))\n''')
    argv=[str(root/'bin/aldor'),'-Q0','-Fao','smoke.fm'];p=subprocess.run(argv,cwd=out,env=dict(os.environ,ALDORROOT=str(root),ALDORARGS=''),capture_output=True)
    (out/'generate.out').write_bytes(p.stdout);(out/'generate.err').write_bytes(p.stderr);commands.append(dict(argv=argv,exit=p.returncode))
    def check(name,ok,reason=''):results[name]=dict(passed=int(ok),failed=int(not ok),skipped=0,incomplete=0,reason=reason)
    check('actual-AO',p.returncode==0 and not p.stdout+p.stderr)
    cache=out/'cache'
    if CYGWIN:
        # Exercise a lowered-<digest>/module.lsp beyond MAX_PATH even
        # when the test runner supplies a short scratch directory.
        while len(sbcl_path(cache)) < 200:
            cache=cache/'long-sbcl-cache-path'
    linker=hl.HostedLinker(private,src,cache=cache);plan=linker.resolve(out/'smoke.ao',[])
    try:
        linker.prepare(plan,'SBCL',out/'unstable')
    except hl.LinkError as e:check('producer-update-rejected','changed during hosted lowering' in str(e),str(e))
    else:check('producer-update-rejected',False,'a changed producer published an old-identity lowering')
    check('no-uncommitted-receipt',not list(cache.glob('lowered-*/lowering.json')))
    # Returning to the original identity must regenerate, not reuse the product
    # of an interrupted/changed producer. The marker disables further mutation.
    wrapper.write_text(original);wrapper.chmod(0o755)
    retry=hl.HostedLinker(private,src,cache=cache);plan=retry.resolve(out/'smoke.ao',[])
    try:
        prepared=retry.prepare(plan,'SBCL',out/'retry')
        lowerings=[c for c in retry.commands if '-Flsp=' in ' '.join(c['argv'])]
        check('retry-regenerates',len(lowerings)>0)
        if shutil.which('sbcl'):
            driver=retry.driver(prepared,out/'retry','(assert (= |G-value| 42))')
            output=retry.execute(prepared,driver);check('actual-hosted-retry',b'HOSTED INIT PASS' in output)
    except hl.LinkError as e:check('actual-hosted-retry',False,str(e))
    # Changing the actual interface compiler options must select a different
    # cache entry, even when a harmless define produces identical code.
    saved_cxx=os.environ.get('HOST_CXX')
    os.environ['HOST_CXX']=shlex.join(shlex.split(saved_cxx or 'c++')+['-DALDOR_HOSTED_CACHE_PROBE=1'])
    try:
        different=hl.HostedLinker(private,src,cache=cache)
        check('interface-tool-options-key',different.helper!=retry.helper)
        commands.extend(different.commands)
    finally:
        if saved_cxx is None:os.environ.pop('HOST_CXX',None)
        else:os.environ['HOST_CXX']=saved_cxx
    saved=retry.helper.read_bytes();retry.helper.write_bytes(saved+b'cache-corruption')
    try:
        try:hl.HostedLinker(private,src,cache=cache)
        except hl.LinkError as e:check('interface-cache-corruption-rejected','AO interface cache' in str(e),str(e))
        else:check('interface-cache-corruption-rejected',False)
    finally:retry.helper.write_bytes(saved)
    # Host execution must preserve the same producer/configuration snapshot.
    if shutil.which('sbcl'):
        fresh=hl.HostedLinker(private,src,cache=cache)
        prepared=fresh.prepare(fresh.resolve(out/'smoke.ao',[]),'SBCL',out/'during-execution')
        post='(assert (= |G-value| 42)) (with-open-file (stream '+json.dumps(sbcl_path(private/'include/aldor.conf'))+' :direction :output :if-exists :append) (write-line "-- test input changed" stream))'
        driver=fresh.driver(prepared,out/'during-execution',post)
        try:fresh.execute(prepared,driver)
        except hl.LinkError as e:check('execution-input-update-rejected','changed during host execution' in str(e),str(e))
        else:check('execution-input-update-rejected',False)
        commands.extend(fresh.commands)
    elif os.environ.get('ALDOR_PRIMITIVE_REQUIRE_LISP')=='1':
        check('SBCL/required',False,'SBCL is required for actual host execution')
    else:results['SBCL/available']=dict(passed=0,failed=0,skipped=1,incomplete=0)
    commands.extend(linker.commands);commands.extend(retry.commands)
    counts={k:sum(v[k] for v in results.values()) for k in ('passed','failed','skipped','incomplete')};payload=dict(results=results,counts=counts,commands=commands,artifact_dir=str(out));text=json.dumps(payload,indent=2)+'\n';(out/'results.json').write_text(text)
    if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'):Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(text)
    print('Hosted input stability: '+str(counts)+'; artifacts: '+str(out));return int(bool(counts['failed'] or counts['incomplete']))


if __name__=='__main__':raise SystemExit(main())
