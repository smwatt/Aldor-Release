# math_test_source.py: Shared source exposure rules for archive and source-
# provider Math oracles.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Shared source exposure rules for archive and source-provider Math oracles."""
import re
from pathlib import Path

_LIBRARIES = {'PolynomialTypes': 'polynomial-type.ao',
              'PolynomialValues': 'univariate-values.ao',
              'ExtensionValues': 'algebraic-values.ao'}


def public_source(source):
    for name, member in _LIBRARIES.items():
        source = source.replace('#library '+name+' "'+member+'"\n', '')
        source = re.sub(r'(?m)^import from '+name+r';\n', '', source)
        source = re.sub(r'\b'+name+r',\s*', '', source)
    return source


def copy_client(source, target, installed):
    text = Path(source).read_text()
    Path(target).write_text(public_source(text) if installed else text)
