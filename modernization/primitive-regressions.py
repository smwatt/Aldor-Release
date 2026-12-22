#!/usr/bin/env python3
# primitive-regressions.py: Run existing primitive regressions once, retain
# evidence, and report counts.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Run existing primitive regressions once, retain evidence, and report counts.

No arithmetic test implementation lives here. Each runner exports its own
structured result via ALDOR_PRIMITIVE_RESULT_FILE; nonzero exits always fail.
"""
import argparse
import collections
import concurrent.futures
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))
from process_runner import run_bounded, diagnostic_excerpt

REGISTRATIONS = (
    ('unicode-conformance', 'unicode-conformance.py'),
    ('unicode-source', 'unicode-source.py'),
    ('unicode-boundaries', 'unicode-boundaries.py'),
    ('build43-2-target-emission','foam-build43-2-regression.py'),
    ('build43-1-diagnostics','foam-build43-1-regression.py'),
    ('build42-3-harness','foam-build42-3-harness-regression.py'),
    ('build42-3-fortran-export','foam-build42-3-fortran-regression.py'),
    ('build42-3-literal-folding','foam-build42-3-literal-regression.py'),
    ('build42-default-selection', 'foam-default-regression.py'),
    ('optimization-policy', 'optimization-policy.py', 'world'),
    ('late-loop-expansion', 'late-loop-expansion.py', 'world', (), 300),
    ('reduction-branch', 'foam-reduction-branch.py', 'world', (), 300),
    ('lang1-infix', 'lang1-infix.py', 'world'),
    ('conditional-atoms', 'conditional-atoms.py', 'world'),
    ('associated-self', 'associated-self.py', 'world'),
    ('legacy-parent-cache', 'legacy-parent-cache.py', 'world'),
    ('signed-shift-direction', 'signed-shift-direction.py', 'world'),
    ('singleton-cross', 'singleton-cross.py', 'world'),
    ('category-parent', 'category-parent.py', 'world'),
    ('record-format-copy', 'record-format-copy.py', 'world'),
    ('packed-map-embeddings', 'packed-map-embeddings.py', 'world'),
    ('packed-map-wide-results', 'packed-map-embeddings.py', 'world', ('--wide',), 600),
    ('packed-map-fixed-floats', 'packed-map-embeddings.py', 'world', ('--floats',), 300),
    ('packed-map-default-callbacks', 'packed-map-embeddings.py', 'world', ('--defaults',), 600),
    ('hosted-statement-contexts', 'hosted-statement-contexts.py', 'world', (), 300),
    ('hosted-ordinary-records', 'foam-hosted-record-regression.py'),
    ('hosted-typed-records', 'foam-hosted-typed-record-regression.py'),
    ('build42-2-dead-expression-semantics', 'foam-b41-0-regression.py'),
    ('build42-2-dead-expression-codegen', 'foam-build42-2-regression.py'),
    ('build42-2-float-spacing', 'foam-build42-2-float-regression.py'),
    ('chicken-record-prototype', 'chicken-record-evaluation.py'),
    ('pointer-identity-alias', 'foam-b41-0-regression.py'),
    ('build39-int16', 'build39-int16-regression.py'),
    ('build39-fma', 'build39-fma-regression.py'),
    ('memory-restoration', 'foam-memory-restoration.py'),
    ('value-promotion', 'value-promotion.py'),
    ('native-box-gate', 'foam-box-capability.py'),
    ('box-scanner', 'foam-box-scanner.py'),
    ('gc-pending-work', 'foam-gc-work-regression.py'),
    ('native-allocator-audit', 'native-allocator-audit.py'),
    ('nonassoc-frontend', 'foam-nonassoc-frontend-regression.py'),
    ('nonassoc-optimizer', 'foam-nonassoc-optimizer-regression.py'),
    ('nonassoc-backends', 'foam-nonassoc-backend-regression.py'),
    ('builtin-unification', 'foam-builtin-unification-regression.py'),
    ('gate-integration', 'primitive-gates-test.py'),
    ('acceptance', 'primitive-contracts-regression.py'),
    ('wide-division', 'primitive-wide-oracle.py'),
    ('euclidean-mod', 'primitive-mod-oracle.py'),
    ('fused-timesplus', 'primitive-timesplus-oracle.py'),
    ('nonreference-types', 'nonreference-types-regression.py'),
    ('foam-opcode', 'foam-opcode-regression.py'),
    ('foam-scalar', 'foam-scalar-regression.py'),
    ('b41-0-bool-small-bits', 'foam-b41-0-regression.py'),
    ('b41-0a-word-representation', 'foam-b41-0a-regression.py'),
    ('b41-1-scalar-semantics', 'foam-b41-1-regression.py'),
    ('b41-2-constant-folder', 'foam-b41-2-regression.py'),
    ('b41-3-constant-controls', 'foam-b41-3-regression.py'),
    ('b41-4-peephole', 'foam-b41-4-regression.py'),
    ('b41-5-scalar-transition', 'foam-b41-5-regression.py'),
    ('b41-5a-records-consumers', 'foam-b41-5a-regression.py'),
    ('b41-5b-scalar-performance', 'foam-b41-5b-regression.py'),
    ('b41-6-runtime-bootstrap', 'foam-b41-6-regression.py'),
    ('b41-6a-category-timing', 'foam-b41-6a-regression.py'),
    ('b41-6b-runtime-acceptance', 'foam-b41-6b-regression.py'),
    ('b41-6c-runtime-C-optimization', 'foam-b41-6c-regression.py'),
    ('b41-6d-machine-new', 'foam-b41-6d-regression.py'),
    ('b41-7-switch-readiness', 'foam-b41-7-regression.py'),
    ('b41-7a-performance-multiplication-host', 'foam-b41-7a-regression.py'),
    ('b41-7a-host-environment', 'foam-b41-7a-host-regression.py'),
    ('b41-7a-integer-providers', 'foam-b41-7a-provider-regression.py'),
    ('b41-7b-final-acceptance', 'foam-b41-7b-regression.py'),
    ('box-native', 'foam-box-native-regression.py'),
    ('rep1-parameters', 'rep1-parameters.py'),
    ('rep1-generic-encoding', 'rep1-generic-encoding.py'),
    ('rep1-boxflo', 'rep1-boxflo.py'),
    ('rep1-queries', 'rep1-queries.py'),
    ('rep1-profile', 'rep1-profile.py'),
    ('box-hosted', 'foam-box-hosted-regression.py'),
    ('box-64', 'foam-box-64-regression.py'),
    ('pair-references', 'foam-pair-regression.py'),
    ('discarded-scalar-calls', 'discarded-cast-regression.py'),
    ('record-call-word', 'record-call-word.py'),
    ('foam-independent-metadata', 'foam-metadata-regression.py'),
    ('optimized-compiler-metadata', 'optimized-compiler-metadata.py'),
    ('arr-references', 'foam-arr-regression.py', 'world'),
    ('het-references', 'foam-het-regression.py'),
    ('gar-references', 'foam-gar-regression.py'),
    ('mixed-width-rec-carrier', 'foam-mixed-width-rec-carrier-regression.py'),
    ('mixed-width-het-gar', 'foam-mixed-width-het-gar-regression.py'),
    ('foam-label-validation', 'foam-label-validation.py'),
    ('arr-hosted-allocation', 'foam-arr-hosted-allocation.py'),
    ('rec-hosted', 'foam-rec-hosted-regression.py'),
    ('runtime-array-hosted', 'foam-runtime-array-hosted.py'),
    ('hosted-input-stability', 'hosted-input-stability.py'),
    ('hosted-archive-link', 'hosted-archive-link-regression.py'),
    ('hosted-loader-adapters', 'hosted-loader-adapter-regression.py'),
    ('fortran-prototypes', 'fortran-prototype-regression.py'),
    ('hosted-runtime-warnings', 'hosted-runtime-warning-regression.py'),
    ('guile-legacy-primitives', 'guile-legacy-primitives.py'),
    ('hosted-domain-bootstrap', 'hosted-domain-bootstrap-regression.py'),
    ('hosted-domain-transport', 'hosted-domain-transport-regression.py'),
    ('generated-output-contracts', 'generated-output-contract-regression.py'),
    ('testaldor-ao-comparison', 'testaldor-ao-comparison.py'),
    ('testaldor-ao-negative-controls', 'testaldor-ao-negatives.py'),
    ('testaldor-library-shadow', 'testaldor-library-shadow.py'),
    ('response-file-driver', 'response-file-driver.py'),
    ('axllib-ao-reconciliation', 'axllib-ao-reconciliation.py'),
    ('forn0-foreign-interface', 'forn0-foreign-interface.py'),
    ('b43-5-generated-output-controls', 'build43-5-golden-controls.py'),
    ('generated-output-foreign-controls', 'generated-output-foreign-controls.py'),
    ('generated-output-references', 'generated-output-reference-regression.py'),
    ('runtime-array-hosted-machine', 'foam-runtime-array-hosted.py'),
    ('runtime-array-hosted-machine-new-typed', 'foam-runtime-array-hosted.py'),
    ('extension-initialization', 'foam-runtime-array-hosted.py'),
    ('extension-initialization-typed', 'foam-runtime-array-hosted.py'),
    ('rec-word-transport', 'foam-rec-word-transport.py'),
    ('scalar-optimizer', 'foam-scalar-optimizer-regression.py'),
    ('scalar-emission-unit', 'foam-scalar-emission-unit.py'),
    ('scalar-emission-source', 'foam-scalar-emission-regression.py'),
    ('scalar-killp', 'foam-scalar-killp-regression.py'),
    ('foamc-kernel', 'foamc-kernel-regression.py'),
    # B50 components used to be serial children of foamc-kernel's 180s outer
    # deadline. Each now has independent accounting and an explicit routine
    # contract at its registration. No coverage is hidden in another suite.
    ('fixed-bit-conversions', 'fixed-bit-conversions.py', 'world', (), 300),
    ('typed-bit-carry', 'typed-bit-carry.py', 'world', (), 300),
    ('typed-bit-carry-source', 'typed-bit-carry-source.py', 'world', (), 300),
    ('foam-loop-arithmetic', 'foam-loop-arithmetic.py', 'world', (), 300),
    ('wide-bit-lowering', 'wide-bit-lowering.py', 'world', (), 300),
    ('foam-memory-schedule', 'foam-memory-schedule.py', 'world', (), 300),
    ('foam-chain-hints', 'foam-chain-hints.py', 'world', (), 600),
    ('foam-chain-recognition', 'foam-chain-hints.py', 'world', ('--automatic',), 600),
    ('foam-chain-loop', 'foam-chain-loop.py', 'world', (), 300),
    ('foam-chain-loop-32', 'foam-chain-loop.py', 'world', ('--width', '32'), 300),
    ('machineops', 'machineops-regression.py'),
    ('foamc-selectors', 'foamc-selector-regression.py'),
    ('hosted-scalars', 'foam-hosted-scalar-regression.py'),
    ('hosted-idata-representation', 'foam-hosted-scalar-regression.py'),
    ('flo16-oracle', 'flo16-oracle.py'),
    ('flo128-addsub-oracle', 'flo128-addsub-oracle.py'),
    ('division-errors', 'foam-division-error-regression.py'),
    ('conversion-errors', 'foam-conversion-error-regression.py'),
    ('legacy-builtins', 'foam-legacy-regression.py'),
    ('four-backend-coverage', 'foam-four-backend-coverage.py'),
    ('ao-format', 'ao-format-regression.py'),
    ('datatype-concrete', 'datatype-concrete.py'),
    ('datatype-box', 'datatype-box.py', 'world', (), 300),
    ('datatype-box-hosted', 'datatype-box-hosted.py', 'boxing', (), 900),
    ('generic-transport', 'generic-transport.py', 'world', (), 300),
    ('partial-datatype', 'partial-datatype.py', 'world', (), 300),
    ('partial-datatype-hosted', 'partial-datatype-hosted.py', 'boxing', (), 600),
    ('datatype-values', 'datatype-values.py', 'world', (), 300),
    ('datatype-values-hosted', 'datatype-values-hosted.py', 'boxing', (), 300),
    ('datatype-cache', 'datatype-cache.py', 'world', (), 300),
    ('datatype-cache-hosted', 'datatype-values-hosted.py', 'boxing', ('--cache',), 300),
    ('generic-hosted', 'generic-hosted.py', 'boxing', (), 300),
    ('datatype-repcell', 'datatype-repcell.py'),
    ('datatype-layout', 'datatype-layout.py'),
    ('datatype-dependent', 'datatype-dependent.py'),
    ('datatype-hosted', 'datatype-hosted.py'),
    ('datatype-dependent-hosted', 'datatype-hosted.py'),
    ('external-backend-smoke', 'backend-smoke.py'),
    ('hosted-control', 'foam-hosted-control-regression.py'),
    ('sbcl-runtime-load', 'sbcl-runtime-load.py'),
    ('guile-runtime-load', 'guile-runtime-load.py'),
    ('guile-cold-runtime', 'guile-cold-runtime.py'),
    ('sbcl-pointer-transports', 'sbcl-pointer-transports.py'),
    ('guile-native-entries', 'guile-native-entries.py'),
    ('legacy-float-parts', 'legacy-float-parts.py'),
    ('native-collector-context', 'native-collector-context.py'),
    ('legacy-rounded-arithmetic', 'legacy-rounded-arithmetic.py'),
    ('sbcl-legacy-float-conversions', 'sbcl-legacy-floats.py'),
    ('sbcl-legacy-scanning', 'sbcl-legacy-scanning.py'),
    ('legacy-array-floats', 'legacy-array-floats.py'),
    ('native-legacy-float-boundaries', 'native-legacy-float-boundaries.py'),
    ('build-flag-roles', 'build-flag-roles.py'),
    ('unicl-native-toolchain', 'unicl-native-toolchain.py'),
    ('gmp-provider-identity', 'gmp-provider-identity.py'),
    ('zacc-invocation', 'zacc-invocation-regression.py'),
    ('memlay-diagnostic', 'memlay-regression.py'),
    ('formatting-inspection', 'formatting-inspection-regression.py'),
    ('sbcl-foam-s2', 'sbcl-foam-regression.py'),
    ('guile-foam-s5', 'guile-foam-regression.py'),
    ('backend-inventory', 'foam-backend-inventory-regression.py'),
)


# Optional registration fields are scope, arguments, and aggregate budget.
# Keep the existing public name/script view for callers and fixture mocks. New
# routine obligations live beside their registration instead of a second list
# that can silently omit them; the gate test exercises this real planner.
SUITES = tuple((entry[0], entry[1]) for entry in REGISTRATIONS)
REGISTERED_SCOPES = {entry[0]: entry[2] for entry in REGISTRATIONS if len(entry)>2}
REGISTERED_ARGUMENTS = {entry[0]: entry[3] for entry in REGISTRATIONS if len(entry)>3}
REGISTERED_TIMEOUTS = {entry[0]: entry[4] for entry in REGISTRATIONS if len(entry)>4}
assert set(REGISTERED_SCOPES.values()) <= {'world', 'boxing', 'compiler', 'session'}


# Whole-program four-backend suites include source and compiled Guile execution.
# B41.5b executes source and compiled Guile at Q0/Q3 (190 s observed on GCC/LoBox).
SUITE_TIMEOUTS = {'b41-5b-scalar-performance': 900, 'b41-5-scalar-transition': 900, 'b41-4-peephole': 900, 'build39-int16': 900,'nonassoc-backends': 1200, 'builtin-unification': 1200, 'hosted-scalars': 3600, 'division-errors': 900, 'conversion-errors': 900, 'legacy-builtins': 1800, 'scalar-emission-source': 600, 'arr-hosted-allocation': 300}
# Cold compilation of the real hosted runtime/library closure is separate from
# tiny FOAM fixtures. Content/profile-pinned compiled files are reused thereafter.
SUITE_TIMEOUTS.update({name: 1800 for name in (
    'runtime-array-hosted', 'runtime-array-hosted-machine',
    'runtime-array-hosted-machine-new-typed', 'extension-initialization',
    'extension-initialization-typed', 'hosted-archive-link')})
# Original 600-by-600 Mandelbrot subjects include actual interpreted Guile
# execution in both optimizer profiles, not only dependency loading.
SUITE_TIMEOUTS['hosted-domain-bootstrap'] = 3600
SUITE_TIMEOUTS['axllib-ao-reconciliation'] = 1800
SUITE_TIMEOUTS['optimized-compiler-metadata'] = 1800
# A cold historical control builds its complete source-pinned predecessor
# before executing the existing parser checks. Keep that build in the budget.
# LANG1 now executes unconditional value reports and four false hosted controls.
# Keep every command bounded; allow the larger GCC/hosted closure to finish.
SUITE_TIMEOUTS['lang1-infix'] = 600
SUITE_TIMEOUTS['packed-map-embeddings'] = 600
SUITE_TIMEOUTS['nonassoc-frontend'] = 900
SUITE_TIMEOUTS['foamc-kernel'] = 300
SUITE_TIMEOUTS.update(REGISTERED_TIMEOUTS)
# A cold real-library closure has several source/compiled host executions;
# the old 180s aggregate limit was shorter than its own 300s subprocess limit.
SUITE_TIMEOUTS['b41-7a-integer-providers'] = 600
# Multiple native and hosted runs share each suite deadline. Individual
# subprocesses retain their own limits.
SUITE_TIMEOUTS['unicode-boundaries'] = 600
SUITE_TIMEOUTS['value-promotion'] = 600
SUITE_TIMEOUTS['datatype-dependent-hosted'] = 600
# Intel macOS needs additional cold-host headroom for these two suites.
# Individual compiler and execution deadlines remain unchanged.
if sys.platform == 'darwin' and os.uname().machine == 'x86_64':
    SUITE_TIMEOUTS['datatype-dependent-hosted'] = 900
    SUITE_TIMEOUTS['box-64'] = 600

# On Cygwin the aggregate native builds and hosted runs can each exceed
# three minutes. Keep the deadlines on individual commands unchanged.
if sys.platform == 'cygwin':
    for suite in ('native-box-gate', 'gc-pending-work', 'pair-references', 'arr-references'):
        SUITE_TIMEOUTS[suite] = 600

# These directly load the same hosted source runtime in each native world.
# Generated-code suites remain separate. The large domain execution is shared
# once; each world's native/boxed/ABI tests and linker adapters remain active.
SHARED_HOST = {'sbcl-runtime-load','guile-runtime-load','guile-cold-runtime',
               'sbcl-legacy-float-conversions','sbcl-legacy-scanning',
               'hosted-runtime-warnings','hosted-domain-bootstrap'}
# Routine is a regression programme, not the complete stage-acceptance history.
# These four small sets are the execution policy; unlisted campaigns remain
# available unchanged through full/stress and explicit --suite selections.
ROUTINE_WORLD = {
    'packed-map-embeddings',
    'packed-map-wide-results',
    'packed-map-fixed-floats',
    'packed-map-default-callbacks',
    'rep1-queries',
    'rep1-profile',
    'unicode-source','unicode-boundaries',
    'value-promotion',
    'native-box-gate','box-scanner','gc-pending-work','native-collector-context',
    'native-allocator-audit',
    'wide-division','euclidean-mod','fused-timesplus','b41-0a-word-representation',
    'b41-7b-final-acceptance','box-native','pair-references','het-references',
    'gar-references','mixed-width-rec-carrier','mixed-width-het-gar',
    'external-backend-smoke','record-call-word','rec-word-transport',
    'build-flag-roles','unicl-native-toolchain','native-legacy-float-boundaries',
    'hosted-idata-representation','runtime-array-hosted',
    'datatype-concrete','datatype-box','datatype-repcell','datatype-layout','datatype-dependent',
}
ROUTINE_BOX = {
    'datatype-box-hosted',
    'hosted-scalars','foamc-kernel','foamc-selectors','box-64',
    'arr-hosted-allocation','b41-7a-integer-providers',
}
ROUTINE_COMPILER = {
    'rep1-parameters',
    'rep1-generic-encoding',
    'rep1-boxflo',
    'machineops',
    'unicode-conformance',
    'build43-2-target-emission','build43-1-diagnostics','build42-default-selection',
    'build42-2-dead-expression-semantics','build42-2-dead-expression-codegen',
    'build42-2-float-spacing','pointer-identity-alias','build42-3-fortran-export',
    'build42-3-literal-folding','nonassoc-frontend','b41-4-peephole',
    'scalar-optimizer','fortran-prototypes','memlay-diagnostic','zacc-invocation',
    'formatting-inspection','foam-independent-metadata','ao-format',
    'b41-6b-runtime-acceptance',
}
ROUTINE_SESSION = {
    'datatype-hosted','datatype-dependent-hosted',
    'gate-integration','testaldor-ao-negative-controls','testaldor-library-shadow',
    'response-file-driver','generated-output-references','b43-5-generated-output-controls',
    'forn0-foreign-interface','hosted-archive-link','hosted-loader-adapters',
    'hosted-input-stability','hosted-domain-bootstrap','hosted-domain-transport',
    'runtime-array-hosted-machine-new-typed','extension-initialization',
    'hosted-typed-records','legacy-builtins','legacy-rounded-arithmetic',
    'legacy-float-parts','legacy-array-floats','guile-legacy-primitives',
    'sbcl-runtime-load','guile-runtime-load','guile-cold-runtime',
    'sbcl-legacy-float-conversions','sbcl-legacy-scanning','sbcl-pointer-transports',
    'guile-native-entries','sbcl-foam-s2','guile-foam-s5',
}

def routine_scope(name):
    if name in REGISTERED_SCOPES:return REGISTERED_SCOPES[name]
    for scope,names in (('world',ROUTINE_WORLD),('boxing',ROUTINE_BOX),
                        ('compiler',ROUTINE_COMPILER),('session',ROUTINE_SESSION)):
        if name in names:return scope
    return 'full/stress'


def runs_routinely(name, shared_host, first_box, first_compiler):
    scope=routine_scope(name)
    return (scope=='world' or scope=='boxing' and first_box or
            scope=='compiler' and first_compiler or scope=='session' and shared_host)


def row(suite, name, passed=0, failed=0, skipped=0, reason='', incomplete=0):
    return dict(suite=suite, name=name, status='FAIL' if failed else 'INCOMPLETE' if incomplete else 'SKIP' if skipped and not passed else 'PASS',
                passed=passed, failed=failed, skipped=skipped, reason=reason, incomplete=incomplete)


def normalize(suite, data, rc):
    rows=[]
    if suite=='acceptance':
        groups=collections.defaultdict(collections.Counter)
        reasons={}
        for item in data['results']:
            status=item['status']
            if status not in ('PASS','FAIL','SKIP'):raise ValueError('unknown assertion status '+status)
            groups[item['path']][status]+=1
            if item.get('detail') and status!='PASS':reasons[item['path']]=item['detail']
        for name,counts in groups.items():
            rows.append(row(suite,name,counts['PASS'],counts['FAIL'],counts['SKIP'],reasons.get(name,'')))
    elif suite=='wide-division':
        for name,result in data['results'].items():
            passed=result['exact_pass']+result['identity_range_pass']
            rows.append(row(suite,name,passed,2*result['cases']-passed))
    else:
        for name,result in data['results'].items():
            rows.append(row(suite,name,result['passed'],result['failed'],result.get('skipped',0),result.get('reason',''),result.get('incomplete',0)))
    errors=data.get('errors',[])
    if errors:rows.append(row(suite,'execution',failed=1,reason='; '.join(errors)))
    if rc and not any(r['failed'] or r['incomplete'] for r in rows):
        rows.append(row(suite,'execution',failed=1,reason=f'runner exited {rc}'))
    if not rows or not any(r['passed']+r['failed']+r['skipped']+r['incomplete'] for r in rows):
        rows.append(row(suite,'execution',failed=1,reason='runner produced no checks'))
    for item in rows:
        if min(item['passed'],item['failed'],item['skipped'],item['incomplete'])<0:raise ValueError('negative counts')
    return rows


def display(data, verbosity='summary'):
    """Print one count line per suite and all non-PASS exceptions by default."""
    if verbosity not in ('summary', 'verbose', 'quiet'):
        raise ValueError('invalid primitive report verbosity: ' + verbosity)
    rows = data['rows']
    if verbosity == 'verbose':
        for item in rows:
            print(f"{item['suite']}/{item['name']}: {item['status']} "
                  f"PASS={item['passed']} FAIL={item['failed']} SKIP={item['skipped']} INCOMPLETE={item.get('incomplete',0)}"
                  +(f" ({item['reason']})" if item['reason'] else ''))
    elif verbosity == 'summary':
        suites = collections.defaultdict(collections.Counter)
        for item in rows:
            for field in ('passed', 'failed', 'skipped', 'incomplete'):
                suites[item['suite']][field] += item.get(field, 0)
        print('Primitive regression suites:')
        for suite, counts in suites.items():
            print(f"  {suite}: PASS={counts['passed']} FAIL={counts['failed']} "
                  f"SKIP={counts['skipped']} INCOMPLETE={counts['incomplete']}")
    if verbosity != 'verbose':
        exceptional = [r for r in rows if r['failed'] or r['skipped']
                       or r.get('incomplete', 0) or r['status'] != 'PASS']
        if exceptional:
            print(f"Exceptions ({len(exceptional)}):")
            for item in exceptional:
                print(f"  {item['status']} {item['suite']}/{item['name']}: "
                      f"PASS={item['passed']} FAIL={item['failed']} "
                      f"SKIP={item['skipped']} INCOMPLETE={item.get('incomplete',0)}"
                      +(f" ({item['reason']})" if item['reason'] else ''))
        else:
            print('Exceptions: none')
    for title, external in (('Primitive and runtime-load suites', False),
                            ('External backend smoke', True)):
        selected=[r for r in rows if (r['suite']=='external-backend-smoke')==external]
        counts={label:sum(r.get(field,0) for r in selected) for label,field in
                [('PASS','passed'),('FAIL','failed'),('SKIP','skipped'),('INCOMPLETE','incomplete')]}
        print(title+': '+' '.join(f'{label}={value}' for label,value in counts.items()))
    t=data['totals']
    print(f"Primitive assertions/execution checks: PASS={t['PASS']} FAIL={t['FAIL']} "
          f"SKIP={t['SKIP']} INCOMPLETE={t['INCOMPLETE']}")
    print('Primitive diagnostics: '+data['artifact_dir'])


def run(root,src,verbosity='summary',selected=None,level='full'):
    target=root/'modernization-validation/primitive-regressions'
    target.mkdir(parents=True,exist_ok=True)
    out=Path(tempfile.mkdtemp(prefix='run-',dir=target))
    keep = os.environ.get('ALDOR_KEEP_TEST_ARTIFACTS') == '1'
    jobs=os.environ.get('ALDOR_HOSTED_SCALAR_JOBS')
    if jobs is not None and (not jobs.isdecimal() or int(jobs)<1):
        raise ValueError('ALDOR_HOSTED_SCALAR_JOBS must be a positive integer')
    rows=[];commands=[];deferred=[];tick=time.monotonic()
    if level=='routine' and selected is None:
        # A failed/interrupted new invocation must not present yesterday's
        # routine result as current. Full evidence remains a separate pointer.
        pending=dict(rows=[row('runner','current-execution',incomplete=1,reason='routine validation has not completed')],
                     totals=dict(PASS=0,FAIL=0,SKIP=0,INCOMPLETE=1),commands=[],artifact_dir=str(out),level=level)
        (target/'routine-results.json').write_text(json.dumps(pending,indent=2)+'\n')
    shared=os.environ.get('ALDOR_TEST_SHARED_HOST','1')=='1'
    # Only the existing dependency lane reports routine progress. Clang LoBox
    # uses the foreground core-gate checkpoints instead; other workers stay quiet.
    dependency_progress=level!='routine' or shared or os.environ.get('ALDOR_TEST_FIRST_COMPILER','1')!='1'
    first_box=os.environ.get('ALDOR_TEST_FIRST_BOX','1')=='1'
    profile=(root/'.aldor-build-profile').read_text() if (root/'.aldor-build-profile').exists() else ''
    suites=[s for s in SUITES if selected is None or s[0] in selected]
    # The existing production linker cache is content/profile/runtime checked.
    # Sharing it within this one run avoids regenerating the same library
    # closure in separate adapter/provider tests. No new cache is introduced.
    cache=os.environ.get('ALDOR_HOSTED_LINK_CACHE',str(out/'hosted-link-cache'))
    # Each pair runs in registration order on a single lane.  A failed,
    # skipped or absent producer never discharges another runner's checks.
    chain_controls = False
    bool_roundtrip = False

    def execute(suite):
        nonlocal chain_controls, bool_roundtrip
        name,script=suite
        omitted=[]
        if selected is None and level=='routine':
            scope=routine_scope(name)
            runs=runs_routinely(name,shared,first_box,os.environ.get('ALDOR_TEST_FIRST_COMPILER','1')=='1')
            if not runs:
                omitted.append(dict(suite=name,reason='routine execution scope: '+scope+'; complete campaign retained in full/stress'))
                return [],None,omitted
        if name=='hosted-idata-representation' and (level=='stress' or shared or 'boxing=2' not in profile):
            omitted.append(dict(suite=name,reason='already included in the complete hosted sweep; narrow repeat is only needed for secondary NaNBox worlds'))
            return [],None,omitted
        if selected is None and level!='routine' and ((level!='stress' and not shared and name in SHARED_HOST)):
            omitted.append(dict(suite=name,reason='shared hosted-runtime execution in first matrix world'))
            return [],None,omitted
        raw=out/(name+'.json')
        env=dict(os.environ,ALDOR_PRIMITIVE_RESULT_FILE=str(raw),ALDOR_TEST_LEVEL=level,ALDOR_HOSTED_LINK_CACHE=cache)
        # Only the new private directory is disposable.  Reports and shared
        # linker inputs live outside it, including during concurrent runs.
        scratch = out/(name+'.work')
        scratch.mkdir()
        env['ALDOR_GATE_SCRATCH'] = str(scratch)
        # Reuse the GMP location already selected by build-fns.sh. Do not
        # rediscover packages or silently test another installation.
        if name=='b41-7a-integer-providers' and not env.get('ALDOR_B41_GMP_PREFIX'):
            inc,lib=env.get('ALDOR_GMP_INCLUDE_DIR'),env.get('ALDOR_GMP_LIB_DIR')
            if inc and lib and Path(inc).name=='include' and Path(lib).name=='lib' and Path(inc).parent==Path(lib).parent:
                env['ALDOR_B41_GMP_PREFIX']=str(Path(inc).parent)
        argv=[sys.executable,str(src/'modernization/tests'/script),str(root),str(src),*REGISTERED_ARGUMENTS.get(name,())]
        if name == 'foam-chain-recognition' and chain_controls:
            argv.append('--shared-controls')
            omitted.append(dict(suite=name, check='nullable and unused-results',
                                reason='executed by foam-chain-hints in this run'))
        if name=='value-promotion' and level=='routine' and not shared:
            argv+=['--native-only']
            omitted.append(dict(suite=name,check='hosted-execution',reason='hosted value-promotion controls execute in the first routine world; native/interpreter controls remain in every world'))
        if name == 'runtime-array-hosted-machine':
            argv += ['--machine-source']
        elif name == 'datatype-dependent-hosted':
            argv += ['--dependent']
        elif name == 'runtime-array-hosted-machine-new-typed':
            argv += ['--machine-new-source', '--record-mode', 'typed']
        elif name in ('extension-initialization', 'extension-initialization-typed'):
            argv += ['--extension-source', '--record-mode', 'typed' if name.endswith('-typed') else 'structural']
        elif name == 'build42-2-dead-expression-semantics':
            argv += ['--case', 'dead-expressions']
        elif name == 'pointer-identity-alias':
            argv += ['--case', 'pointer-identity']
        elif name == 'chicken-record-prototype':
            argv += ['--gate', '--correctness-only']
        if level=='routine' and name in ('hosted-scalars','legacy-builtins'):argv+=['--jobs','2']
        elif jobs is not None and name in ('hosted-scalars','legacy-builtins'):
            argv += ['--jobs',jobs]
        if level!='stress' and not shared and name in ('hosted-scalars','legacy-builtins'):
            argv+=['--backend','native']
        if level!='stress' and not shared and script=='foam-b41-0-regression.py':
            argv+=['--backend','native']
        if name=='hosted-idata-representation':
            argv+=['--case','b417b-idata','--no-native']
            if level=='routine':argv+=['--q-level','0','--q-level','3']
        if level=='full' and not shared and name=='axllib-ao-reconciliation':
            # The first world performs all source/metadata/audit/dual-C proofs.
            # Every world still executes the actual 202-case comparator twice.
            argv+=['--compok-only']
        if selected is None and name=='b41-6b-runtime-acceptance' and level!='routine':
            # B41.6c executes this exact runner and imports every assertion.
            omitted.append(dict(suite=name,reason='executed as the complete child of b41-6c-runtime-C-optimization'))
            return [],None,omitted
        if selected is None and name=='scalar-emission-unit':
            omitted.append(dict(suite=name,reason='complete runner and its assertions execute inside scalar-emission-source, with additional actual source FOAM'))
            return [],None,omitted
        if level=='routine':
            if name=='b41-6b-runtime-acceptance': argv+=['--cse-only']
            if name=='hosted-domain-bootstrap':
                # Permanent witnesses for Record/Segment cache misses and Bool
                # generator completion. Full keeps
                # all 104 executions, including the large Mandelbrot workloads.
                for case in ('domain1','l00p','build43-4a-generator'):argv+=['--case',case]
            if name=='axllib-ao-reconciliation': argv+=['--compok-only']
            if name in ('b41-2-constant-folder','b41-3-constant-controls','b41-4-peephole','b41-5-scalar-transition'): argv+=['--quick']
            if name=='scalar-emission-source': argv+=['--q-level','0','--q-level','3']
            if name=='hosted-scalars':
                for case in ('float-bitcasts','flo16-core','flo128-d061','flo128-addsub',
                             'flo128-integer-conversions','scalar-f1-w1','scalar-f1-w64',
                             'scalar-f2-w32','scalar-f2-w128','scalar-captured-branches',
                             'raw-record-reference-liveness','b417b-idata',
                             'trailing-array-call-reference','hosted-bool-word','emission-bool-roundtrip','scalar-wide'):
                    if case == 'emission-bool-roundtrip' and bool_roundtrip:
                        omitted.append(dict(suite=name, check=case,
                                            reason='Q0/Q3 executed by build43-2-target-emission'))
                        continue
                    argv+=['--case',case]
                argv+=['--q-level','0','--q-level','3']
            if name=='scalar-optimizer':argv+=['--pass','pipeline','--pass','killp','--pass','peep']
            if name=='sbcl-foam-s2':argv+=['--case','sbcl-s2-closures']
            if name=='guile-foam-s5':argv+=['--case','guile-s5-call-order']
        if dependency_progress and shared and selected is None:
            if name=='b41-7a-integer-providers':
                print('Gate tests: starting b41-7a-integer-providers.',flush=True)
            elif name=='hosted-domain-bootstrap':
                print('Gate tests: starting hosted-domain-bootstrap.',flush=True)
        begin=time.monotonic();rc=2
        try:
            proc=run_bounded(argv,env=env,text=True,timeout=SUITE_TIMEOUTS.get(name,180))
            rc=proc.returncode
            (out/(name+'.out')).write_text(proc.stdout)
            (out/(name+'.err')).write_text(proc.stderr)
            if not raw.is_file():raise ValueError('runner did not publish structured results; see stdout/stderr')
            detail=json.loads(raw.read_text())
            records=normalize(name,detail,rc)
            for check in detail.get('deferred',[]):
                omitted.append(dict(suite=name,check=check,reason='not executed in this phase; see child evidence'))
        except (OSError,ValueError,KeyError,TypeError,subprocess.TimeoutExpired) as exc:
            records=[row(name,'execution',incomplete=1,reason=str(exc))] if isinstance(exc,subprocess.TimeoutExpired) else [row(name,'execution',failed=1,reason=str(exc))]
            (out/(name+'.gate-error')).write_text(str(exc)+'\n')
            if isinstance(exc, subprocess.TimeoutExpired):
                (out/(name+'.out')).write_text(exc.output or '')
                (out/(name+'.err')).write_text(exc.stderr or '')
        status='FAIL' if any(r['failed'] for r in records) else 'INCOMPLETE' if any(r['incomplete'] for r in records) else 'PASS'
        (out/(name+'.status')).write_text(status+'\n')
        command=dict(suite=name,argv=argv,status=status,returncode=rc,seconds=time.monotonic()-begin)
        counts={k:sum(r.get(k,0) for r in records) for k in ('passed','failed','skipped','incomplete')}
        if status == 'PASS' and not rc and not counts['skipped']:
            if name == 'foam-chain-hints':
                passed = {r['name'] for r in records if r['passed']}
                chain_controls = {'nullable/native-assertions', 'nullable/portable-assertions',
                                  'unused-results/execute', 'unused-results/interpreter'} <= passed
            if name == 'build43-2-target-emission':
                bool_roundtrip = any(r['name'] == 'emission/four-backend-execution'
                                     and r['passed'] for r in records)
        # The coverage runner produces only reports, including the inventory
        # and matrix referenced by its summary.  Keep those references live.
        if status == 'PASS' and not keep and name != 'four-backend-coverage':
            shutil.rmtree(scratch)
        else:
            command['scratch'] = str(scratch)
        if verbosity=='verbose' or status!='PASS':
            print(f"{name}: {command['seconds']:.2f}s PASS={counts['passed']} FAIL={counts['failed']} SKIP={counts['skipped']} INCOMPLETE={counts['incomplete']}; {raw}",flush=True)
            if status!='PASS':
                print(f"  retained work: {scratch}", flush=True)
                for record in records:
                    if record['failed'] or record['incomplete']:
                        print(f"  {record['status']} {record['suite']}/{record['name']}: "
                              f"{record['reason'] or 'assertion failed; expected PASS'}",flush=True)
                print(f"  runner exit={rc}; command={argv}; evidence={raw}",flush=True)
                for stream in ('out','err'):
                    saved=out/(name+'.'+stream)
                    if saved.is_file() and saved.stat().st_size:
                        print(f"  {stream} excerpt ({saved}):\n"+
                              diagnostic_excerpt(saved.read_text(errors='replace')),flush=True)
        if dependency_progress and selected is None and status=='PASS':
            if name=='b41-7a-integer-providers':
                print('Gate tests: b41-7a-integer-providers complete.',flush=True)
            elif name=='mixed-width-rec-carrier' and (first_box or level!='routine'):
                print('Gate tests: mixed-width-rec-carrier complete.',flush=True)
            elif name=='mixed-width-het-gar' and not first_box:
                print('Gate tests: mixed-width-het-gar complete.',flush=True)
            elif shared or level!='routine':
                if name=='build42-2-dead-expression-codegen':
                    print('Gate tests: build42-2-dead-expression-codegen complete.',flush=True)
                elif name=='fortran-prototypes':
                    print('Gate tests: fortran-prototypes complete.',flush=True)
                elif name=='hosted-domain-bootstrap':
                    print('Gate tests: hosted-domain-bootstrap complete.',flush=True)
                elif name=='generated-output-references':
                    print('Gate tests: generated-output-references complete.',flush=True)
                elif name=='runtime-array-hosted-machine-new-typed':
                    print('Gate tests: runtime-array-hosted-machine-new-typed complete.',flush=True)
        return records,command,omitted

    # Only independent, non-linker probes overlap. Linked-host cases stay in
    # one sequential lane because they share the production closure cache.
    # Full/stress preserves its original serial campaign ordering.
    safe = {'build43-2-target-emission','native-box-gate','box-scanner','wide-division','euclidean-mod',
            'fused-timesplus','b41-0a-word-representation','box-native',
            'build-flag-roles','unicl-native-toolchain','native-legacy-float-boundaries',
            'memlay-diagnostic','zacc-invocation','formatting-inspection',
            'foam-independent-metadata','ao-format','nonassoc-frontend',
            'b41-4-peephole','scalar-optimizer','foamc-kernel','foamc-selectors',
            'hosted-scalars','hosted-idata-representation','legacy-builtins',
            'b41-7b-final-acceptance','gc-pending-work','native-collector-context',
            'legacy-rounded-arithmetic','legacy-array-floats'}
    def collect(result):
        records,command,omitted=result
        rows.extend(records);deferred.extend(omitted)
        if command:commands.append(command)
    if level=='routine' and selected is None:
        parallel=[s for s in suites if s[0] in safe]
        serial=[s for s in suites if s[0] not in safe]
        # One worker handles the independent probes, one the remaining lane.
        # No child of this lane may share an output name with another runner.
        def lane():return [execute(s) for s in serial]
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
            pending=pool.submit(lane)
            for result in map(execute,parallel):collect(result)
            for result in pending.result():collect(result)
        order={name:i for i,(name,_) in enumerate(SUITES)}
        commands.sort(key=lambda c:order[c['suite']])
        rows.sort(key=lambda r:order.get(r['suite'],len(order)))
        deferred.sort(key=lambda r:order[r['suite']])
    else:
        for suite in suites:collect(execute(suite))
    # Keep generic required-runtime checks; actual execution belongs to the smoke suite.
    for family, candidates in (('LISP', ('sbcl', 'clisp', 'ecl')),
                               ('SCHEME', ('guile', 'gosh', 'racket', 'scheme', 'csi'))):
        if os.environ.get('ALDOR_PRIMITIVE_REQUIRE_'+family, '0') == '1' and not any(shutil.which(p) for p in candidates):
            rows.append(row('backends', family+'-required', failed=1, reason='required runtime unavailable'))
            print(f'Primitive regressions: FAIL {family}: required runtime unavailable',flush=True)
    totals={key:sum(r.get(field,0) for r in rows) for key,field in [('PASS','passed'),('FAIL','failed'),('SKIP','skipped'),('INCOMPLETE','incomplete')]}
    data=dict(rows=rows,totals=totals,commands=commands,artifact_dir=str(out),seconds=time.monotonic()-tick,level=level,deferred=deferred,selection=selected,
              affinity=dict(shared_host=shared,first_box=os.environ.get('ALDOR_TEST_FIRST_BOX','1')=='1',first_compiler=os.environ.get('ALDOR_TEST_FIRST_COMPILER','1')=='1'))
    encoded=json.dumps(data,indent=2)+'\n'
    (out/'results.json').write_text(encoded)
    (target/('focused-results.json' if selected else 'routine-results.json' if level=='routine' else 'results.json')).write_text(encoded)
    with (out/'results.tsv').open('w') as stream:
        stream.write('suite\tpath\tstatus\tpass\tfail\tskip\treason\tincomplete\n')
        for r in rows:
            stream.write('\t'.join(str(r[k]).replace('\t',' ').replace('\n',' ') for k in ('suite','name','status','passed','failed','skipped','reason','incomplete'))+'\n')
    if not keep and not totals['FAIL'] and not totals['INCOMPLETE']:
        private_cache = out/'hosted-link-cache'
        if 'ALDOR_HOSTED_LINK_CACHE' not in os.environ and private_cache.is_dir():
            shutil.rmtree(private_cache)
    if verbosity=='verbose':
        if deferred: print('Separate invocations/profile combinations omitted (no additional PASS/SKIP): '+', '.join(dict.fromkeys(r['suite'] for r in deferred))+'; details: '+str(out/'results.json'))
        display(data,verbosity)
    elif selected:
        print(f"Primitive regressions: PASS={totals['PASS']} FAIL={totals['FAIL']} SKIP={totals['SKIP']} INCOMPLETE={totals['INCOMPLETE']}",flush=True)
    elif dependency_progress and shared:
        print('Gate tests: primitive-regressions complete.',flush=True)
    return 1 if totals['FAIL'] or totals['INCOMPLETE'] else 0


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=('run','report'))
    parser.add_argument('build_root',type=Path)
    parser.add_argument('source_root',type=Path,nargs='?',default=Path(__file__).resolve().parent.parent)
    parser.add_argument('--suite',action='append',choices=[n for n,s in SUITES],help='Run only named suites; retain original aggregate results')
    parser.add_argument('--level',choices=('routine','full','stress'),default=os.environ.get('ALDOR_TEST_LEVEL','full'))
    output=parser.add_mutually_exclusive_group()
    output.add_argument('--verbose',action='store_true',help='Show every test row (legacy output)')
    output.add_argument('--quiet',action='store_true',help='Show totals and exceptions only')
    args=parser.parse_args();root=args.build_root.resolve()
    verbosity='verbose' if args.verbose else 'quiet' if args.quiet else 'summary'
    if args.action=='run':return run(root,args.source_root.resolve(),verbosity,args.suite,args.level)
    path=root/('modernization-validation/primitive-regressions/routine-results.json' if args.level=='routine' else 'modernization-validation/primitive-regressions/results.json')
    if not path.is_file():
        print('Primitive regression checks: NOT RUN');return 0
    display(json.loads(path.read_text()), verbosity)
    return 0


if __name__=='__main__':
    raise SystemExit(main())
