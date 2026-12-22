#!/usr/bin/env python3
# scalar-conversions.py: Exact primitive conversion boundary controls; not
# public scalar coercions.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Exact primitive conversion boundary controls; not public scalar coercions.

The registry supplies saturating signed/natural conversions at every width.
No checked-conversion result or implicit mathematical coercion is invented.
"""
from pathlib import Path
import argparse,json,os,shutil,subprocess

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--cc');a=p.parse_args()
 root=a.root.resolve();profile=dict(line.split('=',1)for line in(root/'.aldor-build-profile').read_text().splitlines()if'='in line);a.cc=a.cc or os.environ.get('HOST_CC')or os.environ.get('CC')or profile['cc'];out=a.output.resolve();out.mkdir(parents=True,exist_ok=True);base=Path(__file__).resolve().parent/'foundation';rows=[]
 for variant in ['Q0','Q3','Q3-noinline']:
  w=out/variant;w.mkdir(exist_ok=True);(w/'tmp').mkdir(exist_ok=True);q='0'if variant=='Q0'else'3'
  env=dict(os.environ,ALDORROOT=str(root),PATH=str(root/'bin')+os.pathsep+str(root/'toolbin')+os.pathsep+os.environ['PATH'],TMPDIR=str(w/'tmp'),ALDORTMP=str(w/'tmp'));flags=[root/'bin/aldor','-laldorstd','-laxllib','-Q'+q,'-Ccc='+a.cc]
  for name in ['intrinsic-scalars.as','inputs.as']:shutil.copyfile(base/name,w/name)
  commands=[]
  def run(label,cmd):
   x=subprocess.run(list(map(str,cmd)),cwd=w,env=env,text=True,capture_output=True,timeout=120);(w/(label+'.out')).write_text(x.stdout);(w/(label+'.err')).write_text(x.stderr);commands.append(dict(argv=list(map(str,cmd)),exit=x.returncode));assert x.returncode==0,(label,x.stdout,x.stderr);return x
  run('profile',[*flags,'-Fao','-Fo','intrinsic-scalars.as'])
  lines=['#include "axllib"','#library P "intrinsic-scalars.ao"','import from P,Boolean,SingleInteger;', 'import from Int64;','forceProfile:=probeMin()$Int64;', 'checks:SingleInteger:=0;','check(ok:Boolean):()=={free checks;if not ok then error "primitive conversion mismatch";checks:=checks+1;}'];count=0
  for width in [1,2,4,8,16,32,64,128]:
   bits=f'Bits{width}$MachineNew';si=f'Int{width}$MachineNew';nu=f'Nat{width}$MachineNew';mask=(1<<width)-1;lo=-(1<<(width-1));hi=(1<<(width-1))-1
   lines.append(f'import {{Convert{width}__IntToNatSat:{si}->{nu};Convert{width}__NatToIntSat:{nu}->{si};Bits{width}__EQ:({bits},{bits})->Bits1$MachineNew;}} from Builtin;')
   if width!=128:lines.append(f'import {{Bits128__Trunc{width}:Bits128$MachineNew->{bits};}} from Builtin;')
   def pat(v):
    s='pattern("'+format(v&mask,'b')+'")'
    return f'Bits128__Trunc{width}({s})'if width!=128 else s
   for v in sorted(set([lo,-1,0,hi])):
    lines.append(f'check(Bits{width}__EQ(Convert{width}__IntToNatSat({pat(v)} pretend {si}) pretend {bits},{pat(max(v,0))}) pretend Boolean);');count+=1
   for v in sorted(set([0,1,hi,min(mask,hi+1),mask])):
    lines.append(f'check(Bits{width}__EQ(Convert{width}__NatToIntSat({pat(v)} pretend {nu}) pretend {bits},{pat(min(v,hi))}) pretend Boolean);');count+=1
  lines.append('print<<"PASS primitive conversions "<<checks<<newline;');(w/'conversions.as').write_text('\n'.join(lines)+'\n')
  run('compile',[*flags,*( ['-Qno-inline']if variant.endswith('noinline')else[]),'-Fc','-Ffm','-Fx=conversions','conversions.as','intrinsic-scalars.o'])
  x=run('execute',[w/'conversions']);assert x.stdout==f'PASS primitive conversions {count}\n'and not x.stderr,x.stdout
  rows.append(dict(variant=variant,checks=count,commands=commands));print('PASS',variant,'primitive conversions',count,flush=True)
 (out/'results.json').write_text(json.dumps(dict(passCount=sum(x['checks']for x in rows),failCount=0,skipCount=0,scope='primitive saturating conversions, not new mathematical domain coercions',rows=rows),indent=2)+'\n')
if __name__=='__main__':main()
