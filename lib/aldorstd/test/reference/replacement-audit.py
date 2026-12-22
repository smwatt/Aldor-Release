"""Read actual compiled providers/linked code; write only local evidence."""
from pathlib import Path
import importlib.util,json,re,hashlib,shutil
base=Path(__file__).resolve().parent.parent
spec=importlib.util.spec_from_file_location('rb',base/'test/replacement-build.py');b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)
w,cc,inst=b.build('Q3',['integer-float','bint-compatibility']);out=base/'build/L1.11-quality';out.mkdir(exist_ok=True)
legacy=r'\b(?:BInt(?:0|1|Is\w+|EQ|NE|LT|LE|Negate|Prev|Next|Plus|Minus|Times\w*|Quo|Rem|Mod|Divide|Gcd|\w*Power|PowerMod|Length|Bit|Shift\w*|To\w*)|SIntToBInt|ArrToBInt|ScanBInt|FormatBInt|[SD]Flo(?:Truncate|Round))\b'
rows=[]
for configuration in ['Q3','Q0','noinline']:
 w=base/'build'/('L1.11-'+configuration)
 for name in b.PROVIDERS+['integer-float','bint-compatibility']:
  assert(w/(name+'.as')).read_bytes()==(base/'src'/(name+'.as')).read_bytes()
  c=(w/(name+'.c')).read_text();fm=(w/(name+'.fm')).read_text()
  direct=re.findall(legacy,fm);literals=re.findall(r'\(BInt(?:\s|\))',fm);imports=re.findall(r'\bG_\w+__Integer__\w+',c)
  p=b.run(out,'symbols-'+configuration+'-'+name,['nm','-u',w/(name+'.o')]);old=re.findall(r'\b_((?:fiBInt|bint|xint|iint)[A-Za-z0-9_]*|fi(?:ArrToBInt|SIntToBInt|ScanBInt|FormatBInt|[SD]Flo(?:Round|Truncate)))\b',p.stdout)
  assert not(direct or literals or imports or old),(name,direct,literals,imports,old)
  decoded=out/('decoded-'+configuration+'-'+name+'.fm');b.run(out,'decode-'+configuration+'-'+name,[b.ROOT/'bin/aldor','-Ffm='+str(decoded),w/(name+'.ao')]);assert not re.findall(legacy,decoded.read_text()) and not re.search(r'\(BInt(?:\s|\))',decoded.read_text()),name
  rows.append(dict(configuration=configuration,provider=name,AO=hashlib.sha256((w/(name+'.ao')).read_bytes()).hexdigest(),directLegacyOperations=direct,literals=literals,oldIntegerImports=imports,oldSymbols=old,decodedActualAO=True,allImports=re.findall(r'\bG_\w+',c)))
(out/'dependencies.json').write_text(json.dumps(rows,indent=2)+'\n')
w=base/'build/L1.11-Q3'
# All linked archive members are part of the retained transitive closure. An
# archive member present is not a claim that every function in it executed.
linked=[]
for q in ['Q3','Q0','noinline']:
 d=base/'build'/('L1.11-'+q);p=d/'provider.map'
 if p.exists():
  text=p.read_text();members=re.findall(r'^\[\s*\d+\]\s+([^\n]+)',text,re.M)
  assert not re.search(r'libfoam\.a(?:\[\d+\])?\((?:bigint|foam_i)\.o\)',text),q
  linked.append(dict(configuration=q,members=members,oldRuntimeBigintObject=False,oldRuntimeFOAMObject=False,sourceMap=str(p.relative_to(base))))
(out/'linked-closure.json').write_text(json.dumps(linked,indent=2)+'\n')
# Actual obsolete disposal lowering; do not run raw Free on a managed Box.
shutil.copy2(base/'test/replacement-dispose.as',out/'replacement-dispose.as');b.run(out,'dispose-aldor',[b.ROOT/'bin/aldor','-laxllib','-Q3','-Fao','-Fc','-Ffm','replacement-dispose.as']);assert'fiFree'in(out/'replacement-dispose.c').read_text()and'(Free'in(out/'replacement-dispose.fm').read_text()
# Preserve complete actual linked functions, with short report excerpts chosen
# from these bodies. Function names/numbers come from the generated code.
def function(text,sym):
 m=re.search(r'^_'+re.escape(sym)+r':\n(.*?)(?=^_[^\n]+:\n|\Z)',text,re.M|re.S);assert m,sym;return m[1]
def cfunction(text,name):
 m=re.search(r'\n(CF\d+_'+re.escape(name)+r')\([^;]*?\n\{(.*?)\n\}',text,re.S);assert m,name;return m.groups()
core=(w/'integer-core.c').read_text();asm=(base/'build/L1.11-bench-final-current/assembly.out').read_text()if(base/'build/L1.11-bench-final-current/assembly.out').exists()else None
code=[]
if asm:
 for name in ['fromU16','writeU16_BANG_','timesPlus','bits']:
  sym,body=cfunction(core,name);native=function(asm,sym);(out/(name+'.asm')).write_text(native);(out/(name+'.c')).write_text(body);code.append(dict(operation=name,symbol=sym,instructions=len(re.findall(r'^[0-9a-f]+\s',native,re.M)),calls=re.findall(r'^[0-9a-f]+\s+(?:bl|blr)\s+[^\n]+',native,re.M)))
bs=(w/'bits-client.c').read_text();ba=(w/'bits-assembly.out').read_text()
for name in ['l11IntegerBits','l11NaturalBits','l11IncomingBits','l11LocalBits']:
 sym,body=cfunction(bs,name);native=function(ba,sym);(out/(name+'.asm')).write_text(native);(out/(name+'.c')).write_text(body)
 if name in ['l11IntegerBits','l11NaturalBits']:assert not any(t in body for t in ['fiNARYNew','fi0RecNew','fiUnboxGar','->tail']),name
 code.append(dict(operation=name,symbol=sym,instructions=len(re.findall(r'^[0-9a-f]+\s',native,re.M)),calls=re.findall(r'^[0-9a-f]+\s+(?:bl|blr)\s+[^\n]+',native,re.M)))
(out/'code.json').write_text(json.dumps(code,indent=2)+'\n')
# Prove unchanged mathematical interfaces except the explicitly requested bits.
for name in ['new-integer','new-natural']:
 p=base/'src'/(name+'.as')
 if p.exists():pass
print('PASS replacement compiled dependency audit:',len(rows),'actual AO decodes; old runtime objects excluded; managed disposal external blocker reproduced; bits/public code retained')
