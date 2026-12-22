# comprehensive.py: Run the inherited mathematical qualification against
# current AldorStd sources.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Run the inherited mathematical qualification against current AldorStd sources.

The temporary flat layout is a compatibility adapter for frozen test drivers.
It is generated, never an independently maintained library implementation.
Installed-archive acceptance is a separate mandatory check.py gate.
"""
from pathlib import Path
import argparse,hashlib,json,os,shutil,subprocess,sys

p=argparse.ArgumentParser()
p.add_argument('--root',type=Path,required=True)
p.add_argument('--output',type=Path)
p.add_argument('--prepare-only',action='store_true',help='Prepare the existing flat fixtures for focused drivers; execute no tests')
p.add_argument('--target',choices=['test','test-supported','test-quick','test-replacement-readiness'],default='test')
a=p.parse_args()
library=Path(__file__).resolve().parent.parent
root=a.root.resolve()
w=(a.output or root/'testout/lib/aldorstd/comprehensive').resolve()
for name in ['src','test','bench','build','build/L1.11-baseline','build/L1.10-bint','tmp']:
    (w/name).mkdir(parents=True,exist_ok=True)
files=[]
for rel in [*library.joinpath('src/modules.list').read_text().splitlines(),*library.joinpath('src/headers.list').read_text().splitlines()]:
    src=library/'src'/(rel if rel.endswith('.as') else rel+'.as')
    text=src.read_text().replace('aldorstd-internal/','')
    adapters=['private include prefix']
    # Frozen standalone fixtures do not link the new vocabulary AO. Preserve
    # the exact Boolean identity locally; installed gates use the real module.
    original=text
    text=text.replace('#library FoundationNames "foundation-names.ao"\nimport from FoundationNames;', 'Bool == Boolean;')
    if text!=original:adapters.append('test-local canonical Bool alias')
    # Old drivers copy a fixed header list. Quote new shared includes directly,
    # including when the owned output path contains spaces. Keep ALDORARGS intact.
    for shared in ['integer-ops.as','flo-ops.as','bits-ops.as']:
        include='#include "'+shared+'"'
        if include in text:
            text=text.replace(include,'#include "'+str(w/'src'/shared)+'"')
            adapters.append('absolute shared mathematical header: '+shared)
    target=w/'src'/src.name;target.write_text(text)
    files.append(dict(source=str(src),sha256=hashlib.sha256(src.read_bytes()).hexdigest(),target=str(target),targetSHA256=hashlib.sha256(text.encode()).hexdigest(),adapter=adapters))
reference=library/'test/reference'
for src in reference.iterdir():
    if src.is_file() and src.suffix in ['.py','.as','.c','.fm']:
        shutil.copyfile(src,w/'test'/src.name)
shutil.copytree(reference/'bench',w/'bench',dirs_exist_ok=True)
# Existing benchmark driver reads an independent distribution C control.
bench=w/'bench/digit-bench.py'
bench.write_text(bench.read_text().replace("base.parent/'distro/modernization/tests/foam-b41-7a-reference.c'", "Path(os.environ['AS1_DISTRO'])/'modernization/tests/foam-b41-7a-reference.c'"))
shutil.copyfile(reference/'Makefile',w/'Makefile')
shutil.copyfile(reference/'legacy-bint-traps.c',w/'build/L1.10-bint/poison.c')
# The old helper pinned vCurrent and its original local manifest. Rebind it to
# this explicitly selected installation, preserving all computation and traps.
helper=w/'test/replacement-build.py'
text=helper.read_text().replace("ROOT=(Path.home()/'bin/aldor'/os.uname().machine/'vCurrent').resolve()","ROOT=Path(os.environ['ALDOR_ROOT']).resolve()")
text=text.replace("['storage','span-rep','integer-rep','modular-body','ntt-kernel']","['storage','span-rep','integer-rep','modular-body','ntt-kernel','crt-residues']")
helper.write_text(text)
names=['bin/aldor','lib/libfoam.a','lib/libfoamlib.a','lib/libaxllib.a','lib/libaxllib.al','include/foam_c.h','include/foamc_adapter.h','include/foamc_core.h']
baseline=dict(root=str(root),hashes={s:hashlib.sha256((root/s).read_bytes()).hexdigest()for s in names})
(w/'build/L1.11-baseline/environment.json').write_text(json.dumps(baseline,indent=2)+'\n')
# Unchanged reference MiniBigInt lives in the distribution's existing fixtures.
distro=library.parents[1]
mini=distro/'modernization/tests/machine-new'
shutil.copytree(mini,w/'reference-mini',dirs_exist_ok=True,ignore=shutil.ignore_patterns('*.o','*.ao','*.fm','*.c','__pycache__'))
env=dict(os.environ,ALDOR_ROOT=str(root),ALDORROOT=str(root),PATH=str(root/'bin')+os.pathsep+os.environ['PATH'],TMPDIR=str(w/'tmp'),PYTHONDONTWRITEBYTECODE='1',AS1_DISTRO=str(distro))
(w/'source-map.json').write_text(json.dumps(files,indent=2)+'\n')
if a.prepare_only:
    print('PREPARED focused library fixtures; no tests executed: '+str(w),flush=True)
    sys.exit(0)
command=['make','-j1','ALDOR_ROOT='+str(root),'MINI=reference-mini',a.target]
with (w/'qualification.log').open('w')as log:
    proc=subprocess.Popen(command,cwd=w,env=env,stdout=log,stderr=subprocess.STDOUT)
    code=proc.wait()
controls=None
if code==0 and a.target=='test':
    controlCommand=[sys.executable,distro/'modernization/tests/arithmetic-abstraction/check.py','--root',root,'--output',w/'arithmetic-abstraction']
    with (w/'abstraction-controls.log').open('w')as log:
        control=subprocess.run(list(map(str,controlCommand)),env=env,stdout=log,stderr=subprocess.STDOUT)
    controls=dict(command=list(map(str,controlCommand)),exit=control.returncode,log='abstraction-controls.log')
    code=control.returncode
(w/'result.json').write_text(json.dumps(dict(command=command,exit=code,installation=baseline,sourceMap='source-map.json',log='qualification.log',abstractionControls=controls,boundary='Recompiled source qualification; separately run installed-archive acceptance'),indent=2)+'\n')
print(('PASS'if code==0 else'FAIL')+' AldorStd comprehensive '+a.target+'; '+str(w/'qualification.log'),flush=True)
sys.exit(code)
