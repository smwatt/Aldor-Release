#!/usr/bin/env python3
# guile-native-entries.py: Actual native float decomposition foreign
# entries and real Guile file/argv IO.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Actual native float decomposition foreign entries and real Guile file/argv IO."""
import argparse,json,os,shutil,subprocess,tempfile
from pathlib import Path
from native_test_toolchain import cc_command,cxx_command


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('build_root',type=Path);ap.add_argument('source_root',type=Path);a=ap.parse_args()
    root,src=a.build_root.resolve(),a.source_root.resolve()
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out=Path(tempfile.mkdtemp(prefix='guile-native-entries-',dir=scratch))
    results={};commands=[]
    def check(name,ok,n=1):results[name]=dict(passed=n if ok else 0,failed=int(not ok),skipped=0,incomplete=0)
    def run(name,argv):
        p=subprocess.run(list(map(str,argv)),cwd=out,capture_output=True,timeout=120,env=dict(os.environ,GUILE_AUTO_COMPILE='0'))
        (out/(name+'.out')).write_bytes(p.stdout);(out/(name+'.err')).write_bytes(p.stderr);commands.append(dict(argv=list(map(str,argv)),exit=p.returncode));return p
    body=['#include "foam_c.h"','#include <stdio.h>','#include <stdint.h>','#include <string.h>','int main(void){']
    samples={32:[0,0x80000000,1,0x00800000,0x3f800000,0xbfa00000,0x7f7fffff,0x7f800000,0x7fc00000],64:[0,0x8000000000000000,1,0x10000000000000,0x3ff0000000000000,0xbff4000000000000,0x7fefffffffffffff,0x7ff0000000000000,0x7ff8000000000000]}
    for w,pre in [(32,'SFlo'),(64,'DFlo')]:
        for b in samples[w]:
            body+=['{'+('uint32_t' if w==32 else 'uint64_t')+' bits='+('UINT32_C' if w==32 else 'UINT64_C')+'('+str(b)+'); '+('float' if w==32 else 'double')+' value; memcpy(&value,&bits,sizeof value);']
            for op in ('Exponent','Mantissa'):body+=['printf("'+pre+op+' '+str(b)+' %s\\n",fiBIntToString(fi'+pre+op+'(value)));']
            body+=['}']
    body+=['return 0;}'];(out/'native.c').write_text('\n'.join(body)+'\n')
    p=run('native-compile',[*cc_command(),'-std=c99','-pedantic-errors','-I'+str(root/'include'),'-c','native.c','-o','native.o']);check('C99/compile',p.returncode==0 and not p.stderr)
    p=run('native-link',[*cxx_command(),'native.o',root/'lib/libfoam.a','-lm','-o','native']);check('C99/link',p.returncode==0 and not p.stderr)
    p=run('native-execute',[out/'native']);check('native/execute',p.returncode==0 and not p.stderr)
    assertions=[]
    for line in p.stdout.decode().splitlines():
        op,bits,value=line.split();w=32 if op.startswith('S') else 64
        assertions.append('(check (= (|fi'+op+'| (|FoamBitsFloat'+str(w)+'| '+bits+')) '+value+'))')
    assertions+=['''(check (and (= |G-mainArgc| (length (command-line))) (equal? (map lit->string (vector->list |G-mainArgv|)) (command-line))))''',
    '''(let ((port (|fiFopen| (|MakeLit| "actual-foreign-file") (|MakeLit| "wb"))))
         (check (output-port? port)) (check (= (|fiFputc| 65 port) 65)) (close-port port))''',
    '''(let ((port (|fiFopen| (|MakeLit| "actual-foreign-file") (|MakeLit| "rb"))))
         (check (input-port? port)) (check (char=? (read-char port) #\\A)) (close-port port))''',
    '''(check (null? (|fiFopen| (|MakeLit| "missing/actual-file") (|MakeLit| "rb"))))''']
    # Count every actual assertion, including those inside the IO forms.
    count=sum(s.count('(check ') for s in assertions)
    fixture=out/'checks.scm';fixture.write_text('(define (check ok) (unless ok (error "native entry contract")))\n'+'\n'.join(assertions)+'\n(display "NATIVE ENTRIES PASS\\n")\n')
    if shutil.which('guile'):
        for mode in ('source','compiled'):
            load='(load '+json.dumps(str(fixture))+')' if mode=='source' else '(load-compiled (compile-file '+json.dumps(str(fixture))+' #:env (current-module) #:output-file '+json.dumps(str(out/'checks.go'))+'))'
            driver=out/(mode+'.scm');driver.write_text('(use-modules (system base compile))\n(load '+json.dumps(str(root/'lib/foam_s.scm'))+')\n'+load+'\n')
            p=run(mode,['guile','--no-auto-compile','-s',driver,'argument with spaces']);check('Guile/'+mode,p.returncode==0 and not p.stderr and p.stdout==b'NATIVE ENTRIES PASS\n',count)
    else:
        required=os.environ.get('ALDOR_PRIMITIVE_REQUIRE_SCHEME')=='1';results['Guile/available']=dict(passed=0,failed=int(required),skipped=int(not required),incomplete=0)
    counts={k:sum(v[k] for v in results.values()) for k in ('passed','failed','skipped','incomplete')};data=dict(results=results,counts=counts,commands=commands,artifact_dir=str(out));text=json.dumps(data,indent=2)+'\n';(out/'results.json').write_text(text)
    if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'):Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(text)
    print('Guile native entries: '+str(counts)+'; artifacts: '+str(out));return int(bool(counts['failed'] or counts['incomplete']))


if __name__=='__main__':raise SystemExit(main())
