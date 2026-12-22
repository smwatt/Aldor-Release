#!/usr/bin/env python3
# musttail_support.py: Focused C musttail capability and release-gate
# dispatch, never a version guess.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Focused C musttail capability and release-gate dispatch, never a version guess."""
import argparse,json,os,shlex,subprocess,sys,tempfile
from pathlib import Path

PROBE=r'''#include <stdint.h>
typedef uintptr_t W;
typedef W (*Fn)(void *,W,W,W);
__attribute__((noinline)) W end(void *e,W a,W b,W c) { (void)e; return a+b+c; }
__attribute__((noinline)) W direct(void *e,W a,W b,W c) {
    __attribute__((musttail)) return end(e,a,b,c);
}
__attribute__((noinline)) W indirect(void *e,W a,W b,W c) {
    Fn volatile f=end; __attribute__((musttail)) return f(e,a,b,c);
}
int main(void) { return direct(0,10,20,12)!=42 || indirect(0,10,20,12)!=42; }
'''

def probe(directory,cc=None):
    out=Path(directory);out.mkdir(parents=True,exist_ok=True)
    cc=cc or shlex.split(os.environ.get('HOST_CC',os.environ.get('CC','cc')))
    commands=[];result=dict(status='INCOMPLETE',reason='',compiler=cc,commands=commands,artifact_dir=str(out))
    def run(label,argv,**kwargs):
        p=subprocess.run(list(map(str,argv)),text=True,capture_output=True,timeout=30,**kwargs)
        (out/(label+'.out')).write_text(p.stdout);(out/(label+'.err')).write_text(p.stderr)
        commands.append(dict(label=label,argv=list(map(str,argv)),exit=p.returncode));return p
    flags=['-std=c99','-pedantic-errors','-Werror','-O2']
    try:
        (out/'base.c').write_text('int main(void){return 0;}\n')
        p=run('base-compile',cc+flags+[out/'base.c','-o',out/'base'])
        if p.returncode:result['reason']='baseline C compiler probe failed';return result
        p=run('base-execute',[out/'base'])
        if p.returncode:result['reason']='baseline executable cannot run';return result
        text='#ifndef __has_attribute\n0\n#else\n__has_attribute(musttail)\n#endif\n'
        p=run('feature',cc+['-std=c99','-E','-P','-x','c','-'],input=text)
        if p.returncode or p.stdout.strip() not in ('0','1'):
            result['reason']='C musttail feature probe inconclusive';return result
        if p.stdout.strip()=='0':
            result.update(status='SKIP',reason='compiler reports no C musttail attribute; ordinary-call/ABI controls remain required');return result
        (out/'tail.c').write_text(PROBE)
        p=run('tail-compile',cc+flags+[out/'tail.c','-o',out/'tail'])
        if p.returncode:result.update(status='FAIL',reason='advertised musttail fails eligible direct/indirect compilation');return result
        p=run('tail-execute',[out/'tail'])
        if p.returncode:result.update(status='FAIL',reason='eligible direct/indirect musttail execution failed');return result
        args=','.join(['W']*25);values=','.join(['a']*25)
        (out/'ineligible.c').write_text('typedef unsigned long W;\nextern W many('+args+');\nW bad(W a){__attribute__((musttail)) return many('+values+');}\n')
        p=run('ineligible',cc+flags+['-c',out/'ineligible.c','-o',out/'ineligible.o'])
        if p.returncode==0:result.update(status='FAIL',reason='compiler accepted stack-ineligible mandatory tail call');return result
        result.update(status='PASS',reason='direct/indirect strict-C99 musttail executes; ineligible tail call rejected')
        return result
    except (OSError,subprocess.TimeoutExpired) as exc:
        result['reason']=str(exc);return result
    finally:
        (out/'capability.json').write_text(json.dumps(result,indent=2)+'\n')

def native_profiles(directory):
    result=probe(Path(directory)/'musttail-capability')
    if result['status']=='INCOMPLETE':
        print('C musttail capability INCOMPLETE: '+result['reason'],flush=True)
        raise SystemExit(78)
    if result['status']=='FAIL':
        raise RuntimeError(result['reason'])
    profiles=[('legacy','-Qno-musttail')]
    if result['status']=='PASS':profiles.append(('n3v2','-Qmusttail'))
    else:print('n3v2 native: SKIP — '+result['reason'],flush=True)
    return profiles,result

# These gates specifically require native mandatory-tail execution. Mixed ABI,
# cleanup and interpreter suites are deliberately not skipped as a whole.
def requires_musttail(name):
    return name.startswith('c-musttail-') and name not in ('c-musttail-scalar-fixture-labels','c-musttail-stage4b')

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('build_root',type=Path);ap.add_argument('name');ap.add_argument('command',nargs=argparse.REMAINDER)
    a=ap.parse_args();root=a.build_root.resolve()
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out=Path(tempfile.mkdtemp(prefix='musttail-capability-',dir=scratch))
    command=a.command[1:] if a.command[:1]==['--'] else a.command
    if command and not requires_musttail(a.name):return subprocess.call(command)
    result=probe(out)
    print('C musttail capability: '+result['status']+' — '+result['reason'],flush=True)
    if result['status']=='SKIP':return 77
    if result['status']=='INCOMPLETE':return 78
    if result['status']=='FAIL':return 1
    command=a.command[1:] if a.command[:1]==['--'] else a.command
    if not command:return 0
    return subprocess.call(command)
if __name__=='__main__':raise SystemExit(main())
