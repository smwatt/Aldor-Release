"""Check actual public/composed dispatch and exactly queried workspace boundaries."""
from pathlib import Path
import json,os,subprocess

base=Path(__file__).resolve().parent.parent;work=base/'build/L1.12';out=work/'boundaries';out.mkdir(exist_ok=True)
env=dict(os.environ,TMPDIR=str(work/'tmp'),L12_PUBLIC_ITERATIONS='1');commands=[]
def run(name,args):
    p=subprocess.run([str(work/'tuned/Q3/bench'),*map(str,args)],cwd=work,env=env,text=True,capture_output=True,timeout=180)
    (out/(name+'.out')).write_text(p.stdout);(out/(name+'.err')).write_text(p.stderr)
    commands.append(dict(args=args,exit=p.returncode));assert p.returncode==0 and not p.stderr,(args,p.stderr)
    return p.stdout
policyCases=[31,32,33,39,40,41,47,48,49,63,64,65,16383,16384,16385,32767,32768,32769]
productCases=[31,32,33,39,40,41,47,48,49,63,64,65,16383,16384,16385]
for n in policyCases:
    f=run('policy-'+str(n),['policy',n,n]).split();assert f[:1]==['POLICY']
    kind,size=map(int,f[-2:]);assert kind==(1 if n<64 else 2 if n<32768 else 3)
    assert(size==0)==(n<48),(n,size)
for n in productCases:
    text=run('product-'+str(n),['product',n,n,1,2,'0,32,40,-4']if n<100 else['product',n,n,0,2,'40,-1,-4'])
    rows={}
    for line in text.splitlines():
        f=line.split()
        if f[:1]==['ROW']:
            assert int(f[5])==int(f[6])==0
            rows[int(f[1])]=int(f[8])
    assert rows[-4]==(0 if n<48 else rows[40]if n<16384 else rows[-1]),(n,rows)
    if n<=40:assert rows[40]==0
    elif n<100:assert rows[40]>0
    if n<100:assert(rows[32]==0)==(n<=32)
for n in [63,64,65,32767,32768,32769]:
    assert'PASS public multiplication'in run('public-'+str(n),['public',64*n,64*n,2,0])
(out/'results.json').write_text(json.dumps(dict(commands=commands,policyCases=len(policyCases),exactWorkspaceProducts=len(productCases),publicProducts=6,
    checks='Actual tuned Core policy and configured Hybrid; full GMP values, inputs/guards, queried workspace, zero prepared allocations'),indent=2)+'\n')
print('PASS',len(policyCases),'policy boundaries,',len(productCases),'exactly sized prepared products,6 complete public products; recursive40, public64/32768 and Hybrid48/16384 verified')
