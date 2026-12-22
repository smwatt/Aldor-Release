"""Inspect native64 hot loops and retain linked-code evidence, using local tools."""
from pathlib import Path
import json,os,re,shutil,subprocess
base=Path(__file__).resolve().parent.parent;w=base/'build'
root=Path(os.environ.get('ALDOR_ROOT',Path.home()/'bin/aldor'/os.uname().machine/'vCurrent'))
profile=dict(line.split('=',1) for line in (root/'.aldor-build-profile').read_text().splitlines() if '=' in line)
assert profile.get('boxing') in ('1','2'),'Explicit native boxing profile required'
cc=['/usr/bin/clang','-std=c99','-O3','-S','-DFOAM_BOX_REP='+profile['boxing'],'-I'+str(root/'include')]
commands=[];evidence={};checks=0
primitive_notes={}
for q in (0,3):
 pw=w/f'digit-primitives-Q{q}';pw.mkdir(exist_ok=True)
 shutil.copyfile(base/'test/digit-primitives.as',pw/'digit-primitives.as')
 env=dict(os.environ,ALDORROOT=str(root),PATH=str(root/'bin')+os.pathsep+os.environ['PATH'])
 cmd=[str(root/'bin/aldor'),'-laxllib',f'-Q{q}','-Fao','-Fc','-Ffm','digit-primitives.as']
 subprocess.run(cmd,cwd=pw,env=env,check=True,capture_output=True,text=True);commands.append(dict(cwd=str(pw),argv=cmd))
 cmd=cc+['digit-primitives.c','-o','digit-primitives.s']
 subprocess.run(cmd,cwd=pw,check=True,capture_output=True,text=True);commands.append(dict(cwd=str(pw),argv=cmd))
 asm=(pw/'digit-primitives.s').read_text()
 primitive_notes[q]={}
 for name in ['primitiveLeft','primitiveRight','primitiveSub']:
  b=re.search(r'^_CF\d+_'+name+r':[^\n]*\n(.*?)\.cfi_endproc',asm,re.M|re.S)[1]
  primitive_notes[q][name]=re.findall(r'\b(?:bl|b)\s+_(foamc_\w+)',b)
 print('NOTE primitive lowering Q'+str(q)+': '+str(primitive_notes[q]))
# Preserve BOTH original scalar bounds and the four-product bound. The source
# recurrence is now scalar; compiler unrolling supplies its block treatment.
# Comparing a 27-instruction four-digit block with an11-instruction scalar
# bound would mix work units. Retain historical scalar-control checks, and apply
# the unchanged <=32/no-call/no-spill block assertion to the explicit factor4
# profile. Ordinary arithmetic/allocation is independently tested at Q0/Q3.
# Q3 now selects B50's factor8 policy. The historical *scalar* control must
# explicitly disable those passes, so its unchanged per-digit limits still
# measure scalar work rather than an eight-digit block. This does not relax
# the subMul/Mini assertions; ordinary-Q3 selection and equivalence have their
# own optimization-policy and digit-oracle gates.
profiles={};codes={}
env=dict(os.environ,ALDORROOT=str(root),PATH=str(root/'bin')+os.pathsep+os.environ['PATH'])
scalar_controls=['-Qno-unroll','-Qno-memory-schedule','-Qno-native-chain','-Qno-native-loop-chain','-Qno-arithmetic-coalesce']
for profile,extra in [('scalar',scalar_controls),('blocks',['-Qunroll','-Qunroll-factor=4','-Qmemory-schedule','-Qnative-chain','-Qnative-loop-chain'])]:
 for stem in ['digit-arithmetic','arithmetic-algorithms','classical-multiplication','digit-code']:
  cmd=[str(root/'bin/aldor'),'-laxllib','-Q3',*extra,'-Fao','-Fo','-Fc','-Ffm',stem+'.as']
  subprocess.run(cmd,cwd=w,env=env,check=True,capture_output=True,text=True);commands.append(dict(cwd=str(w),argv=cmd))
 profiles[profile]={};codes[profile]=(w/'digit-code.c').read_text()
 for stem in ['digit-code','digit-arithmetic','mini-core','mini-b41-7a-client']:
  output=stem+'-'+profile+'.s';cmd=cc+[stem+'.c','-o',output]
  subprocess.run(cmd,cwd=w,check=True,capture_output=True,text=True);commands.append(cmd)
  profiles[profile][stem]=(w/output).read_text()
# The linked inspection artifact must correspond to the final generated code.
cmd=[os.sys.executable,base/'bench/digit-bench.py','--build-only']
subprocess.run(cmd,cwd=base,env=env,check=True,capture_output=True,text=True);commands.append(dict(cwd=str(base),argv=list(map(str,cmd))))
def body(stem,name,profile='scalar'):
 s=profiles[profile][stem]
 m=re.search(r'^(_CF\d+_'+name+r'):[^\n]*\n(.*?)\.cfi_endproc',s,re.M|re.S)
 assert m,(stem,name,profile)
 return m[1],m[2]
def loops(text):
 result=[]
 # Native composition has a declared CBNZ back edge and assembler-local Ltmp
 # labels; ordinary compiler loops use conditional B and LBB labels. Inspect
 # both actual forms, retaining the same instruction/call/stack assertions.
 for m in re.finditer(r'^\s*(?:b\.\w+\s+|cbnz\s+[^,]+,\s*)((?:LBB\d+_\d+|Ltmp\d+))\s*$',text,re.M):
  start=re.search(r'^'+m[1]+r':[^\n]*\n',text[:m.start()],re.M)
  if start:
   lines=[l.strip() for l in text[start.end():m.end()].splitlines() if l.startswith('\t') and not l.strip().startswith('.')]
   result.append(dict(begin=start.start(),end=m.end(),label=m[1],instructions=lines,count=len(lines),calls=[l for l in lines if re.match(r'bl\b|blr\b',l)],stack=[l for l in lines if re.search(r'\[(?:sp|x29|fp)(?:,|\])',l)]))
 return result
spec=[('digit-code','digitAdd',10),('digit-code','digitSub',10),('digit-code','digitAddRow',11),('digit-code','digitSubRow',11),('mini-core','addHeap',10),('mini-core','subHeap',10),('mini-b41-7a-client','b7Row',11)]
for stem,name,limit in spec:
 sym,text=body(stem,name);candidates=loops(text)
 if 'Row' in name:candidates=[l for l in candidates if any('umulh' in i for i in l['instructions'])]
 chosen=min(candidates,key=lambda l:l['count']) if 'Row' in name else candidates[0]
 assert chosen['count']<=limit and not chosen['calls'] and not chosen['stack'],(name,chosen)
 checks+=1
 evidence[name]=dict(symbol=sym,**chosen)
 print(f'PASS {name}: {chosen["count"]} instructions, no calls/stack traffic')
 if name=='digitAddRow':
  block_loops=loops(body(stem,name,'blocks')[1])
  # The compiler adds an ordered legality fallback for unknown/shifted aliases.
  # Its instruction budget is not the native fast-path contract. Keep its
  # counts visible; independent graph/alias oracles execute both branches.
  evidence[name]['orderedFallbackLoops']=[l for l in block_loops if not l['label'].startswith('Ltmp')]
  blocks=[l for l in block_loops if l['label'].startswith('Ltmp') and sum('umulh' in i for i in l['instructions'])==4]
  assert blocks and all(l['count']<=32 and not l['calls'] and not l['stack'] for l in blocks),(name,blocks)
  evidence[name]['fourDigitBlocks']=blocks;checks+=1
  print('PASS digitAddRow four-digit block:',','.join(str(l['count'])for l in blocks),'instructions; general compiler unrolling/composition')
for name in ['digitProduct','digitAugment','digitLocalMul','digitLocalAug','b7Set','b7Aug']:
 sym,text=body('mini-b41-7a-client' if name.startswith('b7') else 'digit-code',name)
 all_loops=loops(text)
 rows=[l for l in all_loops if any('umulh' in i for i in l['instructions']) and not any(l['begin']<other['begin'] and other['end']<l['end'] for other in all_loops)]
 assert rows and all(not l['calls'] and not l['stack'] for l in rows),(name,rows)
 checks+=1
 evidence[name]=dict(symbol=sym,rows=rows)
 if name.startswith('digit'):
  block_loops=loops(body('digit-code',name,'blocks')[1])
  evidence[name]['orderedFallbackLoops']=[l for l in block_loops if not l['label'].startswith('Ltmp')]
  blocks=[l for l in block_loops if l['label'].startswith('Ltmp') and sum('umulh' in i for i in l['instructions'])==4]
  assert blocks and all(l['count']<=32 and not l['calls'] and not l['stack'] for l in blocks),(name,blocks)
 print('PASS',name,': row loops',','.join(str(l['count']) for l in rows),'instructions, no calls/stack traffic')
for profile,code in codes.items():
 for name in ['digitAdd','digitSub','digitAddRow','digitSubRow','digitProduct','digitAugment','digitLocalRow','digitLocalMul','digitLocalAug','digitLocalAdd']:
  b=re.search(r'\n(CF\d+_'+name+r')\([^;]*?\n\{(.*?)\n\}',code,re.S)[2]
  assert not re.search(r'fi(?:0RecNew|0New|NARYNew|ClosMake|Box|Call)',b),name
  checks+=1
# Retain relevant actual linked functions, without dumping the entire runtime.
p=subprocess.Popen(['/usr/bin/otool','-tvV',str(w/'digit-bench')],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
keep=False;linked=[]
for line in p.stdout:
 if re.match(r'^_\w+:\s*$',line):
  keep=bool(re.search(r'_(digitAdd|digitSub|digitAddRow|digitSubRow|digitProduct|digitAugment|digitDivOne|b7Row|b7Set|b7Aug):',line))
 if keep:linked.append(line)
err=p.stderr.read();rc=p.wait();assert rc==0 and not err and linked
(w/'digit-linked.s').write_text(''.join(linked))
(w/'digit-quality.json').write_text(json.dumps(dict(profiles=list(profiles),loops=evidence,primitive_notes=primitive_notes,commands=commands,linked_command=['/usr/bin/otool','-tvV','digit-bench']),indent=2)+'\n')
print(f'PASS digit generated code: {checks} checks; linked assembly retained')
