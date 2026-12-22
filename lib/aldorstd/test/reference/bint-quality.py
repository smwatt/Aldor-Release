"""Actual AO/FOAM/C/symbol audit and old/new linked native loop evidence."""
from pathlib import Path
import importlib.util,json,re,hashlib
base=Path(__file__).resolve().parent.parent
spec=importlib.util.spec_from_file_location('bint_build',base/'bench/bint-build.py');b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)
w=base/'build/L1.10-bint';out=base/'build/L1.10-quality';out.mkdir(exist_ok=True)
dep=[]
legacy=r'\b(?:BInt(?:0|1|Is\w+|EQ|NE|LT|LE|Negate|Prev|Next|Plus|Minus|Times\w*|Quo|Rem|Mod|Divide|Gcd|\w*Power|PowerMod|Length|Bit|Shift\w*|To\w*)|SIntToBInt|ArrToBInt|ScanBInt|FormatBInt|[SD]Flo(?:Truncate|Round))\b'
for s in b.PROVIDERS:
 assert(w/(s+'.as')).read_bytes()==(base/'src'/(s+'.as')).read_bytes(),s
 c=(w/(s+'.c')).read_text();fm=(w/(s+'.fm')).read_text();hits=re.findall(legacy,fm)
 literals=re.findall(r'\(BInt(?:\s|\))',fm);oldImports=re.findall(r'\bG_\w+__Integer__\w+',c)
 p=b.run(out,'symbols-'+s,['nm','-u',w/(s+'.o')]);symbols=re.findall(r'\b_((?:fiBInt|bint|xint|iint)[A-Za-z0-9_]*|fi(?:ArrToBInt|SIntToBInt|ScanBInt|FormatBInt|[SD]Flo(?:Round|Truncate)))\b',p.stdout)
 assert not hits and not symbols and not literals and not oldImports,(s,hits,symbols,literals,oldImports)
 decoded=None
 if s in ['number-scan','new-integer','integer-core','integer-functions','ntt','recip-core','recursive-radix']:
  target=out/('decoded-'+s+'.fm');b.run(out,'decode-'+s,[b.ROOT/'bin/aldor','-Ffm='+str(target),w/(s+'.ao')]);decoded=re.findall(legacy,target.read_text());assert not decoded and not re.search(r'\(BInt(?:\s|\))',target.read_text()),(s,decoded)
 dep.append(dict(provider=s,AO=hashlib.sha256((w/(s+'.ao')).read_bytes()).hexdigest(),foamLegacyOperations=hits,legacyBIntLiterals=literals,historicalIntegerImports=oldImports,undefinedLegacySymbols=symbols,decodedActualAO=decoded is not None))
for name in ['bootstrap','prototype','prototype-Q0native','prototype-noinlinenative']:
 path=w/(name+'.map')
 if path.exists():assert not re.search(r'libfoam\.a\((?:bigint|foam_i)\.o\)',path.read_text()),name
(out/'dependencies.json').write_text(json.dumps(dep,indent=2)+'\n')
def function(text,name):
 m=re.search(r'^_'+re.escape(name)+r':\n(.*?)(?=^_[^\n]+:\n|\Z)',text,re.M|re.S);assert m,name;return m[1]
def instructions(body):
 return [(int(m[1],16),m[2],m[3],m[0])for m in re.finditer(r'^([0-9a-f]+)\s+(\S+)(?:\s+([^\n]*))?$',body,re.M)]
def loops(body):
 ins=instructions(body);rows=[]
 for addr,op,args,line in ins:
  if not(op.startswith('b.')or op in ['cbnz','cbz','tbz','tbnz']):continue
  targets=re.findall(r'0x([0-9a-f]+)',args or'')
  if not targets:continue
  target=int(targets[-1],16)
  if target>=addr:continue
  ii=[i for i in ins if target<=i[0]<=addr]
  if not ii or not any(i[1].startswith('st')for i in ii):continue
  rows.append(dict(start=hex(target),end=hex(addr),instructions=len(ii),loads=sum(i[1].startswith('ld')for i in ii),stores=sum(i[1].startswith('st')for i in ii),calls=sum(i[1]in['bl','blr']for i in ii),stackTraffic=sum('[sp'in(i[2]or'')for i in ii),text='\n'.join(i[3]for i in ii)))
 return rows
small=(w/'small-assembly.out').read_text();native=(w/'historical-assembly.out').read_text();matched=(w/'historical-clang-assembly.out').read_text()
rows=[];md=['# Matched actual linked code','','All instruction counts below count static instructions, including all cold branches in a function unless a particular loop is explicitly identified. An immediate fitting path must be read by following its branches; a conditional fallback is not an executed call. Full FOAM, generated C and assembly are retained.','']
for name in ['aNewAddLatency','aOldAddLatency','aNewSubLatency','aOldSubLatency','aNewMulLatency','aOldMulLatency','aNewCmpLoop','aOldCmpLoop','pNewPoly','aNewPolyCached','aOldPoly','aOldPolyCached','pMiniPoly']:
 sym=re.search(r'^_(CF\d+_'+name+r'):',small,re.M)[1];body=function(small,sym);ii=instructions(body)
 rows.append(dict(function=name,symbol=sym,instructions=len(ii),bytes=len(ii)*4,allCallInstructions=sum(i[1]in['bl','blr']for i in ii),loops=loops(body)))
 md+=['## '+name,'','Complete separately compiled linked function (`'+sym+'`):','```asm',body.rstrip(),'```','']
for tag,text,names in [('new-Clang',native,['CF19_l10SetAdd','CF21_l10SetMul']),('installed-old-GCC',native,['iintPlus','iintMinus','iintTimes','iintDivide']),('copied-old-Clang',matched,['iintPlus','iintMinus','iintTimes','iintDivide'])]:
 for name in names:
  body=function(text,name);ls=loops(body);rows.append(dict(function=name,cohort=tag,instructions=len(instructions(body)),loops=ls));md+=['## '+tag+' / '+name,'']
  for row in ls:
   md+=[f"Loop {row['start']}–{row['end']}: {row['instructions']} instructions, {row['loads']} loads, {row['stores']} stores, {row['calls']} calls, {row['stackTraffic']} stack accesses.",'```asm',row['text'],'```','']
  (out/(tag+'-'+name+'.asm')).write_text(body)
(out/'linked-code.json').write_text(json.dumps(rows,indent=2)+'\n');(out/'linked-code.md').write_text('\n'.join(md)+'\n')
# Small original source and corresponding actual generated C/FOAM are retained
# as complete files; no handwritten substitute is used as lowering evidence.
for s in ['bint-immediate','bint-new-entry','bint-old-entry']:
 for ext in ['as','c','fm']:(out/(s+'.'+ext)).write_bytes((w/(s+'.'+ext)).read_bytes())
print('PASS BInt-free static dependencies:',len(dep),'providers,7 actual AO decodes; linked old/new code',len(rows),'functions')
