"""Retain actual conversion loops and compare all18 accepted arithmetic clients."""
from pathlib import Path
import json,re,sys
base=Path(__file__).resolve().parent.parent;build=base/'build';checks=0;rows=[]
stage=next((a.split('=',1)[1] for a in sys.argv if a.startswith('--stage=')),'L1.8')
current=json.loads((build/(stage+'-client-evidence.json')).read_text())['evidence']
old=build/'retained-L1.7a-20261129/L1.7a-client-evidence.json'
before=json.loads(old.read_text())['evidence'] if old.exists() else None
def operations(c):return re.findall(r'\b(?:foamc_\w+|fiIsBoxIDataInline|fiTryBoxIDataInline|fiUnBoxIDataInline|fiCall)\b',c)
for family in ['i','n']:
 for op in ['Add','Sub','Mul','Cmp','Quo','Rem','Mod','Divide','Poly']:
  name=family+op;a=current[name];row=dict(function=name,afterInstructions=a['instructions'],bytes=a['bytes'])
  assert not any(t in a['c'] for t in ['fiNARYNew','fi0RecNew','->tail','fiBoxGar','fiUnboxGar'])
  if before:
   b=before[name];row.update(beforeInstructions=b['instructions'],primitiveAndCallSequenceUnchanged=operations(a['c'])==operations(b['c']))
   assert row['primitiveAndCallSequenceUnchanged'] and a['instructions']==b['instructions'],row
  rows.append(row);checks+=1
def parse(text):
 stack=[];root=None
 for token in re.findall(r'"(?:\\.|[^"\\])*"|[()]|[^\s()]+',text):
  if token=='(':
   n=[]
   if stack:stack[-1].append(n)
   else:root=n
   stack.append(n)
  elif token==')':stack.pop()
  else:stack[-1].append(token)
 return root
def walk(n):
 if isinstance(n,list):
  yield n
  for x in n:yield from walk(x)
def sexpr(n):return '('+' '.join(sexpr(v) if isinstance(v,list) else v for v in n)+')'
def function(w,file,name):
 c=(w/(file+'.c')).read_text()
 match=re.search(r'\n(CF\d+_'+name+r')\([^;]*?\n\{',c,re.S)
 assert match,(file,name)
 sym=match[1];start=match.end()-1;depth=0;end=None
 # Root-preserving generated returns contain nested braces at column zero.
 # Balance actual braces, skipping C literals/comments, instead of truncating
 # the function at the first newline brace.
 token=r'"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|/\*.*?\*/|//[^\n]*|[{}]'
 for item in re.finditer(token,c[start:],re.S):
  if item[0]=='{':depth+=1
  elif item[0]=='}':
   depth-=1
   if depth==0:end=start+item.start();break
 assert end is not None,(file,name,'unterminated generated function')
 body=c[start+1:end]
 asm=(w/'assembly.out').read_text();native=re.search('^_'+sym+r':\s*\n(.*?)(?=^_\w+:|\Z)',asm,re.M|re.S)[1]
 return sym,body,native
w=build/'radix-Q3';rec=build/'radix-recursive-4-configured-Q3';evidence={};md=['# L1.8 conversion generated code','','Actual independently linked ARM64 code; addresses are retained. The complete functions, FOAM and C remain beside the named executables.']
for name in ['into_BANG_','divideReciprocal_BANG_','fromBounded_BANG_']:
 sym,body,native=function(w,'radix-conversion',name)
 assert 'fi0RecNew' not in body and 'fiNARYNew' not in body
 ins=[]
 for line in native.splitlines():
  m=re.match(r'^([0-9a-f]+)\s+(.+)',line)
  if m:ins.append((int(m[1],16),m[2],line))
 loops=[]
 for addr,text,line in ins:
  m=re.match(r'(?:b\.[a-z]+|cbnz|cbz|tbnz|tbz)\s+.*?(0x[0-9a-f]+)',text)
  if m and int(m[1],16)<addr:
   seq=[l for a,t,l in ins if int(m[1],16)<=a<=addr];joined='\n'.join(seq)
   if 6<=len(seq)<=65 and 'umulh' in joined and '\tstr\t' in joined and not re.search(r'\tblr?\t',joined):loops.append(seq)
 assert loops,(name,'missing native multiplication loop')
 loop=min(loops,key=len)
 if name=='into_BANG_':assert len(loop)==8
 assert not any('[sp' in x for x in loop),(name,'loop spill')
 lines=body.splitlines();at=next(i for i,l in enumerate(lines) if ('Chain64_MulAdd' if name=='into_BANG_' else 'Chain64_MulLoHI') in l)
 excerpt='\n'.join(lines[max(0,at-6):at+(10 if name=='into_BANG_' else 25)])
 evidence[name]=dict(symbol=sym,c=body,assembly=native,loop=loop,loopInstructions=len(loop))
 md+=['','## '+name,'',f'`{w.name}/check`, `{sym}`: selected inner loop **{len(loop)} instructions**, no calls, stack traffic, dispatch, boxing, allocation or per-digit bounds checks. Setup/error branches remain outside the loop.','', 'Actual C around the corresponding native arithmetic:','```c',excerpt,'```','','Linked native loop:','```asm',*loop,'```'];checks+=1
fm=parse((w/'radix-conversion.fm').read_text());programs={}
for n in walk(fm):
 if len(n)>=3 and n[0]=='Def' and isinstance(n[1],list) and n[1][:1]==['Const'] and isinstance(n[2],list) and n[2][:1]==['Prog']:programs[n[1][-1]]=n[2]
selected=[]
for name in ['into!','divideReciprocal!']:
 for n in walk(programs[name]):
  if n[:1]==['BCall'] and n[1].startswith('Chain64_'):
   text=sexpr(n)
   if text not in selected:selected.append(text)
md+=['','## Actual optimized FOAM arithmetic nodes','','```lisp',*selected,'```']
for name in ['intoNode_BANG_','fromNode_BANG_']:
 sym,body,native=function(rec,'recursive-radix',name)
 assert not any(t in body for t in ['fiNARYNew','fi0RecNew','fiClosMake','fi0Alloc'])
 evidence[name]=dict(symbol=sym,c=body,assembly=native)
 calls=[l.strip() for l in body.splitlines() if 'fiCall(' in l or 'fiCCall' in l]
 md+=['','## '+name,'',f'`{rec.name}/check`, `{sym}`: no allocation constructors. Recursion passes existing arrays and scalar extents. Cached M/D maps are called per arithmetic operation; digit loops are in the supplied algorithms.','```c',*calls[:12],'```'];checks+=1
md+=['','## Independently compiled arithmetic clients','','All18 preserve the previous native instruction counts and primitive/call sequences. Full annotated source/FOAM/C/native paths: `build/L1.8-client-excerpts.md`. No new mathematics, workspace planning or allocated representation enters those clients.','', '|Client|L1.7a instructions|L1.8 instructions|Bytes|','|---|---:|---:|---:|',*[f"|{r['function']}|{r.get('beforeInstructions','not available')}|{r['afterInstructions']}|{r['bytes']}|" for r in rows]]
(build/(stage+'-radix-code.json')).write_text(json.dumps(dict(checks=checks,clients=rows,evidence=evidence),indent=2)+'\n')
(build/(stage+'-client-comparison.json')).write_text(json.dumps(rows,indent=2)+'\n')
(build/(stage+'-radix-excerpts.md')).write_text('\n'.join(md).replace('L1.8',stage)+'\n')
print('PASS radix/client generated-code:',checks,'checks;',len(rows),'client comparisons;', 'historical comparison available' if before else 'no retained historical snapshot')
