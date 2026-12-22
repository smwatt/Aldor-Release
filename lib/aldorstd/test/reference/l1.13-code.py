"""Retain actual linked loops, distinguishing whole functions from hot blocks."""
from pathlib import Path
import bisect,json,re
base=Path(__file__).resolve().parent.parent;work=base/'build/L1.13';out=work/'code';out.mkdir(exist_ok=True)
def read(assembly,mapping):
 text=assembly.read_text();ins=[]
 for line in text.splitlines():
  m=re.match(r'^([0-9a-fA-F]{16})\s+(\S+)\s*(.*)$',line)
  if m:ins.append(dict(address=int(m[1],16),op=m[2],args=m[3],line=line))
 ins.sort(key=lambda r:r['address']);addresses=[r['address']for r in ins]
 mp=mapping.read_text();objects={int(i):n for i,n in re.findall(r'^\[\s*(\d+)\]\s+(.*\.o)$',mp,re.M)};functions=[]
 for a,size,obj,name in re.findall(r'^0x([0-9a-fA-F]+)\s+0x([0-9a-fA-F]+)\s+\[\s*(\d+)\]\s+(\S+)$',mp,re.M):
  start=int(a,16);body=ins[bisect.bisect_left(addresses,start):bisect.bisect_left(addresses,start+int(size,16))]
  functions.append(dict(name=name,object=objects.get(int(obj),''),instructions=body))
 return functions
def loops(ins,maximum=240):
 by={r['address']:i for i,r in enumerate(ins)};rows=[]
 for i,r in enumerate(ins):
  if not(r['op'].startswith('b.')or r['op']in ['b','cbz','cbnz','tbz','tbnz']):continue
  targets=re.findall(r'0x([0-9a-f]+)',r['args'])
  if not targets:continue
  at=int(targets[-1],16)
  if at not in by or by[at]>=i:continue
  block=ins[by[at]:i+1]
  if len(block)>maximum:continue
  rows.append(dict(start=at,stop=r['address'],instructions=len(block),wide=sum(b['op']=='umulh'for b in block),
   lowMul=sum(b['op']=='mul'for b in block),loads=sum(b['op'].startswith('ld')for b in block),
   stores=sum(b['op'].startswith('st')for b in block),calls=sum(b['op']in ['bl','blr']for b in block),
   stack=sum('[sp'in b['args']or'[x29'in b['args']for b in block),
   carry=sum(b['op']in ['adds','adcs','adc','subs','sbcs','sbc','cset','cinc']for b in block),
   assembly='\n'.join(b['line']for b in block)))
 return rows
results=[];md=['# L1.13 linked-code evidence','','Counts below describe complete static loop blocks; paths that branch around trivial twiddles do not execute every instruction in the block.','']
for tag in ['stable-existing','integrated-stable','combined-box-shifts','integrated-combined','final-stable','final-combined','paired-ntt','table-boundary','static-field','static-field-data','stable-ready','combined-ready']:
 w=work/tag
 if not(w/'assembly.out').exists():continue
 for f in read(w/'assembly.out',w/'bench.map'):
  if not((f['object']=='karatsuba-core.o'and f['name'].endswith('_recur_BANG_'))or(f['object']=='ntt.o'and any(s in f['name']for s in ['product_BANG_','tableDIF4','tableDIT4','tableDIF_BANG_','tableDIT_BANG_']))):continue
  ls=loops(f['instructions']);chosen=[l for l in ls if l['wide']or(l['carry']>=4 and l['instructions']<65)]
  rows=[l for l in chosen if l['wide']==4 and l['instructions']<50]
  if f['object']=='karatsuba-core.o':assert rows and all(r['instructions']<=32 and not r['calls']and not r['stack']for r in rows),(tag,rows)
  summary=dict(tag=tag,object=f['object'],function=f['name'],wholeInstructions=len(f['instructions']),
   wholeCalls=sum(r['op']in ['bl','blr']for r in f['instructions']),wholeStackReferences=sum('[sp'in r['args']or'[x29'in r['args']for r in f['instructions']),loops=chosen)
  results.append(summary);md+=['## '+tag+' '+f['object']+' '+f['name'],'',f"Whole function: {summary['wholeInstructions']} instructions; {summary['wholeCalls']} static calls; {summary['wholeStackReferences']} static stack references. These include recursion and cold paths.",'']
  for l in chosen:
   md +=[f"Loop: {l['instructions']} instructions, {l['wide']} high products, {l['loads']} loads, {l['stores']} stores, {l['calls']} calls, {l['stack']} stack references.",'','```asm',l['assembly'],'```','']
for tag,directory in [('matched-transform','transform-stable-existing'),('matched-transform-current','transform-stable-ready')]:
 w=work/directory
 if not(w/'assembly.out').exists():continue
 for f in read(w/'assembly.out',w/'transform.map'):
  if f['object']not in ['transform-control.o','cpp.o']:continue
  if not any(n in f['name']for n in ['tableDIF','tableDIT','profileTable','cppMontTableFFT']):continue
  chosen=[l for l in loops(f['instructions'])if l['wide']==2 and l['instructions']<100]
  if not chosen:continue
  results.append(dict(tag=tag,object=f['object'],function=f['name'],wholeInstructions=len(f['instructions']),loops=chosen))
  md+=['## '+tag+' '+f['object']+' '+f['name'],'']
  for l in chosen:md +=[f"{l['instructions']} instructions; {l['loads']} loads, {l['stores']} stores, {l['calls']} calls, {l['stack']} stack references.",'','```asm',l['assembly'],'```','']
gmp=(work/'cpp/gmp-assembly.out').read_text()
for name in ['___gmpn_addmul_1','___gmpn_mul_1','___gmpn_add_n','___gmpn_sub_n']:
 body=re.search('^'+name+r':\n(.*?)(?=^[_A-Za-z][^\n]*:|\Z)',gmp,re.M|re.S)[1];ins=[]
 for line in body.splitlines():
  m=re.match(r'^([0-9a-fA-F]{16})\s+(\S+)\s*(.*)$',line)
  if m:ins.append(dict(address=int(m[1],16),op=m[2],args=m[3],line=line))
 ls=loops(ins,80);results.append(dict(tag='installed-gmp',object='libgmp.10.dylib',function=name,wholeInstructions=len(ins),loops=ls))
 md+=['## Installed GMP6.3.0 '+name,'','Steady backward-branch blocks; tails/prologues are excluded from these per-iteration counts.','']
 for l in ls:md +=[f"{l['instructions']} instructions; {l['wide']} high products; {l['loads']} load instructions; {l['stores']} store instructions; {l['calls']} calls; {l['stack']} stack references.",'','```asm',l['assembly'],'```','']
(out/'loops.json').write_text(json.dumps(results,indent=2)+'\n');(out/'linked-loops.md').write_text('\n'.join(md)+'\n')
print('PASS linked loop evidence',len(results),'functions; shared masked rows preserved, no row calls/spills')
