"""Generate measured report sections from retained final evidence."""
from pathlib import Path
import json,re,statistics as st
base=Path(__file__).resolve().parent.parent;build=base/'build';out=build/'L1.11-quality';out.mkdir(exist_ok=True)
report=base/'doc/L1.11-validation.md';text=report.read_text().split('<!-- generated evidence -->')[0]
md=['<!-- generated evidence -->','', '### Executed validation','', '- Full supported `make test`: exit0;270-line `build/L1.11-regression-final.log`. Earlier full pass is also retained. After the final fused mixed-addend fix, `make test-arithmetic-quality` repeats public arithmetic and linked-code/allocation gates.','- Supported scalar matrix:9,402 checks; storage:2,750; digit arithmetic:237,579 result/preservation checks over5,796 contracts.','- Public arithmetic: Q3 normal/boundary each8,549 contracts/68,412 checks; Q0 boundary8,293/66,364. Generated-code/allocation gate2,074 checks; architecture gate359 checks including163 allocation-free GCD loops.','- Classical, Karatsuba, Hybrid, NTT, classical/reciprocal division, radix and mathematical suites pass; individual actual counts and Q0 allocation controls remain in the full log. No compiler whole-world suite was run.','']
readiness=json.loads((build/'L1.11-baseline/readiness.json').read_text());md+=['Focused replacement gate:10 executed commands. This includes two explicit qualification rejections, not ten successful bootstrap configurations.','', '| Configuration | Exact value/error evidence | Bootstrap disposition |','|---|---|---|']
for q in ['Q3','Q0','noinline']:
 r=json.loads((build/('L1.11-'+q)/'results.json').read_text());md.append(f"|{q} U16/float|{r['cases']:,} exact cases;{r['errors']} exact errors|Numerical/ABI control; full unoptimized cold bootstrap assessed separately|")
for q,folder in [('Q3','Q3'),('Q0-client','Q3'),('noinline-client','Q3'),('Q0','Q0'),('noinline','noinline')]:
 r=json.loads((build/('L1.11-'+folder)/('provider-results-'+q+'.json')).read_text());v=(str(r.get('oracleCases',0))+f" Python/GMP oracle rows;{r.get('errorCases',0)} exact errors")if r.get('bootstrapQualified',True)else'Exact constructor/stack/map rejection retained';md.append('|'+q+' provider/consumer|'+v+'|'+('PASS working native island; no old arithmetic'if r.get('bootstrapQualified',True)else'BLOCKED: eager historical SingleInteger initialization')+'|')
md+=['','Bits:29,640 cases per Q3/Q0, four call boundaries;2 exact invalid-count errors;6,000 hypothetical-width addressing/U16 model checks per run. Q3 reports zero objects and zero allocated bytes. Q0 is a correctness control. Eighty-four actual provider AOs are decoded and checked, along with generated FOAM/C/objects and linked-member maps.','', '### Matched focused timings','', 'Same1.5.3 installation and mathematical operands; Clang O3 generated C, installed portable old runtime. Input generation, cross-language setup, reference arithmetic and output validation are outside timing. Old results are fresh allocations, not destructive/reusable outputs. Nine interleaved measured batches plus discarded warmup; all raw rows are retained. Native1 digit=64 bits. **All-sample medians below include legitimate GC costs.** RSS is whole-process peak including oracle/setup, not library-only live bytes.','', '| Operation / size | New median | Old median | Old/new | New allocation bytes/op | Collections new/old in measured batches |','|---|---:|---:|---:|---:|---:|']
results=json.loads((build/'L1.11-bench-final-natural/results.json').read_text());labels={0:'U16 construction',1:'U16 extraction (old borrowed view + memcpy)',2:'DFlo truncate (prepared finite80-bit result)',3:'DFlo nearest(-2.5)',4:'Integer to DFlo, nearest-even',5:'Fused multiply-add',7:'C-export immediate addition'}
def unit(ns):return f'{ns:.2f} ns'if ns<1000 else f'{ns/1000:.2f} us'if ns<1e6 else f'{ns/1e6:.3f} ms'
for item in results:
 a={r['provider']:r for r in item['summary']};n=a[0];o=a[1];md.append(f"|{labels[item['operation']]} / {item['bits']:,} bits|{unit(n['medianNs'])}|{unit(o['medianNs'])}|{o['medianNs']/n['medianNs']:.2f}x|{n['bytes']:.0f}|{n['collections']}/{o['collections']}|")
md+=['','The64-bit fused case is comparable, while small construction can lose; full unfavorable results are retained. Old extraction starts in its native16-bit serialized layout; new extraction performs actual64-to16 repacking. Old allocation OBJECT counts are not instrumented and must not be read as zero; allocated BYTES use the runtime-wide counter for both implementations.','']
# Large constructor: never hide collection-related latency tails.
md+=['| Million-bit U16 construction / final natural workload | All median | Minimum / maximum batch ns per call | Collection-free batches | Conditional collection-free median |','|---|---:|---:|---:|---:|']
for provider,name in [(0,'New direct packing'),(1,'Old portable copy')]:
 r=next(i for i in results if i['operation']==0 and i['bits']==1048576);allrows=[x for x in r['rows']if x['provider']==provider and x['sample']];free=[x['ns']for x in allrows if not x['gc']];ns=[x['ns']for x in allrows];md.append(f"|{name}|{unit(st.median(ns))}|{min(ns):.0f} / {max(ns):.0f}|{len(free)}/{len(ns)}|{unit(st.median(free))if free else'none'}|")
md+=['','Collection-free samples show approximately30us versus22us; the complete public median can be several milliseconds when collection occurs on most result allocations. Earlier matched cohorts have7/9 collection-free batches and all-sample medians near30us/21us; later cohorts have only3/9 and much higher medians. The runtime hashes and packing algorithm are unchanged. This is explicit evidence of the retained collection-frequency qualification, not a claim of a repaired runtime. Collections are counted; their internal phase time is not separately measured.','', 'The wider generic fromDigits(65536,prepared SNat array) control remains in generic-constructor-control.out. Its managed, wider input and required digit validation are genuine costs of that interface; it is not mislabeled as the raw U16 API. A separate copied-source one-line lowering control isolates literal versus resolved-radix multiplication; samples with/without collections are distinguished.','']
# One-line controlled lowering: retain both all-sample and conditional costs.
lower=json.loads((build/'L1.11-packing-lowering/results.json').read_text())
md+=['### Copied-source constant-lowering control','', 'These cohorts differ by one packing-factor binding; all dependent modules are recompiled. No allocator substitution, runtime or GC setting change. The literal factor is strength-reduced into the slow modern shift helper; the resolved invariant remains a native multiply-add.','', '| Packing factor | Complete all-sample median | Collection-free samples | Conditional collection-free median |','|---|---:|---:|---:|']
for r in lower:md.append(f"|{r['variant']}|{unit(r['allMedianNs'])}|{r['collectionFreeSamples']}/{len(r['rows'])}|{unit(r['collectionFreeMedianNs'])if r['collectionFreeMedianNs']is not None else'none'}|")
for variant in ['literal','resolved']:
 d=build/'L1.11-packing-lowering'/variant;c=(d/'integer-core.c').read_text();m=re.search(r'\n(CF\d+_fromU16)\([^;]*?\n\{(.*?)\n\}',c,re.S);sym,body=m.groups();assembly=(d/'assembly.out').read_text();native=re.search(r'^_'+sym+r':\n(.*?)(?=^_[^\n]+:\n|\Z)',assembly,re.M|re.S)[1];ins=[]
 for line in native.splitlines():
  mm=re.match(r'^([0-9a-f]+)\s+(\S+)\s*(.*)',line)
  if mm:ins.append((int(mm[1],16),mm[2],mm[3],line))
 loops=[]
 for addr,op,args,line in ins:
  if not(op.startswith('b.')or op in ['cbnz','cbz']):continue
  target=re.findall(r'0x([0-9a-f]+)',args)
  if not target or int(target[-1],16)>=addr:continue
  ii=[r for r in ins if int(target[-1],16)<=r[0]<=addr]
  if any(r[1]=='ldrh'for r in ii)and(any(r[1]=='madd'for r in ii)if variant=='resolved'else any(r[1]=='bl'for r in ii)):loops.append(ii)
 ii=min(loops,key=len)if loops else ins[:20]
 md+=['',variant+' actual linked inner loop; '+str(len(ii))+' static instructions, '+str(sum(r[1]in['bl','blr']for r in ii))+' calls:','```asm',*[r[3]for r in ii],'```','', 'Generated C (selected, ellipses mark omitted lines):','```c']
 lines=body.splitlines();keep=set()
 for j,line in enumerate(lines):
  if('foamc_Bits64_ShL'in line and'T3_v'in line)or('T3_v ='in line)or('factor ='in line):keep.update(range(max(0,j-1),min(len(lines),j+4)))
 last=-2
 for j in sorted(keep):
  if j!=last+1:md.append('    ...')
  md.append(lines[j]);last=j
 md+=['```','']
md+=['The full optimized FOAM and C for both controlled sources are in their cohort directories. This control isolates a demonstrated lowering deficiency; GC-dominated all-sample latency must still be read independently.','']
# Provider calls are separately compiled; describe boundary honestly.
md+=['### Additional compatibility-boundary cost','', 'The provider-only C translation unit is compiled separately from its timing client. Direct calls and compatibility calls consume identical prepared new representations. These are C-export boundary measurements, not replacements for the ordinary Aldor18-client latency experiments.','', '| Operand shape | Direct new export median | Compatibility facade median | Allocations/bytes per facade operation |','|---|---:|---:|---:|']
for bits,shape in [(16,'fitting immediates'),(47,'immediate promotion'),(64,'allocated/immediate'),(256,'allocated/allocated')]:
 p=build/'L1.11-bench-final-natural'/('provider-overhead-'+str(bits)+'.out');rr=[]
 for line in p.read_text().splitlines():
  if line.startswith('ROW '):
   f=line.split()
   if f[3]!='0':rr.append(dict(provider=int(f[4]),ns=float(f[6]),bytes=int(f[7])/int(f[5]),objects=int(f[8])/int(f[5])))
 aa=[r for r in rr if r['provider']==0];bb=[r for r in rr if r['provider']==2];md.append(f"|{shape}|{unit(st.median(r['ns']for r in aa))}|{unit(st.median(r['ns']for r in bb))}|{st.median(r['objects']for r in bb):.0f} / {st.median(r['bytes']for r in bb):.0f}|")
p=build/'L1.11-bench-final-natural/provider-warm-init.out';rr=[x.split()for x in p.read_text().splitlines()if x.startswith('ROW ')and x.split()[3]!='0'];md+=['',f"Warm repeated provider initialization: median{unit(st.median(float(r[6])for r in rr))}; zero allocations/bytes. This includes the experimental repeated-init counter. Cold INIT ns/bytes/objects appear in every raw process log; initialization includes real domain/export setup, not process startup."]
init=[];rss=[]
for p in (build/'L1.11-bench-final-natural').glob('*.out'):
 s=p.read_text();m=re.search(r'^INIT (\d+) (\d+) (\d+)$',s,re.M);r=re.search(r'^RSS (\d+)$',s,re.M)
 if m:init.append(tuple(map(int,m.groups())))
 if r:rss.append(int(r[1]))
if init:md+=['',f"Across these focused process configurations, cold initialization median{unit(st.median(x[0]for x in init))}, range{unit(min(x[0]for x in init))}–{unit(max(x[0]for x in init))}; median instrumented objects{st.median(x[2]for x in init):.0f}, runtime allocated bytes{st.median(x[1]for x in init):.0f}. Peak RSS range{min(rss)/1048576:.1f}–{max(rss)/1048576:.1f} MiB (macOS byte units). Raw per-configuration values are retained."]
# Native code excerpts are actual, with addresses retained.
code=json.loads((out/'code.json').read_text());md+=['','### Actual generated-code evidence','','Complete source, optimized FOAM, generated C, linked ARM64 and symbol/member maps are retained. Static instruction counts include cold/error branches; they are not executed-immediate-path counts.','', '| Function | Linked symbol | Static instructions |','|---|---|---:|']
for r in code:md.append(f"|{r['operation']}|`{r['symbol']}`|{r['instructions']}|")
md+=['','Public Integer/Natural bits source uses the primitive fragment on immediate operands and a bound out-of-line Core map otherwise. Its C bodies have no Gar unboxing, arithmetic-digit storage access, span construction or allocator. Only cold general calls and current native scalar shift helpers remain. Allocated Core/Span extraction performs one guarded low load and one optional consecutive high load. Both incoming and local descriptors are eliminated where the Q3 allocation gate reports zero.','']
for name in ['l11IntegerBits','l11IncomingBits','fromU16','writeU16_BANG_']:
 p=out/(name+'.asm')
 if not p.exists():continue
 lines=p.read_text().splitlines()
 if name=='fromU16':
  points=[i for i,l in enumerate(lines)if'\tmadd\t'in l]
 elif name=='writeU16_BANG_':points=[i for i,l in enumerate(lines)if'\tstrh\t'in l]
 else:points=[i for i,l in enumerate(lines)if re.search(r'\t(?:tbnz|tbz|lsr|lsrv|and|cneg)\t',l)]
 selected=set()
 for i in points[:2]:selected.update(range(max(0,i-3),min(len(lines),i+6)))
 if not selected:selected=set(range(min(18,len(lines))))
 md+=['#### '+name,'','Actual linked excerpt (omissions explicitly marked):','```asm'];prev=-2
 for i in sorted(selected):
  if i!=prev+1:md.append('    ...')
  md.append(lines[i]);prev=i
 md+=['```','']
# The accepted18 clients are independently compiled, not private helper tests.
new=json.loads((build/'L1.11-client-evidence.json').read_text());old=json.loads((build/'retained-L1.10-final/evidence/L1.10-client-evidence.json').read_text());comparisons=[]
for family in ['i','n']:
 for op in ['Add','Sub','Mul','Cmp','Quo','Rem','Mod','Divide','Poly']:
  name=family+op;a=old['evidence'][name];bb=new['evidence'][name];comparisons.append(dict(function=name,beforeInstructions=a['instructions'],afterInstructions=bb['instructions'],sameInstructions=a['instructions']==bb['instructions']))
(out/'clients-comparison.json').write_text(json.dumps(comparisons,indent=2)+'\n');assert all(x['sameInstructions']for x in comparisons)
md+=['### Accepted ordinary arithmetic clients','', 'All 18 independently compiled Integer/Natural add/sub/mul/compare/quo/rem/mod/divide/polynomial functions retain their previous linked instruction counts. The 359-check architecture gate re-establishes immediate zero-allocation execution, promotion without product recomputation, out-of-line mixed/allocated paths and 163 allocation-free prepared GCD iterations. Full annotated FOAM/C/assembly is retained in the [client excerpts](../build/L1.11-client-excerpts.md) and [JSON evidence](../build/L1.11-client-evidence.json).','', '| Function | Before / after linked instructions |','|---|---:|']
for r in comparisons:md.append(f"|{r['function']}|{r['beforeInstructions']} / {r['afterInstructions']}|")
md+=['','The principal existing digit loops retain their supported10-instruction add and12-instruction classical row results, with no inner calls/stack traffic. Disabled-inlining controls retain the previously documented descriptor allocations; they are not relabeled as optimized zero-allocation algorithms.','', '### Exact outstanding requirements','', '1. Full Q0/noinline cold provider bootstrap: SingleInteger eager Integer-valued initialization cycle.','2. Production carrier, cohort/ABI guards, roots/foreign interfaces and managed BIntDispose lowering; no pointer/Box equivalence inferred from sizeof.','3. Global selection of foam_c.o float/parts services; interpreter constant/copy/free/foreign-format boundaries; hosted semantic reconciliation.','4. Existing GC arena cap, frequent-collection cost and conservative digit tracing; runtime modern-shift helper costs.','5. Referred nested-packed foreign-call compiler failure and C99 BInt global-initializer failure.','', 'No consequential mathematical compatibility decision remains hidden. Unsupported unsafe pointer construction, ambient-fenv/output exception flags, exact old exception-payload identity and eventual selector retirement require explicit integration decisions rather than dummy library exports.']
report.write_text('\n'.join(line.rstrip()for line in (text+'\n'+'\n'.join(md)).splitlines())+'\n');print('PASS generated final report;18 instruction-count comparisons; complete timing medians and unfavorable GC tails retained')
