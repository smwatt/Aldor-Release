"""Retain client/native evidence and enforce optimized allocation contracts."""
from pathlib import Path
from native_boxing import idata_bounds
import json,re,subprocess,sys
if hasattr(sys,"set_int_max_str_digits"):sys.set_int_max_str_digits(0)
base=Path(__file__).resolve().parent.parent;w=base/'build/bigint-Q3'
cases=json.loads((w/'cases.json').read_text());lines=(w/'oracle.out').read_text().splitlines();assert len(cases)==len(lines)
TOP=int(re.search(r'topCutoff:Nat==(\d+)@SingleInteger',(base/'src/integer-core.as').read_text())[1])
idataMin,idataLimit=idata_bounds(base)
checks=0;groups={}
for t,line in zip(cases,lines):
 f=line.split('|');count,nbytes,generated,small,cap,used,bits=map(int,f[1:8]);op=t['op'];x=t['x'];y=t['y'];calls=list(map(int,f[10:]))
 # This installation's signed IData range is established by the native header and scanned boundary
 # cases below, rather than used by the library implementation as a constant.
 if op==10:
  v=t['value'];groups.setdefault('native-boundaries',[]).append(dict(value=v,immediate=bool(small)))
 if op in [0,1,2,14,15,16,21]:
  key={0:'add',1:'sub',2:'mul',14:'nat-add',15:'nat-sub',16:'nat-mul',21:'forced-mul'}[op]
  if idataMin<=x<idataLimit and idataMin<=y<idataLimit:
   expected=0 if idataMin<=t['value']<idataLimit else 1
   assert calls[0]==0 and calls[1]==0,(t,calls)
   if op in [2,16]:assert calls[2]==expected,(t,calls,expected)
   assert count==expected,(t,count,expected);checks+=1;key+='-immediate'
  elif op!=21:
   # Automatic multiplication uses at most result+workspace; other ops one.
   assert count<=(2 if op in [2,16] else 1),(t,count);checks+=1
   nx=(abs(x).bit_length()+63)//64;ny=(abs(y).bit_length()+63)//64
   if op in [2,16] and min(nx,ny)>1:
    assert count==(2 if min(nx,ny)>=TOP else 1),(t,count,TOP);checks+=1
  elif t['k']==1:assert count<=1;checks+=1
  elif t['k']==2:assert count<=2;checks+=1
  groups.setdefault(key,[]).append(dict(objects=count,bytes=nbytes,requested_bytes=generated,x_bits=abs(x).bit_length(),y_bits=abs(y).bit_length()))
 if op in [17]:assert count==0 and nbytes==0;checks+=1
 if op==20:assert count==0 and nbytes==0;checks+=1
client=(w/'bigint-client.c').read_text();core=(w/'integer-core.c').read_text();new=(w/'new-integer.c').read_text()
def body(s,name):return re.search(r'\n(CF\d+_'+name+r')\([^;]*?\n\{(.*?)\n\}',s,re.S).groups()
evidence={}
for name in ['bigImmediate','bigPoly']:
 sym,b=body(client,name);assert 'fiTryBoxIDataInline' in b and 'foamc_Chain64_MulLoHI' in b;assert not re.search(r'fi(?:NARYNew|0RecNew|0New|ClosMake)',b);checks+=1;evidence[name]=dict(symbol=sym,c=b)
sym,promote=body(core,'promoteProduct');assert 'Chain64__MulLoHI' not in promote and 'Chain64_MulLoHI' not in promote;checks+=1;evidence['promotion']=dict(symbol=sym,c=promote)
sym,comparison=body(client,'bigCompareLoop');assert 'fiIsBoxIDataInline' in comparison and 'foamc_Int64_LT' in comparison;assert 'fi0RecNew' not in comparison;checks+=1;evidence['comparison']=dict(symbol=sym,c=comparison)
# Core arithmetic must not allocate descriptors; only managed digit arrays.
for name in ['sum','product','productMode']:
 sym,b=body(core,name);assert 'fi0RecNew' not in b;checks+=1
# Q0 and Q3, linked executable assembly, not merely standalone C assembly.
for q,boundary in [(0,True),(3,False),(3,True)]:
 d=base/'build'/f'bigint-Q{q}{"-boundary" if boundary else ""}';asm=(d/'assembly.out').read_text();selected=[];keep=False
 for line in asm.splitlines():
  if re.match(r'^_\w+:\s*$',line):keep=bool(re.search(r'_(bigImmediate|bigPoly|bigCompareLoop|bigProduced|bigAdd|bigSub|bigMul|promoteProduct|recur_BANG_):',line))
  if keep:selected.append(line)
 assert selected
 (d/'client-linked.s').write_text('\n'.join(selected)+'\n')
 for name in ['bigImmediate','bigPoly','bigProduced']:
  m=re.search(r'^_CF\d+_'+name+r':\s*\n(.*?)(?=^_\w+:|\Z)',asm,re.M|re.S)
  assert m,name;instructions=[l for l in m[1].splitlines() if re.match(r'^[0-9a-f]+\s+',l)];evidence[f'Q{q}-{"boundary" if boundary else "optimized"}-{name}']=dict(instructions=len(instructions),bytes=4*len(instructions))
summary={}
for key,entries in groups.items():
 if key=='native-boundaries':summary[key]=entries;continue
 summary[key]=dict(cases=len(entries),max_objects=max(e['objects'] for e in entries),max_bytes=max(e['bytes'] for e in entries))
(base/'build/bigint-quality.json').write_text(json.dumps(dict(checks=checks,allocations=summary,evidence=evidence),indent=2)+'\n')
print('PASS bigint generated-code/allocation:',checks,'checks; Q0/Q3 linked assembly retained')
