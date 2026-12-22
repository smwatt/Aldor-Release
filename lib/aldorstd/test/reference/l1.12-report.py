"""Render retained measurements without filtering collected or unfavorable samples."""
from pathlib import Path
import functools, json, math, statistics

base=Path(__file__).resolve().parent.parent
work=base/'build/L1.12';out=work/'tables';out.mkdir(exist_ok=True)
def data(phase):return json.loads((work/f'measure-{phase}/results.json').read_text())
def table(title,header,rows,note=''):
    return '\n'.join(['# '+title,'',note,'','| '+' | '.join(map(str,header))+' |',
        '| '+' | '.join(['---']*len(header))+' |',
        *['| '+' | '.join(map(str,row))+' |'for row in rows],''])
def write(name,text):(out/(name+'.md')).write_text(text+'\n')
def lookup(rows,**match):return next(r for r in rows if all(r.get(k)==v for k,v in match.items()))
def ns(r):return r['medianNs']
def med(r,key):return statistics.median(s[key]for s in r['samples'])
@functools.cache
def operand_bits(n,m):
    # Reproduce the driver's untimed deterministic SplitMix64 data exactly.
    mask=(1<<64)-1;state=(0x79bd135468ace024+37*n+113*m)&mask;lengths=[]
    for size in [n,m]:
        bits=0
        for i in range(size):
            state=(state+0x9e3779b97f4a7c15)&mask;z=state
            z=((z^(z>>30))*0xbf58476d1ce4e5b9)&mask
            z=((z^(z>>27))*0x94d049bb133111eb)&mask;z^=z>>31
            if z:bits=64*i+z.bit_length()
        lengths.append(bits)
    return lengths
def excess(groups,cut):
    return math.expm1(statistics.mean(math.log(v[cut]/min(v.values()))for v in groups.values()))*100
integration=data('integration');race=data('race')
rows=[]
for n in [1,2,3,4,8,16,32,64,128,256,1024]:
    b=lookup(integration,kind='row',tag='before',provider=0,n=n)
    a=lookup(integration,kind='row',tag='integrated',provider=0,n=n)
    g=lookup(integration,kind='row',tag='integrated',provider=1,n=n)
    rows.append([n,f'{ns(b)/n:.3f}',f'{ns(a)/n:.3f}',f'{ns(g)/n:.3f}',f'{ns(b)/ns(a):.3f}',f'{ns(a)/ns(g):.3f}'])
write('rows',table('Elementary add-multiply, ns/digit',
    ['Digits','L1.11','Integrated','GMP addmul_1','Old/new','New/GMP'],rows,
    'Carry-in zero, same mathematical row, full-value/carry/guard checks; five interleaved samples.'))
rows=[]
for n in [4,8,16,32,64,128,256,1024]:
    v=[lookup(integration,kind='mul1',tag=t,provider=p,n=n)for t,p in [('before',0),('integrated',0),('integrated',1)]]
    rows.append([n,*[f'{ns(r)/n:.3f}'for r in v],f'{ns(v[0])/ns(v[1]):.3f}'])
write('mul1',table('Overwrite digit multiply, ns/digit',['Digits','L1.11','L1.12','GMP mul_1','Old/new'],rows,
    'The overwrite single-digit kernel was not changed; any small variation is measurement/calling-context variation.'))
rows=[]
for n,m in [(64,64),(128,128),(1024,1024),(4096,4096),(512,2048)]:
    b=lookup(integration,kind='product',tag='before',provider=32,n=n,m=m)
    a=lookup(integration,kind='product',tag='integrated',provider=32,n=n,m=m)
    rows.append([f'{n}x{m}',f'{ns(b)/1000:.3f}',f'{ns(a)/1000:.3f}',f'{ns(b)/ns(a):.3f}',med(a,'workspace')])
write('fixed32',table('Fixed-cutoff integration acceptance',['Digits','L1.11 us','L1.12 us','Old/new','Workspace digits'],rows,
    'Both complete prepared recursions use cutoff32. No cutoff retuning contributes to this improvement.'))
for phase in ['leaf','leaf-refine']:
    d=data(phase);groups={}
    for r in d:
        if r['provider']>0:groups.setdefault((r['n'],r['m'],r['pattern']),{})[r['provider']]=ns(r)
    cuts=sorted(next(iter(groups.values())))
    rows=[[c,f'{excess(groups,c):.3f}',f'{max(v[c]/min(v.values())-1 for v in groups.values())*100:.3f}']for c in cuts]
    text=table(phase+' complete recursion scores',['Cutoff','Geometric excess %','Worst excess %'],rows,
        'Excess over the best candidate for each complete size/shape/pattern. It includes measurement noise.')
    rows=[[f'{n}x{m}',p,*[f'{v[c]/1000:.3f}'for c in cuts]]for(n,m,p),v in groups.items()]
    text+='\n'+table('Complete medians, microseconds',['Digits','Pattern',*cuts],rows,
        'Pattern0 deterministic random;1 all maximum. Power-of-two/3-times-power-of-two broad points give identical recursion for32 and40; the refinement resolves their different leaves.')
    write(phase,text)
rows=[];shapes=[]
for r in race:
    if r['kind']=='product'and r['tag']=='tuned'and r['provider']>=-1:shapes.append((r['n'],r['m']))
for n,m in shapes:
    v=[next(r for r in race if r['kind']=='product'and r['tag']==t and r['n']==n and r['m']==m and r['provider']>=-1)for t in ['before','integrated','tuned']]
    g=lookup(race,kind='product',tag='tuned',provider=-2,n=n,m=m)
    bits=operand_bits(n,m)
    rows.append([f'{n}x{m}','x'.join(map(str,bits)),*[f'{ns(r)/1000:.3f}'for r in v],f'{ns(g)/1000:.3f}',
        f'{ns(v[0])/ns(v[2]):.3f}',f'{ns(v[2])/ns(g):.3f}',med(v[2],'workspace')])
write('prepared',table('Prepared best-available general multiplication, microseconds',
    ['Native64 digits','Significant bits','L1.11','New row/old cutoffs','Tuned','GMP','Old/tuned','Tuned/GMP','Workspace digits'],rows,
    'GMP mpn_mul_n/mpn_mul uses its own algorithm selection. Distinct operands; not squaring. All timed Aldor kernels allocate zero objects/bytes.'))
rows=[]
for r in race:
    if r['kind']!='product'or r['tag']!='tuned'or r['provider']!=-3:continue
    a=next(s for s in race if s['kind']=='product'and s['tag']=='tuned'and s['n']==r['n']and s['m']==r['m']and s['provider']>=-1)
    rows.append([f"{r['n']}x{r['m']}",f'{ns(a)/1000:.3f}',f'{ns(r)/1000:.3f}'])
write('optional-basecase',table('Optional GMP basecase control',['Digits','Selected Aldor us','GMP basecase us'],rows,
    'Aldor is classical only below64 digits. The optional undocumented symbol is probed experimentally; no library dependency is introduced.'))
rows=[];allocation=[]
for a in race:
    if a['kind']!='public'or a['tag']!='tuned'or a['provider']!=0:continue
    h,k=a['h'],a['k'];v=[lookup(race,kind='public',tag=t,provider=0,h=h,k=k)for t in ['before','integrated','tuned']]
    g=lookup(race,kind='public',tag='tuned',provider=1,h=h,k=k);reuse=lookup(race,kind='public',tag='tuned',provider=2,h=h,k=k)
    rows.append([f'{h}x{k}',*[f'{ns(r)/1000:.3f}'for r in v],f'{ns(g)/1000:.3f}',f'{ns(reuse)/1000:.3f}',f'{ns(v[0])/ns(a):.3f}',f'{ns(a)/ns(g):.3f}'])
    allocation.append([f'{h}x{k}',med(a,'objects'),f'{med(a,"bytes"):.1f}',sum(s['collections']for s in a['samples']),
        f'{a["minNs"]/1000:.3f}',f'{a["medianNs"]/1000:.3f}',f'{a["maxNs"]/1000:.3f}',f'{a["madNs"]/1000:.3f}',
        f'{max(s["peakRSS"]for s in a["samples"])/1048576:.1f}'])
write('public',table('Complete public multiplication, microseconds',
    ['Significant operand bits','L1.11','New row/old cutoffs','Tuned','GMP fresh','GMP reuse','Old/tuned','Tuned/GMP fresh'],rows,
    'All samples, including GC, retained. Deterministic equal result-volume batches; GMP fresh includes init/multiply/clear. No GMP allocator counters.')+'\n'+
    table('Tuned public allocations and batch dispersion',['Bits','Objects/op','Runtime bytes/op','GCs in5 samples','Min us','Median us','Max us','MAD us','Mixed-process peak MiB'],allocation,
        'Bytes are stoBytesAlloc deltas, which may include collector/infrastructure work. RSS is mixed-process peak, not per-library live storage. Tails are per-batch average operation times.'))
for phase in ['crossover','crossover-final','public-short','public-full']:
    d=data(phase);rows=[]
    cut=40 if phase=='crossover-final'else 32
    for a in d:
        if a['kind']=='product'and a['provider']==0:
            b=lookup(d,case=a['case'],provider=cut);rows.append([f"{a['n']}x{a['m']}",'prepared',f'{ns(a)/1000:.3f}',f'{ns(b)/1000:.3f}',f'{ns(a)/ns(b):.3f}','0','0'])
        if a['kind']=='public'and a['mode']==1 and a['provider']==0:
            match=dict(kind='public',mode=2,provider=0,n=a['n'],m=a['m'])
            if 'batch'in a:match['batch']=a['batch']
            b=lookup(d,**match)
            gc=[sum(s['collections']for s in r['samples'])for r in [a,b]]
            rows.append([f"{a['n']}x{a['m']}",'public '+a.get('batch',''),f'{ns(a)/1000:.3f}',f'{ns(b)/1000:.3f}',f'{ns(a)/ns(b):.3f}',*gc])
    text=table(phase+' classical/Karatsuba curves',['Digits','Boundary','Classical us',f'Karatsuba{cut} us','CM/KM','CM GCs','KM GCs'],rows,
        ('Final tuned40 confirmation.'if phase=='crossover-final'else'Exploration uses the candidate32 library.')+' Complete valid raw driver/source artifacts are retained. Public timing includes all samples; no GC policy changes.')
    if phase=='crossover-final':
        conditional=[]
        for a in d:
            if a['kind']!='public'or a['mode']!=1 or a['provider']!=0 or a.get('batch')!='short':continue
            b=lookup(d,kind='public',mode=2,provider=0,n=a['n'],m=a['m'],batch='short')
            cfs=[[s['ns']for s in r['samples']if s['collections']==0]for r in [a,b]]
            conditional.append([f"{a['n']}x{a['m']}",*[len(s)for s in cfs],
                *[f'{statistics.median(s)/1000:.3f}'if s else'none'for s in cfs]])
        text+='\n'+table('Conditional collection-free short-batch samples',
            ['Digits','CM samples of5','KM samples of5','CM median us','KM median us'],conditional,
            'Descriptive subset only. All-sample medians and every collected sample are reported above. No GC settings or forced collection.')
    write(phase,text)
d=data('ntt');rows=[]
for a in d:
    if a['kind']=='product'and a['provider']==32:
        b=lookup(d,case=a['case'],provider=-1);rows.append([f"{a['n']}x{a['m']}",'prepared',f'{ns(a)/1e6:.3f}',f'{ns(b)/1e6:.3f}',f'{ns(a)/ns(b):.3f}'])
    if a['kind']=='public'and a['provider']==0 and a['mode']==2:
        b=lookup(d,kind='public',provider=0,mode=3,n=a['n'],m=a['m']);rows.append([f"{a['n']}x{a['m']}",'public',f'{ns(a)/1e6:.3f}',f'{ns(b)/1e6:.3f}',f'{ns(a)/ns(b):.3f}'])
write('ntt',table('Small NTT cutoff confirmation',['Digits','Boundary','Karatsuba ms','NTT ms','KM/NTT'],rows,
    'These shapes produce the same24/32-digit leaves with recursive cutoffs32 and40; the public32768 and prepared Hybrid16384 defaults are retained.'))
inventory={p.name:dict(configurations=len({r['case']for r in data(p.name.removeprefix('measure-'))}),
    samples=sum(len(r['samples'])for r in data(p.name.removeprefix('measure-'))))for p in work.glob('measure-*')if(p/'results.json').exists()}
(out/'inventory.json').write_text(json.dumps(inventory,indent=2)+'\n')
q=json.loads((work/'quality/loops.json').read_text());records=q['records']
old=next(l for r in records if r['tag']=='before'and r['object']=='classical-multiplication.o'for l in r['loops']if l['instructions']==12)
new=q['integratedBlock']
code=table('Linked inner-loop comparison',
    ['Context','Digits/group','Instructions/group','Instructions/digit','Loop calls','Loop spills'],
    [['L1.11 elementary row',1,11,11,0,0],['L1.11 Classical/recursive leaf',1,12,12,0,0],
     ['Winning experimental recursive leaf',4,30,7.5,0,0],['Integrated Classical/recursive leaf',4,30,7.5,0,0],
     ['Integrated standalone row',4,31,7.75,0,0],['Integrated scalar tail',1,11,11,0,0]],
    'Actual linked ARM64. Bounds/setup and out-of-line recursion are outside the displayed digit loops.')
code+='\nOriginal Classical inner loop (one digit):\n\n```asm\n'+old['assembly']+'\n```\n'
code+='\nIntegrated recursive Classical leaf (four digits; exact opcode sequence matches the winning experiment):\n\n```asm\n'+new['assembly']+'\n```\n'
code+='\nThe new block has4 `umulh`+4 `mul`,10 carry-chain instructions,4 paired loads (eight words),2 paired stores (four words), and6 induction/branch instructions. No runtime helpers, masks, generic dispatch, bounds checks or stack accesses execute in it. The public standalone context adds one induction instruction. Full functions, tails, original experimental assembly and the explicit no-inline export call are in `quality/linked-functions.md`.\n'
code+='\nThe source leaf remains the ordinary `setMul!(...)$ClassicalMultiplication` call in KaratsubaCore. Normal Q3 inlines it; `Q3/no-inline` retains the export lookup and `fiCall(void,T24,...)` in generated C. The source has one maintained optimized row. Inlining increases generated Classical overwrite163->297 instructions and recursive core1089->1163; the18 ordinary arithmetic clients keep their prior sizes.\n'
write('lowering',code)
report=base/'doc/L1.12-validation.md';text=report.read_text()
def replace_block(label,body):
    global text
    start='<!-- BEGIN L1.12 '+label+' -->';end='<!-- END L1.12 '+label+' -->'
    assert text.count(start)==text.count(end)==1
    left,rest=text.split(start);_,right=rest.split(end)
    text=left+start+'\n\n'+body.strip()+'\n\n'+end+right
lowering=code.replace('# Linked inner-loop comparison','### Linked inner-loop comparison',1)
fm=(work/'tuned/Q3/digit-arithmetic.fm').read_text().splitlines()
at=next(i for i,l in enumerate(fm)if '(Loc 10 c0)'in l and i+1<len(fm)and'Bits64_And'in fm[i+1])
cs=(work/'tuned/Q3/digit-arithmetic.c').read_text().splitlines()
ct=next(i for i,l in enumerate(cs)if'foamc_Chain64_AddStep((FiBits64) UINT64_C(0), T15, T11_carry'in l)
lowering+='\nActual optimized FOAM retains the range-exposing masks (selected consecutive nodes):\n\n```lisp\n'+'\n'.join(fm[at-1:at+8])+'\n```\n'
lowering+='\nCorresponding generated C (the helper names are inline adapters; the linked loop above has no calls):\n\n```c\n'+'\n'.join(cs[ct:ct+7])+'\n```\n'
replace_block('LOWERING',lowering)
timings='\n\n'.join((out/(name+'.md')).read_text().replace('# ','### ')for name in ['rows','fixed32','prepared'])
timings+='\n\n'+(out/'public.md').read_text().split('# Tuned public allocations')[0].replace('# ','### ')
timings+='\nFull overwrite/GMP mul_1, optional basecase, candidate curves, allocation/dispersion and conditional collection-free tables are retained in `build/L1.12/tables/`. NTT timings at32768/131072 are unchanged within noise: the optimized row is not in the transform path. Small1–3 digit rows lose5–11% versus L1.11; the current setup costs0.2–0.3ns per call. A second short-row implementation is not justified by that absolute difference. The elementary long row approaches GMP; whole multiplication retains an increasing algorithmic gap, and GC-inclusive public costs can be much worse.\n'
replace_block('TIMINGS',timings)
report.write_text('\n'.join(line.rstrip()for line in text.splitlines())+'\n')
print('PASS rendered retained timings; every sample, GMP fresh/reuse and complete allocation boundaries retained')
