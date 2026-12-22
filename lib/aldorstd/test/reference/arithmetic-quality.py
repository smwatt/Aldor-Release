"""Explicit runtime and generated-code acceptance of public arithmetic clients."""
from pathlib import Path
from native_boxing import idata_bounds
import json,re,subprocess,sys
stage=next((a.split('=',1)[1] for a in sys.argv if a.startswith('--stage=')),'L1.7')
tag=next((a.split('=',1)[1] for a in sys.argv if a.startswith('--tag=')),None)
if tag is not None and not re.fullmatch(r'[A-Za-z0-9_.-]+',tag):raise SystemExit('invalid artifact tag')
base=Path(__file__).resolve().parent.parent;w=base/'build'/('bigint-'+tag+'-Q3' if tag else 'bigint-Q3')
idataMin,idataLimit=idata_bounds(base)
checks=0;cases=json.loads((w/'cases.json').read_text());lines=(w/'oracle.out').read_text().splitlines();assert len(cases)==len(lines)
assert not re.search('integer-core|integer-rep|pretend', (base/'test/arithmetic-client.as').read_text())
matrix={};gcdCases=0
for t,line in zip(cases,lines):
 f=line.split('|');objects,nbytes=map(int,f[1:3]);values=list(map(int,f[10:]));calls=values[:9];loopObjects,loopBytes=values[9:11];x,y,v=t['x'],t['y'],t['value'];op=t['op']
 if op in [35,41] and min(abs(x).bit_length(),abs(y).bit_length())>64 and abs(x)!=abs(y):
  assert objects==4 and calls[5]==1 and loopObjects==0 and loopBytes==0,(t,objects,calls,loopObjects,loopBytes);checks+=1;gcdCases+=1
 if op not in [*range(50,57),58,*range(60,67),68]:continue
 natural=op>=60;which=7 if op in [58,68] else op-(60 if natural else 50);name=('Natural' if natural else 'Integer')+' '+['add','sub','mul','compare','quo','rem','mod','divide'][which]
 sx=idataMin<=x<idataLimit;sy=idataMin<=y<idataLimit;sv=idataMin<=v<idataLimit
 shape=('immediate-fit' if sv else 'promotion') if sx and sy else 'immediate/allocated' if sx else 'allocated/immediate' if sy else 'allocated/allocated'
 row=matrix.setdefault((name,shape),dict(operation=name,shape=shape,cases=0,maxObjects=0,maxBytes=0,coreCalls=set()))
 if sx and sy:
  assert calls[0]==0 and calls[1]==0 and calls[4]==0 and calls[7]==0 and calls[8]==0,(t,calls)
  assert objects==(0 if sv else 1),(t,objects)
  if which==2:assert calls[2]==(0 if sv else 1)
  elif which in [0,1,4,7]:assert calls[6]==(0 if sv else 1)
  checks+=1
 else:
  index={0:0,1:0,2:1,3:7,4:4,5:4,6:8,7:4}[which];assert calls[index]>=1,(t,calls)
  checks+=1
 row['cases']+=1;row['maxObjects']=max(row['maxObjects'],objects);row['maxBytes']=max(row['maxBytes'],nbytes);row['coreCalls'].add(tuple(calls))
assert gcdCases>100
# A negative Natural result has no successful immediate/allocated subtraction
# case. Exercise rejection through the same compiled client instead.
for directory in [w.name] if tag else ['bigint-Q3','bigint-Q3-boundary','bigint-Q0-boundary']:
 d=base/'build'/directory
 p=subprocess.run([d/'check'],input='1\n61|1|18446744073709551616|1|1|10\n',text=True,capture_output=True,timeout=30)
 (d/'natural-client-negative.out').write_text(p.stdout);(d/'natural-client-negative.err').write_text(p.stderr)
 assert p.stdout=='Natural: negative difference\n' and not p.stderr,(directory,p.stdout,p.stderr)
 checks+=1
# Actual optimized FOAM, parsed without rewriting its operators or operands.
def parse(s):
 stack=[];root=None
 for t in re.findall(r'"(?:\\.|[^"\\])*"|[()]|[^\s()]+',s):
  if t=='(':
   n=[]
   if stack:stack[-1].append(n)
   else:root=n
   stack.append(n)
  elif t==')':stack.pop()
  else:stack[-1].append(t)
 return root
def walk(n):
 if isinstance(n,list):
  yield n
  for c in n:yield from walk(c)
def sexpr(n):return '('+' '.join(sexpr(c) if isinstance(c,list) else c for c in n)+')'
fm=parse((w/'arithmetic-client.fm').read_text());programs={}
for n in walk(fm):
 if len(n)>=3 and n[0]=='Def' and isinstance(n[1],list) and n[1][:1]==['Const'] and isinstance(n[2],list) and n[2][:1]==['Prog']:programs[n[1][-1]]=n[2]
source=(w/'arithmetic-client.c').read_text();asm=(w/'assembly.out').read_text();evidence={};md=['## Annotated public-client generated code','', f'These excerpts come from the same separately compiled Q3 client used with every runtime operand representation. Complete FOAM/C and linked assembly remain in `build/{w.name}/`. The source uses only public NewInteger/NewNatural interfaces. Private function values are resolved once in the facades: no core implementation is copied into the client. The literal node/field numbers below are actual generated output.','', 'C field `generalSum` calls IntegerCore.sum; `generalProduct` calls IntegerCore.product; `generalCompare` calls IntegerCore.compare; `promoteWord`/`promoteDouble` call IntegerCore.promoteSigned/promoteProduct. Division fields call quotient/remainder/modulus. The immediate branch never executes those fields for a fitting result. Natural subtraction additionally checks nonnegativity. Cold native `blr` instructions invoke these resolved ordinary map values; they are not executed as generic arithmetic dispatch on the immediate path.','']
for family in ['i','n']:
 for operation in ['Add','Sub','Mul','Cmp','Quo','Rem','Mod','Divide','Poly']:
  name=family+operation;m=re.search(r'\n(CF\d+_'+name+r')\([^;]*?\n\{(.*?)\n\}',source,re.S);assert m,name;sym,body=m.groups()
  assert 'fiNARYNew' not in body and 'fi0RecNew' not in body and '->tail' not in body and 'fiBoxGar' not in body and 'fiUnboxGar' not in body and 'fiUnBoxGar' not in body,(name,'thick client')
  assert 'fiIsBoxIDataInline' in body
  if operation in ['Add','Sub','Mul','Divide','Poly']:assert 'fiTryBoxIDataInline' in body
  if operation in ['Mul','Poly']:assert body.count('foamc_Chain64_MulLoHI')==1
  if operation=='Cmp':assert 'foamc_Int64_LT' in body
  native=re.search('^_'+sym+r':\s*\n(.*?)(?=^_\w+:|\Z)',asm,re.M|re.S)[1];instructions=[l for l in native.splitlines() if re.match(r'^[0-9a-f]+\s',l)]
  selected=[]
  for n in walk(programs[name]):
   if n[:1]==['BCall'] and (n[1] in ['BoolAnd','IsBoxIData','TryBoxIData','UnboxIData','Chain64_MulLoHI'] or n[1].startswith('Int64_')):
    f=sexpr(n)
    if f not in selected:selected.append(f)
   elif n[:1]==['CCall'] and any(x in sexpr(n) for x in ['general','promote']):
    f=sexpr(n)
    if f not in selected:selected.append(f)
  # Include arithmetic and cold call sites, retaining native addresses and branch
  # instructions. Omitted prologue/epilogue/loop-control code is in the artifact.
  keep=set();pattern={'Add':r'\tadd\tx\d+, x\d+, x\d+(?:, asr #16)?$','Sub':r'\tsub\tx\d+, x\d+, x\d+(?:, asr #16)?$','Mul':r'\tumulh\t','Cmp':r'\t(?:cset|csinv)\t','Quo':r'\t(?:sdiv|udiv)\t','Rem':r'\t(?:sdiv|udiv|msub)\t','Mod':r'\t(?:sdiv|udiv|msub)\t','Poly':r'\tumulh\t','Divide':r'\t(?:sdiv|udiv|msub)\t'}[operation]
  for i,l in enumerate(instructions):
   if re.search(pattern,l):keep.update(range(max(0,i-4),min(len(instructions),i+8)))
   if '\tblr\t' in l or '\tbl\t_foamc_' in l:keep.update(range(max(0,i-2),min(len(instructions),i+3)))
  if not keep:keep.update(range(min(24,len(instructions))))
  excerpts=[];last=-2
  for i in sorted(keep):
   if i!=last+1:excerpts.append('    ...')
   excerpts.append(instructions[i]);last=i
  evidence[name]=dict(symbol=sym,c=body,foam=selected,assembly=native,instructions=len(instructions),bytes=4*len(instructions),calls=[l for l in instructions if '\tbl' in l]);checks+=1
  md+=['### '+('Integer' if family=='i' else 'Natural')+' '+operation,'',f'Runtime-dependent public source: `Client({"NewInteger" if family=="i" else "NewNatural"}, ...)` defines `{name}` in arithmetic-client.as. Linked function `{sym}`: **{len(instructions)} instructions / {4*len(instructions)} bytes**.','', 'Actual optimized FOAM nodes (selected tag tests, native computation and cold calls):','```lisp',*selected,'```','','Actual generated C function body (labels expose immediate and fallback branches):','```c',body.strip(),'```','','Linked ARM64 excerpts (ellipses mark omitted instructions):','```asm',*excerpts,'```','']
# Constructors are truly out of line and never multiply again.
core=(w/'integer-core.c').read_text()
for name in ['promoteSigned','promoteProduct']:
 sym,b=re.search(r'\n(CF\d+_'+name+r')\([^;]*?\n\{(.*?)\n\}',core,re.S).groups();assert 'Chain64_MulLoHI' not in b and 'fiTryBoxIDataInline' not in b
 evidence[name]=dict(symbol=sym,c=b);checks+=1
targets={}
for name in ['sum','product','compare','quotient','remainder','divide','modulus','promoteSigned','promoteProduct','gcdPrepared_BANG_']:
 pattern=r'\n(CF\d+_'+name+r')\((?=[^;]*P1_y)[^;]*?\n\{' if name in ['remainder','divide'] else r'\n(CF\d+_'+name+r')\([^;]*?\n\{'
 targets[name]=re.search(pattern,core,re.S)[1]
md+=['## Out-of-line target identities','', '| Purpose | Actual linked Core function |','|---|---|',*[f'| {k} | `{v}` |' for k,v in targets.items()], '']
for row in matrix.values():row['coreCalls']=[list(v) for v in sorted(row['coreCalls'])]
(base/('build/'+stage+'-client-evidence.json')).write_text(json.dumps(dict(checks=checks,gcdCases=gcdCases,targets=targets,matrix=list(matrix.values()),evidence=evidence),indent=2)+'\n')
(base/('build/'+stage+'-client-excerpts.md')).write_text('\n'.join(md)+'\n')
print('PASS',stage,'architecture/allocation:',checks,'checks;',gcdCases,'prepared public GCD loops; annotated FOAM/C/linked assembly retained')
