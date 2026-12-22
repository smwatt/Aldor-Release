#!/usr/bin/env python3
# runtime-no-gets.py: B41.6a: reject bootstrap dependencies in generated
# runtime FOAM and C.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""B41.6a: reject bootstrap dependencies in generated runtime FOAM and C.

Runtime implementations of lookup are legitimate. Imported FOAM bindings and
foreign file initializers needed to obtain those implementations are not.
The existing native rtexns initializer is the sole external bootstrap exception.
"""
import argparse
import json
from pathlib import Path
import re
import sys


def read_foam(text):
    tokens = re.findall(r';[^\n]*|"(?:\\.|[^"\\])*"|[()]|[^\s()]+', text)
    stack, result = [], None
    for token in tokens:
        if token.startswith(';'):
            continue
        if token == '(':
            item = []
            if stack:
                stack[-1].append(item)
            elif result is not None:
                raise ValueError('multiple FOAM roots')
            else:
                result = item
            stack.append(item)
        elif token == ')':
            if not stack:
                raise ValueError('unmatched FOAM close')
            stack.pop()
        elif not stack:
            raise ValueError('FOAM token outside root')
        else:
            stack[-1].append(token)
    if stack or not result or result[0] != 'Unit':
        raise ValueError('expected complete FOAM Unit')
    return result


def audit(foam, code):
    errors = []
    pending = [read_foam(foam)]
    while pending:
        node = pending.pop()
        if node and node[0] == 'GDecl':
            if len(node) != 7:
                raise ValueError('unexpected GDecl schema')
            if node[-2] == '1' and node[-1] in ('Foam', 'Init'):
                errors.append('imported bootstrap binding '+node[2])
        pending.extend(x for x in node if isinstance(x, list))
    for arg in re.findall(r'\bfiFileInitializer\s*\(([^)]*)\)', code):
        if arg.strip() != '"rtexns"':
            errors.append('prohibited file initializer '+arg.strip())
    for name in sorted(set(re.findall(r'\bINIT__\d+_(\w+)\s*\(', code))):
        if name not in ('runtime', 'rtexns'):
            errors.append('prohibited native initializer '+name)
    return errors


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('foam', type=Path)
    ap.add_argument('c', type=Path)
    a = ap.parse_args()
    try:
        errors = audit(a.foam.read_text(), a.c.read_text())
    except (OSError, ValueError) as e:
        errors = [str(e)]
    print('B41.6a runtime no-gets: '+json.dumps(dict(
        passed=0 if errors else 3, failed=len(errors), skipped=0, errors=errors)))
    return int(bool(errors))


if __name__ == '__main__':
    sys.exit(main())
