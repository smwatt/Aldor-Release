#!/usr/bin/env python3
# sum-regression.py: Installed arithmetic: exact Python values,
# preservation, GC and digit oracles.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Installed arithmetic: exact Python values, preservation, GC and digit oracles.

No throughput clock is part of this correctness gate. The optional decode build
is a diagnostic native archive, never a modified installation or a timing input.
"""
from pathlib import Path
import argparse, copy, hashlib, json, os, random, re, shutil, subprocess, sys, time
from native_allocation import build_runtime

BASE = Path(__file__).resolve().parent
if hasattr(sys, "set_int_max_str_digits"):
    sys.set_int_max_str_digits(20000)

class Build:
    def __init__(self, root, output, cc=None, poison=None, collect=False, runtime=False):
        self.root=root.resolve(); self.output=output.resolve()
        if self.output==self.root or (self.root in self.output.parents and self.root/'testout' not in self.output.parents):
            raise ValueError('Output must be outside the selected installation')
        self.output.mkdir(parents=True,exist_ok=True)
        self.profile=dict(line.split('=',1) for line in (self.root/'.aldor-build-profile').read_text().splitlines() if '=' in line)
        self.cc=cc or os.environ.get('HOST_CC') or self.profile['cc']
        self.poison=poison;self.collect=collect;self.runtime=runtime
        self.commands=[]
        self.inputs={n:hashlib.sha256((self.root/n).read_bytes()).hexdigest() for n in ['bin/aldor','lib/libfoam.a','lib/libaxllib.a','lib/libaldorstd.al','lib/libaldorstd.a','.aldor-build-profile']}
    def run(self,w,label,args,binary=False,extra_env=None,**kw):
        (w/'tmp').mkdir(exist_ok=True)
        env=dict(os.environ,ALDORROOT=str(self.root),TMPDIR=str(w/'tmp'),ALDORTMP=str(w/'tmp'),PYTHONDONTWRITEBYTECODE='1',ALDOR_BOX_REP='NanBox' if self.profile['boxing']=='2' else 'LoBox',PATH=str(self.root/'bin')+':'+str(self.root/'toolbin')+':'+os.environ['PATH'])
        env.update(extra_env or {})
        argv=list(map(str,args));start=time.monotonic()
        timeout = 180
        if (sys.platform in ('darwin', 'cygwin') and os.uname().machine == 'x86_64'
                and label == 'oracle' and Path(argv[0]).name == 'sum-driver'):
            timeout = 1800 if self.collect else 1200
        p = subprocess.run(argv, cwd=w, env=env, capture_output=True,
                           text=not binary, timeout=timeout, **kw)
        (w/(label+'.out')).write_bytes(p.stdout) if binary else (w/(label+'.out')).write_text(p.stdout)
        (w/(label+'.err')).write_bytes(p.stderr) if binary else (w/(label+'.err')).write_text(p.stderr)
        self.commands.append(dict(cwd=str(w),argv=argv,exit=p.returncode,seconds=time.monotonic()-start))
        (self.output/'commands.json').write_text(json.dumps(self.commands,indent=2)+'\n')
        if p.returncode:raise RuntimeError(label+': '+str((p.stdout+p.stderr)[-2000:]))
        return p
    def prepare(self,variant):
        w=self.output/variant;w.mkdir(exist_ok=True)
        for f in (self.root/'include/aldorstd-internal').glob('*.as'):shutil.copyfile(f,w/f.name)
        return w
    def native(self):
        return [self.cc,'-std=c99','-O','-DFOAM_BOX_REP='+self.profile['boxing'],'-I'+str(self.root/'include')]
    def flags(self,q):
        return [self.root/'bin/aldor','-laldorstd','-laxllib','-Q'+str(q),'-Ccc='+self.cc]
    def public(self,q,decode=False):
        w=self.prepare('public-Q'+str(q)+('-decode' if decode else ''));initializers=[];declarations=[]
        for stem in ['bigint-producer','bigint-client','bigint-controls']:
            shutil.copyfile(BASE/'reference'/(stem+'.as'),w/(stem+'.as'))
            self.run(w,stem,self.flags(q)+['-Fao','-Fo','-Fc','-Ffm',stem+'.as'])
            c=(w/(stem+'.c')).read_text();init=re.search(r'\b(INIT__0_\w+)\(void\)',c)[1];glob=re.search(r'extern FiClos (G_\w+);',c)[1]
            initializers.append(init+'();fiCall0(void,'+glob+');')
            declarations.append('extern int '+init+'(void);extern FiClos '+glob+';')
        (w/'driver.c').write_text((BASE/'sum-driver.c').read_text().replace('G21_INITIALIZE',''.join(initializers)).replace('G21_DECLARATIONS','\n'.join(declarations)))
        fill='' if self.poison is None else f'if(p)memset(p,{self.poison},n);'
        collect='fiStoForceGC();' if self.collect else ''
        (w/'counter.c').write_text('#include "foam_c.h"\n#include <string.h>\n'
            'extern unsigned long stoBytesAlloc;\nunsigned long g21Unboxes,g21Objects,g21Requested,g21Accounted;\n'
            'double *g21Scalar(unsigned long n){++g21Objects;g21Requested+=n;'+collect+
            'unsigned long before=stoBytesAlloc;double *p=fi0AllocScalar(n);g21Accounted+=stoBytesAlloc-before;'+fill+'return p;}\n'
            'FiTR g21Unbox(FiBox x){++g21Unboxes;return FI_GARBOX_FN(UnboxGar)(x);}\n'
            'unsigned long g21AllObjects,g21AllRequested,g21ScalarObjects,g21ScalarRequested;\n'
            'void g21AllocationObserved(unsigned code,unsigned long bytes){++g21AllObjects;g21AllRequested+=bytes;if(code==CENSUS_ScalarStorage){++g21ScalarObjects;g21ScalarRequested+=bytes;}}\n')
        extras=[]
        if decode:
            # Regenerate the actual installed AO; only this owned archive is replaced.
            p=self.run(w,'AO',['ar','p',self.root/'lib/libaldorstd.al','integer-core.ao'],binary=True)
            (w/'integer-core.ao').write_bytes(p.stdout)
            self.run(w,'core-C',self.flags(q)+['-Fc','-Ffm','integer-core.ao'])
            shutil.copyfile(self.root/'lib/libaldorstd.a',w/'libaldorstd.a')
            self.run(w,'remove-core',['ar','d',w/'libaldorstd.a','integer-core.o'])
            self.run(w,'index',['ranlib',w/'libaldorstd.a'])
            suffix='NanBox' if self.profile['boxing']=='2' else 'LoBox'
            self.run(w,'counted-core',self.native()+['-DfiUnboxGar_'+suffix+'=g21Unbox','-Dfi0AllocScalar=g21Scalar','-c','integer-core.c','-o','core.o'])
            extras=['core.o','-L'+str(w)]
        runtime=['-L'+str(self.counter_runtime)] if self.runtime else []
        self.run(w,'link',self.native()+['driver.c','counter.c','bigint-producer.o','bigint-controls.o',*extras,*runtime,'-L'+str(self.root/'lib'),'-laldorstd','-laxllib','-lfoam','-lm','-o','sum-driver'])
        return w
    def kernels(self,q):
        w=self.prepare('kernels-Q'+str(q))
        shutil.copyfile(BASE/'reference/digit-code.as',w/'digit-code.as')
        self.run(w,'code',self.flags(q)+['-Fao','-Fc','-Ffm','digit-code.as'])
        c=(w/'digit-code.c').read_text();init=re.search(r'\b(INIT__0_\w+)\(void\)',c)[1];glob=re.search(r'extern FiClos (G_\w+);',c)[1]
        (w/'driver.c').write_text((BASE/'reference/digit-driver.c').read_text().replace('DIGIT_INIT()',init+'()').replace('DIGIT_INITIALIZE','fiCall0(void,'+glob+')'))
        shutil.copyfile(BASE/'reference/storage-count.c',w/'storage-count.c')
        runtime=['-L'+str(self.counter_runtime)] if self.runtime else []
        self.run(w,'link',self.native()+['driver.c','storage-count.c','-L'+str(self.root/'lib'),'-laldorstd','-laxllib','-lfoam','-lm','-o','digit-driver'])
        return w

def public_cases():
    rng=random.Random(2101);pairs=[]
    bounds=[0,1,-1,2**31,-2**31,2**47-1,2**47,-2**47,-2**47-1,2**60-1,2**60,-2**60,2**62-1,2**62,-2**62,-2**62-1,2**63-1,-2**63,2**64-1,2**64,2**128-1,-2**128]
    # Both currently qualified immediate profiles, plus carrier/limb boundaries.
    pairs.extend((x,y) for x in bounds for y in bounds)
    for n in [*range(1,17),64,256]:
        maximum=(1<<(64*n))-1
        pairs.extend([(maximum,1),(maximum,-1),(maximum,maximum),(-maximum,maximum),(maximum,maximum-1),(-maximum,-7),(7,maximum),(-7,maximum)])
        for _ in range(4):
            x=rng.getrandbits(64*n);y=rng.getrandbits(64*n)
            pairs.extend([(x,y),(-x,y),(x,-y),(-x,-y)])
    cases=[]
    for x,y in pairs:
        for op in [0,1]:cases.append(dict(op=op,x=x,y=y,same=False,value=x+y if op==0 else x-y))
        cases.append(dict(op=4,x=x,y=y,same=False,value=x*y))
        cases.append(dict(op=10,x=x,y=y,same=False,value=(x>y)-(x<y)))
        if y:
            q=abs(x)//abs(y)
            if (x<0)!=(y<0):q=-q
            cases.extend([dict(op=6,x=x,y=y,same=False,value=q),
                          dict(op=7,x=x,y=y,same=False,value=x-q*y)])
        if x>=0 and y>=0:
            cases.append(dict(op=2,x=x,y=y,same=False,value=x+y))
            if x>=y:cases.append(dict(op=3,x=x,y=y,same=False,value=x-y))
            cases.append(dict(op=5,x=x,y=y,same=False,value=x*y))
            cases.append(dict(op=11,x=x,y=y,same=False,value=(x>y)-(x<y)))
            if y:
                cases.extend([dict(op=8,x=x,y=y,same=False,value=x//y),
                              dict(op=9,x=x,y=y,same=False,value=x%y)])
    for x in [0,1,-1,2**128+7,-(2**128+7)]:
        for op in ([0,1,2,3] if x>=0 else [0,1]):
            cases.append(dict(op=op,x=x,y=x,same=True,value=2*x if op in [0,2] else 0))
    # Normalized nonzero multiword products have either nx+ny-1 or nx+ny
    # digits. Sparse radix powers and maximal limbs exercise both boundaries,
    # word/row shapes, all signs and identical immutable input storage.
    B=1<<64
    for nx in range(2,17):
        for ny in sorted({1,2,nx}):
            for a,b in [(B**(nx-1),B**(ny-1) if ny>1 else 2),
                        (B**nx-1,B**ny-1)]:
                for sx in [-1,1]:
                    for sy in [-1,1]:
                        x,y=sx*a,sy*b
                        cases.append(dict(op=4,x=x,y=y,same=x==y,value=x*y,productPublication=True))
                cases.append(dict(op=5,x=a,y=b,same=a==b,value=a*b,productPublication=True))
    # Existing private policy controls still invoke ordinary public arithmetic.
    # Pin both publication lengths for every algorithm, including recursive
    # shapes. The decoded variant poisons and collects before Core allocations.
    for mode in range(1,5):
        for nx,ny in [(2,2),(17,8),(64,48)]:
            for a,b in [(B**(nx-1),B**(ny-1)),(B**nx-1,B**ny-1)]:
                for sx in [-1,1]:
                    for sy in [-1,1]:
                        x,y=sx*a,sy*b
                        cases.append(dict(op=12+2*(mode-1),x=x,y=y,same=x==y,
                                          value=x*y,productPublication=True,forcedMode=mode))
                cases.append(dict(op=13+2*(mode-1),x=a,y=b,same=a==b,
                                  value=a*b,productPublication=True,forcedMode=mode))
    # A full native word can be allocated. The arithmetic word-kernel choice
    # must not depend on whether that word fits the current boxing payload.
    for n in [*range(2,17),64]:
        for a in [B**(n-1),B**n-1,B**(n-1)+B-1]:
            for d in [1,3,1<<47,(1<<60)-1,1<<60,1<<63,B-1]:
                for sx in [-1,1]:
                    for sy in [-1,1]:
                        for reverse in [False,True]:
                            x,y=(sy*d,sx*a)if reverse else(sx*a,sy*d)
                            for op in [0,1]:
                                cases.append(dict(op=op,x=x,y=y,same=False,
                                    value=x+y if op==0 else x-y,
                                    wordKernelBoundary=True,wordOperand=0 if reverse else 1))
                for reverse in [False,True]:
                    x,y=(d,a)if reverse else(a,d)
                    for op in ([2]if reverse else[2,3]):
                        cases.append(dict(op=op,x=x,y=y,same=False,
                            value=x+y if op==2 else x-y,
                            wordKernelBoundary=True,wordOperand=0 if reverse else 1))
    # Divisor width is independent of its immediate/allocated representation.
    # Include unit reuse, quotient demotion, stored full words and signed
    # truncating remainders without changing the existing mathematical oracle.
    for n in [1,2,8,16,64]:
        dividends=[B-1]if n==1 else[B**(n-1),B**n-1,B**(n-1)+B-1]
        for a in dividends:
            for d in [1,2,3,1<<47,1<<60,1<<63,B-1]:
                for sx in [-1,1]:
                    for sy in [-1,1]:
                        x,y=sx*a,sy*d;q=abs(x)//abs(y)
                        if sx!=sy:q=-q
                        for op,value in [(6,q),(7,x-q*y)]:
                            cases.append(dict(op=op,x=x,y=y,same=False,value=value,
                                              divisionWordBoundary=True))
                cases.extend([dict(op=8,x=a,y=d,same=False,value=a//d,divisionWordBoundary=True),
                              dict(op=9,x=a,y=d,same=False,value=a%d,divisionWordBoundary=True)])
    # After sign adjustment, nonzero magnitude addition with at least one
    # multiword operand uses either max(nx,ny) or max(nx,ny)+1 digits.
    for c in cases:
        x,y=c['x'],c['y']
        if c['op'] in (0,1,2,3) and x and y and max(abs(x).bit_length(),abs(y).bit_length())>64:
            same_sign=(x<0)==((y<0)^(c['op'] in (1,3)))
            if same_sign:c['sumPublication']=True
    return cases

def digit_cases():
    rng=random.Random(210123);B=1<<64;M=B-1;cases=[]
    for n in [0,1,2,7,32]:
        for pad in [0,3]:
            for d in [0,1,M,rng.getrandbits(64)]:
                for op in [23,24]:
                    for alias in ([False,True] if pad==0 else [False]):
                        nr=n+pad;rs=3;xs=rs if alias else 5;xi=0 if alias else 1
                        arrays=[[rng.getrandbits(64) for _ in range(rs+nr+3)],[rng.getrandbits(64) for _ in range(xs+n+3)],[rng.getrandbits(64) for _ in range(10)]]
                        # Include zero, high zero padding and maximal carry chains.
                        v=[M if j%2==0 else 0 for j in range(n)] if d==0 else [M if op==23 else 0]*n
                        arrays[xi][xs:xs+n]=v
                        x=sum(a<<(64*j) for j,a in enumerate(v));mod=B**nr;value=x+d if op==23 else x-d
                        result=copy.deepcopy(arrays);low=value%mod;carry=(value-low)//mod if op==23 else (low-value)//mod
                        result[0][rs:rs+nr]=[(low>>(64*j))&M for j in range(nr)]
                        meta=[op,rs,nr,xs,n,7,0,xi,2,d,0,1,0]
                        cases.append(dict(meta=meta,arrays=arrays,expected=[carry]+sum(result,[])))
    def permitted_shift_layout(rs,nr,xs,nx,shared):
        if nr<nx:return False
        overlap=shared and nr>0 and nx>0 and rs<xs+nx and xs<rs+nr
        return not overlap or (rs==xs and nr==nx)
    # Harness rejection only: the kernel does not promise runtime alias checks.
    assert not permitted_shift_layout(3,3,3,2,True)
    assert not permitted_shift_layout(3,3,4,2,True)
    assert not permitted_shift_layout(4,3,3,3,True)
    assert not permitted_shift_layout(3,1,7,2,False)
    # Out-of-place shifts use copy-and-zero-pad followed by the existing
    # mathematical shift, independently reconstructed with Python integers.
    for n in [0,1,2,7,32]:
        for pad in [0,2]:
            nr=n+pad
            for k in [0,1,17,63]:
                for fragment in sorted({0,(1<<k)-1}):
                    for fill in [0,M,rng.getrandbits(64)]:
                        for layout in ['separate','shared-after','shared-before']+(['exact']if pad==0 else[]):
                            rs=3;xs=5;xi=1
                            if layout=='exact':xi=0;xs=rs
                            if layout=='shared-after':xi=0;xs=rs+nr+2
                            if layout=='shared-before':xi=0;xs=1;rs=xs+n+2
                            assert permitted_shift_layout(rs,nr,xs,n,xi==0)
                            arrays=[[rng.getrandbits(64)for _ in range(max(rs+nr,xs+n if xi==0 else 0)+3)],
                                    [rng.getrandbits(64)for _ in range(xs+n+3)],
                                    [rng.getrandbits(64)for _ in range(10)]]
                            arrays[xi][xs:xs+n]=[fill]*n
                            x=sum(a<<(64*j)for j,a in enumerate(arrays[xi][xs:xs+n]));mod=B**nr
                            for op in [25,26]:
                                if op==25:high,low=divmod((x<<k)+fragment,mod)
                                else:low,high=divmod(x+fragment*mod,1<<k)
                                result=copy.deepcopy(arrays);result[0][rs:rs+nr]=[(low>>(64*j))&M for j in range(nr)]
                                cases.append(dict(meta=[op,rs,nr,xs,n,7,0,xi,2,0,fragment,k,0],arrays=arrays,expected=[high]+sum(result,[])))
    return cases

def qualify(build,q,kernels=True,decode=False):
    w=build.public(q,decode);cases=public_cases();data=str(len(cases))+'\n'+''.join(f"{c['op']} {int(c['same'])} {c['x']} {c['y']}\n" for c in cases)
    (w/'cases.txt').write_text(data);p=build.run(w,'oracle',[w/'sum-driver'],input=data);lines=p.stdout.splitlines()
    if p.stderr or len(lines)!=len(cases):raise RuntimeError('incomplete public oracle: '+p.stderr+p.stdout[-500:])
    checks=0;observations=[]
    for c,line in zip(cases,lines):
        f=line.split('|');assert len(f)==26,(c,line)
        actual,x,y,allocated,unboxes,small,cap,used,valid,small_x,small_y,piece_bytes,kind,objects,requested,cap_x,used_x,cap_y,used_y,division_budget,core_accounted,division_requested,all_objects,all_requested,scalar_objects,scalar_requested=f
        assert actual==str(c['value']) and x==str(c['x']) and y==str(c['y']),(c,line);checks+=3
        assert int(valid)==1 and (int(cap)==0 or int(used)<=int(cap)),(c,line);checks+=1
        if int(small_x) and int(small_y) and int(small):
            assert int(allocated)==0,(c,line);checks+=1
        if c['value']==0:assert int(small)==1;checks+=1
        if not int(small):
            assert int(kind)==28,(c,line);checks+=1
        for operand,immediate,capacity,digits in [(c['x'],small_x,cap_x,used_x),(c['y'],small_y,cap_y,used_y)]:
            if not int(immediate):
                assert int(capacity)>=int(digits)==(abs(operand).bit_length()+63)//64,(c,line)
                checks+=1
        # Classical public division needs only its scalar workspace and result
        # buffers. This catches temporary spans even when allocation moves out
        # of the optionally decoded Core object and escapes its local counters.
        nx=(abs(c['x']).bit_length()+63)//64;ny=(abs(c['y']).bit_length()+63)//64
        if c.get('wordKernelBoundary'):
            operand,immediate,digits=(c['x'],small_x,used_x)if c['wordOperand']==0 else(c['y'],small_y,used_y)
            assert int(digits)==1,(c,'native word operand length',line);checks+=1
            if abs(operand)>=1<<63:
                assert not int(immediate),(c,'full word unexpectedly immediate',line);checks+=1
            subtract=c['op']in(1,3);same_sign=(c['x']<0)==((c['y']<0)^subtract)
            capacity=max(nx,ny)+int(same_sign)
            if not int(small):
                assert int(cap)==capacity and int(used)==(abs(c['value']).bit_length()+63)//64,(c,'word result metadata',line);checks+=1
            if q==3 and build.runtime:
                assert int(all_objects)==int(scalar_objects)==1,(c,'word result owners',line);checks+=1
                assert int(all_requested)==int(scalar_requested)==8*(capacity+2),(c,'word result request',line);checks+=1
        if c.get('sumPublication'):
            assert not int(small) and int(cap)==max(nx,ny)+1,(c,'sum publication capacity',line);checks+=1
            assert int(used)==(abs(c['value']).bit_length()+63)//64,(c,'sum publication length',line);checks+=1
            if q==3 and build.runtime:
                assert int(all_objects)==int(scalar_objects)==1,(c,'sum publication owners',line);checks+=1
                assert int(all_requested)==int(scalar_requested)==8*(max(nx,ny)+3),(c,'sum publication request',line);checks+=1
        if c.get('productPublication'):
            assert not int(small) and int(cap)==nx+ny,(c,'product publication capacity',line);checks+=1
            assert int(used)==(abs(c['value']).bit_length()+63)//64,(c,'product publication length',line);checks+=1
            if q==3 and build.runtime:
                mode=c.get('forcedMode',0);owners=1 if mode<=1 else 2
                assert int(all_objects)==int(scalar_objects)==owners,(c,'product publication owners',line);checks+=1
                if mode<=1:
                    assert int(all_requested)==int(scalar_requested)==8*(nx+ny+2),(c,'product publication request',line);checks+=1
                else:
                    assert int(all_requested)==int(scalar_requested)>8*(nx+ny+2),(c,'product/workspace request',line);checks+=1
            if q==3 and decode and c.get('forcedMode'):
                assert int(objects)==(1 if c['forcedMode']==1 else 2),(c,'forced publication scalar owners',line);checks+=1
        if c.get('divisionWordBoundary'):
            assert int(used_y)==1,(c,'one-word divisor length',line);checks+=1
            if abs(c['y'])>=1<<63:
                assert not int(small_y),(c,'full-word divisor unexpectedly immediate',line);checks+=1
        if q==3 and c['op'] in (6,7,8,9) and ny==1 and abs(c['y'])>1 and abs(c['x'])>abs(c['y']):
            if decode:
                assert int(unboxes)<=2,(c,'repeated one-word division operand decode',line);checks+=1
            if c.get('divisionWordBoundary') and build.runtime:
                expected=1 if c['op']in(6,8)and nx>1 else int(not int(small))
                capacity=nx if c['op']in(6,8)and nx>1 else 1
                assert int(all_objects)==int(scalar_objects)==expected,(c,'word division owners',line);checks+=1
                assert int(all_requested)==int(scalar_requested)==expected*8*(capacity+2),(c,'word division requests',line);checks+=1
                if not int(small):
                    assert int(cap)==capacity,(c,'word division result capacity',line);checks+=1
        if q==3 and c['op'] in (6,7,8,9) and 1<ny<=nx<=16 and abs(c['x'])>abs(c['y']):
            bound=int(division_budget);assert bound>0,(c,line)
            # Fixed-size allocation classes are deterministic. Packed scratch
            # above256bytes uses mixed blocks whose actual extent depends on GC
            # state, so a previous calibration is not an acceptance bound.
            packed_words=nx+ny+2+(nx==ny)
            if c['op'] in (7,9) or packed_words*8<=256:
                assert int(allocated)<=bound,(c,'unexpected temporary allocation',allocated,bound);checks+=1
            if decode:
                assert int(unboxes)<=2,(c,'repeated division operand decode',line);checks+=1
                expected_objects=(1 if nx==ny and int(small) else 2) if c['op'] in (6,8) else 2
                assert int(objects)==expected_objects,(c,'unexpected scalar owners',line);checks+=1
                assert int(requested)==int(division_requested),(c,'unexpected requested bytes',line);checks+=1
                # Exact whole-library attribution catches allocations outside
                # Core even when a legitimate scalar receives a larger block.
                assert int(allocated)==int(core_accounted),(c,'allocation outside scalar buffers',line);checks+=1
            if build.runtime:
                expected_objects=(1 if nx==ny and int(small) else 2) if c['op'] in (6,8) else 2
                assert int(all_objects)==int(scalar_objects)==expected_objects,(c,'installed native allocation owners',line);checks+=1
                assert int(all_requested)==int(scalar_requested)==int(division_requested),(c,'installed native requested bytes',line);checks+=1
            if c['op'] in (6,8):
                if nx==ny and not int(small):
                    assert int(cap)==1,(c,'scratch escaped as public quotient',line);checks+=1
                if decode:
                    assert int(objects)<=2,(c,'split quotient scratch owners',line);checks+=1
        if q==3 and decode and c['op'] in (10,11):
            assert int(unboxes)<=4,(c,line);checks+=1
        if q==3 and decode and c['op'] in (0,1,2,3) and c['x'] and c['y']:
            assert int(unboxes)<=2,(c,'repeated sum operand decode',line);checks+=1
        observations.append(dict(**c,bytes=int(allocated),unboxes=int(unboxes),small=int(small),capacity=int(cap),used=int(used),smallX=int(small_x),smallY=int(small_y),capacityX=int(cap_x),usedX=int(used_x),capacityY=int(cap_y),usedY=int(used_y),pieceBytes=int(piece_bytes),storageKind=int(kind),scalarObjects=int(objects),requestedBytes=int(requested),classicalScalarBudget=int(division_budget),coreAccountedBytes=int(core_accounted),classicalRequestedBytes=int(division_requested),runtimeObjects=int(all_objects),runtimeRequestedBytes=int(all_requested),runtimeScalarObjects=int(scalar_objects),runtimeScalarRequestedBytes=int(scalar_requested)))
    if build.poison is not None:
        assert any(c['scalarObjects']>0 for c in observations),'poison hook was not exercised'
        checks+=1
    result=dict(variant='Q'+str(q),publicCases=len(cases),passCount=checks,kernelCases=0)
    (w/'observations.json').write_text(json.dumps(observations,indent=2)+'\n')
    if kernels:
        w=build.kernels(q);cases=digit_cases();data=str(len(cases))+'\n'
        for c in cases:
            data+=' '.join(map(str,c['meta']))+'\n'
            for a in c['arrays']:data+=' '.join(map(str,[len(a)]+a))+'\n'
        (w/'cases.txt').write_text(data);p=build.run(w,'oracle',[w/'digit-driver'],input=data);lines=p.stdout.splitlines()
        assert not p.stderr and len(lines)==len(cases),'incomplete digit oracle'
        for c,line in zip(cases,lines):
            values=list(map(int,line.split()));allocation=values[1:3];actual=values[:1]+values[3:]
            assert actual==c['expected'],(c,line);checks+=len(actual)
            if q==3:assert allocation==[0,0],allocation;checks+=2
        result.update(kernelCases=len(cases),passCount=checks)
    # Error transport must use the production Aldor main, not an unhandled
    # RuntimeError escaping into an arbitrary native C test main.
    w=build.prepare('errors-Q'+str(q))
    shutil.copyfile(BASE/'sum-errors.as',w/'sum-errors.as')
    build.run(w,'control',build.native()+['-c',BASE/'installed-control.c','-o','control.o'])
    build.run(w,'compile',build.flags(q)+(['-DG21Before'] if not kernels else [])+['-Fao','-Fc','-Ffm','-Fx=sum-errors','sum-errors.as','control.o'])
    for mode,message in [(m,'Natural: negative difference')for m in (1,4,5,6)]+([(2,'digit: insufficient extent'),(3,'digit: insufficient extent')]+[(m,'digit: insufficient extent')for m in (7,11)]+[(m,'digit: shift must be 0..63')for m in (8,12)]+[(m,'digit: nonzero zero-shift fragment')for m in (9,13)]+[(m,'digit: fragment out of range')for m in (10,14)] if kernels else []):
        error=build.run(w,'error-'+str(mode),[w/'sum-errors'],extra_env={'AS1_MODE':str(mode)})
        assert error.stdout.splitlines()==[message,'Unhandled Exception: RuntimeError(??)','(Aldor error) Halt'] and not error.stderr,(mode,error.stdout,error.stderr)
        checks+=1
    result['passCount']=checks
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--cc');p.add_argument('--variants',nargs='+',choices=['Q0','Q3'],default=['Q0','Q3']);p.add_argument('--decode',action='store_true',help='Diagnostic regenerated core with entry and scalar-request counters');p.add_argument('--baseline',action='store_true',help='Pre-change public controls only; new overloads are not available');p.add_argument('--poison-scalar',type=lambda s:int(s,0),choices=[0x5a,0xa5],help='Poison decoded Core scalar buffers before construction; implies --decode');p.add_argument('--collect-scalar',action='store_true',help='Force GC before every decoded Core scalar allocation; implies --decode');p.add_argument('--runtime-allocation',action='store_true',help='Observe every allocator request while retaining installed native mathematical objects');a=p.parse_args()
    if a.poison_scalar is not None or a.collect_scalar:a.decode=True
    build=Build(a.root,a.output,a.cc,a.poison_scalar,a.collect_scalar,a.runtime_allocation);rows=[]
    if a.runtime_allocation:build.counter_runtime=build_runtime(build.root,build.output,build.profile,build.run)
    try:
        for v in a.variants:rows.append(qualify(build,int(v[1:]),not a.baseline,a.decode))
        result=dict(passCount=sum(r['passCount'] for r in rows),failCount=0,skipCount=0,rows=rows,inputs=build.inputs,scalarPoison=a.poison_scalar,collectBeforeScalar=a.collect_scalar,runtimeAllocationObserver=a.runtime_allocation,scope='Selected clients against Q3 installed providers; decoded Core scalar poisoning when requested; no performance clock')
    except Exception as e:
        result=dict(passCount=sum(r['passCount'] for r in rows),failCount=1,skipCount=0,rows=rows,inputs=build.inputs,error=str(e));raise
    finally:(build.output/'results.json').write_text(json.dumps(result,indent=2)+'\n')
    print('Sum regression: PASS',result['passCount'],'FAIL 0 SKIP 0',flush=True)
if __name__=='__main__':main()
