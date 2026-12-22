#!/usr/bin/env python3
# inspect-code.py: Retain matched linked-loop blocks; static counts are not
# execution profiles.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Retain matched linked-loop blocks; static counts are not execution profiles."""
from pathlib import Path
import argparse,json,re
p=argparse.ArgumentParser();p.add_argument('--standard',type=Path,required=True);p.add_argument('--historical',type=Path,required=True);p.add_argument('--gmp',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
out=a.output;out.mkdir(parents=True,exist_ok=True);rows=[];excerpts=['# AS1.1 linked inner loops','', 'These are actual linked ARM64 blocks. Counts are static instructions including the back branch, not sampled execution time. Distinct digit widths and unroll factors must be retained.','']
patterns={'standard':r'^_CF\d+_(recur_BANG_|setAdd_BANG_|setSub_BANG_|add_BANG_|sub_BANG_|product_BANG_|transform_BANG_)$', 'historical':r'^_iint(Plus|Minus|Times)$', 'gmp':r'^___gmpn_(add_n|sub_n|addmul_1|mul_1|mul_basecase)$'}
for provider,path in [('standard',a.standard),('historical',a.historical),('gmp',a.gmp)]:
    funcs={};name=None
    for line in path.read_text().splitlines():
        if re.match(r'^[_A-Za-z][^\s]*:$',line):name=line[:-1];funcs[name]=[]
        elif name and re.match(r'^[0-9a-f]{12,16}\s',line):
            m=re.match(r'^([0-9a-f]+)\s+(\S+)\s*(.*)$',line)
            if m:funcs[name].append((int(m[1],16),m[2],m[3],line))
    for name,inst in funcs.items():
        if not re.match(patterns[provider],name):continue
        (out/(provider+'-'+name+'.asm')).write_text(name+':\n'+'\n'.join(v[3]for v in inst)+'\n')
        byAddress={v[0]:i for i,v in enumerate(inst)}
        for i,v in enumerate(inst):
            target=re.search(r'0x([a-f0-9]+)',v[2])if v[1].startswith(('b.','cb','tb'))else None
            if not target:continue
            start=byAddress.get(int(target[1],16),i+1)
            if not(0<=start<i):continue
            block=inst[start:i+1]
            if len(block)>96:continue
            op=[t[1]for t in block];text='\n'.join(t[3]for t in block)
            row=dict(provider=provider,function=name,start=hex(block[0][0]),end=hex(v[0]),instructions=len(block),wideMultiplies=op.count('umulh'),lowMultiplies=op.count('mul'),loads=sum(s.startswith('ld')for s in op),stores=sum(s.startswith('st')for s in op),calls=sum(s in ['bl','blr']for s in op),stackReferences=sum(bool(re.search(r'\[(sp|x29)',t[2]))for t in block))
            rows.append(row)
            # Keep the characteristic arithmetic loops, not every clear/copy
            # tail. Full selected functions remain in separate files.
            if (provider=='standard'and (row['wideMultiplies']>=2 and row['lowMultiplies']>=2 or ('setAdd' in name or 'setSub'in name or 'add_BANG_'in name or 'sub_BANG_'in name)and ('adcs'in op or 'adds'in op)))or provider!='standard'and len(block)>=5:
                excerpts+=['## '+provider+' '+name+' '+row['start'],'',str(row),'','```asm',text,'```','']
(out/'loops.json').write_text(json.dumps(rows,indent=2)+'\n');(out/'excerpts.md').write_text('\n'.join(excerpts)+'\n')
print('PASS retained',len(rows),'linked loop candidates; inspect mathematical unroll factors before comparing')
