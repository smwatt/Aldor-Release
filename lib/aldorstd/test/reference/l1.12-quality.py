"""Retain linked loops and the explicit Classical leaf-call/inlining evidence."""
from pathlib import Path
import hashlib,json,re

base=Path(__file__).resolve().parent.parent;work=base/'build/L1.12';out=work/'quality';out.mkdir(exist_ok=True)
environment=json.loads((work/'environment.json').read_text())
for name in ['classical-multiplication','karatsuba-core']:
    assert hashlib.sha256((base/'src'/(name+'.as')).read_bytes()).hexdigest()==environment['source']['src/'+name+'.as']
source=(base/'src/digit-arithmetic.as').read_text()
body=source.split(' addMul!(r:DigitSpanRW',1)[1].split(' subMul!(',1)[0]
assert body.count('Bits64__And(')==8
core=(base/'src/karatsuba-core.as').read_text()
assert 'setMul!(rw(r,rs,nr),ro(x,xs,nx),ro(y,ys,ny),rw(w,ws,0))$ClassicalMultiplication' in core

def loops(ins):
    result=[];by={r['address']:i for i,r in enumerate(ins)}
    for i,r in enumerate(ins):
        if not(r['op'].startswith('b.')or r['op']in['b','cbz','cbnz','tbz','tbnz']):continue
        targets=re.findall(r'0x([0-9a-f]+)',r['args'])
        if not targets:continue
        target=int(targets[-1],16)
        if target not in by or by[target]>=i:continue
        block=ins[by[target]:i+1];products=sum(t['op']=='umulh'for t in block)
        if not products or len(block)>65:continue
        result.append(dict(instructions=len(block),products=products,
            wideMultiply=sum(t['op']=='umulh'for t in block),lowMultiply=sum(t['op']=='mul'for t in block),
            loads=sum(t['op'].startswith('ld')for t in block),stores=sum(t['op'].startswith('st')for t in block),
            carryInstructions=sum(t['op']in['adds','adcs','adc','cinc','cset']for t in block),
            calls=sum(t['op']in['bl','blr']for t in block),
            stack=sum('[sp'in t['args']or'[x29'in t['args']for t in block),
            opcodes=[t['op']for t in block],assembly='\n'.join(t['line']for t in block)))
    return result

records=[];md=['# L1.12 linked loops and Classical leaf call','',
    'Source: KaratsubaCore.recur! calls setMul!$ClassicalMultiplication. There is no second maintained multiplication loop.',
    'Only DigitArithmetic.addMul! is changed. Q3 inlines the separately compiled Classical provider; the no-inline diagnostic retains its export call.','']
for tag in ['before','integrated','tuned']:
    w=work/tag/'Q3';text=(w/'assembly.out').read_text();mapping=(w/'bench.map').read_text()
    objects={int(k):v for k,v in re.findall(r'^\[\s*(\d+)\]\s+(.*\.o)$',mapping,re.M)}
    flat=[]
    for line in text.splitlines():
        m=re.match(r'^([0-9a-fA-F]{16})\s+(\S+)\s*(.*)$',line)
        if m:flat.append(dict(address=int(m[1],16),op=m[2],args=m[3],line=line))
    for a,size,oid,symbol in re.findall(r'^0x([0-9a-fA-F]+)\s+0x([0-9a-fA-F]+)\s+\[\s*(\d+)\]\s+(_CF\d+_[\w_]+)$',mapping,re.M):
        obj=objects.get(int(oid),'')
        if not((obj=='karatsuba-core.o'and symbol.endswith('_recur_BANG_'))or
               (obj=='l1.12-client.o'and symbol.endswith('_l12Row'))or obj=='classical-multiplication.o'):continue
        start=int(a,16);ins=[r for r in flat if start<=r['address']<start+int(size,16)];ls=loops(ins)
        if not ls:continue
        blocks=[l for l in ls if l['products']==4]
        if tag!='before':
            assert blocks and all(b['instructions']<=32 and not b['calls']and not b['stack']for b in blocks),(tag,obj,symbol,ls)
        record=dict(tag=tag,object=obj,symbol=symbol,instructions=len(ins),loops=ls);records.append(record)
        md += ['## '+tag+' '+obj+' '+symbol,'','Full linked function:','```asm',*[r['line']for r in ins],'```','']
experiment=json.loads((base/'experiments/classical-multiplication/code-analysis/karatsuba-loops.json').read_text())
winner=next(l for l in experiment['kcore-maskedfour.o']['loops']if l['wideProducts']==4 and l['instructions']==30)
normal=next(l for r in records if r['tag']=='tuned'and r['object']=='karatsuba-core.o'for l in r['loops']if l['products']==4)
assert normal['instructions']==30 and not normal['calls']and not normal['stack']
md+=['## Exact winning experimental recursive block','','```asm',winner['assembly'],'```','']
control=work/'leaf-call-control';c=(control/'karatsuba-core.c').read_text();fm=(control/'karatsuba-core.fm').read_text()
assert 'setMul!'in fm and 'ClassicalMultiplication'in fm and 'X38_setMul_BANG_'in c
lines=c.splitlines();at=next(i for i,l in enumerate(lines)if l.startswith('L1:')and'X38_setMul_BANG_'in l)
md+=['## Non-inlined separately compiled Classical call (diagnostic only)','','```c',*lines[at:at+14],'```','',
    'Q3/no-inline control intentionally disables ordinary scalar/span inlining too; no zero-allocation or performance claim is made for it.',
    'Normal Q3 has the shared 30-instruction block above and no Classical call inside that digit loop.']
(out/'loops.json').write_text(json.dumps(dict(records=records,experimentalBlock=winner,
    integratedBlock=normal,experimentalOpcodeSequenceEqual=normal['opcodes']==[re.split(r'\s+',l.strip())[1]for l in winner['assembly'].splitlines()],
    sourceLeafCall=True,normalInlining=True,noInlineExportCall=True),indent=2)+'\n')
(out/'linked-functions.md').write_text('\n'.join(md)+'\n')
print('PASS source/FOAM/C/linked code:',len(records),'functions; shared recursive block30 instructions, zero calls/spills; Classical call and no-inline control verified')
