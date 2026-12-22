# scalar_annotations.py: Project test operands through compiler-published
# mathematical signatures.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Project test operands through compiler-published mathematical signatures.

This contains no selector/name inventory. Both metadata probes publish the
existing foamChainBase/foamChainAnnotations relationship. Mathematical oracles see
only the base operands; generated FOAM retains every selector and its typed,
literal Single annotations. The dedicated chain gates exercise other positions,
stale requests, interleaved identities and recomputation independently.
"""

# Independent accepted-extension contract, not a count derived from the live
# implementation. Historical selector/signature checks remain in foam-scalar.cpp.
SIGNATURE_COUNTS = {0: 957 + 2 * 8, 1: 2 * 8 + 10, 2: 2 * 8 + 6}
REGISTRY_SIZE = sum(SIGNATURE_COUNTS.values())
# Historical313, four host facts, three IData operations, nine existing
# DataType transport operations and two REP1 parameters. This count claims
# registration, not execution; rep1-queries executes the target-dependent facts.
LEGACY_REGISTRY_SIZE = 313 + 4 + 3 + 9 + 2


def slots(row, field):
    value = row[field]
    if isinstance(value, list):
        return value
    types = row[field[:-1] + '_types'].split(',') if int(value) else []
    if len(types) != int(value):
        raise ValueError('incomplete signature for ' + row['name'])
    return [dict(carrier=name, width=int(name[4:]) if name.startswith('Bits')
                 else 32 if name == 'SFlo' else 64 if name == 'DFlo' else 0)
            for name in types]


def mathematical(row, catalog):
    selector = int(row['selector'])
    base = int(row['mathematical_selector'])
    count = int(row['annotation_count'])
    if base not in catalog:
        raise ValueError('missing mathematical base for ' + row['name'])
    result = catalog[base]
    arguments, original = slots(row, 'arguments'), slots(result, 'arguments')
    if (count not in (0, 1, 2) or (base == selector) != (count == 0)
            or len(arguments) != len(original) + count
            or arguments[:len(original)] != original
            or slots(row, 'results') != slots(result, 'results')):
        raise ValueError('inconsistent annotated signature for ' + row['name'])
    return result


def operands(row, base, values):
    values = list(values)
    if len(values) != len(slots(base, 'arguments')):
        raise ValueError('incomplete mathematical operands for ' + row['name'])
    # Zero is the independently specified Single position and independent ID.
    # Widths/carriers come from the signature, not the operation spelling.
    extra = slots(row, 'arguments')[len(values):]
    if any(not slot['carrier'].startswith('Bits') for slot in extra):
        raise ValueError('non-bit annotation carrier for ' + row['name'])
    return values + [0] * len(extra)


def literals(row, values, bit_literal, float_literal=None):
    signature = slots(row, 'arguments')
    if len(values) != len(signature):
        raise ValueError('argument count mismatch for ' + row['name'])
    result = []
    for slot, value in zip(signature, values):
        carrier = slot['carrier']
        if carrier.startswith('Bits'):
            if not isinstance(value, int):
                raise ValueError('noninteger bit operand for ' + row['name'])
            result.append(bit_literal(int(carrier[4:]), value))
        elif carrier in ('SFlo', 'DFlo'):
            width = 32 if carrier == 'SFlo' else 64
            result.append(float_literal(value, width) if float_literal else f'({carrier} {value})')
        elif carrier == 'SInt' and isinstance(value, int):
            result.append(f'(SInt {value})')
        else:
            raise ValueError('unhandled operand carrier ' + carrier + ' for ' + row['name'])
    return result
