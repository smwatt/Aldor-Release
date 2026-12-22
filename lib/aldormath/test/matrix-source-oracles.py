#!/usr/bin/env python3
# matrix-source-oracles.py: Private Matrix source qualification; no
# public/archive completeness claim.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Private Matrix source qualification; no public/archive completeness claim."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import random
import re
import shutil
import subprocess

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--root',type=Path,required=True)
a=p.parse_args();root=a.root.resolve();lib=Path(__file__).resolve().parent.parent
src=lib/'experiments/matrices';out=Path(os.environ.get('ALDOR_TEST_OUTPUT_ROOT',root/'testout'))/'lib/aldormath/matrix-source';out.mkdir(parents=True,exist_ok=True)
inputs=[Path(__file__).resolve(),lib/'experiments/linear-storage.as',*[src/n for n in ('vector-values.as','matrix-type.as','matrix-values.as','matrix-probe.as','matrix-client.as','matrix-retention.as')],lib/'test/matrix-fixture.as']
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest();identity={str(f.relative_to(lib)):sha(f) for f in inputs}
products=[f for d in ('bin','toolbin','include','lib','share') for f in (root/d).rglob('*') if f.is_file()]
products += [f for f in root.glob('.aldor*') if f.is_file()]
productHashes={str(f.relative_to(root)):sha(f) for f in sorted(products)}
env=dict(os.environ,ALDORROOT=str(root),ALDORARGS='',PATH=str(root/'bin')+':'+str(root/'toolbin')+':'+os.environ['PATH'])
rows=[];commands=[]
def run(w,name,args,expected_exit=0):
 args=list(map(str,args));r=subprocess.run(args,cwd=w,env=env,text=True,capture_output=True,timeout=180);(w/(name+'.out')).write_text(r.stdout);(w/(name+'.err')).write_text(r.stderr);commands.append(dict(cwd=str(w),argv=args,exit=r.returncode))
 if r.returncode!=expected_exit or r.stderr or any(x in r.stdout for x in ('(Error)','(Fatal Error)','(Warning)','Compiler bug','Program fault')):
  raise RuntimeError(name+': '+r.stdout+r.stderr)
 return r.stdout

def matrix_source(n,origin,entries,ring='Integer'):
 return '(i:Int,j:Int):'+ring+' +-> { '+''.join('if i = '+str(origin+i)+' and j = '+str(origin+j)+' then return ('+str(entries[i][j])+')@Integer; ' for i in range(n) for j in range(n))+'error "oracle index"; }'

rng=random.Random(1319);source=[];expected=[]
for k,n in enumerate((1,2,3,4)):
 origin=(-3,0,1,7)[k];width=(1,17,65,127)[k];x=[[rng.getrandbits(width)*(-1 if rng.randrange(2) else 1) for j in range(n)]for i in range(n)];y=[[rng.getrandbits(width)*(-1 if rng.randrange(2) else 1) for j in range(n)]for i in range(n)]
 d='D'+str(k);source += [f'bounds{k}:ClosedRange == ({origin}@Int)..({origin+n-1}@Int);',f'{d} == Matrix(bounds{k},bounds{k},Integer);',f'import from {d};',f'x{k}:{d} := matrix({matrix_source(n,origin,x)})${d};',f'y{k}:{d} := matrix({matrix_source(n,origin,y)})${d};',f'verify({d} has Ring);',f'if {d} has Ring then {{',f'import from {d};',f'z{k}:{d} := x{k}*y{k};']
 for i in range(n):
  for j in range(n):
   source += [f'print << "I " << elt(z{k},{origin+i},{origin+j})${d} << newline;']
   expected += ['I '+str(sum(x[i][h]*y[h][j] for h in range(n)))]
 source += [f'verify((1${d})*x{k}=x{k});',f'verify(x{k}*(1${d})=x{k});','}']
 source += [f'C{k} == MatrixClient(Integer,bounds{k},bounds{k},{d});',f'import from C{k};',f'verify(combine(2@Integer,x{k},y{k},x{k})$C{k} = 2@Integer*(y{k}+x{k}));']
# Independent noncommutative coefficient oracle; do not derive expectations by
# calling the implementation's matrix formulas.
def mm(x,y):return [x[0]*y[0]+x[1]*y[2],x[0]*y[1]+x[1]*y[3],x[2]*y[0]+x[3]*y[2],x[2]*y[1]+x[3]*y[3]]
def add(x,y):return [a+b for a,b in zip(x,y)]
def cv(x):return 'matrix('+','.join('('+str(v)+')@Integer' for v in x)+')$TestMatrix'
x=[[[1,2,3,4],[0,1,0,0]],[[1,0,0,-1],[2,1,-1,3]]];y=[[[1,0,2,1],[3,0,0,2]],[[0,2,1,0],[1,1,0,1]]];scalar=[0,1,-1,0]
source += ['NBound:ClosedRange == (1@Int)..(2@Int);','NM==Matrix(NBound,NBound,TestMatrix);','import from NM,TestMatrix;']
for name,entries in [('nx',x),('ny',y)]:
 body=''.join(f'if i={i+1} and j={j+1} then return {cv(entries[i][j])};'for i in range(2)for j in range(2));source += [f'{name}:NM := matrix((i:Int,j:Int):TestMatrix +-> {{ {body} error "noncomm index"; }})$NM;']
source += ['verify(NM has Ring);','if NM has Ring then {','import from NM;','nz:NM := nx*ny;']
for i in range(2):
 for j in range(2):
  z=add(mm(x[i][0],y[0][j]),mm(x[i][1],y[1][j]));source += [f'verify(elt(nz,{i+1},{j+1})$NM = {cv(z)});']
source += ['}',f'left:NM := {cv(scalar)}*nx;',f'right:NM := nx*{cv(scalar)};','verify(left ~= right);']
for i in range(2):
 for j in range(2):
  source += [f'verify(elt(left,{i+1},{j+1})$NM = {cv(mm(scalar,x[i][j]))});',f'verify(elt(right,{i+1},{j+1})$NM = {cv(mm(x[i][j],scalar))});']
source += ['verify((left+right)-right=left);']
# Boundary extrema and exact empty geometry, without assuming a word width.
source += ['lo:ClosedRange == min$Int..(min$Int+1);','hi:ClosedRange == (max$Int-1)..max$Int;','Edge==Matrix(lo,hi,Integer);','import from Edge;','edge:Edge := matrix((i:Int,j:Int):Integer +-> 23)$Edge;','verify(elt(edge,min$Int,max$Int)$Edge=23);','verify(elt(edge,min$Int+1,max$Int-1)$Edge=23);','all:ClosedRange == min$Int..max$Int;','none:ClosedRange == (1@Int)..(0@Int);','Empty==Matrix(none,all,Integer);','import from Empty;','empty:Empty:=matrix((i:Int,j:Int):Integer +-> error "empty callback")$Empty;','verify(empty=0$Empty);']
source += ['shifted:ClosedRange == (0@Int)..(1@Int);','other:ClosedRange == (1@Int)..(2@Int);','Rect==Matrix(shifted,other,Integer);','verify(not (Rect has Ring));','emptyA:ClosedRange == (1@Int)..(0@Int);','emptyB:ClosedRange == (1@Int)..(0@Int);','ES==Matrix(emptyA,emptyB,Integer);','verify(ES has Ring);','if ES has Ring then { import from ES; verify(1$ES=0$ES); }']
checks=4*4+1+4+1+8+1+3+3 # domain/identity/generic, noncomm, bounds/empty
# Mathematical builder operations accumulate directly, including through a
# separately compiled ModuleBuilder client. Independent coefficient expectations
# distinguish left multiplication from right multiplication.
source += ['NB==Builder$NM;import from NB;', 'nb:NB:=new()$NB;nbAlias:NB:=nb;',
           f'addMultiple!(nb,{cv(scalar)},nx);', 'add!(nbAlias,ny);sub!(nb,nx);',
           'built1:NM:=build!(nbAlias)$NB;']
for i in range(2):
 for j in range(2):
  z=[a+b-c for a,b,c in zip(mm(scalar,x[i][j]),y[i][j],x[i][j])]
  source += [f'verify(elt(built1,{i+1},{j+1})$NM={cv(z)});',
             f'verify(elt(nx,{i+1},{j+1})$NM={cv(x[i][j])});']
source += ['sub!(nb,ny);',f'addMultiple!(nbAlias,{cv(scalar)},nx);',
           'built2:NM:=build!(nb)$NB;',
           'BuilderClient==MatrixBuilderClient(TestMatrix,NBound,NBound,NM,NB);',
           f'verify(accumulate({cv(scalar)},nx,ny)$BuilderClient=built2);']
for i in range(2):
 for j in range(2):
  z=[a-b for a,b in zip(mm(scalar,x[i][j]),y[i][j])]
  old=[a+b-c for a,b,c in zip(mm(scalar,x[i][j]),y[i][j],x[i][j])]
  source += [f'verify(elt(built2,{i+1},{j+1})$NM={cv(z)});',
             f'verify(elt(built1,{i+1},{j+1})$NM={cv(old)});']
checks += 17
# Rectangular actions use unrelated absolute row/column origins and genuinely
# noncommutative coefficients. The independent oracle preserves v_i*A_ij and
# A_ij*w_j, including separate generic MatrixType clients.
rect=[[[1,2,0,1],[2,0,1,3],[0,1,-1,2]],[[3,1,0,2],[-1,2,1,0],[1,0,2,1]]]
rv=[[0,1,-1,0],[2,1,0,1]];cvv=[[1,0,2,1],[0,2,1,0],[3,1,-1,2]]
source += ['AR:ClosedRange==(-2@Int)..(-1@Int);','AC:ClosedRange==(5@Int)..(7@Int);',
           'AM==Matrix(AR,AC,TestMatrix);','VR==Vector(AR,TestMatrix);','VC==Vector(AC,TestMatrix);',
           'import from AM,VR,VC;',
           'am:AM:=matrix((i:Int,j:Int):TestMatrix+->{ '+''.join(f'if i={i-2} and j={j+5} then return {cv(rect[i][j])};' for i in range(2)for j in range(3))+'error "action index";})$AM;',
           'vr:VR:=vector((i:Int):TestMatrix+->{ '+''.join(f'if i={i-2} then return {cv(rv[i])};'for i in range(2))+'error "row index";})$VR;',
           'vc:VC:=vector((j:Int):TestMatrix+->{ '+''.join(f'if j={j+5} then return {cv(cvv[j])};'for j in range(3))+'error "column index";})$VC;',
           'outRow:VC:=vr*am;','outColumn:VR:=am*vc;']
for j in range(3):
 value=add(mm(rv[0],rect[0][j]),mm(rv[1],rect[1][j]));source += [f'verify(elt(outRow,{j+5})$VC={cv(value)});']
for i in range(2):
 value=add(add(mm(rect[i][0],cvv[0]),mm(rect[i][1],cvv[1])),mm(rect[i][2],cvv[2]));source += [f'verify(elt(outColumn,{i-2})$VR={cv(value)});']
source += ['Actions==MatrixClient(TestMatrix,AR,AC,AM);',
           'verify(rowAction(vr,am)$Actions=outRow);','verify(columnAction(am,vc)$Actions=outColumn);',
           'verify((vr+vr)*am=outRow+outRow);','verify(am*(vc+vc)=outColumn+outColumn);',
           'EZ==Vector(none,Integer);','EV==Vector(other,Integer);','EM==Matrix(none,other,Integer);',
           'import from EZ,EV,EM;',
           'ez:EZ:=vector((i:Int):Integer+->error "empty row callback")$EZ;',
           'ew:EV:=vector((i:Int):Integer+->7)$EV;',
           'em:EM:=matrix((i:Int,j:Int):Integer+->error "empty matrix callback")$EM;',
           'verify(ez*em=0$EV);','verify(em*ew=0$EZ);']
checks += 11
source += ['addMultiple!(nb,0$TestMatrix,nx);verify(build!(nb)$NB=0$NM);',
           'addMultiple!(nb,1$TestMatrix,nx);sub!(nb,nx);verify(build!(nb)$NB=0$NM);',
           'EmptyBuilder==Builder$EM;import from EmptyBuilder;',
           'emptyBuilder:EmptyBuilder:=new()$EmptyBuilder;',
           'sub!(emptyBuilder,em);addMultiple!(emptyBuilder,7@Integer,em);',
           'verify(build!(emptyBuilder)$EmptyBuilder=0$EM);']
checks += 3
# Filling is a separate coefficient initializer, not a matrix-copy overload.
# Consume it through a separately compiled constrained builder client as well.
source += ['FillingClient==MatrixFillingClient(TestMatrix,NBound,NBound,NM,NB);',
           f'filledScalar:NM:=filled({cv(scalar)})$FillingClient;']
for i in range(2):
 for j in range(2):source += [f'verify(elt(filledScalar,{i+1},{j+1})$NM={cv(scalar)});']
source += ['HugeEmptyBuilder==Builder$Empty;import from HugeEmptyBuilder;',
           'hugeEmptyFilled:HugeEmptyBuilder:=new(17@Integer)$HugeEmptyBuilder;',
           'verify(build!(hugeEmptyFilled)$HugeEmptyBuilder=0$Empty);']
checks += 5
errors=[
    ('verify(ok:Bool):()=={if not ok then error "Matrix forced verification failure";} verify(false);','Matrix forced verification failure'),
    ('wide:ClosedRange==min$Int..max$Int;one:ClosedRange==(0@Int)..(0@Int);Huge==Matrix(wide,one,Integer);print << elt(0$Huge,min$Int,0)$Huge << newline;','Integer: not representable as Nat'),
    ('wide:ClosedRange==(0@Int)..max$Int;one:ClosedRange==(0@Int)..(0@Int);Huge==Matrix(wide,one,Integer);print << elt(0$Huge,0,0)$Huge << newline;','NewArray: capacity too large'),
    ('wide:ClosedRange==(0@Int)..max$Int;one:ClosedRange==(0@Int)..(0@Int);Huge==Matrix(wide,one,Integer);HB==Builder$Huge;import from HB;hb:HB:=new(7@Integer)$HB;print << elt(hb,0,0)$HB << newline;','NewArray: capacity too large'),
    ('elt(a,-2,3)$M;','Matrix: index outside bounds'),
    ('elt(a,-1,6)$M;','Matrix: index outside bounds'),
    ('B==Builder$M;import from B;b:B:=new()$B;set!(b,0,2,7@Integer);','Matrix: index outside bounds'),
    ('B==Builder$M;import from B;b:B:=new()$B;elt(b,1,3)$B;','Matrix: index outside bounds'),
]
try:
 for q in (0,3):
  w=out/('Q'+str(q));w.mkdir(exist_ok=True);flags=[root/'bin/aldor','-laldormath','-laldorstd','-laxllib','-Q'+str(q),'-Qno-del-assert']
  providers=('linear-storage','vector-values','matrix-type','matrix-values','matrix-client','matrix-fixture')
  objects=[name+'.o' for name in providers]
  for stem in providers[:-1]:
   path=lib/'experiments/linear-storage.as' if stem=='linear-storage' else src/(stem+'.as')
   run(w,stem+'-compile',[*flags,'-Fao','-Fo',path])
  run(w,'coefficient-ring-compile',[*flags,'-Fao','-Fo',lib/'test/matrix-fixture.as'])
  for name,text,oracle,count in [('matrix-probe',(src/'matrix-probe.as').read_text(),[],32),('matrix-oracles','#include "aldormath"\n#library VectorValues "vector-values.ao"\n#library MatrixTypes "matrix-type.ao"\n#library MatrixValues "matrix-values.ao"\n#library MatrixConsumers "matrix-client.ao"\n#library Coefficients "matrix-fixture.ao"\nimport from VectorValues,MatrixTypes,MatrixValues,MatrixConsumers,Coefficients,Int,Integer,ClosedRange,SingleInteger;\nchecks:SingleInteger:=0;\nverify(ok:Bool):()=={free checks;if not ok then error "matrix oracle failed";checks:=checks+1;}\n'+'\n'.join(source)+'\nprint << "Matrix oracle PASS=" << checks << " FAIL=0 SKIP=0" << newline;\n',expected,checks)]:
   (w/(name+'.as')).write_text(text);run(w,name+'-compile',[*flags,'-Fao','-Fx='+name,name+'.as',*objects]);iw=w/(name+'-interp');iw.mkdir(exist_ok=True)
   for ao in (name,*providers):shutil.copyfile(w/(ao+'.ao'),iw/(ao+'.ao'))
   for mode,cwd,args in [('native',w,[w/name]),('interpreter',iw,[*flags,'-Ginterp',name+'.ao'])]:
    lines=run(cwd,name+'-'+mode,args).splitlines();prefix='Matrix oracle' if oracle else 'Matrix';want=[*oracle,f'{prefix} PASS={count} FAIL=0 SKIP=0'];
    if lines!=want:raise RuntimeError(name+'/'+mode+': '+repr(lines[-5:])+' expected '+repr(want[-2:]))
    rows.append(dict(q=q,case=name,mode=mode,passed=count+len(oracle),failed=0))
  shutil.copyfile(src/'matrix-retention.as',w/'matrix-retention.as')
  (w/'collect.c').write_text('#include "foam_c.h"\nvoid as1Collect(void){fiStoForceGC();}\n')
  cc=env.get('HOST_CC','cc');profile='2' if 'boxing=2' in (root/'.aldor-build-profile').read_text() else '1'
  run(w,'collect-compile',[cc,'-std=c99','-DFOAM_BOX_REP='+profile,'-I'+str(root/'include'),'-c','collect.c','-o','collect.o'])
  run(w,'managed-compile',[*flags,'-Fx=matrix-retention','matrix-retention.as',*objects,'collect.o'])
  text=run(w,'managed',[w/'matrix-retention'])
  if text!='Matrix managed PASS=60 FAIL=0 SKIP=0\n':raise RuntimeError('managed: '+repr(text))
  rows.append(dict(q=q,case='native-managed-publication-and-reuse-21-force-calls',passed=60,failed=0))
  for k,(action,message)in enumerate(errors):
   text='#include "aldormath"\n#library MatrixTypes "matrix-type.ao"\n#library MatrixValues "matrix-values.ao"\nimport from MatrixTypes,MatrixValues,Int,Integer,ClosedRange;\nrb:ClosedRange==(-1@Int)..(0@Int);cb:ClosedRange==(3@Int)..(5@Int);M==Matrix(rb,cb,Integer);import from M;a:M:=0$M;\n'+action+'\n';(w/'matrix-invalid.as').write_text(text);run(w,'invalid-'+str(k)+'-compile',[*flags,'-Fao','-Fx=matrix-invalid','matrix-invalid.as',*objects]);iw=w/'invalid-interp';iw.mkdir(exist_ok=True)
   for ao in ('matrix-invalid',*providers):shutil.copyfile(w/(ao+'.ao'),iw/(ao+'.ao'))
   for mode,cwd,args in [('native',w,[w/'matrix-invalid']),('interpreter',iw,[*flags,'-Ginterp','matrix-invalid.ao'])]:
    text=run(cwd,'invalid-'+str(k)+'-'+mode,args)
    if text!=message+'\nUnhandled Exception: RuntimeError(??)\n(Aldor error) Halt\n':raise RuntimeError('invalid '+str(k)+': '+repr(text))
    rows.append(dict(q=q,case='invalid-'+str(k),mode=mode,passed=1,failed=0))
  (w/'matrix-natural.as').write_text('#include "aldormath"\n#library MatrixValues "matrix-values.ao"\nimport from MatrixValues,Int,ClosedRange;\nr:ClosedRange==(0@Int)..(1@Int);M==Matrix(r,r,Natural);0$M;\n')
  args=[*flags,'-Fao','matrix-natural.as'];negative=subprocess.run(list(map(str,args)),cwd=w,env=env,text=True,capture_output=True,timeout=120)
  (w/'negative-ring.out').write_text(negative.stdout);(w/'negative-ring.err').write_text(negative.stderr);commands.append(dict(cwd=str(w),argv=list(map(str,args)),exit=negative.returncode))
  if not negative.returncode or negative.stderr or 'Ring' not in negative.stdout or 'Compiler bug' in negative.stdout:
   raise RuntimeError('Missing Ring constraint diagnostic: '+negative.stdout+negative.stderr)
  rows.append(dict(q=q,case='reject-semiring-coefficients',mode='compile',passed=1,failed=0))
 if any(sha(lib/f)!=h for f,h in identity.items()):raise RuntimeError('source changed during qualification')
 if any(sha(root/f)!=h for f,h in productHashes.items()):raise RuntimeError('product changed during qualification')
except Exception as e:rows.append(dict(case='qualification',passed=0,failed=1,error=str(e)))
d=dict(rows=rows,passed=sum(x['passed']for x in rows),failed=sum(x['failed']for x in rows),commands=commands,inputs=identity,compilerSHA256=sha(root/'bin/aldor'),productHashes=productHashes,profile=(root/'.aldor-build-profile').read_text(),toolchain={k:env.get(k) for k in ('HOST_CC','ALDOR_UNICL_CC','ALDOR_UNICL_LINK')},scope='Private source Matrix Ring prototype with vector actions and direct builder accumulation; curried generic prod/transpose and Vector builder/module remain unqualified, not in public archive.')
(out/'results.json').write_text(json.dumps(d,indent=2)+'\n');print('Matrix source PASS='+str(d['passed'])+' FAIL='+str(d['failed'])+' SKIP=0');print(out)
if d['failed']:print(rows[-1])
raise SystemExit(bool(d['failed']))
