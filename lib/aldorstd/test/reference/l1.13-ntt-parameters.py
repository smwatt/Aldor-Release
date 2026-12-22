"""Expose independently checked static field data to unchanged generic formulas."""
from pathlib import Path
import argparse,hashlib,json,shutil
parser=argparse.ArgumentParser();parser.add_argument('--both',action='store_true');a=parser.parse_args()
base=Path(__file__).resolve().parent.parent;source=base/('build/L1.13/static-field-data-source'if a.both else'build/L1.13/static-field-source');source.mkdir(exist_ok=True)
for p in(base/'src').glob('*.as'):shutil.copyfile(p,source/p.name)
p=source/'modular-body.as';old=p.read_text();s=old
point='ModBody(BARRETT?,MONT?,MODULUS,WIDTH) ==> add {';assert s.count(point)==1
s=s.replace(point,'''ModBody(BARRETT?,MONT?,MODULUS,WIDTH) ==> ModConfiguredBody(BARRETT?,MONT?,MODULUS,WIDTH,false,0@SNat);
-- Optional precomputed Montgomery data for statically configured fields.
-- The arithmetic formulas are shared with ordinary runtime-parameter domains.
ModConfiguredBody(BARRETT?,MONT?,MODULUS,WIDTH,STATIC_INVERSE?,INVERSE) ==> add {''',1)
point=' local negativeInverse:SNat=={\n  if not MONT? then 0;';assert s.count(point)==1
s=s.replace(point,' local computedNegativeInverse:SNat=={\n  if STATIC_INVERSE? or not MONT? then 0;',1)
point=' local montgomery(a:SNat,b:SNat):SNat=={';assert s.count(point)==1
s=s.replace(point,' negativeInverse ==> (if STATIC_INVERSE? then INVERSE else computedNegativeInverse);\n'+point,1)
if a.both:
 s=s.replace('STATIC_INVERSE?','STATIC_DATA?')
 s=s.replace('WIDTH,false,0@SNat);','WIDTH,false,0@SNat,0@SNat);',1)
 s=s.replace('WIDTH,STATIC_DATA?,INVERSE) ==>','WIDTH,STATIC_DATA?,INVERSE,R_SQUARED) ==>',1)
 point=' local rSquared:SNat=={\n  if not MONT? then 0;';assert s.count(point)==1
 s=s.replace(point,' local computedRSquared:SNat=={\n  if STATIC_DATA? or not MONT? then 0;',1)
 point=' modulus:SNat==p;';assert s.count(point)==1
 s=s.replace(point,' rSquared ==> (if STATIC_DATA? then R_SQUARED else computedRSquared);\n'+point,1)
p.write_text(s)
p=source/'ntt-field.as';oldField=p.read_text();s=oldField
prime=15564440312192434177;inverse=(-pow(prime,-1,1<<64))%(1<<64)
assert inverse==15564440312192434175 and (prime*inverse+1)%(1<<64)==0
s=s.replace('FFTPrime:ModularArithmetic==ModBody(false,true,','FFTPrime:ModularArithmetic==ModConfiguredBody(false,true,',1)
point='(64@SingleInteger pretend SNat));';assert s.count(point)==1
s=s.replace(point,'(64@SingleInteger pretend SNat),true,(NatW__Sub(NatW__MaxVal(),2882303761517117440@SingleInteger pretend NatW$MachineNew) pretend SNat));',1)
if a.both:
 point=' pretend SNat));';assert s.count(point)==1
 s=s.replace(point,' pretend SNat),(3501465310287461188@SingleInteger pretend SNat));',1)
 assert pow(2,128,prime)==3501465310287461188
p.write_text(s)
(source/'experiment.json').write_text(json.dumps(dict(prime=prime,negativeInverse=inverse,identity='prime*negativeInverse = -1 mod 2^64',hashes={n:hashlib.sha256((source/n).read_bytes()).hexdigest()for n in ['modular-body.as','ntt-field.as']},description='Only generic static field data visibility changes. Transform traversal, Montgomery formulas and runtime-parameter constructors are retained.'),indent=2)+'\n')
print('PASS independently checked static Montgomery parameter experiment')
