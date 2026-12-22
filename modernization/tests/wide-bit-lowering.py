#!/usr/bin/env python3
# wide-bit-lowering.py: Independent wide/constituent transport oracle and
# fixed-layout native witnesses.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Independent wide/constituent transport oracle and fixed-layout native witnesses."""
from pathlib import Path
import argparse,ctypes,gzip,json,os,random,re,shlex,subprocess,sys,tempfile
from native_test_toolchain import assembly_function

class Pair(ctypes.Structure):
    _fields_=[('lo',ctypes.c_uint64),('hi',ctypes.c_uint64)]

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=Path);p.add_argument('source',type=Path);a=p.parse_args()
    root=a.root.resolve();src=a.source.resolve()
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
    out=Path(tempfile.mkdtemp(prefix='wide-bit-lowering-',dir=scratch))
    cc=shlex.split(os.environ.get('HOST_CC','cc'));cxx=shlex.split(os.environ.get('HOST_CXX','c++'));results={};commands=[]
    def check(name,ok,count=1):results[name]=dict(passed=count if ok else 0,failed=0 if ok else 1,skipped=0)
    def run(name,cmd):
        cmd=list(map(str,cmd));r=subprocess.run(cmd,cwd=out,capture_output=True,text=True,timeout=60);commands.append(dict(argv=cmd,exit=r.returncode));(out/(name+'.out')).write_text(r.stdout);(out/(name+'.err')).write_text(r.stderr);check(name,r.returncode==0);return r
    code=['#include "foamc_adapter.h"\n#ifdef __cplusplus\nextern "C" {\n#endif\n']
    for w in (1,2,4,8,16,32,64,128):
        for op in ('ShL','ShR','RotL','RotR'):
            operand='x' if w==128 else '(FiBits'+str(w)+')x.lo'
            value='foamc_Bits'+str(w)+'_'+op+'('+operand+',s)'
            code.append(f'FiBits128 f{w}{op}(FiBits128 x,FiBits64 s){{'+(f'return {value};' if w==128 else f'FiBits128 r={{(uint64_t){value},0}};return r;')+'}\n')
    for w in (2,4,8,16,32,64,128):
        half=w//2;value=f'foamc_Bits{w}_Concat((FiBits{half})h,(FiBits{half})l)'
        code.append(f'FiBits128 join{w}(uint64_t h,uint64_t l){{'+(f'return {value};' if w==128 else f'FiBits128 r={{(uint64_t){value},0}};return r;')+'}\n')
    code += ['FiBits64 low64(FiBits128 x){return foamc_Bits128_Trunc64(x);}\n',
             'FiBits64 high64(FiBits128 x){return foamc_Bits128_Trunc64(foamc_Bits128_ShR(x,64));}\n',
             'FiBits128 round128(FiBits128 x){return foamc_Bits128_Concat(foamc_Bits128_Trunc64(foamc_Bits128_ShR(x,64)),foamc_Bits128_Trunc64(x));}\n',
             'FiBits128 words128(FiBits64 l,FiBits64 h){return foamc_Bits128_Concat(h,l);}\n',
             '#ifdef __cplusplus\n}\n#endif\n']
    file=out/'witness.c';file.write_text(''.join(code));rng=random.Random(5023)
    for language,compiler,std in [('C',cc,'c99'),('C++',cxx,'c++20')]:
        lib=out/(language.replace('+','p')+('.dylib' if sys.platform=='darwin' else '.so'))
        flags=['-x','c++'] if language=='C++' else []
        common=['-std='+std,'-O2','-fno-builtin','-I'+str(root/'include')]
        r=run(language+'-build',compiler+flags+common+(['-dynamiclib'] if sys.platform=='darwin' else ['-shared','-fPIC'])+[file,*(['-x','none'] if language=='C++' else []),root/'lib/libfoam.a','-lm','-o',lib])
        if r.returncode:continue
        module=ctypes.CDLL(str(lib));count=0;failure=None
        try:
            for w in (1,2,4,8,16,32,64,128):
                mask=(1<<w)-1
                counts=sorted({0,1,w//2,w-1,w,w+1,63,64,65,127,128,129,(1<<32)+1,(1<<64)-1})
                for op in ('ShL','ShR','RotL','RotR'):
                    fn=getattr(module,f'f{w}{op}');fn.argtypes=[Pair,ctypes.c_uint64];fn.restype=Pair
                    for raw in [0,1,mask,1<<(w-1),*(rng.getrandbits(w) for _ in range(16))]:
                        raw&=mask;x=Pair(raw&((1<<64)-1),raw>>64)
                        for shift in counts:
                            if op=='ShL':wanted=0 if shift>=w else (raw<<shift)&mask
                            elif op=='ShR':wanted=0 if shift>=w else raw>>shift
                            else:
                                s=shift%w
                                wanted=raw if not s else (((raw<<s)|(raw>>(w-s))) if op=='RotL' else ((raw>>s)|(raw<<(w-s))))&mask
                            got=fn(x,shift);actual=got.lo+(got.hi<<64);count+=1
                            assert actual==wanted,(w,op,raw,shift,actual,wanted)
            for w in (2,4,8,16,32,64,128):
                half=w//2;mask=(1<<half)-1;fn=getattr(module,'join'+str(w));fn.argtypes=[ctypes.c_uint64,ctypes.c_uint64];fn.restype=Pair
                values=list(range(1<<half)) if half<=4 else [0,1,mask,mask>>1,*(rng.getrandbits(half) for _ in range(24))]
                for hi in values:
                    for lo in values:
                        r=fn(hi,lo);count+=1;assert r.lo+(r.hi<<64)==((hi&mask)<<half)|(lo&mask)
            check(language+'-independent-oracle',True,count)
        except AssertionError as error:failure=repr(error);check(language+'-independent-oracle',False);(out/(language+'-failure.txt')).write_text(failure)
        asm=out/(language+'.s');r=run(language+'-assembly',compiler+flags+common+['-S',file,'-o',asm])
        if r.returncode==0:
            text=asm.read_text()
            for name in ('low64','high64','round128','words128'):
                body=assembly_function(text,name)
                calls=re.findall(r'^\s*(?:(?:rex64|rex\.W)\s+)?(?:bl|b|callq?|jmpq?)\s+([^\n]*foamc_[^\n]*)',body[0],re.M) if body else ['missing witness']
                check(language+'-no-outlined-'+name,body is not None and not calls)
    encoded=json.dumps(dict(results=results,commands=commands,artifact_dir=str(out)),indent=2)+'\n';(out/'results.json').write_text(encoded)
    if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'):Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']).write_text(encoded)
    totals={k:sum(row[k] for row in results.values())for k in ('passed','failed','skipped')};print('Wide bit lowering:',totals,'artifacts='+str(out),flush=True);return int(bool(totals['failed']))
if __name__=='__main__':raise SystemExit(main())
