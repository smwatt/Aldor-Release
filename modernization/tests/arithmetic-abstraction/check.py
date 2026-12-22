#!/usr/bin/env python3
# check.py: Relocated general controls; no optimizer success is presumed or
# required.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Relocated general controls; no optimizer success is presumed or required."""
from pathlib import Path
import argparse,json,os,re,shutil,subprocess
p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
here=Path(__file__).resolve().parent;rt=a.root.resolve();out=a.output.resolve();out.mkdir(parents=True,exist_ok=True);commands=[];checks=0
env=dict(os.environ,ALDORROOT=str(rt),TMPDIR=str(out),ALDORTMP=str(out),PYTHONDONTWRITEBYTECODE='1')
def run(w,label,args):
 args=list(map(str,args));r=subprocess.run(args,cwd=w,env=env,text=True,capture_output=True,timeout=120);(w/(label+'.out')).write_text(r.stdout);(w/(label+'.err')).write_text(r.stderr);commands.append(dict(cwd=str(w),argv=args,exit=r.returncode));(out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
 if r.returncode:raise RuntimeError(label+': '+r.stdout+r.stderr)
 return r
native=['/usr/bin/clang','-std=c99','-fno-builtin','-O3','-I'+str(rt/'include')]
run(out,'carry-build',[*native,here/'carry-chain-control.c','-L'+str(rt/'lib'),'-lfoam','-lm','-o','carry'])
r=run(out,'carry-values',[out/'carry']);m=re.fullmatch(r'PASS carry lowering controls: (\d+) checked four-digit additions; FAIL=0 SKIP=0\n',r.stdout);assert m and not r.stderr;checks+=int(m[1])
for q in [0,3]:
 w=out/('Q'+str(q));w.mkdir(exist_ok=True);declarations=['#include "foam_c.h"'];initializers=[];objects=[]
 for source in ['l1.13-record-control','l1.13-box-layout-control','span-swap-repro','carry-chain-repro']:
  text=(here/(source+'.as')).read_text()
  if source=='span-swap-repro':text+='''
export {spanCheck:()->SingleInteger;}to Foreign C;
spanCheck():SingleInteger=={
 a:=new(5@Nat)$NewArray(Digit);b:=new(3@Nat)$NewArray(Digit);
 set!(a,coerce(0@Nat)$Index,coerce(17@Nat)$Digit);set!(b,coerce(0@Nat)$Index,coerce(29@Nat)$Digit);
 if spanSwap(a,b)=coerce(1090@Nat)$Digit and spanBranch(a,b)=coerce(1090@Nat)$Digit then 0 else 1;
}
'''
  (w/(source+'.as')).write_text(text);run(w,source,[rt/'bin/aldor','-laldorstd','-laxllib','-Q'+str(q),'-Fao','-Fc','-Ffm',source+'.as'])
  c=(w/(source+'.c')).read_text();init=re.search(r'\b(INIT__0_\w+)\(void\)',c)[1];g=re.search(r'extern FiClos (G_\w+);',c)[1];declarations.append(f'extern int {init}(void);extern FiClos {g};');initializers.append(init+'();fiCall0(void,'+g+');')
  declarations+=['extern '+ret+' '+name+'('+args+');'for ret,name,args in re.findall(r'^(Fi\w+|void)\n((?:r13\w+|boxLayoutEcho|spanCheck|carryFour))\((.*?)\)\n\{',c,re.M|re.S)]
  run(w,source+'-native',[*native,'-c',source+'.c','-o',source+'.o']);objects.append(source+'.o')
 driver='\n'.join(declarations)+'''
#include <stdio.h>
int main(void){fiInitialiseFpu();INITIALIZE
 unsigned checks=0;long ns[]={0,1,4,9};
 for(unsigned i=0;i<4;i++){long n=ns[i];
  if((long)r13Walk(n)!=11+3*n)return 1;checks++;
  if((long)r13Mutate(n)!=6+3*n)return 2;checks++;
  if((long)r13Alias(n)!=6+3*n)return 3;checks++;
  if((long)r13Escape(n)!=11+3*n)return 4;checks++;
 }
 long bs[]={-123,0,123};for(unsigned i=0;i<3;i++){if((long)boxLayoutEcho(bs[i])!=bs[i])return 5;checks++;}
 if(spanCheck())return 6;checks++;
 printf("PASS relocated record/alias/escape/Box/span controls: %u\\n",checks);return 0;
}
'''
 (w/'driver.c').write_text(driver.replace('INITIALIZE',''.join(initializers)));run(w,'link',[*native,'driver.c',*objects,'-L'+str(rt/'lib'),'-laldorstd','-laxllib','-lfoam','-lm','-o','check'])
 r=run(w,'values',[w/'check']);m=re.fullmatch(r'PASS relocated record/alias/escape/Box/span controls: (\d+)\n',r.stdout);assert m and not r.stderr,r.stdout+r.stderr;checks+=int(m[1]);run(w,'assembly',['/usr/bin/otool','-tvV','check'])
summary=dict(checks=checks,failures=0,root=str(rt),qualification='Existing correctness controls relocated; allocation/scalar-replacement/native-shift optimization success not asserted; 1.5.4 not investigated')
(out/'results.json').write_text(json.dumps(summary,indent=2)+'\n');print('PASS arithmetic abstraction controls',checks,'checks; FAIL=0')
