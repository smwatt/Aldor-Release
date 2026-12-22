#!/usr/bin/env python3
# native-control.py: Create an owned native-library control from identical
# installed AO members.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Create an owned native-library control from identical installed AO members.

This rebuilds only AldorStd's native archive. Compiler/runtime/historical archive
bytes are copied unchanged. It never modifies the input installation.
"""
from pathlib import Path
import argparse,hashlib,json,os,shutil,subprocess
p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--cc',required=True);p.add_argument('--optimization',choices=['O1','O2','O3'],default='O3');a=p.parse_args()
src=a.root.resolve();out=a.output.resolve();out.mkdir(parents=True,exist_ok=True);rt=out/'installation';work=out/'native';work.mkdir(exist_ok=True)
assert rt!=src and src not in out.parents and out not in src.parents
if not rt.exists():
    rt.mkdir()
    for name in ['bin','toolbin','include','lib','share']:
        if(src/name).exists():shutil.copytree(src/name,rt/name,symlinks=True)
    if(src/'.aldor-build-profile').exists():shutil.copy2(src/'.aldor-build-profile',rt)
env=dict(os.environ,ALDORROOT=str(rt),PATH=str(rt/'bin')+':/opt/local/bin:'+os.environ['PATH'],PYTHONDONTWRITEBYTECODE='1');commands=[]
def run(label,args):
    args=list(map(str,args));r=subprocess.run(args,cwd=work,env=env,text=True,capture_output=True,timeout=120)
    (work/(label+'.out')).write_text(r.stdout);(work/(label+'.err')).write_text(r.stderr);commands.append(dict(argv=args,exit=r.returncode))
    (out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
    if r.returncode:raise RuntimeError(label+': '+r.stdout+r.stderr)
run('extract',['ar','x',rt/'lib/libaldorstd.al']);objects=[];members={}
for ao in sorted(work.glob('*.ao')):
    members[ao.name]=hashlib.sha256(ao.read_bytes()).hexdigest();run(ao.stem+'-decode',[rt/'bin/aldor','-laldorstd','-laxllib','-Fc','-Ffm',ao.name])
    run(ao.stem+'-native',[a.cc,'-std=c99','-fno-builtin','-'+a.optimization,'-I'+str(rt/'include'),'-c',ao.stem+'.c','-o',ao.stem+'.o']);objects.append(ao.stem+'.o')
# Create a new archive, not an update that could retain obsolete members.
(work/'libcontrol.a').unlink(missing_ok=True)
run('archive',['ar','rcs','libcontrol.a',*objects]);shutil.copyfile(work/'libcontrol.a',rt/'lib/libaldorstd.a')
metadata=dict(sourceInstallation=str(src),ownedInstallation=str(rt),compilerRuntimeUnchanged=True,cc=a.cc,optimization=a.optimization,AOsha256=hashlib.sha256((rt/'lib/libaldorstd.al').read_bytes()).hexdigest(),nativeSHA256=hashlib.sha256((rt/'lib/libaldorstd.a').read_bytes()).hexdigest(),members=members,boundary='Native compiler control from identical installed AO; not a compiler/runtime repair')
(out/'control.json').write_text(json.dumps(metadata,indent=2)+'\n');print('PASS native library control',rt)
