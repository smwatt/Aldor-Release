#!/usr/bin/env python3
# foam-backend-inventory.py: Export live FOAM namespaces without equating
# declarations with conformance.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Export live FOAM namespaces without equating declarations with conformance.

The registry executable links the selected compiler archive. Static handler
locations are leads for review, never execution evidence. Optional execution
reports are joined by namespace/selector/backend, preserving their provenance.
"""
import argparse
import collections
import csv
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import subprocess

BACKENDS = ('C99', 'interpreter', 'SBCL', 'Guile')
SOURCES = {
    'C99': ('aldor/src/genc.cpp', 'aldor/src/foam_c.h', 'aldor/src/foam_c.cpp',
            'aldor/src/foamc_dispatch.c'),
    'interpreter': ('aldor/src/fint.cpp', 'aldor/src/foam_i.cpp',
                    'aldor/src/foamc_dispatch.c'),
    'SBCL': ('aldor/src/genlisp.cpp', 'aldor/lib/libfoam/foam_l.lsp',
             'aldor/lib/libfoam/foam_l_primitives.lsp'),
    'Guile': ('aldor/src/genlisp.cpp', 'aldor/lib/libfoam/foam_s.scm',
              'aldor/lib/libfoam/foam_s_primitives.scm', 'aldor/lib/libfoam/foam_s_legacy.scm'),
}
# These are metadata/container tags rather than standalone executable operations.
METADATA = {'Unit', 'Prog', 'DDecl', 'DFluid', 'DEnv', 'DDef', 'DFmt',
            'GDecl', 'Decl', 'MFmt'}
LEGACY_INPUT_FORMS = {'Kill', 'CFCall', 'OFCall'}
# Frozen identities are not newly admitted portable operations. ScalarOp/BitsOp
# are existing input sugar normalized to BCall; Unimp must diagnose, never run.
CARRIERS = {'Nil', 'Char', 'Bool', 'Byte', 'HInt', 'SInt', 'SFlo', 'DFlo',
            'Word', 'Arb', 'BInt', 'Ptr', 'Prog', 'Box', 'Rec',
            'RRec', 'Arr', 'TR', 'Env', 'Clos'}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def json_write(path, value):
    path.write_text(json.dumps(value, indent=2) + '\n')


def source_locations(src, names):
    matches = collections.defaultdict(list)
    for relative in set(sum((list(v) for v in SOURCES.values()), [])):
        for number, line in enumerate((src / relative).read_text().splitlines(), 1):
            for name in re.findall(r'\bcase\s+FOAM_(\w+)\s*:', line):
                if name in names:
                    matches[relative, name].append(number)
    return matches


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('build_root', type=Path)
    parser.add_argument('source_root', type=Path)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--execution-report', type=Path, action='append', default=[])
    parser.add_argument('--transport-report', type=Path, action='append', default=[])
    parser.add_argument('--serialization-report', type=Path, help='Executed live-registry identity-node binary/text round-trip report')
    parser.add_argument('--coverage-report', type=Path, help='Executed four-backend profile reconciliation, including concrete compatibility exclusions')
    parser.add_argument('--evidence-label', default='prior execution; not rerun by this exporter')
    args = parser.parse_args()
    root, src, out = args.build_root.resolve(), args.source_root.resolve(), args.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    commands = []

    def run(argv, name):
        result = subprocess.run(list(map(str, argv)), cwd=out, capture_output=True, text=True)
        (out / (name + '.out')).write_text(result.stdout)
        (out / (name + '.err')).write_text(result.stderr)
        commands.append(dict(argv=list(map(str, argv)), cwd=str(out), exit=result.returncode))
        json_write(out / 'commands.json', commands)
        result.check_returncode()
        return [json.loads(line) for line in result.stdout.splitlines()] if name != 'compile' else []

    executable = out / 'registry'
    run(shlex.split(os.environ.get('HOST_CXX', 'c++')) + [
        '-std=c++20', '-I' + str(src / 'aldor/src'), '-I' + str(root / 'include'),
        src / 'modernization/tests/foam-primitive-registry.cpp',
        root / 'lib/libascomp.a', '-lm', '-lz', '-o', executable], 'compile')
    builtins = run([executable], 'builtins')
    structures = run([executable, '--structure'], 'structures')
    assert len({(r['namespace'], r['selector']) for r in builtins}) == len(builtins)
    assert len({(r['namespace'], r['identity']) for r in structures}) == len(structures)
    source_files = set(sum((list(v) for v in SOURCES.values()), [])) | {
        'aldor/src/foam.h', 'aldor/src/foam.cpp', 'aldor/src/foamop.h',
        'aldor/src/foamscalar.h', 'aldor/src/foamscalar.cpp',
        'modernization/foam-backend-inventory.py',
        'modernization/tests/foam-primitive-registry.cpp'}
    hashes = {n: digest(src / n) for n in sorted(source_files)}
    original = src.parent / 'dev/notes/build38-foam-coverage/inventory.tsv'
    frozen = list(csv.DictReader(original.open(), delimiter='\t'))
    old_legacy = {int(r['selector'], 0) for r in frozen if r['namespace'] == 'legacy'}
    evidence = []
    transport_from_operations = []
    transport_seen = set()
    tag_names = {r['name'] for r in structures if r['namespace'] == 'tag'}
    carrier_names = CARRIERS | {r.get('carrier', '') for r in structures}
    by_operation = collections.defaultdict(list)
    for path in args.execution_report:
        report = json.loads(path.read_text())
        if report.get('compiler_sha256') != digest(root / 'bin/aldor'):
            raise ValueError('Execution report uses a different compiler: ' + str(path))
        evidence.append(dict(path=str(path.resolve()), sha256=digest(path),
                             label=args.evidence_label,
                             compiler_sha256=report.get('compiler_sha256')))
        registry = report.get('registry')
        if registry is None and report.get('artifact_dir'):
            registry_path = Path(report['artifact_dir']) / 'registry.json'
            if registry_path.exists():
                registry = json.loads(registry_path.read_text())
        if registry is not None and registry != builtins:
            raise ValueError('Execution report registry differs from live compiler: ' + str(path))
        for row in report.get('matrix', []):
            namespace = row.get('namespace')
            if namespace is None:
                namespace = next(r['namespace'] for r in builtins if r['selector'] == row['selector'])
            by_operation[namespace, row['selector'], row['backend']].append(row)
            coordinate = (row.get('artifact'), row['backend'], row.get('optimization'), row.get('mode'))
            if row.get('executed') and row.get('status') == 'PASS' and coordinate not in transport_seen:
                source = Path(row['artifact']) / 'smoke.fm'
                if source.is_file():
                    text = source.read_text()
                    forms = set(re.findall(r'\(\s*([A-Za-z][A-Za-z0-9_]*)', text))
                    words = set(re.findall(r'\b[A-Za-z][A-Za-z0-9_]*\b', text))
                    transport_from_operations.append(dict(
                        case=row.get('fixture', row['id']), optimization=row.get('optimization'),
                        backend=row['backend'], mode=row.get('mode'), status='PASS', executed=True,
                        artifact=row['artifact'], instructions_exercised=sorted(forms & tag_names),
                        carriers_exercised=sorted(words & carrier_names),
                        evidence_scope='Executed operation fixture forms, not per-branch instrumentation'))
                    transport_seen.add(coordinate)
    by_tag, by_carrier = collections.defaultdict(list), collections.defaultdict(list)
    transport_round_trips = collections.defaultdict(list)
    for path in args.transport_report:
        report = json.loads(path.read_text())
        if report.get('compiler_sha256') != digest(root / 'bin/aldor'):
            raise ValueError('Transport report uses a different compiler: ' + str(path))
        evidence.append(dict(path=str(path.resolve()), sha256=digest(path),
                             label='executed transport fixtures; not branch instrumentation',
                             compiler_sha256=report['compiler_sha256']))
        serialized = set()
        for row in report.get('matrix', []):
            for name in row.get('instructions_exercised', []):
                by_tag[name, row['backend']].append(row)
            for name in row.get('carriers_exercised', []):
                by_carrier[name, row['backend']].append(row)
            coordinate = (row['case'], row['optimization'])
            if coordinate in serialized:
                continue
            case, q = coordinate
            # Existing hosted fixture runners publish these exact checks.
            # Merely appearing in an executed fixture is not round-trip proof.
            pairs = [(f'Q{q}/{case}/AO29-write',
                      f'Q{q}/{case}/AO29-text-reencode'),
                     (f'{case}/Q{q}/text-and-binary-write',
                      f'{case}/Q{q}/text-read')]
            checks = report.get('results', {})
            verified = next((pair for pair in pairs if all(
                checks.get(key, {}).get('passed', 0) > 0 and
                not checks[key].get('failed') and not checks[key].get('skipped')
                for key in pair)), None)
            if verified:
                serialized.add(coordinate)
                item = dict(report=str(path.resolve()), case=case,
                            optimization=q, test_ids=list(verified))
                for name in set(row.get('instructions_exercised', []) +
                                row.get('carriers_exercised', [])):
                    transport_round_trips[name].append(item)
    for row in transport_from_operations:
        for name in row['instructions_exercised']:
            by_tag[name, row['backend']].append(row)
        for name in row['carriers_exercised']:
            by_carrier[name, row['backend']].append(row)
    profiles = {}
    if args.coverage_report:
        coverage = json.loads(args.coverage_report.read_text())
        if any(r['failed'] for r in coverage['results'].values()):
            raise ValueError('Coverage reconciliation contains failed checks')
        for path in map(Path, coverage['execution_reports']):
            if json.loads(path.read_text()).get('compiler_sha256') != digest(root / 'bin/aldor'):
                raise ValueError('Coverage reconciliation uses a different compiler')
        profile_file = Path(coverage['inventory_file'])
        profiles = {(r['namespace'],r['selector'],r['backend']):r
                    for r in json.loads(profile_file.read_text())}
        evidence.append(dict(path=str(args.coverage_report.resolve()),
                             sha256=digest(args.coverage_report),
                             profile_file=str(profile_file), profile_sha256=digest(profile_file),
                             label='Executed profile classifications and concrete compatibility exclusions'))
    serialization = None
    if args.serialization_report:
        report = json.loads(args.serialization_report.read_text())
        if report.get('compiler_sha256') != digest(root / 'bin/aldor'):
            raise ValueError('Serialization report uses a different compiler')
        transport = {name: value for name, value in report.get('results', {}).items()
                     if name.endswith('-selector-identity-transport')}
        serialization = dict(path=str(args.serialization_report.resolve()),
                             sha256=digest(args.serialization_report), checks=transport,
                             verified=bool(transport) and all(
                                 r.get('passed', 0) > 0 and not r.get('failed', 0)
                                 for r in transport.values()),
                             scope='Every live selector identity node through binary and textual FOAM; not arithmetic conformance')
    entries = []
    for row in builtins:
        scalar = row['namespace'] == 'scalar'
        unsupported = scalar and all(v == 'unsupported' for v in row['backends'].values())
        status = ('intentionally-unsupported' if unsupported else 'admitted') if scalar else (
            'legacy' if row['selector'] in old_legacy else 'admitted')
        backends = {}
        for backend in BACKENDS:
            tests = by_operation[row['namespace'], row['selector'], backend]
            executed = [t for t in tests if t.get('executed')]
            profile = profiles.get((row['namespace'],row['selector'],backend), {})
            backends[backend] = dict(
                tested_profile=profile.get('classification','not-reconciled'),
                limitation_reason=profile.get('reason',''),
                declared=row['backends'][backend],
                implementation=('descriptor-implemented' if row['backends'][backend] == 'implemented'
                                else 'explicit-rejection' if unsupported else 'requires-profile-review'),
                source_files=SOURCES[backend],
                executed=len(executed), statuses=dict(collections.Counter(t['status'] for t in tests)),
                coordinates=sorted({str((t.get('optimization'), t.get('mode'))) for t in executed}),
                conformant='tested-profile-only' if executed and all(t['status'] == 'PASS' for t in executed)
                else 'not-established',
                test_ids=sorted({t['id'] for t in tests}),
                exclusions=sorted({t.get('actual', '') for t in tests if t['status'] == 'SKIP'}))
        entries.append(dict(
            namespace=row['namespace'], identity=row['selector'], name=row['name'],
            signature=dict(arguments=row['arguments'], results=row['results']), semantic_status=status,
            semantic_basis='D033/D086 minimum arithmetic width' if unsupported else
                           'live assigned descriptor; frozen historical identity' if status == 'legacy'
                           else 'existing assigned descriptor; no new operation admitted by audit',
            backends=backends,
            AO29=dict(status='identity-node-binary-and-text-roundtrip' if serialization and serialization['verified']
                      else 'registered-u16-selector; execution evidence separate',
                      evidence=serialization, test='foam-scalar.cpp / foam-builtin-unification.cpp'),
            source_interface='canonical Builtin name when all four descriptors are implemented' if scalar
                             else 'historical/assigned Builtin name; context and profile restrictions apply',
            limitation='Historical sub-16 Int/Nat arithmetic must reject, not execute' if unsupported else
                       'Execution evidence establishes its tested inputs/profile, not all transport boundaries'))
    names = {r['name'] for r in structures if r['namespace'] == 'tag'}
    locations = source_locations(src, names)
    for row in structures:
        kind = row['namespace']
        backends = {}
        for backend in BACKENDS:
            anchors = [dict(file=f, lines=locations[f, row['name']]) for f in SOURCES[backend]
                       if locations[f, row['name']]]
            tests = (by_carrier[row['carrier'], backend] if kind == 'scalar-type' else
                     by_tag[row['name'], backend] + by_carrier[row['name'], backend])
            executed = [t for t in tests if t.get('executed')]
            backends[backend] = dict(declared='live compiler metadata',
                                    implementation='source-handler-located' if anchors else 'review-required',
                                    locations=anchors, executed=len(executed),
                                    conformant=('fixture-profile-only' if executed and
                                                all(t['status'] == 'PASS' for t in tests) else 'not-established'),
                                    test_ids=sorted({str((t['case'],t['optimization'],t['mode'])) for t in tests}),
                                    evidence_scope='Forms/carriers in independently checked executed fixtures; not all branch/input combinations')
        entries.append(dict(
            namespace=kind, identity=row['identity'], name=row['name'],
            signature={k:v for k,v in row.items() if k not in ('namespace','identity','name')},
            semantic_status=('derived' if kind == 'tag' and row['name'] in {'BitsOp','ScalarOp'} else
                             'intentionally-unsupported' if kind == 'tag' and row['name'] == 'Unimp' else
                             'legacy' if kind == 'tag' and row['name'] in
                             LEGACY_INPUT_FORMS | {'BInt','Int8','Int16','Int32','Int64','Int128'} else 'admitted'),
            role='scalar-interpretation' if kind == 'scalar-type' else
                 'program-definition-and-carrier' if row['name'] == 'Prog' else
                 'builtin-metadata-and-nullary-value' if row['name'] == 'BVal' else
                 'metadata' if row['name'] in METADATA else
                 'carrier-and-expression' if row['name'] in CARRIERS or row['name'].startswith(('Bits','Int')) else
                 'structural-instruction',
            backends=backends,
            AO29=dict(status=('executed-fixture-binary-and-text-roundtrip'
                              if transport_round_trips[row.get('carrier', row['name'])]
                              else 'registered-encoding; no fixture round trip joined'),
                      evidence=transport_round_trips[row.get('carrier', row['name'])],
                      scope='Listed forms/carriers in verified round-trip fixtures; not every field or input',
                      test='foam-opcode/AO29 and operation-specific fixture gates'),
            source_interface='compiler-generated FOAM / existing literal and type mappings; no new reflection API',
            limitation=('Frozen legacy input, not an admitted portable invocation/release operation; '
                        'Kill crush semantics unresolved; CFCall/OFCall have no executable producers or handlers'
                        if kind == 'tag' and row['name'] in LEGACY_INPUT_FORMS else
                        'Input-normalization sugar; normalized BCall executes the assigned selector'
                        if kind == 'tag' and row['name'] in {'BitsOp','ScalarOp'} else
                        'Unimplemented-input placeholder; requires deterministic rejection'
                        if kind == 'tag' and row['name'] == 'Unimp' else
                        'Static case presence is not implementation or conformance proof; audit movement independently')))
    summary = dict(namespaces=dict(collections.Counter(e['namespace'] for e in entries)),
                   scalar_status=dict(collections.Counter(e['semantic_status'] for e in entries if e['namespace']=='scalar')),
                   baseline_original_legacy=len(old_legacy), source_hashes=hashes,
                   compiler_sha256=digest(root / 'bin/aldor'), compiler_archive_sha256=digest(root / 'lib/libascomp.a'),
                   execution_reports=evidence, serialization_report=serialization,
                   static_audit_only_for_structures=not args.transport_report)
    json_write(out / 'inventory.json', dict(summary=summary, entries=entries))
    # A reviewable snapshot complements the full evidence graph. The JSON
    # pointer locates complete source anchors and exact test IDs without
    # repeating large fixture lists in every tabular cell.
    columns = ['namespace', 'identity', 'name', 'semantic_status', 'role',
               'signature', 'AO29', 'source_interface', 'limitation',
               *BACKENDS, 'evidence_json_pointer']
    with (out / 'inventory.tsv').open('w', newline='') as table:
        writer = csv.DictWriter(table, fieldnames=columns, delimiter='\t', lineterminator='\n')
        writer.writeheader()
        for index, entry in enumerate(entries):
            row = {name: entry.get(name, '') for name in columns[:9]}
            for name in ('signature', 'AO29'):
                row[name] = json.dumps(row[name], separators=(',', ':'))
            for backend in BACKENDS:
                data = entry['backends'][backend]
                row[backend] = json.dumps({key: data[key] for key in
                    ('declared', 'implementation', 'executed', 'conformant',
                     'tested_profile', 'limitation_reason', 'coordinates')
                    if key in data}, separators=(',', ':'))
            row['evidence_json_pointer'] = '/entries/' + str(index)
            writer.writerow(row)
    checks = {
        'metadata/builtin-identities-unique': len({(r['namespace'],r['selector']) for r in builtins}) == len(builtins),
        'metadata/structural-identities-unique': len({(r['namespace'],r['identity']) for r in structures}) == len(structures),
        'metadata/legacy-baseline-preserved': old_legacy <= {r['selector'] for r in builtins if r['namespace']=='legacy'},
        'metadata/narrow-arithmetic-only-exclusion': all(
            r['family'] in (2,3) and r['width'] < 16
            for r in builtins if r['namespace']=='scalar' and
            all(v=='unsupported' for v in r['backends'].values())),
        'metadata/four-backend-declarations': all(set(r['backends'])==set(BACKENDS) for r in builtins),
        'metadata/structural-signatures-present': all('operand_encoding' in r for r in structures if r['namespace']=='tag'),
        'metadata/scalar-carriers-present': all(r['carrier']!='NOp' for r in structures if r['namespace']=='scalar-type'),
        'metadata/namespace-total-reconciles': len(entries)==len(builtins)+len(structures),
    }
    report = dict(results={name:dict(passed=int(ok),failed=int(not ok),skipped=0)
                           for name,ok in checks.items()}, artifact_dir=str(out),
                  scope='Metadata assertions only, not operation conformance', summary=summary)
    json_write(out / 'results.json', report)
    if os.environ.get('ALDOR_PRIMITIVE_RESULT_FILE'):
        json_write(Path(os.environ['ALDOR_PRIMITIVE_RESULT_FILE']), report)
    text = ['# Live FOAM backend coverage audit', '',
            'Namespaces: ' + ', '.join(f'{k}={v}' for k,v in summary['namespaces'].items()),
            'Scalar semantic status: ' + json.dumps(summary['scalar_status']), '',
            'Declared support, static source locations and execution conformance remain separate.',
            'Inherited evidence is explicitly labelled; this exporter does not run operation assertions.', '',
            '## Structural review leads (no expression handler found)', '']
    for backend in ('C99','interpreter','SBCL'):
        missing=[e['name'] for e in entries if e['namespace']=='tag' and e['role']=='structural-instruction'
                 and not e['backends'][backend]['locations']]
        text.append(backend + ': ' + ', '.join(missing))
    (out / 'summary.md').write_text('\n'.join(text) + '\n')
    print('\n'.join(text[:7]))
    print('Manifest:', out / 'inventory.json')
    print(f'Metadata inventory: {sum(checks.values())} PASS / {sum(not v for v in checks.values())} FAIL')
    return int(not all(checks.values()))


if __name__ == '__main__':
    raise SystemExit(main())
