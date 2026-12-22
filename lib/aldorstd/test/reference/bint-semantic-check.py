"""Assert observable legacy contracts separately from known discrepancies.

This checks retained native output, not a reimplementation of the old routines.
It deliberately records counterexamples rather than endorsing legacy defects.
"""
from pathlib import Path
import json,struct
from fractions import Fraction
base=Path(__file__).resolve().parent.parent;w=base/'build/L1.10-bint'
lines=(w/'semantics.out').read_text().splitlines();checks=0
def require(ok,label):
 global checks
 assert ok,label
 checks+=1
def one(prefix):return next(l.split()[len(prefix.split()):]for l in lines if l.startswith(prefix+' '))
require(one('layout')==['8','2','8','24','8'],'native layout')
require(one('provider')==['0'],'portable provider')
for n in [0,1,-1,65535,65536,(1<<47)-1,1<<47,(1<<62)-1,-((1<<62)-1),1<<62,-(1<<62),-(1<<63),(1<<63)-1]:
 fields=one('value word-'+str(n));require(int(fields[0])==n,'native value')
 require(int(fields[1])==int(abs(n)<1<<62),'old immediate boundary')
 require(int(one('length word-'+str(n))[0])==max(1,abs(n).bit_length()),'magnitude length')
for l in lines:
 p=l.split()
 if p[0]=='negative-bit':require(list(map(int,p[2:]))==[(13>>int(p[1]))&1]*2,'stored/immediate magnitude bit')
 if p[0]=='divide':
  a,b,q,r,m=map(int,p[1:]);require(a==q*b+r and abs(r)<abs(b)and (not r or (r<0)==(a<0))and m==a%abs(b),'division sign conventions')
expected=[(123,3),(-123,6),(0,0),(16,2),(2,1),(1,1),(0,1),(0,0),(12,7),(3,1),(1,1)]
for i,pair in enumerate(expected):require(tuple(map(int,one('scan '+str(i))))==pair,'decimal prefix scan')
require(one('format')==['7','???-123'],'format offset/terminator')
require(one('value negative-shift-down')[0]=='-3','truncate negative shift')
require(one('value negative-count-up')[0]=='-3','negative shift count')
require(one('value negative-shift-rem-immediate')[0]=='3'and one('value negative-shift-rem-stored')[0]=='5','representation-dependent ShiftRem counterexample')
require(one('value wide-count-up')[0]=='1','observed narrowing defect, not desired contract')
require(one('wrapped-native')==['3'],'old wrapping conversion')
require(one('value zero-power-zero')[0]=='1','zero power zero')
require(one('value zero-exponent-mod-one')[0]=='1','legacy mod-one defect')
for l in lines:
 if l.startswith('power-mod '):
  a,m,answer=map(int,l.split()[1:]);r=abs(a**3)%abs(m)*(-1 if a<0 else 1)
  require(answer==r,'legacy PowerMod uses signed remainder; negative base differs from New nonnegative modulus')
for l in lines:
 if not l.startswith('float '):continue
 p=l.split();i=int(p[1]);x=struct.unpack('>d',bytes.fromhex(p[2]))[0];trunc,nearest,up,exp,mant=map(int,p[3:])
 if i<9:
  import math
  require(trunc==int(x),'finite truncation')
  require(up==math.ceil(x),'finite ceil')
  if i in [2,3,4,5]:require(nearest==int(x),'nearest ties toward zero')
  actual=Fraction(mant)*(Fraction(2)**exp)
  if i==6:require(actual!=Fraction(x),'subnormal decomposition defect')
  else:require(actual==Fraction(x),'normal mantissa/exponent reconstruction')
 else:require(trunc!=0 and mant!=0,'nonfinite silently produces finite integer')
# Exact midpoint arithmetic, avoiding a host double conversion of the integer.
n=(1<<80)+(1<<56)+1;lo=1<<80;step=1<<57
require(n-lo>step//2,'binary32 next value is mathematically closer')
require(one('double-round')==['67800000'],'legacy double rounding; correct bits67800001')
if any(l.startswith('sfloat ')for l in lines):
 for l in lines:
  if not l.startswith('sfloat '):continue
  p=l.split();i=int(p[1]);x=struct.unpack('>f',bytes.fromhex(p[2]))[0];trunc,nearest,exp,mant=map(int,p[3:])
  if i<6:
   require(trunc==int(x),'finite SFlo truncation')
   if i in [2,3]:require(nearest==int(x),'SFlo nearest ties toward zero')
   actual=Fraction(mant)*(Fraction(2)**exp)
   require((actual!=Fraction(x))if i==4 else(actual==Fraction(x)),'SFlo mantissa/exponent normal/subnormal distinction')
  else:require(trunc!=0,'SFlo nonfinite produces finite integer')
 require(one('float-overflow')==['1','1'],'old overflow returns infinity despite Machine except OFLOW annotation')
 require(one('stored-zero-length')==['1'],'forced stored zero length')
errors=json.loads((w/'semantics.json').read_text())['errors']
for e in errors:require('error '+str(e['case'])+' '+('1'if e['case']==8 else'0')in e['stdout'],'error ordering')
(w/'semantic-validation.json').write_text(json.dumps(dict(checks=checks,failures=0,knownDiscrepancies=['negative ShiftRem representation dependency','wide count narrowing','BIntIsSingle excludes LONG_MIN','zero bit length','negative magnitude bits vs hosted twos complement','wrapping native conversion','modular power zero modulo one','zero base negative exponent ordering','SFlo double rounding','subnormal mantissa/exponent','nonfinite truncation']),indent=2)+'\n')
print('PASS native BInt semantic checks',checks,'FAIL0; discrepancies recorded separately')
