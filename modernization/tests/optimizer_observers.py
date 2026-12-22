# optimizer_observers.py: Independent expected FOAM observer policy, shared
# by existing probe drivers.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Independent expected FOAM observer policy, shared by existing probe drivers.

This is an acceptance contract, not a projection of the compiler flags under
measurement. An observer means the pass was invoked, not that it transformed
this witness. GenC memory scheduling and counted-loop expansion do not have
these observer hooks. Their effects have dedicated generated-code gates.
"""
_LEVEL_0=frozenset({'patch'})
_LEVEL_1=frozenset({'deadv','cfold','hfold','cprop','peep','patch','selftail'})
_LEVEL_2=frozenset({'deadv','inline','cfold','hfold','cprop','peep','retype',
                    'cse','deada','rrfmt','emerg','env','jflow','patch','summary','selftail'})
_LEVEL_3=_LEVEL_2|{'native-chain'}


def enabled_passes(level):
    return (_LEVEL_0,_LEVEL_1,_LEVEL_2,_LEVEL_3)[min(level,3)]
