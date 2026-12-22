#!/usr/bin/env python3
# build-private.py: Build only AldorStd using a read-only compiler and an
# owned output root.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Build only AldorStd using a read-only compiler and an owned output root.

This delegates compilation/archive construction to build.sh. It does not build
or install a compiler, change vCurrent, or use a distribution build directory.
"""
from pathlib import Path
import argparse,hashlib,json,os,shutil,subprocess,time

def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--compiler-root',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--source',type=Path,help='Read-only AldorStd source snapshot; defaults to this library');a=p.parse_args()
    compiler=a.compiler_root.resolve();out=a.output.resolve();library=(a.source or Path(__file__).resolve().parent).resolve()
    if compiler==out or compiler in out.parents or out in compiler.parents:p.error('Output must be separate from the input installation')
    profile=compiler/'.aldor-build-profile'
    if not(compiler/'bin/aldor').is_file()or not profile.is_file():p.error('Select a coherent installed compiler with its build profile')
    options=dict(line.split('=',1)for line in profile.read_text().splitlines()if'='in line)
    if options.get('boxing')not in['1','2']:p.error('Unrecognized Box profile; do not guess its ABI')
    marker=out/'aldorstd-private.json'
    if out.exists()and any(out.iterdir())and not marker.is_file():p.error('Nonempty output is not an owned AldorStd build area')
    if marker.exists()and json.loads(marker.read_text())['compilerRoot']!=str(compiler):p.error('Use a separate output for a different compiler')
    out.mkdir(parents=True,exist_ok=True)
    # Validate every directory before copying headers or creating output links.
    # A retained marker does not prove that its directories remain unaliased.
    root=out/'installation'
    for dst in [root,root/'include',root/'lib']:
        if dst.is_symlink() or (dst.exists() and not dst.is_dir()):
            raise RuntimeError('Refusing an aliased output directory: '+str(dst))
        if out not in dst.resolve().parents:
            raise RuntimeError('Output directory escapes the owned build area: '+str(dst))
        dst.mkdir(exist_ok=True)
    for name in ['include/aldorstd.as','include/aldorstd-internal','lib/libaldorstd.al','lib/libaldorstd.a']:
        dst=root/name
        if dst.is_symlink() or root not in dst.resolve().parents:
            raise RuntimeError('Refusing an aliased AldorStd output: '+str(dst))
    # build.sh writes these specific files after the directory checks above.
    internal=[root/'include/aldorstd-internal'/Path(n).name
              for n in (library/'src/headers.list').read_text().splitlines() if n]
    for dst in [root/'.aldor-build-profile',*internal]:
        if dst.is_symlink() or root not in dst.resolve().parents:
            raise RuntimeError('Refusing an aliased library write: '+str(dst))
    watched=['bin/aldor','lib/libfoam.a','lib/libfoamlib.a','lib/libaxllib.al','lib/libaxllib.a','.aldor-build-profile']
    before={n:digest(compiler/n)for n in watched}
    record=dict(compilerRoot=str(compiler),outputRoot=str(root),compilerProducts=before,sourceHashes={str(f.relative_to(library)):digest(f)for f in [library/'build.sh',*sorted((library/'src').rglob('*'))]if f.is_file()})
    marker.write_text(json.dumps(record,indent=2)+'\n')
    for name in ['bin','toolbin','share']:
        q=root/name
        if not q.exists():q.symlink_to(compiler/name,target_is_directory=True)
        if q.resolve()!=(compiler/name).resolve():raise RuntimeError('Unexpected tool directory: '+str(q))
    for name in ['include','lib']:
        d=root/name;d.mkdir(exist_ok=True)
        for src in (compiler/name).iterdir():
            if(name=='include'and src.name.startswith('aldorstd'))or(name=='lib'and src.name.startswith('libaldorstd')):continue
            dst=d/src.name
            if name=='include' and dst.is_symlink():
                raise RuntimeError('Refusing an aliased copied header: '+str(dst))
            if dst.exists():continue
            if name=='lib':dst.symlink_to(src,target_is_directory=src.is_dir())
            elif src.is_dir():shutil.copytree(src,dst)
            else:shutil.copyfile(src,dst)
    for name in ['include/aldorstd.as','include/aldorstd-internal','lib/libaldorstd.al','lib/libaldorstd.a']:
        dst=root/name
        if dst.is_symlink()or root not in dst.resolve().parents:raise RuntimeError('Refusing an aliased AldorStd output: '+str(dst))
    shutil.copyfile(profile,root/'.aldor-build-profile');tmp=out/'tmp';tmp.mkdir(exist_ok=True)
    cc=options['cc'];cxx=options['cxx'];toolchain='gcc'if'gcc'in cc else'clang'if'clang'in cc else None
    if toolchain is None:p.error('Unsupported private-build toolchain: '+cc)
    env=dict(os.environ,ALDORROOT=str(root),PATH=str(root/'bin')+':'+str(root/'toolbin')+':'+os.environ['PATH'],ALDOR_TOOLCHAIN=toolchain,ALDOR_CC=cc,ALDOR_CXX=cxx,CC=cc,CXX=cxx,ALDOR_BOX_REP='NanBox'if options['boxing']=='2'else'LoBox',TMPDIR=str(tmp),ALDORTMP=str(tmp),PYTHONDONTWRITEBYTECODE='1')
    start=time.monotonic()
    with(out/'build.log').open('w')as log:result=subprocess.run(['bash',library/'build.sh','build'],cwd=out,env=env,stdout=log,stderr=subprocess.STDOUT)
    after={n:digest(compiler/n)for n in watched};record.update(buildExit=result.returncode,seconds=time.monotonic()-start,compilerUnchanged=before==after,profile=options,scope='New AldorStd products and copied headers; all compiler and non-Std libraries remain read-only inputs')
    if result.returncode==0:record['archives']={n:digest(root/'lib'/n)for n in ['libaldorstd.al','libaldorstd.a']}
    marker.write_text(json.dumps(record,indent=2)+'\n')
    print(('PASS'if result.returncode==0 and before==after else'FAIL')+' private AldorStd build: '+str(root))
    if before!=after:raise RuntimeError('Input compiler changed during library build')
    raise SystemExit(result.returncode)
if __name__=='__main__':main()
