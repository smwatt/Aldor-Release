#!/usr/bin/env python3
# foam-four-backend-coverage.py: Reconcile executed tests against scalar
# and historical/extended ordinals.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Reconcile executed tests against scalar and historical/extended ordinals."""
import argparse,collections,csv,hashlib,json,os,tempfile
from pathlib import Path
from scalar_annotations import REGISTRY_SIZE, LEGACY_REGISTRY_SIZE

# Collector callbacks are not legal standalone mutator operations. Export-table
# services require the native bootstrap/FFI context absent from the common profile.
CONTEXT = {
 'SFixBits':'Target-selected parameter; native/interpreter and SBCL/Guile source/compiled execution are verified by the registered rep1-queries gate, not a common backend-independent numerical answer.',
 'SFloBits':'Target-selected significand precision; verified across local/separate-AO and hosted boundaries by rep1-queries.',
 'Host_Environment':'Backend-selected constant; actual target/AO behavior is verified by foam-b41-7a-host-regression.py, not a common backend-independent numerical answer.',
 'Host_HasNativeIntegers':'Backend capability; verified by the dedicated host/provider gates.',
 'Host_HasGmpProvider':'Actual linked-provider availability requires the dedicated host/link configuration gate.',
 'Host_UsesBdwGc':'Actual allocator capability requires the dedicated host/CMM gate.',
 'UnboxIData':'Compound TryBoxIData fixture executes signed roundtrip; full invalid-tag semantics are in the B41.7b gate.',
 'IsBoxIData':'Compound TryBoxIData fixture executes tag recognition; full tag matrix is in the B41.7b gate.',
 'SIntTimesModInv':'Native implementation has no supported preinverse algorithm; Guile deliberately rejects this operation. No modular arithmetic result is claimed.',
 'StoMarkObject':'May only mark objects during a real collector tracing phase; not a mutator primitive.',
 'StoRecode':'Requires a live object and registered collector tag/layout; no shared hosted tag contract.',
 'StoNewObject':'Collector allocation-class notification, requiring registered native object layout.',
 'StoATracer':'Registers a collector callback with native tag/closure conventions; no hosted collector contract.',
 'StoCTracer':'Registers a native C tracing callback; no common hosted C callback ABI.',
 'StoShow':'Native collector diagnostic stream; no shared hosted collector state or output contract.',
 'StoShowArgs':'Native collector diagnostic parser and pointer ABI; no shared hosted collector contract.',
 'NewExportTable':'Native bootstrap/FFI service; no interpreter BCall or hosted export-table implementation.',
 'AddToExportTable':'Native bootstrap/FFI service; no interpreter BCall or hosted export-table implementation.',
 'FreeExportTable':'Native bootstrap/FFI service; no interpreter BCall or hosted export-table implementation.',
}
DEPRECATED={'SFloTruncate','SFloFraction','SFloRound','DFloTruncate','DFloFraction','DFloRound'}

def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('build_root',type=Path);ap.add_argument('source_root',type=Path);ap.add_argument('--scalar',type=Path);ap.add_argument('--legacy',type=Path);ap.add_argument('--historical-inventory',type=Path,default=os.environ.get('ALDOR_FOAM_COVERAGE_INVENTORY'),help='Frozen Stage3 inventory; required explicitly for distro-only layouts');a=ap.parse_args()
 root=a.build_root.resolve();target=os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE');parent=Path(target).parent if target else None
 scratch = os.environ.get('ALDOR_GATE_SCRATCH', root/'testout')
 out=Path(tempfile.mkdtemp(prefix='four-backend-coverage-',dir=scratch))
 results={}
 def check(name,ok):results[name]=dict(passed=int(ok),failed=int(not ok),skipped=0)
 paths=[a.scalar or (parent/'hosted-scalars.json' if parent else root/'missing-scalar-report'),a.legacy or (parent/'legacy-builtins.json' if parent else root/'missing-legacy-report')]
 check('both-execution-reports-exist',all(p.is_file() for p in paths))
 if not all(p.is_file() for p in paths):
  report=dict(results=results,artifact_dir=str(out));encoded=json.dumps(report,indent=2)+'\n';(out/'results.json').write_text(encoded)
  if target:Path(target).write_text(encoded)
  print('Four-backend coverage: missing execution reports');return 1
 reports=[json.loads(p.read_text()) for p in paths]
 level=os.environ.get('ALDOR_TEST_LEVEL','full')
 shared=os.environ.get('ALDOR_TEST_SHARED_HOST','1')=='1' or level=='stress'
 required_backends=('interpreter','C99','SBCL','Guile') if shared else ('interpreter','C99')
 scalar_q=(0,3) if level=='routine' else (0,1,2,3)
 for report,qs in zip(reports,(scalar_q,(0,3))):
  scope=report.get('execution_scope')
  # Older full evidence has the original fixed, four-backend contract.
  valid_old=scope is None and level=='full' and shared
  check('execution-scope/'+('scalar' if report is reports[0] else 'legacy'),valid_old or
        scope==dict(level=level,backends=list(required_backends),q_levels=list(qs),focused=False))
 unavailable={b for b in ('SBCL','Guile') if any(r.get('runtime_availability',{}).get(b) is False for r in reports)}
 registries=[r.get('registry') or json.loads((Path(r['artifact_dir'])/'registry.json').read_text()) for r in reports]
 check('same-live-registry',registries[0]==registries[1]);registry=registries[0];matrix=sum((r['matrix'] for r in reports),[])
 # This pins the current registry inventory. It is not a completion count;
 # per-backend implementation and execution status are reconciled below.
 check('complete-registered-scalar-selectors',sum(r['namespace']=='scalar' for r in registry)==REGISTRY_SIZE)
 check('historical-plus-host-IData-transport-ordinals',sum(r['namespace']=='legacy' for r in registry)==LEGACY_REGISTRY_SIZE)
 # Preserve the executed Stage3 snapshot as historical evidence; compare its
 # signatures and declared scalar support against the live registry.
 frozen_path=a.historical_inventory or a.source_root.resolve().parent/'dev/notes/build38-foam-coverage/inventory.tsv'
 check('historical-inventory-exists',frozen_path.is_file())
 if frozen_path.is_file():
  # Pin the original historical evidence even when a standalone validation
  # layout explicitly supplies it. A live/generated inventory is not a control.
  check('historical-inventory-sha256',hashlib.sha256(frozen_path.read_bytes()).hexdigest()=='61bfd6aa01fd9073929f5c918c2fb4913f81aaf1c07ce6023a47aff2bb9a5e4d')
  frozen=list(csv.DictReader(frozen_path.open(),delimiter='\t'))
  live={r['selector']:r for r in registry}
  invalid={int(r['selector'],0) for r in csv.DictReader((a.source_root.resolve()/'modernization/tests/foam-b41-7b-invalid-selectors.tsv').open(),delimiter='\t')}
  check('40-invalid-operation-combinations',len(invalid)==40 and not invalid&live.keys())
  check('historical-471-scalar-assignments',sum(r['namespace']=='scalar' for r in frozen)==471)
  for old in frozen:
   selector=int(old['selector'],0);now=live.get(selector)
   if selector in invalid:
    check('removed-invalid-descriptor/'+old['name'],now is None)
    continue
   check('preserved-assignment/'+old['name'],now is not None and now['name']==old['name'] and now['namespace']==old['namespace'])
   if now is None:continue
   transitioned_cmp=(old['namespace']=='scalar' and int(old['family']) in (2,3,4)
                     and old['name'].endswith('_Cmp'))
   for slot in ('arguments','results'):
    # B41.0 adds the explicit logical Bool view to the same existing Bool
    # carrier/width. The frozen Stage3 snapshot predates that annotation.
    def strip(rows):
     result=[]
     for x in rows:
      item={k:x[k] for k in ('carrier','interpretation','width')}
      if item['carrier']=='Bool' and item['interpretation']=='Bool':item['interpretation']=''
      result.append(item)
     return result
    if slot=='results' and transitioned_cmp:
     check('uniform-Cmp-IntW-result/'+old['name'],
           strip(now[slot])==[{'carrier':'SInt','interpretation':'','width':0}])
    else:
     check('preserved-'+slot+'/'+old['name'],strip(now[slot])==strip(json.loads(old[slot])))
   if old['namespace']=='scalar':
    for backend in ('interpreter','C99','SBCL','Guile'):
     expected='unsupported' if old[backend+'_classification']=='unsupported' else 'approximate' if old[backend+'_classification']=='approximate' else 'implemented'
     # Build39 implements the 28 already-assigned Int16/Nat16 arithmetic
     # selectors plus the two historical strict FMA selectors on hosted backends.
     upgraded16=(expected=='unsupported' and now['width']==16 and now['family'] in (2,3))
     upgraded_fma=(expected=='approximate' and backend in ('SBCL','Guile') and
                   now['name'] in ('Flo32_MulAdd','Flo64_MulAdd') and now['width'] in (32,64))
     upgraded_cmp=transitioned_cmp
     upgraded=upgraded16 or upgraded_fma or upgraded_cmp
     label=('implemented-16bit/' if upgraded16 else
            'implemented-strict-fma/' if upgraded_fma else
            'implemented-uniform-Cmp/' if upgraded_cmp else 'preserved-support/')
     check(label+old['name']+'/'+backend,
           now['backends'][backend]==('implemented' if upgraded else expected))

 check('no-unexpected-execution-failures',not any(c['status']=='FAIL' for c in matrix))
 hashes=[r.get('compiler_sha256') for r in reports]
 check('same-compiler-for-both-corpora',bool(hashes[0]) and hashes[0]==hashes[1])
 bykey=collections.defaultdict(list)
 namespaces={r['selector']:r['namespace'] for r in registry}
 for c in matrix:
  c.setdefault('namespace',namespaces[c['selector']])
  bykey[c['namespace'],c['selector'],c['backend']].append(c)
 keys=[(c['namespace'],c['selector'],c['id'],c['backend'],c.get('optimization'),c.get('mode')) for c in matrix]
 check('no-duplicate-execution-keys',len(keys)==len(set(keys)))
 inventory=[]
 for r in registry:
  for backend in ('interpreter','C99','SBCL','Guile'):
   tests=bykey[r['namespace'],r['selector'],backend];executed=[c for c in tests if c.get('executed') and c['status'] in ('PASS','INCOMPLETE')]
   rejection=[c for c in tests if c.get('conformance')=='unsupported' and c['status']=='PASS']
   reason='';classification='not-tested'
   if backend not in required_backends:
    classification='deferred-shared-host';reason='Host execution belongs to the shared matrix world; not an execution PASS in this world'
   elif r['namespace']=='scalar':
    declared=r['backends'][backend]
    if declared=='unsupported':
     classification='unsupported';reason='Stage 3 descriptor explicitly rejects execution';check(r['name']+'/'+backend+'/rejection',bool(rejection))
    elif backend in unavailable:
     classification='not-tested-runtime-unavailable';reason='Optional hosted runtime unavailable'
    else:
     classification='approximate' if declared=='approximate' else 'conformant-tested-profile'
     modes=('source','compiled') if backend in ('SBCL','Guile') else ('native',)
     for q in scalar_q:
      required_modes=((('source',) if q==0 else ('compiled',)) if level=='routine' and backend in ('SBCL','Guile') else modes)
      for mode in required_modes:check(f"{r['name']}/{backend}/Q{q}/{mode}",any(c.get('optimization')==q and c['mode']==mode for c in executed))
     if declared=='approximate':
      reason='Production nonfused/double-rounded FMA; D011 counterexamples retained'
      check(r['name']+'/'+backend+'/counterexample',any(c['status']=='INCOMPLETE' and c['id'].endswith('/fused-witness') for c in executed))
   elif backend in unavailable:
    classification='not-tested-runtime-unavailable';reason='Optional hosted runtime unavailable'
   elif r['name']=='ssaPhi':
    classification='optimizer-only';check('ssaPhi/'+backend+'/boundary',any(c['status']=='PASS' and c['conformance']=='optimizer-only' for c in tests))
   elif r['name']=='Halt':
    classification='intentional-failure';check('Halt/'+backend+'/failure-propagation',any(c['status']=='PASS' and c['conformance']=='intentional-failure' for c in executed))
   elif executed:
    classification='conformant-tested-profile'
    if r['name'] in ('SFloDissemble','DFloDissemble','SFloAssemble','DFloAssemble'):
     reason='Numeric roundtrip executes in this corpus. Exact packed fields and zero padding execute independently in the required legacy-float-parts primitive suite; this row is not an additional field-level execution.'
   elif tests:
    classification='blocked-semantic' if any(c['conformance']=='blocked-semantic' for c in tests) else 'unsupported-common-profile';reason='; '.join(sorted(set(c['actual'] for c in tests)))
   elif r['name'] in CONTEXT:
    classification='unsupported-common-profile' if backend in ('SBCL','Guile') or r['name']=='SIntTimesModInv' or (backend=='interpreter' and r['name'] in ('NewExportTable','AddToExportTable','FreeExportTable')) else 'context-dependent-not-tested'
    reason=CONTEXT[r['name']]
   if backend in required_backends:check(r['namespace']+'/'+r['name']+'/'+backend+'/accounted',classification!='not-tested')
   if backend in required_backends and not tests and reason:
    matrix.append(dict(id=f"{r['namespace']}/{r['selector']}/context",namespace=r['namespace'],selector=r['selector'],name=r['name'],backend=backend,expected='execution requires the documented missing context/implementation',actual='not executed: '+reason,status='SKIP',conformance=classification,executed=False,artifact=str(out)))
   inventory.append(dict(namespace=r['namespace'],selector=r['selector'],name=r['name'],family=r['family'],width=r['width'],mode=r['mode'],arguments=r['arguments'],results=r['results'],backend=backend,classification=classification,executed_tests=len(executed),test_ids=sorted(set(c['id'] for c in tests)),reason=reason,deprecated_by_runtime_comment=r['name'] in DEPRECATED))
 summary={}
 for namespace in ('scalar','legacy'):
  for backend in ('interpreter','C99','SBCL','Guile'):
   rows=[r for r in inventory if r['namespace']==namespace and r['backend']==backend]
   summary[namespace+'/'+backend]=dict(collections.Counter(r['classification'] for r in rows))
 for backend in ('interpreter','C99','SBCL','Guile'):
  if backend not in required_backends:continue
  actual=summary['scalar/'+backend]
  if backend in unavailable:
   required=os.environ.get('ALDOR_PRIMITIVE_REQUIRE_'+('LISP' if backend=='SBCL' else 'SCHEME'))=='1'
   results['complete-implemented-scalar-selectors/'+backend]=dict(passed=0,failed=int(required),skipped=int(not required));continue
  check('complete-implemented-scalar-selectors/'+backend,
        sum(actual.get(k,0) for k in ('conformant-tested-profile','approximate'))==REGISTRY_SIZE)
 (out/'matrix.json').write_text(json.dumps(matrix,indent=2)+'\n');(out/'inventory.json').write_text(json.dumps(inventory,indent=2)+'\n')
 for name,rows in [('matrix',matrix),('inventory',inventory)]:
  fields=sorted(set().union(*(r.keys() for r in rows)))
  with (out/(name+'.tsv')).open('w') as stream:
   writer=csv.DictWriter(stream,fieldnames=fields,delimiter='\t');writer.writeheader()
   for r in rows:writer.writerow({k:json.dumps(v) if isinstance(v,(dict,list)) else v for k,v in r.items()})
 report=dict(results=results,summary=summary,inventory_file=str(out/'inventory.json'),matrix_file=str(out/'matrix.json'),execution_reports=[str(p) for p in paths],artifact_dir=str(out),deferred=[] if shared else ['SBCL/Guile execution inventory belongs to shared matrix world; no execution passes claimed here'])
 encoded=json.dumps(report,indent=2)+'\n';(out/'results.json').write_text(encoded)
 if target:Path(target).write_text(encoded)
 passed=sum(v['passed'] for v in results.values());failed=sum(v['failed'] for v in results.values());print(f"Four-backend coverage: PASS={passed} FAIL={failed} SKIP={sum(v['skipped'] for v in results.values())}");print('Artifacts: '+str(out));return int(bool(failed))
if __name__=='__main__':raise SystemExit(main())
