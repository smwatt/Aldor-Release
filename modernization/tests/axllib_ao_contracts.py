# axllib_ao_contracts.py: Actual AxlLib compilation directives and lossless
# FOAM structure inspection.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Actual AxlLib compilation directives and lossless FOAM structure inspection."""
import collections
import hashlib
import re
import shlex
import zlib

PROFILES = {
    'modern': ['-Qscalar-emit', '-Qcfold-new', '-Qpeep-new'],
    'historical': ['-Qno-scalar-emit', '-Qno-cfold-new', '-Qno-peep-new'],
}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def metadata_variant(data, old, new):
    """Change only the current AO29 library ID and its CRC, for a negative test."""
    assert data[:12] == b'ALDOAO\x02\0\x12\x01\x1d\0'
    assert len(old) == len(new)
    changed = bytearray(data)
    for index in range(int.from_bytes(data[14:16], 'little')):
        entry = 24+32*index
        if data[entry] != 14:  # LIB_Id
            continue
        assert data[entry+1] == 0  # small, uncompressed ID section
        start = 8+int.from_bytes(data[entry+4:entry+12], 'little')
        size = int.from_bytes(data[entry+12:entry+20], 'little')
        payload = data[start:start+size]
        assert payload.count(old) == 1
        payload = payload.replace(old, new)
        changed[start:start+size] = payload
        changed[entry+28:entry+32] = zlib.crc32(payload).to_bytes(4, 'little')
        return bytes(changed)
    raise ValueError('AO has no library ID section')


def census(src):
    tests = src/'lib/axllib/test'
    classes = {name: shlex.split(body, comments=True) for name, body in
               re.findall(r'^(\w+)=\((.*?)^\)', (tests/'build.sh').read_text(), re.M | re.S)}
    rows = []
    for source in sorted(tests.glob('*.as')):
        text = source.read_bytes().decode('utf8', 'replace')
        for number, line in enumerate(text.splitlines(), 1):
            if re.match(r'^-->\s+testcomp\b', line):
                rows.append(dict(source=source.name, line=number, directive=line,
                    options=shlex.split(line.split('testcomp', 1)[1]),
                    classes=[name for name, members in classes.items() if source.name in members],
                    active=source.name in classes['CompOk'], source_sha256=digest(source)))
    return classes, rows


def parse_foam(text):
    # Keep every atom, string and ordered operand. This is not a golden
    # normalizer: the result is used only for independently checked structure.
    tokens = re.findall(r';[^\n]*|"(?:\\.|[^"\\])*"|[()]|[^\s();]+', text)
    stack, root = [], None
    for token in tokens:
        if token.startswith(';'):
            continue
        if token == '(':
            node = []
            if stack:
                stack[-1].append(node)
            else:
                if root is not None:
                    raise ValueError('multiple FOAM roots')
                root = node
            stack.append(node)
        elif token == ')':
            if not stack:
                raise ValueError('unmatched FOAM close')
            stack.pop()
        else:
            if not stack:
                raise ValueError('atom outside FOAM root')
            stack[-1].append(token)
    if stack or not root or root[0] != 'Unit':
        raise ValueError('invalid FOAM unit')
    return root


def structure(text):
    tree = parse_foam(text)
    tags, builtins, carriers, result_counts = (collections.Counter() for _ in range(4))
    def walk(node):
        if not isinstance(node, list) or not node:
            return
        tag = node[0]
        if not isinstance(tag, str):
            raise ValueError('non-atomic FOAM tag')
        tags[tag] += 1
        if tag == 'BCall':
            builtins[node[1]] += 1
        if tag in ('Decl', 'GDecl'):
            carriers[node[1]] += 1
        if tag == 'Values':
            result_counts[str(len(node)-1)] += 1
        for child in node[1:]:
            walk(child)
    walk(tree)
    return dict(tags=dict(tags), builtins=dict(builtins), carriers=dict(carriers),
                explicit_values_counts=dict(result_counts))
