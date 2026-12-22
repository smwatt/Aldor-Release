#!/usr/bin/env python3
# unicl-native-toolchain.py: Actual unicl compile/link calls must use the
# selected native build tools.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Actual unicl compile/link calls must use the selected native build tools."""
import argparse,json,os,pathlib,re,shlex,shutil,subprocess,sys,tempfile


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('build_root',type=pathlib.Path);ap.add_argument('source_root',type=pathlib.Path)
    a=ap.parse_args();root,src=a.build_root.resolve(),a.source_root.resolve()
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out=pathlib.Path(tempfile.mkdtemp(prefix='unicl-native-toolchain-',dir=scratch))
    env=dict(os.environ,ALDORROOT=str(root))
    cc=shlex.split(env.get('HOST_CC','cc'));results={};commands=[]
    def check(name,ok):results[name]=dict(passed=int(ok),failed=int(not ok),skipped=0,incomplete=0)
    def run(label,argv,e=env):
        argv=list(map(str,argv));p=subprocess.run(argv,cwd=out,env=e,capture_output=True,timeout=120)
        (out/(label+'.out')).write_bytes(p.stdout);(out/(label+'.err')).write_bytes(p.stderr)
        commands.append(dict(label=label,argv=argv,exit=p.returncode));return p
    log=out/'tools.jsonl'
    wrappers={}
    for role in ('compile','link','configured'):
        p=out/(role+' driver; literal')
        p.write_text('#!'+sys.executable+'\n'+'''import json,os,pathlib,sys
with pathlib.Path(os.environ['NATIVE_DRIVER_LOG']).open('a') as f:
 f.write(json.dumps(dict(role='''+repr(role)+''',argv=sys.argv[1:],unicl=os.environ.get('UNICL','')))+'\\n')
argv=json.loads(os.environ['NATIVE_DRIVER_REAL_CC'])+sys.argv[1:]
os.execv(argv[0],argv)
''');p.chmod(0o755);wrappers[role]=p
    actual=[shutil.which(cc[0]) or cc[0],*cc[1:]]
    e=dict(env,ALDOR_UNICL_CC=str(wrappers['compile']),ALDOR_UNICL_LINK=str(wrappers['link']),NATIVE_DRIVER_LOG=str(log),NATIVE_DRIVER_REAL_CC=json.dumps(actual))
    sdk_alias=None
    if sys.platform=='darwin':
        sdk=pathlib.Path(env.get('ALDOR_MACOS_SDK') or subprocess.check_output(['xcrun','--show-sdk-path'],text=True).strip())
        sdk_alias=out/'SDK with spaces';sdk_alias.symlink_to(sdk,target_is_directory=True)
        e.update(ALDOR_MACOS_SDK=str(sdk_alias),SDKROOT=str(sdk))
    (out/'probe.c').write_text('#include <stdio.h>\nint main(void){volatile int a=19,b=23;return a+b!=42;}\n')
    def calls():return [json.loads(l) for l in log.read_text().splitlines()] if log.exists() else []
    for mode,flags in [('ordinary',[]),('stdc',['-Wstdc'])]:
        p=run(mode+'-compile',[root/'bin/unicl',*flags,'-c','probe.c'],e)
        check(mode+'/compile',not p.returncode and not p.stdout+p.stderr and (out/'probe.o').is_file())
        if (out/'probe.o').is_file():shutil.move(out/'probe.o',out/(mode+'.o'))
        p=run(mode+'-link',[root/'bin/unicl',*flags,mode+'.o','-o',mode],e)
        check(mode+'/link',not p.returncode and not p.stdout+p.stderr and (out/mode).is_file())
        if (out/mode).is_file():
            p=run(mode+'-execute',[out/mode],e);check(mode+'/actual-result',not p.returncode and not p.stdout+p.stderr)
    check('actual-native-driver-identities',[r['role'] for r in calls()]==['compile','link','compile','link'])
    if sdk_alias:
        check('literal-SDK-argv',len(calls())==4 and all('-isysroot' in r['argv'] and r['argv'][r['argv'].index('-isysroot')+1]==str(sdk_alias) for r in calls()))
    (out/'invalid.c').write_text('#error expected_native_driver_failure\n')
    p=run('native-compiler-failure',[root/'bin/unicl','-c','invalid.c'],e)
    check('real-native-compiler-failure-propagates',p.returncode==1 and b'expected_native_driver_failure' in p.stderr and calls()[-1]['role']=='compile')
    # An explicit custom configuration is an independent caller contract.
    # Build defaults must not hijack deliberately selected foreign drivers.
    config=out/'custom.conf'
    original=(root/'include/aldor.conf').read_text()
    config.write_text(re.sub(r'(?m)^(\s*(?:std-)?(?:cc|link)-name\s*=).*$',lambda m:m[1]+' '+str(wrappers['configured']),original))
    p=run('configured-compile',[root/'bin/unicl','-Wconfig='+str(config),'-c','probe.c'],e)
    check('explicit-config-preserved',not p.returncode and not p.stdout+p.stderr and (out/'probe.o').is_file() and calls()[-1]['role']=='configured')
    p=run('foreign-system-preserved',[root/'bin/unicl','-Wsys=gcc','-Wn','-Wv','-c','probe.c'],e)
    check('explicit-foreign-system-preserved',not p.returncode and not p.stderr and 'driver; literal' not in p.stdout.decode() and 'Exec:' in p.stdout.decode())
    if sys.platform.startswith('linux') and sys.maxsize > 2**32:
        for option in ('-Wsys=', '-WSYS='):
            for system in ('linux', 'linux64'):
                key = option[2:-1] + '-' + system
                p = run(key, [root/'bin/unicl', option + system, '-Wn', '-Wv', '-c', 'probe.c'], e)
                check(key, not p.returncode and not p.stderr and b'Exec:' in p.stdout
                      and option.encode() not in p.stdout
                      and (b'driver; literal' in p.stdout) == (system == 'linux64'))
        # Follow CONFIGSYS through Aldor's hidden UNICL arguments to the
        # actual C compiler and linker, including generated initialization.
        p = run('platform', [root/'bin/platform'])
        check('linux64/platform', p.returncode == 0 and not p.stderr
              and p.stdout.strip() == b'linux64 - LINUX')
        check('linux64/installed-config',
              (root/'include/aldor.conf').read_bytes() == (src/'aldor/src/aldor.conf').read_bytes())
        (out/'hello.as').write_text('#include "axllib"\nimport from SingleInteger;\n'
                                    'print << (40 + 2) << newline;\n')
        native = dict(e, CC='unicl', UNICL='', ALDORARGS='',
                      PATH=str(root/'bin') + os.pathsep + e['PATH'])
        start = len(calls())
        p = run('aldor-linux64', [root/'bin/aldor', '-Q0', '-laxllib',
                                  '-Fc', '-Fx=hello', 'hello.as'], native)
        tools = calls()[start:]
        check('linux64/compile-link', p.returncode == 0 and not p.stdout + p.stderr
              and (out/'hello').is_file())
        check('linux64/propagation', len(tools) >= 2 and tools[-1]['role'] == 'link'
              and all(t['role'] == 'compile' for t in tools[:-1])
              and all('-Wsys=linux64' in t['unicl'].split() for t in tools))
        if (out/'hello').is_file():
            p = run('execute-linux64', [out/'hello'], native)
            check('linux64/result', p.returncode == 0 and not p.stderr and p.stdout == b'42\n')
    if sys.platform == 'cygwin':
        (out/'hello.as').write_text('#include "axllib"\nimport from SingleInteger;\n'
                                    'print << (40 + 2) << newline;\n')
        for attempt in ('first', 'repeat'):
            p = run(attempt, [root/'bin/aldor', '-laxllib', '-Fx=hello', 'hello.as'])
            check('cygwin/' + attempt, p.returncode == 0 and (out/'hello.exe').is_file())
        if (out/'hello.exe').is_file():
            p = run('execute-cygwin', [out/'hello.exe'])
            check('cygwin/result', p.returncode == 0 and p.stdout == b'42\n')
        (out/'plain').write_text('keep me')
        p = run('plain', [root/'bin/aldor', '-laxllib', '-Fx=plain', 'hello.as'])
        check('cygwin/preserve-plain', p.returncode == 0 and (out/'plain.exe').is_file()
              and (out/'plain').read_text() == 'keep me')
    # Default portable configuration remains available outside a build.
    plain=dict(env);plain.pop('ALDOR_UNICL_CC',None);plain.pop('ALDOR_UNICL_LINK',None)
    p=run('portable-default',[root/'bin/unicl','-Wn','-Wv','-c','probe.c'],plain)
    check('portable-default-preserved',not p.returncode and not p.stderr and 'driver; literal' not in p.stdout.decode() and 'Exec:' in p.stdout.decode())
    # The real build environment must replace inherited no-execute/config
    # options, and publish the selected native tools for child scripts.
    hostile=dict(env,UNICL='-Wn -Wconfig=/missing/old.conf',ALDOR_UNICL_CC='/missing/cc',ALDOR_UNICL_LINK='/missing/link')
    p=run('build-environment',['bash','-c','source "$1"; printf "%s\\0" "$ALDOR_UNICL_CC" "$ALDOR_UNICL_LINK" "$UNICL" "$HOST_CC"','environment',src/'build-fns.sh'],hostile)
    fields=p.stdout.decode().split('\0')[:-1]
    check('build-environment-native-tools',not p.returncode and not p.stderr and len(fields)==4 and fields[0]==fields[1]==fields[3])
    check('build-environment-rejects-stale-options',len(fields)==4 and '-Wn' not in fields[2] and '/missing/' not in fields[2])
    counts={k:sum(r[k] for r in results.values()) for k in ('passed','failed','skipped','incomplete')}
    text=json.dumps(dict(results=results,counts=counts,commands=commands,actual_cc=actual,artifact_dir=str(out)),indent=2)+'\n'
    (out/'results.json').write_text(text)
    if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'):pathlib.Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(text)
    print('Unicl native toolchain: '+str(counts)+'; artifacts: '+str(out))
    return int(bool(counts['failed'] or counts['incomplete']))


if __name__=='__main__':raise SystemExit(main())
