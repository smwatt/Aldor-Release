# native_box_support.py: Recognize only the explicit milestone-1 native
# managed-Box exclusion.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Recognize only the explicit milestone-1 native managed-Box exclusion.

Keep compiling/round-tripping fixtures and running hosted backends. Native
execution is a SKIP only after the runtime deliberately rejects it with this
exact diagnostic; crashes, compiler failures and unrelated errors still fail.
The independent managed-box gate verifies each rejected API and immediates.
"""
DIAGNOSTIC = 'Native managed Box references are temporarily unavailable until modernization milestone 4.'
REASON = 'Milestone 1: native managed Box GC support is deferred to milestone 4.'


def deferred_native_execution(label, process):
    leaf = label.rsplit('/', 1)[-1].lower()
    native = leaf.startswith(('interpreter', 'c99-', 'native-', 'clang', 'gcc'))
    execution = leaf.startswith('interpreter') or leaf.endswith(('-execute', '-run'))
    output = process.stdout + process.stderr
    fault = any(text in output for text in
                ('Program fault', 'Segmentation fault', 'Fatal Error', 'Traceback'))
    return (native and execution and process.returncode in (1, 2) and
            DIAGNOSTIC in output and not fault)


def contains_builtin(text, name):
    """Match a FOAM BCall token across printer line wrapping, not a prefix."""
    import re
    return re.search(r"\(BCall\s+" + re.escape(name) + r"(?=\s|\))", text) is not None
