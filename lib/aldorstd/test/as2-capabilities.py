#!/usr/bin/env python3
# as2-capabilities.py: Small AS2 design probes; no library migration or
# compiler modification.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Small AS2 design probes; no library migration or compiler modification.

All AO/native outputs and exact diagnostics are written to --output. This is
an opt-in design study, separate from routine library regression acceptance.
"""
from pathlib import Path
import argparse, hashlib, json, os, shutil, subprocess

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--root',type=Path,required=True)
p.add_argument('--output',type=Path,required=True)
a=p.parse_args();root=a.root.resolve();out=a.output.resolve();out.mkdir(parents=True,exist_ok=True)
fixtures=Path(__file__).resolve().parent/'as2'
env=dict(os.environ,ALDORROOT=str(root),PATH=str(root/'bin')+':/opt/local/bin:'+os.environ['PATH'],PYTHONDONTWRITEBYTECODE='1')
commands=[];results=[]
def run(w,label,args):
    args=list(map(str,args));r=subprocess.run(args,cwd=w,env=env,text=True,capture_output=True,timeout=120)
    (w/(label+'.out')).write_text(r.stdout);(w/(label+'.err')).write_text(r.stderr)
    commands.append(dict(cwd=str(w),argv=args,exit=r.returncode))
    (out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
    return r
negative={
 'implicit-trait':('define UnnamedPlus:Category==DataType with{+:(%,%)->%;} forward(T:UnnamedPlus,x:T):T==traitTwice(T,x);','Expected type DataType with PlusTrait.'),
 'generic-adapter':('bad(x:Probe128):Generic(Probe128)==x;',"There are no suitable meanings for the operator `Generic'."),
 'ordinary-value64':('ordinary(T:Type,x:T):T==x; bad(x:Probe64):Probe64==ordinary(Probe64,x);','Expected type Type.'),
 'ordinary-value128':('ordinary(T:Type,x:T):T==x; bad(x:Probe128):Probe128==ordinary(Probe128,x);','Expected type Type.'),
 'std-array64':('bad(x:Probe64):Probe64=={import from SNat,Index,Array(Probe64);a:=new(1@SNat);set!(a,0@Index,x);elt(a,0@Index);}',"Argument 1 of `NewArray' did not match any possible parameter type."),
 'std-array128':('bad(x:Probe128):Probe128=={import from SNat,Index,Array(Probe128);a:=new(1@SNat);set!(a,0@Index,x);elt(a,0@Index);}',"Argument 1 of `NewArray' did not match any possible parameter type."),
 'aggregate-layout':('D:DataType with{}==add{Rep==Record(x:SingleInteger);}','statically known scalar layout'),
 'wide-constant':('D:DataType with{value:%;}==add{Rep==Int128$MachineNew;import{Int128__One:()->Rep;}from Builtin;value:%==per Int128__One();}','Non-Word DataType value exports'),
 'ordinary-default':('define ProbeDefaults:Category==with{id:%->%;default id(x:%):%==x;} ProbeDefault128:DataType with{ProbeDefaults;}==add{Rep==Int128$MachineNew;}','DataType defaults require'),
 'ordinary-extension':('extend Probe128:with{id:%->%;}==add{id(x:%):%==x;}','DataType category-value escape is not implemented; retain its DataType constraint'),
 'map-kind-invariance':('f(T:Type,x:T):T==x;g:(T:DataType,x:T)->T==f;',"There are 0 meanings for `f' in this context."),
}
for label,q,flags in [('Q0',0,[]),('Q3',3,[]),('Q3-noinline',3,['-Qno-inline'])]:
    w=out/label;w.mkdir(exist_ok=True);tmp=w/'tmp';tmp.mkdir(exist_ok=True);env['TMPDIR']=str(tmp)
    for name in ['scalar-model','scalar-functions','scalar-client']:
        shutil.copyfile(fixtures/(name+'.as'),w/(name+'.as'))
        args=[root/'bin/aldor','-laxllib','-Q'+str(q),*flags,'-Fao','-Fo','-Fc','-Ffm',name+'.as']
        if name=='scalar-client':args=[root/'bin/aldor','-laxllib','-Q'+str(q),*flags,'-Fao','-Fc','-Ffm','-Fx=probe','scalar-client.as','scalar-model.o','scalar-functions.o']
        r=run(w,name,args)
        assert r.returncode==0,(label,name,r.stdout,r.stderr)
    r=run(w,'execute',[w/'probe'])
    # Three invocations: 10 assertions plus power repeated-division checks.
    expected='PASS AS2 scalar capabilities 273\n'
    assert r.returncode==0 and r.stdout==expected and not r.stderr,(label,r.stdout,r.stderr)
    results.append(dict(configuration=label,kind='native separate-provider execution',checks=273,status='PASS',providers='Q'+str(q)))
    for name,(body,diagnostic)in negative.items():
        (w/'negative.as').write_text(('#include "aldorstd"\n'if name.startswith('std-array')else'#include "axllib"\n')+'#library Model "scalar-model.ao"\n#library Functions "scalar-functions.ao"\nimport from Model,Functions;\n'+body+'\n')
        shutil.copyfile(w/'negative.as',w/('negative-'+name+'.source.as'))
        r=run(w,'negative-'+name,[root/'bin/aldor','-laxllib',*(['-laldorstd']if name.startswith('std-array')else[]),'-Q'+str(q),*flags,'-Fao','negative.as'])
        observed=r.stdout+r.stderr
        # An exact recorded diagnostic substring is required, not merely failure.
        assert r.returncode!=0 and diagnostic in observed,(label,name,r.returncode,observed)
        results.append(dict(configuration=label,kind=name,status='EXPECTED REJECTION',diagnostic=diagnostic))
metadata=dict(root=str(root),compilerSHA256=hashlib.sha256((root/'bin/aldor').read_bytes()).hexdigest(),results=results,sourceHashes={x.name:hashlib.sha256(x.read_bytes()).hexdigest()for x in fixtures.glob('*.as')},scope='Concrete one/two-word scalar DataType; no unrestricted aggregates or Generic implementation inferred')
(out/'results.json').write_text(json.dumps(metadata,indent=2)+'\n')
print('PASS AS2 scalar probes: 3 executions, 819 assertions, 33 specified rejections')
