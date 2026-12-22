# installed-clients.py: Requalify the accepted 18 clients against installed
# AO archive members.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Requalify the accepted 18 clients against installed AO archive members.

The counted native archive is a diagnostic rebuild of exactly those AO members.
Only allocation/core-entry/GCD-iteration probes are added to generated C; no
mathematical provider is recompiled from source. Ordinary installed-native
linkage is covered independently by check.py and installed-algorithms.py.
"""
from pathlib import Path
import argparse,hashlib,json,os,shutil,subprocess,sys

p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--poison-scalar',type=lambda s:int(s,0),choices=[0x5a,0xa5]);a=p.parse_args()
library=Path(__file__).resolve().parent.parent;root=a.root.resolve();w=a.output.resolve()
for name in ['src','test','build','members','tmp']:(w/name).mkdir(parents=True,exist_ok=True)
env=dict(os.environ,ALDOR_ROOT=str(root),ALDORROOT=str(root),PATH=str(root/'bin')+':'+os.environ['PATH'],PYTHONDONTWRITEBYTECODE='1',TMPDIR=str(w/'tmp'),AS1_MEMBERS=str(w/'members'))
for line in [*library.joinpath('src/modules.list').read_text().splitlines(),*library.joinpath('src/headers.list').read_text().splitlines()]:
    src=library/'src'/(line if line.endswith('.as')else line+'.as');(w/'src'/src.name).write_text(src.read_text().replace('aldorstd-internal/',''))
for f in(library/'test/reference').iterdir():
    if f.is_file()and f.suffix in ['.py','.as','.c']:
        shutil.copyfile(f,w/'test'/f.name)
if a.poison_scalar is not None:
    # Only this diagnostic hook changes. Mathematical bodies are still the
    # installed AO, and ordinary benchmark counters keep their original cost.
    counter=w/'test/storage-count.c';text=counter.read_text()
    needle='return fi0AllocScalar(n);'
    assert text.count(needle)==1
    counter.write_text(text.replace(needle,
        f'double *p=fi0AllocScalar(n);if(p)memset(p,{a.poison_scalar},n);return p;'))
commands=[]
def run(cwd,label,args):
    args=list(map(str,args));r=subprocess.run(args,cwd=cwd,env=env,text=True,capture_output=True,timeout=240)
    (cwd/(label+'.out')).write_text(r.stdout);(cwd/(label+'.err')).write_text(r.stderr)
    commands.append(dict(cwd=str(cwd),argv=args,exit=r.returncode));(w/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
    if r.returncode:raise RuntimeError(label+': '+r.stdout+r.stderr)
    return r
members=w/'members';run(members,'extract',['ar','x',root/'lib/libaldorstd.al'])
for ao in sorted(members.glob('*.ao')):run(members,ao.stem+'-decode',[root/'bin/aldor','-laldorstd','-laxllib','-Fc','-Ffm',ao.name])
source=(w/'test/bigint-check.py').read_text()
# Reemit the actual installed member closure, including foundation dependencies
# introduced since this reference client's original fixed provider inventory.
declaration=next(line for line in source.splitlines() if line.startswith('providers=['))
assert source.count(declaration)==1
source=source.replace(declaration,
    "providers=sorted(p.stem for p in Path(os.environ['AS1_MEMBERS']).glob('*.ao'))")
old=" for s in providers:run(w,s,[root/'bin/aldor','-laxllib',f'-Q{q}','-Fao','-Fc','-Ffm',s+'.as'])"
assert old in source
source=source.replace(old," for s in providers:\n  for ext in ['ao','c','fm']:shutil.copyfile(Path(os.environ['AS1_MEMBERS'])/(s+'.'+ext),w/(s+'.'+ext))")
source=source.replace("[root/'bin/aldor','-laxllib'","[root/'bin/aldor','-laldorstd','-laxllib'")
# Keep separately compiled clients separate; mathematical providers are archived.
marker=" shutil.copyfile(base/'test/storage-count.c',w/'storage-count.c');"
assert marker in source
source=source.replace(marker," run(w,'probe-archive',['ar','rcs','libaldorstd-probes.a',*[s+'.o'for s in providers]])\n"+marker)
source=source.replace("*[s+'.o' for s in providers+['bigint-producer','bigint-controls','arithmetic-client','category-producer']]","'libaldorstd-probes.a',*[s+'.o' for s in ['bigint-producer','bigint-controls','arithmetic-client','category-producer']]")
source=source.replace("*[s+'.o' for s in providers+['bigint-producer']]","'libaldorstd-probes.a','bigint-producer.o'")
source=source.replace("*[s+'.o' for s in providers+['category-producer']]","'libaldorstd-probes.a','category-producer.o'")
# Executable Aldor fixtures link the ordinary installed native archive selected
# by -laldorstd. The counted archive is only for the explicit native oracle.
source=source.replace("'bigint-program.as','libaldorstd-probes.a','bigint-producer.o'","'bigint-program.as','bigint-producer.o'")
source=source.replace("fixture+'.as','libaldorstd-probes.a','category-producer.o'","fixture+'.as','category-producer.o'")
(w/'test/bigint-check.py').write_text(source)
for name,args in [('bigint-check.py',['--all']),('bigint-quality.py',[]),('arithmetic-quality.py',['--stage=AS1'])]:
    r=run(w,name,[sys.executable,w/'test'/name,*args]);print(r.stdout.strip(),flush=True)
(w/'provenance.json').write_text(json.dumps(dict(installedAOArchiveSHA256=hashlib.sha256((root/'lib/libaldorstd.al').read_bytes()).hexdigest(),memberHashes={f.name:hashlib.sha256(f.read_bytes()).hexdigest()for f in members.glob('*.ao')},sourceCompilation=False,scalarPoison=a.poison_scalar,nativeDiagnosticArchive='libaldorstd-probes.a; allocation/entry probes and optional scalar poisoning',clients=18),indent=2)+'\n')
