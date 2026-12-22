# pgc1_observer.py: Private Store-copy instrumentation; production source
# and policy stay intact.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Private Store-copy instrumentation; production source and policy stay intact.

The existing Darwin fixture uses the same exact-marker observation technique.
This module is also used to prepare the bounded PGC1 counter/shadow products.
"""
from pathlib import Path


def once(text, before, after):
    if text.count(before) != 1:
        raise ValueError('PGC1 observation marker changed: ' + before[:100])
    return text.replace(before, after, 1)


def observed_store(text):
    legacy = 'stoGcMarkBaseRange(void **lo' not in text
    marker = 'local void\nstoGcMarkAndSweep(void)'
    text = once(text, marker, '#include "pgc1-shadow.inc"\n\n' + marker)
    text = once(text, '        setjmp(jb);',
                '        pgc1Begin(jb, sizeof(jb));\n        setjmp(jb);')
    text = once(text, '        nm = stoGcMark();', '''        nm = stoGcMark();
        pgc1.stats.rootEntryCpu += pgc1Seconds(pgc1.started, pgc1.rootDone);
        pgc1.stats.deferredMarkCpu += pgc1Seconds(pgc1.rootDone, clock());
        pgc1Shadow();
        pgc1.markDone = clock();''')
    text = once(text, '        ns = stoGcSweep();', '''        ns = stoGcSweep();
        pgc1.sweepDone = clock();
        pgc1.stats.sweepCpu += pgc1Seconds(pgc1.markDone, pgc1.sweepDone);''')
    text = once(text, '        stoGcWrapUp();', '''        stoGcWrapUp();
        pgc1.stats.wrapCpu += pgc1Seconds(pgc1.sweepDone, clock());''')
    start = text.index('local int\nstoGcMark(void)')
    stop = text.index('local int\nstoGcMarkRangeOuter(', start)
    body = text[start:stop]
    if 'switch ((*mm)->use)' in body:
        body = once(body, '                switch ((*mm)->use)',
                    '                pgc1.native = (*mm)->use == OSMEM_STACK;\n'
                    '                switch ((*mm)->use)')
    else:
        body = once(body, '        for (; (*mm)->use != OSMEM_END; ++mm)',
                    '        pgc1.native = true;\n        for (; (*mm)->use != OSMEM_END; ++mm)')
    body = once(body, '        /* Scan additional marked root sets.  */',
                '        pgc1.native = false;\n        /* Scan additional marked root sets.  */')
    body = once(body, '        n += stoGcWorkDrain();',
                '        pgc1.rootDone = clock();\n        n += stoGcWorkDrain();')
    text = text[:start] + body + text[stop:]
    start = text.index('local int\nstoGcMarkRangeOuter(')
    stop = text.index('\nextern "C++"', start) if legacy else text.index('/* Direct application-base recognition.', start)
    body = text[start:stop]
    body = once(body, '        void *upper = limit;', '''        void *upper = limit;
        void *privateBase=(void *)&pgc1;
        void *privateEnd=(char *)&pgc1+sizeof(pgc1);
        if (ptrLT(base,privateEnd) && ptrLT(privateBase,upper)) {
            if (!ptrLT(base,privateBase)) {base=privateEnd;continue;}
            upper=privateBase;
        }''')
    marker = '        n += stoGcMarkRange((void **)newBase, (void **)newLimit, check);' if legacy else '        n += baseOnly ? stoGcMarkBaseRange((void **)newBase, (void **)newLimit)'
    body = once(body, marker,
                '        pgc1Capture((void **)newBase,(void **)newLimit,' +
                ('false' if legacy else 'baseOnly') + ');\n' + marker)
    text = text[:start] + body + text[stop:]
    if legacy:
        text = once(text, '                word=(uintptr_t)*pp;',
                    '                ++pgc1.stats.words1;\n                word=(uintptr_t)*pp;')
        text = once(text, '++pp;word=decoded;p=(void *)decoded;goto ValidateCandidate;',
                    '++pgc1.stats.words1;++pp;word=decoded;p=(void *)decoded;goto ValidateCandidate;')
        text = once(text, '                        if (skip==16) { pp+=15; continue; }',
                    '                        pgc1.stats.words1+=skip==16?15:skip;\n'
                    '                        if (skip==16) { pp+=15; continue; }')
        text = once(text, 'ValidateCandidate:', 'ValidateCandidate:\n                ++pgc1.stats.containingProbes;')
        marker = '''                n++;

                /* Check that this contains pointers.'''
        text = once(text, marker, '''                n++;
                ++pgc1.stats.markedObjects;
                pgc1.stats.markedBytes+=(uintptr_t)phi-(uintptr_t)plo;
                if(QmIsPtrFree(qmtag)) {
                    ++pgc1.stats.scalarObjects;
                    pgc1.stats.scalarBytes+=(uintptr_t)phi-(uintptr_t)plo;
                }

                /* Check that this contains pointers.''')
    else:
        text = once(text, 'stoGcBase(uintptr_t p, Section **ps, int *pq)\n{',
                    'stoGcBase(uintptr_t p, Section **ps, int *pq)\n{\n        ++pgc1.stats.baseProbes;')
        text = once(text, 'stoGcContaining(uintptr_t p, Section **ps, int *pq, uintptr_t *end)\n{',
                    'stoGcContaining(uintptr_t p, Section **ps, int *pq, uintptr_t *end)\n{\n        ++pgc1.stats.containingProbes;')
        text = once(text, 'stoGcContaining(word - 1, &s, &q, &allocationEnd)',
                    '(++pgc1.stats.endpointProbes,stoGcContaining(word - 1, &s, &q, &allocationEnd))')
        marker = '        if (QmIsPtrFree(info)) return 1;'
        text = once(text, marker, '''        ++pgc1.stats.markedObjects;
        pgc1.stats.markedBytes+=bytes;
        if (QmIsPtrFree(info)) {
                ++pgc1.stats.scalarObjects;pgc1.stats.scalarBytes+=bytes;
                return 1;
        }''')
        for name, end, field in [('stoGcMarkBaseRange(void **lo, void **hi)\n{',
                                  'local int\nstoGcMarkRootAllocation', 'words2'),
                                 ('stoGcMarkRange(void **lo, void **hi, int check)\n{',
                                  '/*\n * Trace a marked object.', 'words1')]:
            a = text.index(name); z = text.index(end, a)
            part = text[a:z]
            part = once(part, '                uintptr_t word;',
                        '                ++pgc1.stats.' + field + ';\n                uintptr_t word;')
            part = once(part, '                        at += skip*sizeof(void *);',
                        '                        pgc1.stats.' + field + '+=skip==16?15:skip;\n'
                        '                        at += skip*sizeof(void *);')
            text = text[:a] + part + text[z:]
        # Observe creator-tracer edges during the actual traversal; child
        # analysis never invokes arbitrary application callbacks itself.
        a = text.index('local int\nstoGcTraceMarked(void *vlo')
        z = text.index('local int\nstoGcRescanMarked(void)', a)
        part = text[a:z]
        part = once(part, '''        if (QmAldorTraced(qmtag))
                return (int)stoFiCall2(int, QmAldorTraced(qmtag), lo, hi);''',
                    '''        if (QmAldorTraced(qmtag)) {
                pgc1.tracer=(uintptr_t)lo;
                int result=(int)stoFiCall2(int,QmAldorTraced(qmtag),lo,hi);
                pgc1.tracer=0;return result;
        }''')
        part = once(part, '''        if (QmCTraced(qmtag))
                return (QmCTraced(qmtag))(lo, hi);''',
                    '''        if (QmCTraced(qmtag)) {
                pgc1.tracer=(uintptr_t)lo;
                int result=(QmCTraced(qmtag))(lo,hi);
                pgc1.tracer=0;return result;
        }''')
        text = text[:a] + part + text[z:]
        text = once(text, 'stoMarkObject(void *p)\n{',
                    'stoMarkObject(void *p)\n{\n        pgc1Edge((uintptr_t)p);')
    return text


def prepare(source, output):
    source, output = Path(source), Path(output)
    output.mkdir(parents=True, exist_ok=True)
    store = (source/'aldor/src/store.cpp').read_text()
    store = '#include "pgc1-stats.h"\n#include <sys/wait.h>\n' + store
    (output/'store.cpp').write_text(store)
    (output/'sto_btree.c0').write_text(observed_store((source/'aldor/src/sto_btree.c0').read_text()))
    return output
