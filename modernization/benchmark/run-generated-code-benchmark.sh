#!/bin/bash
# Copyright (C) 2026 Stephen M. Watt. See distro/legal/LICENSE.
# One installed historical batch and the selected current worlds, serially.
set -euo pipefail
export ALDOR_BENCH_SOURCE="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)/sm_dmp0-benchmark.as"
exec python3 - "$@" <<'PY'
import hashlib,json,os,pathlib,re,resource,shutil,statistics,subprocess,sys,time

if len(sys.argv)<4:
    raise SystemExit('usage: run-generated-code-benchmark.sh BASELINE_ROOT OUTDIR CURRENT_ROOT ...')
baseline=pathlib.Path(sys.argv[1]).expanduser().resolve()
out=pathlib.Path(sys.argv[2]).resolve();out.mkdir(parents=True,exist_ok=True)
if any(out.iterdir()):raise SystemExit('benchmark output directory must be fresh: '+str(out))
roots=[pathlib.Path(p).resolve() for p in sys.argv[3:]]
# The caller runs from distro/rebuild.sh's source directory. Resolve the source
# explicitly in the caller rather than discovering an installed source tree.
source=pathlib.Path(os.environ['ALDOR_BENCH_SOURCE']).resolve()
runs=int(os.environ.get('BENCH_RUNS','5'));warmups=int(os.environ.get('BENCH_WARMUPS','1'))
compile_runs=int(os.environ.get('BENCH_COMPILE_RUNS','3'))
if min(runs,compile_runs)<1 or warmups<0:raise SystemExit('invalid benchmark sample count')
commands=[];rows=[]

def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def environment(root,work):
    env=dict(os.environ)
    # Do not let a surrounding current build select historical providers,
    # compiler flags, headers, native tools or generated-code calling profiles.
    for key in list(env):
        if key.startswith(('ALDOR','HOST_')) or key in ('INCPATH','LIBPATH','ALGEBRA','ALGEBRAROOT','UNICL','CPATH','C_INCLUDE_PATH','CPLUS_INCLUDE_PATH','LIBRARY_PATH','CFLAGS','CXXFLAGS','CPPFLAGS','LDFLAGS','DYLD_LIBRARY_PATH','LD_LIBRARY_PATH'):
            env.pop(key,None)
    env.update(ALDORROOT=str(root),ALDORTMP=str(work/'tmp'),TMPDIR=str(work/'tmp'),
               INCPATH=str(root/'include'),LIBPATH=str(root/'lib'),ALGEBRAROOT=str(root),
               ALGEBRA=str(root/'lib/libalgebra.al'),LC_ALL='C',
               PATH=os.pathsep.join([str(root/'bin'),str(root/'toolbin'),'/usr/bin','/bin','/opt/local/bin','/opt/homebrew/bin']))
    (work/'tmp').mkdir(exist_ok=True)
    if root!=baseline:
        profile=(root/'.aldor-build-profile').read_text()
        cc=re.search(r'^cc=(.+)$',profile,re.M)
        if not cc:raise ValueError('current installation has no native C compiler identity')
        driver=shutil.which(cc[1])
        if not driver:raise ValueError('selected native C compiler unavailable: '+cc[1])
        env.update(ALDOR_UNICL_CC=driver,ALDOR_UNICL_LINK=driver)
    return env

def run(label,argv,work,env):
    before=resource.getrusage(resource.RUSAGE_CHILDREN);tick=time.perf_counter()
    p=subprocess.run(list(map(str,argv)),cwd=work,env=env,capture_output=True,text=True,timeout=180)
    wall=time.perf_counter()-tick;after=resource.getrusage(resource.RUSAGE_CHILDREN)
    cpu=(after.ru_utime-before.ru_utime)+(after.ru_stime-before.ru_stime)
    (work/(label+'.out')).write_text(p.stdout);(work/(label+'.err')).write_text(p.stderr)
    commands.append(dict(name=label,argv=list(map(str,argv)),cwd=str(work),exit=p.returncode,wall_seconds=wall,cpu_seconds=cpu))
    if p.returncode or p.stderr or re.search(r'(?im)warning:|\(Warning\)|\(Fatal Error\)|\(Error\)',p.stdout):raise ValueError(label+' failed or produced diagnostics; see '+str(work))
    return p,wall,cpu

def collect(root,label):
    work=out/label;work.mkdir();env=environment(root,work)
    for relative in ('bin/aldor','bin/unicl','bin/uniar','include/foam_c.h','lib/libfoam.a','lib/libaldor.al','lib/libaldor.a','lib/libalgebra.al','lib/libalgebra.a'):
        if not (root/relative).is_file():raise ValueError('missing '+str(root/relative))
    shutil.copyfile(source,work/'benchmark.as')
    # -V alone emits the normal "No files" diagnostic. Help is a metadata
    # invocation and avoids that diagnostic; banners may use either stream.
    version_argv=[str(root/'bin/aldor'),'-V','-help']
    p=subprocess.run(version_argv,cwd=work,env=env,capture_output=True,text=True,timeout=30)
    (work/'version.out').write_text(p.stdout);(work/'version.err').write_text(p.stderr)
    commands.append(dict(name='version',argv=version_argv,cwd=str(work),exit=p.returncode,kind='metadata'))
    version=p.stdout+p.stderr
    if p.returncode or re.search(r'(?im)warning:|\(Warning\)|\(Error\)|\(Fatal Error\)',version):raise ValueError('version metadata invocation failed; see '+str(work))
    if root==baseline and not re.search(r'\b1\.5\.1\b',version):raise ValueError('historical executable does not report version1.5.1')
    options=['-I'+str(root/'include'),'-Y'+str(root/'lib'),'-Lalgebra','-Laldor','-O','-Qall']
    compiler=[]
    for i in range(compile_runs):
        # This invocation never invokes a native C compiler or linker.
        p,wall,cpu=run('compiler-'+str(i),[root/'bin/aldor',*options,'-Fc=benchmark.c','benchmark.as'],work,env)
        compiler.append(dict(wall_seconds=wall,cpu_seconds=cpu))
    # Keep the measured generated C, but do not leave it under the output name
    # of the subsequent executable-generation invocation (an intentional
    # testaldor-style stale-product diagnostic, not a compiler warning to hide).
    (work/'benchmark.c').rename(work/'compiler-generated.c')
    # Executable preparation is deliberately outside the Aldor timing. Its
    # elapsed time includes regeneration, C compilation and linking, not a
    # claim of separately isolated C compiler time.
    p,prepare_wall,prepare_cpu=run('prepare-program',[root/'bin/aldor',*options,'-Fx=program','benchmark.as'],work,env)
    observed,_,_=run('verify-program',[work/'program'],work,env)
    if 'ERROR' in observed.stdout or 'FAILED' in observed.stdout:raise ValueError('benchmark reported mathematical failure')
    if rows and observed.stdout!=rows[0]['output']:raise ValueError('historical/current benchmark output differs')
    for i in range(warmups):run('warmup-'+str(i),[work/'program'],work,env)
    execution=[]
    for i in range(runs):
        p,wall,cpu=run('execute-'+str(i),[work/'program'],work,env)
        if p.stdout!=observed.stdout:raise ValueError('nondeterministic benchmark output')
        execution.append(dict(wall_seconds=wall,cpu_seconds=cpu))
    rec=dict(label=label,root=str(root),compiler_sha256=digest(root/'bin/aldor'),
        version=version,source_sha256=digest(source),
        inputs_sha256={relative:digest(root/relative) for relative in ('bin/aldor','bin/unicl','bin/uniar','include/foam_c.h','lib/libfoam.a','lib/libaldor.al','lib/libaldor.a','lib/libalgebra.al','lib/libalgebra.a')},
        environment={key:env[key] for key in ('ALDORROOT','INCPATH','LIBPATH','PATH','ALDORTMP','SDKROOT','ALDOR_UNICL_CC','ALDOR_UNICL_LINK') if key in env},options=options,
        compiler=compiler,execution=execution,prepare_seconds=dict(wall=prepare_wall,cpu=prepare_cpu),
        output=observed.stdout,output_sha256=hashlib.sha256(observed.stdout.encode()).hexdigest(),
        artifact_dir=str(work),status='PASS')
    rec['medians']={phase:{metric:statistics.median(r[metric+'_seconds'] for r in rec[phase]) for metric in ('wall','cpu')} for phase in ('compiler','execution')}
    if rows:
        rec['ratios']={phase:rec['medians'][phase]['cpu']/rows[0]['medians'][phase]['cpu'] for phase in ('compiler','execution')}
    rows.append(rec)
    print(label+': compiler %.4fs; program %.4fs'%(rec['medians']['compiler']['cpu'],rec['medians']['execution']['cpu'])+(' ratios %.3f / %.3f'%(rec['ratios']['compiler'],rec['ratios']['execution']) if 'ratios' in rec else ''),flush=True)

status=0
try:
    if not (baseline/'bin/aldor').is_file():
        print('Historical timing NOT RUN: installed v1.5.1 baseline unavailable: '+str(baseline))
        availability='unavailable'
    else:
        availability='available'
        collect(baseline,'historical-v1.5.1')
        for root in roots:
            if not (root/'bin/aldor').is_file():
                rows.append(dict(root=str(root),label=root.name,status='NOT RUN',reason='current compiler unavailable'));status=1;continue
            try:collect(root,root.name)
            except (OSError,ValueError,subprocess.TimeoutExpired) as error:
                rows.append(dict(root=str(root),label=root.name,status='ERROR',reason=str(error)));status=1
                print('Timing ERROR: '+str(error),flush=True)
except (OSError,ValueError,subprocess.TimeoutExpired) as error:
    # A broken installed baseline cannot be replaced automatically. It is
    # reported as unavailable, rather than preventing native builds/tests.
    availability='unavailable';print('Historical timing NOT RUN: '+str(error),flush=True)
record=dict(baseline_root=str(baseline),baseline_availability=availability,
            source=str(source),warmups=warmups,execution_samples=runs,compiler_samples=compile_runs,
            metric='median process CPU seconds; ratio=current/historical; lower is faster',
            affinity='not imposed',rows=rows,commands=commands)
(out/'results.json').write_text(json.dumps(record,indent=2)+'\n')
with (out/'timings.tsv').open('w') as f:
    f.write('configuration\tcompiler_seconds\tprogram_seconds\tcompiler_ratio\tprogram_ratio\tstatus\n')
    for r in rows:
        f.write('\t'.join(map(str,[r['label'],r.get('medians',{}).get('compiler',{}).get('cpu','N/A'),r.get('medians',{}).get('execution',{}).get('cpu','N/A'),r.get('ratios',{}).get('compiler','N/A'),r.get('ratios',{}).get('execution','N/A'),r['status']]))+'\n')
print('Timing evidence: '+str(out))
raise SystemExit(status)
PY
