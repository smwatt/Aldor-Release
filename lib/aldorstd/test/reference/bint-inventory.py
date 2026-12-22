"""Extract the actual FOAM BInt registry and source call sites, read-only outside libdev."""
from pathlib import Path
import csv,hashlib,json,re
base=Path(__file__).resolve().parent.parent;repo=base.parent;src=repo/'distro/aldor/src';out=base/'build/L1.10-inventory';out.mkdir(exist_ok=True)
foam=(src/'foam.cpp').read_text();genc=(src/'genc.cpp').read_text();header=(src/'foam_c.h').read_text();items=[]
matches={
 'BInt0':('0','exact match','canonical zero'), 'BInt1':('1','exact match','canonical one'),
 'BIntIsZero':('zero?','exact match','zero predicate'), 'BIntIsNeg':('negative?','exact match','negative predicate'),
 'BIntIsPos':('positive?','exact match','positive predicate'), 'BIntIsEven':('even?','exact match','low bit parity'), 'BIntIsOdd':('odd?','exact match','low bit parity'),
 'BIntIsSingle':('checked toSInt','semantic discrepancy','native signed range is distinct from Box immediacy; historical predicate rejects LONG_MIN'),
 'BIntEQ':('=','exact match','mathematical equality'), 'BIntNE':('~=','exact match','mathematical inequality'), 'BIntLT':('<','exact match','signed comparison'), 'BIntLE':('<=','exact match','signed comparison'),
 'BIntNegate':('- unary','exact match','sign reversal'), 'BIntPrev':('x-1','adapter needed','predecessor'), 'BIntNext':('x+1','adapter needed','successor'),
 'BIntPlus':('+','exact match','exact sum'), 'BIntMinus':('-','exact match','exact difference'), 'BIntTimes':('*','exact match','exact product'),
 'BIntTimesPlus':('x*y+z; DigitArithmetic/Classical/Hybrid accumulation','adapter needed','mathematically present; no fused immutable export; old implementation publishes an intermediate'),
 'BIntQuo':('quo','exact match','truncate quotient toward zero; reject zero divisor'), 'BIntRem':('rem','exact match','remainder sign follows dividend; reject zero divisor'), 'BIntMod':('mod','exact match','nonnegative modulo abs(divisor), unlike bintMod internal remainder'),
 'BIntDivide':('divide','exact match','quotient then remainder, one operation'), 'BIntGcd':('gcd','exact match','nonnegative gcd including gcd(0,0)=0'),
 'BIntSIPower':('power','adapter needed','reject negative signed exponent before SNat conversion; 0^0=1'), 'BIntBIPower':('^','exact match','nonnegative arbitrary exponent; 0^0=1'),
 'BIntPowerMod':('powMod','semantic discrepancy','old negative base can return negative remainder; exponent-zero modulo1 returns1; negative exponent ordering and negative-modulus domain need review'),
 'BIntLength':('max(1,bitLength x)','adapter needed','portable zero length1; new and hosted zero length0'),
 'BIntBit':('bit? or magnitude radixDigit','semantic discrepancy','portable negative bits use magnitude; hosted/new bit? infinite twos complement; requires decision'),
 'BIntShiftUp':('shift','adapter needed','signed count translation; old narrows FiSInt to int; negative/extreme counts need explicit contract'),
 'BIntShiftDn':('shift with negated count','adapter needed','portable negative values truncate magnitude; hosted ash rounds downward; avoid MIN negation'),
 'BIntShiftRem':('low magnitude bits / remainder by power2','semantic discrepancy','positive contract supported; negative result depends on immediate/stored representation historically'),
 'SIntToBInt':('coerce SInt','exact match','full native signed range, potentially allocated'),
 'BIntToSInt':('checked toSInt / explicit low bits adapter','semantic discrepancy','historical wraps low native bits; new checked conversion intentionally rejects'),
 'BIntToSFlo':('none','missing','requires explicit exact-rounding policy; old atof-to-double-then-float can double-round'),
 'BIntToDFlo':('none','missing','requires correctly rounded bit construction and overflow policy; old decimal atof engine'),
 'SFloTruncate':('none','missing','finite binary32 exact decomposition to magnitude; nonfinite behavior needs policy'),
 'DFloTruncate':('none','missing','finite binary64 exact decomposition to magnitude; nonfinite behavior needs policy'),
 'SFloRound':('none','missing','old nearest ties toward zero; explicit rounding modes and nonfinite policy'),
 'DFloRound':('none','missing','old nearest ties toward zero; explicit rounding modes and nonfinite policy'),
 'ArrToBInt':('scan / literal function','adapter needed','nul terminated lexical string; old parser grammar/error handling must be distinguished'),
 'ScanBInt':('scan(String,position)','adapter needed','native byte offset0 vs Aldor String position1; old scanner grammar differs'),
 'FormatBInt':('format / write!','adapter needed','write decimal into caller Arr at0-based offset; capacity/trailing nul and result position'),
 'TypeBInt':('preserve FOAM type identity','adapter needed','type code6; representation policy separate from arithmetic'),
 'SizeOfBInt':('sizeof one carrier word','exact match','one-word representation does not imply pointer equivalence')}
def loc(path,offset):return str(path.relative_to(repo))+':'+str(path.read_text(errors='replace')[:offset].count('\n')+1)
for m in re.finditer(r'\{FOAM_BVal_(\w+)\s*,',foam):
 depth=0;end=m.start()
 for k in range(m.start(),len(foam)):
  if foam[k]=='{':depth+=1
  elif foam[k]=='}':
   depth-=1
   if not depth:end=k+1;break
 block=foam[m.start():end]
 name=re.search(r'"([^"]+)"',block)
 if not name:continue
 name=name[1]
 if 'BInt' not in block:continue
 sig=re.search(r'"[^"\n]+"\s*,\s*(\d+)\s*,\s*(\d+)\s*,\s*\{([^}]*)\}\s*,\s*FOAM_(\w+)\s*,\s*(\d+)\s*,\s*\{([^}]*)\}',block,re.S)
 assert sig,(name,block)
 effect,n,args,ret,nret,rets=sig.groups();params=re.findall(r'FOAM_(\w+)',args);results=re.findall(r'FOAM_(\w+)',rets) if ret=='NOp'else[ret]
 assert name in matches,name
 eq,status,semantics=matches[name];cm=re.search(r'\{FOAM_BVal_'+name+r'\s*,[^\n]*?"(fi\w+)"',genc)
 items.append(dict(operation=name,signature='('+','.join(params)+')->('+','.join(results)+')',boundary='FOAM/native/runtime/hosted',semantics=semantics,registry=loc(src/'foam.cpp',m.start()),runtimeSymbol=cm[1]if cm else'',newEquivalent=eq,status=status,validation='legacy-corpus, bigint64, hosted primitive gates; L1.10 semantic/runtime controls'))
assert len(items)==45,(len(items),[i['operation']for i in items])
# These C ABI services are not all registry operations. Keep that distinction.
extras={
 'fiBIntFrPlacev':('fromDigits(65536, U16 values)','adapter needed','sign + count + LSF16-bit digits; AO format unchanged'),
 'fiBIntFrInt':('coerce SInt','adapter needed','compiler-emitted native signed literal constructor'),
 'fiBIntNew':('coerce SInt','adapter needed','native runtime constructor'),
 'fiBIntFree':('no-op for immutable managed values','adapter needed','must audit aliases/destructive historical callers; never stoFree an encoded Box'),
 'fiBIntToString':('format','adapter needed','managed decimal nul-terminated String ownership'),
 'fiBIntInit':('explicit new domain/provider initialization','adapter needed','old no-op; new initializer must precede redirected literals'),
 'fiBIntMake':('carrier identity only','obsolete','old C symbol lacks registry operation; unsafe arbitrary pointer cannot become a valid Integer'),
 'fiBIntIsEven':('even?','obsolete','header declaration; native generated C expands EQ(Mod(x,2),0), no current implementation symbol'),
 'fiBIntIsOdd':('odd?','obsolete','header declaration; generated C expands NE(Mod(x,2),0), no current implementation symbol'),
 'fiSFloExponent':('none','missing','foreign AxlLib sfloat service; returns BInt exponent'),
 'fiSFloMantissa':('none','missing','foreign AxlLib sfloat service; returns BInt significand'),
 'fiDFloExponent':('none','missing','foreign AxlLib dfloat service; returns BInt exponent'),
 'fiDFloMantissa':('none','missing','foreign AxlLib dfloat service; returns BInt significand'),
 'formatBInt':('format','adapter needed','AxlLib/FOAM interpreter Foreign formatter; runtime output.cpp forwards fiBIntToString; compiler build uses internal bint formatter')}
for name,(eq,status,semantics) in extras.items():
 declPath=src/('output.h'if name=='formatBInt'else'foam_c.h');declText=declPath.read_text()
 decl=re.search(r'extern\s+(\w+\s*\*?)\s*'+name+r'\s*\(([^;]*)\);',declText)
 items.append(dict(operation=name,signature=(decl[2]+' -> '+decl[1])if decl else'FiPtr -> FiBInt (definition only)',boundary='C ABI / foreign, not FOAM registry',semantics=semantics,registry=loc(declPath,decl.start())if decl else'distro/aldor/src/foam_i.cpp:62',runtimeSymbol=name,newEquivalent=eq,status=status,validation='AxlLib float callers; L1.10 semantic/constructor/prototype controls'))
files=[p for p in src.glob('*')if p.is_file()and p.suffix in ['.cpp','.h','.c']]+[repo/p for p in ['distro/lib/axllib/src/machine.as','distro/aldor/lib/libfoamlib/machine.as','distro/lib/axllib/src/integer.as','distro/lib/aldor/src/arith/sal_int.as','distro/lib/axllib/src/sfloat.as','distro/lib/axllib/src/dfloat.as','distro/aldor/lib/libfoam/foam_l.lsp','distro/aldor/lib/libfoam/foam_s.scm','distro/aldor/lib/libfoam/foam_l_primitives.lsp','distro/aldor/lib/libfoam/foam_s_primitives.scm']]
texts={p:p.read_text(errors='replace')for p in files}
testFiles=[p for p in (repo/'distro/modernization/tests').rglob('*')if p.is_file()and p.suffix in ['.py','.c','.cpp','.as','.fm','.lsp','.scm']]
testTexts={p:p.read_text(errors='replace')for p in testFiles}
for i in items:
 name=i['operation'];terms=[name,i['runtimeSymbol']];hits=[]
 for p,t in texts.items():
  if p.name in ['foam.h','foam.cpp','foam_c.h']:continue
  for m in re.finditer(r'\b(?:'+'|'.join(re.escape(x)for x in terms if x)+r')\b',t):
   hits.append(str(p.relative_to(repo))+':'+str(t[:m.start()].count('\n')+1))
 i['callers']='; '.join(hits[:30]);i['callerCount']=len(hits)
 tests=[]
 for p,t in testTexts.items():
  m=re.search(r'\b(?:'+'|'.join(re.escape(x)for x in terms if x)+r')\b',t)
  if m:tests.append(str(p.relative_to(repo))+':'+str(t[:m.start()].count('\n')+1))
 i['validation']='Existing source references (not newly run): '+('; '.join(tests[:8])or'none located by operation name')+'; L1.10: native semantic probes / public-runtime-prepared oracle as applicable; remaining: adapter-specific Q0/Q3, malformed inputs, backend semantic agreement and provider-cohort integration'
 abi=i['runtimeSymbol'];defs=[]
 for p in [src/'foam_i.cpp',src/'foam_c.cpp',src/'output.cpp']:
  t=texts[p];m=re.search(r'^'+re.escape(abi)+r'\s*\(',t,re.M)if abi else None
  if m:defs.append(loc(p,m.start()))
 i['implementation']='; '.join(defs)or'native C expansion / type metadata; see registry and genc'
(out/'operations.json').write_text(json.dumps(items,indent=2)+'\n')
with (out/'operations.csv').open('w')as f:
 w=csv.DictWriter(f,fieldnames=list(items[0]));w.writeheader();w.writerows(items)
md=['# Complete FOAM BInt and auxiliary ABI inventory','','45 actual registry operations plus14 distinct C/foreign services. Callers, per-operation existing test references and full metadata are retained in operations.json/CSV. Status is readiness, not permission to choose unresolved semantics.','', '|Operation/signature|Boundary|New equivalent/status|Semantics|Implementation/callers|','|---|---|---|---|---|']
for i in items:md.append('|`'+i['operation']+' '+i['signature']+'`|'+i['boundary']+'|'+i['newEquivalent']+'; **'+i['status']+'**|'+i['semantics']+'|'+i['registry']+'; '+i['implementation']+'; '+i['callers']+'|')
(out/'operations.md').write_text('\n'.join(md)+'\n')
manifest={str(p.relative_to(repo)):hashlib.sha256(p.read_bytes()).hexdigest()for p in files};(out/'source-manifest.json').write_text(json.dumps(manifest,sort_keys=True,indent=2)+'\n')
md+=['','## Generic operations and internal interfaces (not additional BInt registry entries)','','|Actual interface|Implementation and callers|Transition requirement|','|---|---|---|','|Builtin BIntDispose(BInt)->(); FOAM_Free(place)->()|genfoam.cpp:2754; genc.cpp:4145; fint.cpp:2487; Machine.dispose!|Typed managed disposal/no-op; never raw-free an encoded Box.|','|fiArrNew_BInt(unsigned long)->FiBInt*; FOAM_AElt/ASet; Record fields declared BInt|foam_c.cpp:1583; fint.cpp:410,477,6027; genc.cpp typed layouts|Preserve Box bits, null is uninitialized, check GC root decoding and remove interpreter bintCopy.|','|FOAM_BInt constant; foamToBuffer/foamFrBuffer sign/count/U16 payload|foam.cpp:2526; genc.cpp:5736; fint.cpp:5913|Keep AO payload; adapter constructs new value once; compiler internal constants may remain old.|','|bintToPlacevS(BInt,int*,U16**); bintReleasePlacevS(U16*)|bigint.cpp:807/814 on native64; foam.cpp serializer|Borrowed mutable U16 pointer on current16-bit representation, no-op release. Keep internal only; no writable published NewInteger view.|','|bint family returns values; xint family consumes/reallocates; iint family writes supplied structures|bigint.h:114–146; bigint.cpp algorithms; compiler utilities/constant folding/serializer|Compiler-internal ownership separate. iintDivide temporarily changes divisor and restores it; new algorithms preserve inputs without exposing mutation.|','']
(out/'operations.md').write_text('\n'.join(md)+'\n')
print('PASS registry inventory:',len(items),'rows;45 registry +14 auxiliary ABI; source/call-site evidence retained')
