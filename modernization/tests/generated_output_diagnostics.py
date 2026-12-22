# generated_output_diagnostics.py: Exact, retained source diagnostics for
# the selected generation contracts.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Exact, retained source diagnostics for the selected generation contracts."""
import json
from pathlib import Path


def expected_stdout(source):
    if Path(source).name == 't1142.as':
        fixture = Path(__file__).with_name('build43-4b-t1142-diagnostics.json')
        return json.loads(fixture.read_text())['stdout'].encode('utf8')
    return b''


def generation_diagnostics_match(source, stdout, stderr):
    # Do not ignore additional warnings, advisory text, errors or stderr.
    # t1142 intentionally returns stored domains; the two exact advisories
    # are expected and retained, independently of generated-file comparison.
    return not stderr and stdout == expected_stdout(source)
