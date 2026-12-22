"""Reproduce concise tables and selected complete linked inner loops."""
from pathlib import Path
import json,statistics
base=Path(__file__).resolve().parent.parent;work=base/'build/L1.13'
def data(n):return json.loads((work/n).read_text())
def table(header,rows):return ['| '+' | '.join(header)+' |','|'+'|'.join(['---']*len(header))+'|',*['| '+' | '.join(map(str,r))+' |'for r in rows],'']
def ns(v):return f'{v/1000:.3f}'
d=data('measure-final/results.json')['rows'];md=['# L1.13 retained timing tables','','All times below are medians in microseconds unless stated otherwise. Prepared cases use native64 digit counts; public cases use significant input bits. Each competing result is checked. Full samples, commands, MAD, maxima, GC counts and process high-water RSS remain in the linked JSON/raw files. No GC settings are changed.','','## Prepared products: library and compiler ablations','','`old` is frozen L1.12. `compiler only` is the same source on accepted5d00af71 plus the necessary private Box-publication repair. `library only` is the integrated fused middle and leaf32 on stable1.5.3. `combined` adds the private native-shift adapter to the repaired compiler. GMP uses its best selected algorithm and reusable caller-supplied result. GMP allocation is not instrumented by the Aldor hooks.','']
rows=[];tails=[]
for n in [64,1024,4096,16384,32768,131072]:
 def row(tag,provider=None):return next(r for r in d if r['tag']==tag and r['n']==n and(r['provider']==provider if provider is not None else r['provider']in[32,40,-1]))
 old,comp,lib,both=[row(t)for t in ['stable-existing','private-box-layout','final-stable','final-combined']];g=row('final-combined',-2)
 rows.append([n,*[ns(t['medianNs'])for t in[old,comp,lib,both,g]],f"{old['medianNs']/lib['medianNs']:.2f}x",f"{both['medianNs']/g['medianNs']:.2f}x"])
 tails.append([n,ns(both['madNs']),ns(both['maxNs']),ns(g['madNs']),ns(g['maxNs']),both['samples'][0]['workspace'],f"{max(t['peakRSS']for t in both['samples'])/1048576:.1f}"])
md+=table(['Native digits','Old','Compiler only','Library only','Combined','GMP','Library speedup','Combined/GMP'],rows)
md+=['Nine samples per provider/case. Source: `build/L1.13/measure-final/`. This first-stage ablation precedes static field-data exposure; the later NTT change is tabulated below. The 1024-digit combined cohort has noticeable timing dispersion; no Karatsuba speedup is attributed to the newer compiler. All Aldor prepared cases report zero objects and zero bytes over the entire call.','']
md+=table(['Digits','Combined MAD','Combined maximum','GMP MAD','GMP maximum','Workspace digits','Process peak MiB'],tails)
md+=['RSS includes domain initialization, the driver, reference operands and GMP; it is not a measurement of live arithmetic workspace alone. Kernel GC counts are zero.','','## Complete immutable public multiplication','']
d=data('measure-public-final/results.json')['rows'];rows=[];tails=[]
for n in [16,47,4096,65536,2097152]:
 def row(tag,k):return next(r for r in d if r['tag']==tag and r['n']==n and r['provider']==k)
 old,lib,both=[row(t,0)for t in ['stable-existing','final-stable','final-combined']];fresh,reuse=row('final-combined',1),row('final-combined',2)
 rows.append([n,*[ns(t['medianNs'])for t in[old,lib,both,fresh,reuse]],both['samples'][0]['objects']])
 tails.append([n,ns(both['madNs']),ns(both['maxNs']),sum(t['gc']for t in both['samples']),both['samples'][0]['bytes']])
md+=table(['Input bits each','Old','Library only','Combined','GMP fresh','GMP reuse','Warm Aldor objects/op'],rows)
md+=table(['Input bits','Combined MAD','Combined maximum','Collections across nine batches','Runtime-accounted bytes/op'],tails)
md+=['The public operation constructs a fresh immutable result; GMP fresh initializes and clears a result every operation, while GMP reuse retains its result buffer. Source: `build/L1.13/measure-public-final/`. Runtime-accounted bytes may include allocator rounding/infrastructure. Independent request tracing distinguishes exact generated-code requests below; hooks do not instrument GMP malloc. Collection-inclusive promotion remains very costly. No result is discarded because a collection occurred.','']
alloc=data('public-allocation-warm/results.json')
md+=table(['Input bits','Warm request count','Requested bytes','Individual requests (tag, bytes)'],[[r['bits'],r['objects'],r['requestedBytes'],str(r['requests'])]for r in alloc])
md+=['Warm requests are the result plus, when needed, one workspace array. The first large request is workspace; the other is result. Cold lazy export/domain initialization is separately retained in `public-allocation-cold/`; it adds closures/environments. The original first-call trace is also retained in `public-allocation/`. These are diagnostic calls, not the primary timed samples.','','## Compositional Toom-3 diagnostic','']
d=data('toom-timing-final-combined/results.json');rows=[]
for n in [128,1024,4096,16384,32768]:
 def find(k):
  r=next((r for r in d if r['n']==n and r['m']==n and r['algorithm']==k),None)
  return ns(r['medianNs'])if r else'—'
 rows.append([n,*[find(k)for k in[32,-6,-7,-8,-1]]])
md+=table(['Digits','Karatsuba32','One Toom level','Two levels','Three levels','NTT'],rows)
md+=['These explicitly permitted diagnostic Toom timings include descriptor allocation and any collections. The normal prepared gate rejects those allocations. They are not qualified nonallocating-kernel results. Small cases, including the unfavorable three-level128-digit case, are retained. Source: `build/L1.13/toom-timing-final-combined/`.','','## Matched generic Montgomery transforms','']
d=data('transform-stable-existing/results.json');rows=[]
for n in [16384,131072,524288]:
 for k,name in[(0,'root table'),(1,'forward'),(2,'inverse')]:
  a,c=[next(r for r in d if r['n']==n and r['kind']==k and r['cpp']==cpp)for cpp in[0,1]]
  rows.append([n,name,ns(a['medianNs']),ns(c['medianNs']),f"{a['medianNs']/c['medianNs']:.3f}"])
md+=table(['Coefficients','Operation','Generic Aldor','Matched C++','Aldor/C++'],rows)
md+=['Same field, Montgomery representation, root tables, traversal and layout; seven samples. Eighteen implementation/configuration combinations are checked, with zero prepared Aldor allocation. This bounded static-field result does not prove every category instantiation cost-free. Source: `build/L1.13/transform-stable-existing/`.','']
if (work/'measure-readiness-final/results.json').exists():
 ready=data('measure-readiness-final/results.json')['rows'];rows=[]
 for n in [32768,131072]:
  rs=[next(r for r in ready if r['n']==n and r['tag']==tag and r['provider']==-1)for tag in ['stable-existing','stable-ready','combined-ready']]
  g=next(r for r in ready if r['n']==n and r['tag']=='combined-ready'and r['provider']==-2)
  rows.append([n,*[ns(r['medianNs'])for r in rs],ns(g['medianNs']),f"{rs[0]['medianNs']/rs[2]['medianNs']:.2f}x",f"{rs[2]['medianNs']/g['medianNs']:.2f}x"])
 md+=['## Final production static field-data change','','Nine-sample quiet repeat on the final source, including removal of butterfly readiness dependencies. Same workspace and zero allocation. Source: `measure-readiness-final/`.','']
 md+=table(['Native digits','L1.12 stable','Final library/stable','Final library/private shifts','GMP','Combined speedup over L1.12','Final/GMP'],rows)
if (work/'measure-public-ready/results.json').exists():
 ready=data('measure-public-ready/results.json')['rows'];rows=[]
 for n in [16,47,4096,65536,2097152]:
  rs=[next(r for r in ready if r['n']==n and r['tag']==tag and r['provider']==0)for tag in ['stable-ready','combined-ready']]
  fresh,reuse=[next(r for r in ready if r['n']==n and r['tag']=='combined-ready'and r['provider']==k)for k in[1,2]]
  rows.append([n,*[ns(r['medianNs'])for r in rs],ns(fresh['medianNs']),ns(reuse['medianNs']),sum(s['gc']for s in rs[1]['samples']),ns(rs[1]['maxNs'])])
 md+=['## Final source: complete public operations','','Same nine-sample, GC-inclusive method, after static field-data integration. Source: `measure-public-ready/`.','']
 md+=table(['Input bits each','Final stable','Final private','GMP fresh','GMP reuse','Private collections/batches','Private maximum'],rows)
if (work/'archived-ntt/results.json').exists():
 rows=[]
 for r in data('archived-ntt/results.json'):rows.append([r['n'],ns(r['medianNs']),r['samples'][0]['workspace'],max(s['objects']for s in r['samples'])])
 md+=['## Unchanged archived CRT NTT control','','These use the exact same SplitMix operands and independent Python products, seven samples and caller-supplied workspace. The archived multi-prime/mixed-radix planner and ordinary modular arithmetic differ from the single-prime Montgomery implementation. This is not a matched abstraction-cost experiment. The retained original executable and source hashes are verified.','']
 md+=table(['Native digits','Archived CRT microseconds','Workspace native digits','C++ new/new[] calls'],rows)
if (work/'plans/results.json').exists():
 rows=[]
 for r in data('plans/results.json'):rows.append([f"{r['xDigits']} x {r['yDigits']}",r['width'],r['length'],r['xChunks'],r['yChunks'],f"{r['paddingRatio']:.3f}",r['workspaceDigits']])
 md+=['## Actual final compiled transform plans','','One64-bit prime and three transforms. Queries are executed against the final compiled domain; independent Python checks the exact coefficient bound, coefficient counts and full linear-convolution capacity.','']
 md+=table(['Native digits','Coefficient bits','Transform length','x chunks','y chunks','Padding ratio','Workspace digits'],rows)
if (work/'transform-stable-ready/results.json').exists():
 d=data('transform-stable-ready/results.json');rows=[]
 for n in [16384,131072,524288]:
  for k,name in[(0,'root table'),(1,'forward'),(2,'inverse')]:
   a,c=[next(r for r in d if r['n']==n and r['kind']==k and r['cpp']==cpp)for cpp in[0,1]]
   rows.append([n,name,ns(a['medianNs']),ns(c['medianNs']),f"{a['medianNs']/c['medianNs']:.3f}"])
 md+=['## Matched transforms after static field-data integration','','Same generic source and matched C++ organization as the earlier control, now using final compiled static field data. Eighteen configurations x7, exact complete-output checks and zero allocation. This remains a bounded static-field result.','']
 md+=table(['Coefficients','Operation','Final generic Aldor','Matched C++','Aldor/C++'],rows)
(base/'doc/L1.13-timings.md').write_text('\n'.join(md)+'\n')
fs=data('code/loops.json');md=['# L1.13 selected linked inner loops','','Complete selected loop blocks below are copied from linked ARM64 disassembly; addresses, operands and branches are unmodified. Full functions, maps, generated C/FOAM and loop census remain under `build/L1.13/code/` and the named cohorts. Static block counts include branches to cold paths; they are not dynamic instruction profiles.','']
def add(title,tag,obj,predicate):
 f=next(f for f in fs if f['tag']==tag and f['object']==obj)
 l=next(l for l in f['loops']if predicate(l))
 md.extend(['## '+title,'',f"Cohort `{tag}`, object `{obj}`, function `{f['function']}`. {l['instructions']} instructions; {l['wide']} `umulh`; {l['lowMul']} low `mul`; {l['loads']} load instructions; {l['stores']} store instructions; {l['calls']} calls; {l['stack']} stack references.",'','```asm',l['assembly'],'```',''])
add('Shared classical four-digit row','final-stable','karatsuba-core.o',lambda l:l['wide']==4 and l['instructions']==30)
md+=['Four full products, two native carry chains, paired source/destination loads and paired stores. Four load instructions transfer eight words; two store instructions write four words. There is no allocation, dispatch, bounds check, helper call or spill inside this loop. The source has one maintained DigitArithmetic row; ClassicalMultiplication is called by Karatsuba and inlined here. Scalar tails remain11 instructions per digit.','']
add('Fused middle sum-minus-difference','final-stable','karatsuba-core.o',lambda l:l['instructions']==17 and l['wide']==0 and '\tsubs\tx0, x0, x2'in l['assembly'])
md+=['The common prefix reads all three operands before writing, preserving exact aliases. Two proved one-bit chains produce the signed high correction. The full sum variant is also17 instructions. Zero-extended tails have extra length tests; those are not hidden in this common-prefix count. No per-digit descriptor, call, stack access or bounds check remains.','']
add('Production forward butterfly','final-combined','ntt.o',lambda l:l['instructions']==45 and l['wide']==2 and l['calls']==0)
md+=['Three payload/twiddle loads plus five domain/export-related loads remain in this block. The ending `cbz` tests readiness; the untaken alternative reaches a cold ensure path. Constant modulus materialization also appears inside the block. Thus zero hot calls does not mean all abstraction overhead disappeared. The inverse hot block is44 instructions.','']
add('Isolated generic Aldor butterfly','matched-transform','transform-control.o',lambda l:l['instructions']==36)
add('Matched C++ butterfly','matched-transform','cpp.o',lambda l:l['instructions']==35)
md+=['The generic Aldor block has one stack reload for a loop bound; C++ has none. There are no hot calls in either. With identical complete transforms their measured costs are within about1–3%. Production carries more domain state and initialization checks.','', '## Actual optimized FOAM and generated C for the ternary sum','', 'From `final-stable/digit-arithmetic.fm` and `.c`; these are selected contiguous excerpts, not normalized pseudocode.','', '```lisp']
s=(work/'final-stable/digit-arithmetic.fm').read_text().splitlines();md+=s[3548:3567]+['```','','```c']
s=(work/'final-stable/digit-arithmetic.c').read_text().splitlines();md+=s[1515:1523]+['```','','The `&1` proofs survive FOAM/C. Native code removes the masks and uses bit-valued carry/borrow events. It still materializes `cset`/`eor` between the two chains; broader carry-range/effect propagation remains a general compiler opportunity.','', '## Whole recursive function and rejected stage fusion','', 'L1.12 Karatsuba recur:1163 instructions,214 static stack references. Integrated:1115 instructions,189 static stack references. These totals include prologues, recursion and cold errors; they are not all executed per digit. Both have17 static call sites. The middle phase improvement is measured independently at the original cutoff40.','', 'The rejected paired-stage NTT grows the whole product from1742 to2503 instructions. Its large stage blocks contain23–26 stack references and cold readiness sites, compared with no stack accesses in the production hot butterfly. It is mathematically correct and allocation-free atQ3 but3–7% slower in quiet repeats, so it is not integrated.','']
if any(f['tag']=='combined-ready'and f['object']=='ntt.o'for f in fs):
 add('Final production butterfly: static field data','combined-ready','ntt.o',lambda l:l['wide']==2 and l['stores']==2 and l['loads']==3 and l['calls']==l['stack']==0 and l['instructions']<40)
 md+=['The final generic field uses independently certified configuration constants. No lazy environment, export metadata or readiness test occurs in this block. Unlike speculative initializer motion, this preserves empty-loop, mutation and exceptional behavior. Runtime-parameter domains keep their original cached initialization.','']
md+=['## Installed GMP6.3.0 steady loops','','| Work | Aldor | GMP |','|---|---:|---:|','| Multiply-accumulate four digits |30|26|','| Generic in-place addition, four digits |44 (four scalar iterations)|12|','| Isolated addition control, four digits |40 (four scalar iterations)|12|','','GMP addmul_1 and Aldor each have four mul/umulh pairs, four paired load instructions, two paired stores and no calls/spills. GMP uses tighter counter/pointer scheduling. Its addition loop keeps carry flags across the backedge and pairs memory access; the Aldor scalar loop materializes each carry. The fused ternary17-instruction/digit loop performs different mathematics and has no directly matched GMP public primitive here. GMP large multiplication uses Toom/Nussbaumer algorithms; its internals are not a comparable Montgomery butterfly.','']
for name,count in [('___gmpn_addmul_1',26),('___gmpn_add_n',12)]:
 f=next(f for f in fs if f['tag']=='installed-gmp'and f['function']==name)
 l=next(l for l in f['loops']if l['instructions']==count)
 md+=['### '+name,'','```asm',l['assembly'],'```','']
if any(f['tag']=='matched-transform-current'and f['object']=='transform-control.o'for f in fs):
 add('Final isolated generic Aldor butterfly','matched-transform-current','transform-control.o',lambda l:l['instructions']==34 and l['loads']==3 and l['calls']==l['stack']==0)
 md+=['The final isolated forward/inverse blocks are34/35 instructions, matching C++35/35 without readiness tests or stack reloads. The complete-transform timing table reports the actual small difference and its limited static-field scope.','']
(base/'doc/L1.13-inner-loops.md').write_text('\n'.join(md)+'\n')
print('PASS reproducible timing tables and actual linked inner-loop excerpts')
