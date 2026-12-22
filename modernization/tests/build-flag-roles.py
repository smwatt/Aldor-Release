#!/usr/bin/env python3
# build-flag-roles.py: Real compiler/linker commands must use the
# configured headers and flag roles.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Real compiler/linker commands must use the configured headers and flag roles.

The tiny private prefix is a configuration fixture, not a GMP implementation.
No GMP arithmetic or provider execution is claimed by these controls.
"""
import argparse
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
from unittest.mock import patch
from instruction_compilers import build_compiler


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('build_root',type=Path);ap.add_argument('source_root',type=Path)
    a=ap.parse_args();root,src=a.build_root.resolve(),a.source_root.resolve()
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out=Path(tempfile.mkdtemp(prefix='build-flag-roles-',dir=scratch))
    prefix=out/'selected-prefix';(prefix/'include').mkdir(parents=True);(prefix/'lib').mkdir()
    (prefix/'include/gmp.h').write_text('#define ALDOR_SELECTED_HEADER 1\n')
    env=dict(os.environ,ALDORROOT=str(root),ALDOR_GMP_INCLUDE_DIR=str(prefix/'include'),
             ALDOR_GMP_LIB_DIR=str(prefix/'lib'),ALDORARGS='',PYTHONDONTWRITEBYTECODE='1')
    fields=('GLOBAL_CFLAGS','GLOBAL_CXXFLAGS','GLOBAL_LDFLAGS','ALDORARGS','HOST_CC','HOST_CXX')
    script='source "$1"; printf "%s\\0" '+ ' '.join('"${'+f+'-}"' for f in fields)
    results,commands={},[]
    def check(label,ok):results[label]=dict(passed=int(ok),failed=int(not ok),skipped=0,incomplete=0)
    def run(label,argv,environment=env):
        argv=list(map(str,argv));p=subprocess.run(argv,cwd=out,env=environment,capture_output=True,timeout=120)
        (out/(label+'.out')).write_bytes(p.stdout);(out/(label+'.err')).write_bytes(p.stderr)
        commands.append(dict(label=label,argv=argv,exit=p.returncode));return p
    p=run('configuration',['bash','-c',script,'flag-probe',src/'build-fns.sh'])
    check('configuration',p.returncode==0 and not p.stderr)
    if p.returncode:return 1
    config=dict(zip(fields,p.stdout.decode().split('\0')[:-1]))
    (out/'flags.json').write_text(json.dumps(config,indent=2)+'\n')
    # The distribution copies shared runtime sources beside CMM's alternate
    # store.h. Its allocator ignores kinds, so normal-Store equality assertions
    # must not require definitions absent from that interface.
    cmm=out/'cmm';cmm.mkdir()
    cmm_source=src/'aldor/contrib/frisco/foam'
    files=re.search(r'FoamFiles="(.*?)"',
                    (cmm_source/'build.sh').read_text(),re.S)[1].split()
    for name in files:shutil.copyfile(src/'aldor/src'/name,cmm/name)
    shutil.copyfile(cmm_source/'store.h',cmm/'store.h')
    for name in ('foam_c','bigint'):
        p=run('CMM-'+name,[*shlex.split(config['HOST_CXX']),*shlex.split(config['GLOBAL_CXXFLAGS']),
            '-DFOAM_RTS','-DNDEBUG','-I'+str(src/'aldor/contrib/frisco/cmm'),
            '-I'+str(root/'include'),'-fsyntax-only',cmm/(name+'.cpp')])
        check('CMM/'+name+'/alternate-Store-compilation',p.returncode==0 and not p.stderr)
    flags={name:shlex.split(config[name]) for name in ('GLOBAL_CFLAGS','GLOBAL_CXXFLAGS','GLOBAL_LDFLAGS','ALDORARGS')}
    check('no-default-blanket-warning-suppression',not any('-Wno-' in f for fs in flags.values() for f in fs))
    marker=out/'compiler-argv.jsonl'
    wrapper=out/'compiler-role-check.py'
    wrapper.write_text('#!'+sys.executable+'\n'+'''import json,os,pathlib,shlex,sys
args=sys.argv[1:]
with pathlib.Path(os.environ['ROLE_ARGV']).open('a') as log:log.write(json.dumps(args)+'\\n')
if 'smoke.c' in args:
    args=['-include',os.environ['ROLE_INCLUDE_ASSERTION']]+args
if '-c' in args and any(a.startswith(('-L','-l','-Wl,')) for a in args):
    print('link-only option passed to compile-only command',file=sys.stderr);sys.exit(86)
os.execvp(shlex.split(os.environ['ROLE_COMPILER'])[0],shlex.split(os.environ['ROLE_COMPILER'])+args)
''')
    wrapper.chmod(0o755)
    body='#include <gmp.h>\n#ifndef ALDOR_SELECTED_HEADER\n#error wrong configured header selected\n#endif\n'
    (out/'selected-header-check.h').write_text(body)
    (out/'probe.c').write_text(body+'int role_value(void){return 42;}\n')
    (out/'probe.cpp').write_text(body+'static_assert(__cplusplus >= 202002L);\nint role_cpp(){return 42;}\n')
    for lang,compiler,options,file in [('C99',config['HOST_CC'],flags['GLOBAL_CFLAGS'],'probe.c'),
                                      ('CXX20',config['HOST_CXX'],flags['GLOBAL_CXXFLAGS'],'probe.cpp')]:
        e=dict(env,ROLE_COMPILER=compiler,ROLE_ARGV=str(marker))
        helper='ccCmd' if lang=='C99' else 'cxxCmd'
        tool_env='ALDOR_CC' if lang=='C99' else 'ALDOR_CXX'
        e[tool_env]=str(wrapper)
        p=run(lang+'-compile-role',['bash','-c','source "$1"; '+helper+' -c "$2" -o "$3"','compile-role',src/'build-fns.sh',file,lang+'.o'],e)
        check(lang+'/compile-role',p.returncode==0 and not p.stderr)
        p=run(lang+'-header-priority',['bash','-c','source "$1"; '+helper+' -c "$2" -o "$3"','header-role',src/'build-fns.sh',file,lang+'-header.o'])
        check(lang+'/configured-header-priority',p.returncode==0 and not p.stderr)
    (out/'library.c').write_text('int role_value(void){return 42;}\n')
    p=run('library-object',[*shlex.split(config['HOST_CC']),'-std=c99','-c','library.c','-o','library.o'])
    check('fixture-native-object',p.returncode==0 and not p.stderr)
    p=run('library-archive',['ar','cr',prefix/'lib/libb435_role_fixture.a','library.o'])
    check('fixture-native-archive',p.returncode==0 and not p.stderr)
    (out/'main.c').write_text('extern int role_value(void);int main(void){return role_value()!=42;}\n')
    p=run('native-link',['bash','-c','source "$1"; ccCmd "$2" -lb435_role_fixture -o "$3"','link-role',src/'build-fns.sh',out/'main.c',out/'native'])
    check('native-link-search-role',p.returncode==0 and not p.stderr)
    if p.returncode==0:
        p=run('native-execute',[out/'native']);check('actual-native-result',p.returncode==0 and not p.stdout+p.stderr)
    (out/'smoke.fm').write_text('''(Unit (DFmt (DDecl Globals (GDecl Clos "smoke" -1 4 0 Init))
(DDecl Consts (Decl Prog "smoke" -1 4)) (DDecl LocalEnv) (DDecl Fluids) (DDecl LocalEnv))
(DDef (Def (Const 0) (Prog 0 0 NOp 0 0 0 0 0 (DDecl Params) (DDecl Locals) (DFluid) (DEnv 4)
(Seq (Return (Values))))) (Def (Glo 0) (Clos (Env 0) (Const 0)))))''')
    e=dict(env,ROLE_COMPILER=config['HOST_CC'],ROLE_ARGV=str(marker),ROLE_INCLUDE_ASSERTION=str(out/'selected-header-check.h'))
    p=run('actual-generated-object',[root/'bin/aldor',*flags['ALDORARGS'],'-Ccc='+str(wrapper),'-Fo','smoke.fm'],e)
    check('actual-generated-C-object-role',p.returncode==0 and not p.stdout+p.stderr and (out/'smoke.o').is_file())
    e=dict(env,ROLE_COMPILER=config['HOST_CC'],ROLE_ARGV=str(marker),ROLE_INCLUDE_ASSERTION=str(out/'selected-header-check.h'))
    (out/'smoke.o').unlink(missing_ok=True)
    p=run('actual-generated-link',[root/'bin/aldor',*flags['ALDORARGS'],'-Ccc='+str(wrapper),'-Clink='+str(wrapper),'-Clib=b435_role_fixture','-laxllib','-Fx=generated-program','smoke.fm'],e)
    check('actual-generated-native-link-role',p.returncode==0 and not p.stderr and (out/'generated-program').is_file())
    if p.returncode==0:
        p=run('generated-execute',[out/'generated-program']);check('actual-generated-execution',p.returncode==0 and not p.stdout+p.stderr)
    p=run('repeat-configuration',['bash','-c','source "$1"; first=$ALDORARGS; source "$1"; [ "$first" = "$ALDORARGS" ]','repeat-configuration',src/'build-fns.sh'])
    check('configuration-remains-idempotent',p.returncode==0 and not p.stdout+p.stderr)
    # Exercise the real private-builder environment without building a compiler.
    # A deliberately failing subprocess fixture stops before product validation.
    fixture=out/'historical environment';fixture.mkdir()
    captured=[]
    def child(argv,**kwargs):
        captured.append(kwargs['env'])
        return subprocess.CompletedProcess(argv,1,'environment fixture','')
    with patch.dict(os.environ,ALDOR_MACOS_SDK=str(fixture),SDKROOT='obsolete SDK'):
        with patch('instruction_compilers.subprocess.run',side_effect=child), patch('instruction_compilers.subprocess.check_output',return_value='environment fixture'):
            try:
                build_compiler(fixture,out/'historical-child', '1')
            except ValueError as error:
                check('historical-child-deliberate-failure',str(error).startswith('complete optimized compiler build failed'))
    check('historical-child-selected-SDKROOT',len(captured)==1 and captured[0].get('SDKROOT')==str(fixture) and 'ALDOR_MACOS_SDK' not in captured[0])
    counts={k:sum(row[k] for row in results.values()) for k in ('passed','failed','skipped','incomplete')}
    data=dict(results=results,counts=counts,commands=commands,artifact_dir=str(out),configuration_fixture=str(prefix))
    text=json.dumps(data,indent=2)+'\n';(out/'results.json').write_text(text)
    if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'):Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(text)
    print('Build flag roles: '+str(counts)+'; artifacts: '+str(out))
    return int(bool(counts['failed'] or counts['incomplete']))


if __name__=='__main__':raise SystemExit(main())
