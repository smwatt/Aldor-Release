# hosted_runtime_inputs.py: Fail early when a hosted test would consume
# another source's runtime files.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Fail early when a hosted test would consume another source's runtime files."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import time

FILES = {
    'SBCL': ('foam_l.lsp','foam_l_primitives.lsp','foam_l_records.lsp',
             'foam_l_fma_exact_finite.lsp','foam_l_loader.lsp'),
    'Guile': ('foam_s.scm','foam_s_primitives.scm','foam_s_legacy.scm',
              'foam_s_records.scm','foam_s_loader.scm'),
}


def verify(root, source, backends):
    root,source=Path(root),Path(source)
    result={}
    for backend in backends:
        for name in FILES[backend]:
            installed=root/'lib'/name;original=source/'aldor/lib/libfoam'/name
            if not installed.is_file() or not original.is_file():
                raise ValueError('Required hosted runtime source/product missing: '+name)
            expected=hashlib.sha256(original.read_bytes()).hexdigest()
            if hashlib.sha256(installed.read_bytes()).hexdigest()!=expected:
                raise ValueError('Hosted runtime does not match source: '+str(installed))
            result[str(installed)]=expected
    return result


def source_linker(root, source, cache):
    """Use the existing archive linker once for a fixture runner."""
    spec = importlib.util.spec_from_file_location('fixture_hosted_link', Path(source)/'hosted-link.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    # Pair, Box and LANG1 run on the same sequential linker lane.
    cache = os.environ.get('ALDOR_HOSTED_LINK_CACHE', cache)
    return module.HostedLinker(root, source, cache=cache)


def execute_source_initializer(linker, plan, host, mode, out, expected_error=None):
    """Run the real dependency closure, preserving the no-results assertion.

    A negative Box-bound fixture must fail for its bound, rather than an
    unrelated missing hosted binding. Each runner owns its linker;
    Q0/Q3 and source/compiled modes reuse the existing checked artifacts.
    """
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    started = time.monotonic()
    try:
        verify(linker.root, linker.source, [host])
        prepared = linker.prepare(plan, host, out, execution=mode)
        driver = linker.driver(prepared, out, check_void=True)
        try:
            output = linker.execute(prepared, driver)
            okay = expected_error is None and output == b'HOSTED INIT PASS\n'
        except RuntimeError:
            if expected_error is None:
                raise
            diagnostics = (out/'execute.stderr').read_text()
            output = (out/'execute.stdout').read_text()
            okay = (linker.commands[-1]['exit'] == 1 and expected_error in diagnostics and
                    '7202' in diagnostics and 'HOSTED INIT PASS' not in output)
        detail = '' if okay else 'Unexpected hosted initializer result; see '+str(out)
    except Exception as error:
        okay, detail = False, str(error)
    finally:
        (out/'commands.json').write_text(json.dumps(linker.commands, indent=2)+'\n')
    return okay, time.monotonic()-started, detail
