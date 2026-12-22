/* Semantic condition atoms preserve meanings independently of source spelling.
 * Copyright (C) 2026 Stephen M. Watt. See legal/LICENSE. */
#include "axltop.h"
#include <cstdio>

static unsigned passed;
static unsigned failed;

static void
check(bool result, const char *name)
{
        if (result)
                ++passed;
        else {
                ++failed;
                std::fprintf(stderr, "FAIL %s\n", name);
        }
}

static AbSyn
meaning(Syme syme)
{
        AbSyn value = abNewId(SrcPos::none, symeId(syme));

        abSetState(value, AB_State_HasUnique);
        abTUnique(value) = tfUnknown;
        abSetSyme(value, syme);
        return value;
}

static AbSyn
application(Syme operation, Syme argument, bool infix)
{
        AbSyn result = abNewApply2(SrcPos::none, meaning(operation),
                                   meaning(argument), meaning(argument));

        abSetState(result, AB_State_HasUnique);
        abTUnique(result) = tfUnknown;
        result->abHdr.infix = infix;
        return result;
}

int
main()
{
        osInit();
        dbInit();
        sxiInit();
        ssymInit();
        keyInit();
        tfInit();
        ablogInit();

        Syme operation = symeNewBuiltin(Symbol::intern("selected"),
                                        tfUnknown, nullptr, 1);
        Syme other = symeNewBuiltin(Symbol::intern("selected"),
                                    tfUnknown, nullptr, 2);
        Syme argument = symeNewParam(Symbol::intern("argument"),
                                     tfUnknown, nullptr);
        AbSyn prefix = application(operation, argument, false);
        AbSyn infix = application(operation, argument, true);
        AbSyn distinct = application(other, argument, false);
        AbLogic atom = ablogFrSefo(prefix);

        check(!abEqual(prefix, infix), "syntactic infix remains distinct");
        check(abHash(prefix) != abHash(infix), "syntactic hash remains distinct");
        check(sefoEqual(prefix, infix), "same selected semantic application");
        check(!sefoEqual(prefix, distinct), "different selected meaning");

        AbSyn unknownA = abNewId(SrcPos::none, Symbol::intern("unselectedA"));
        AbSyn unknownB = abNewId(SrcPos::none, Symbol::intern("unselectedB"));
        AbLogic unknownAtomA = ablogFrSefo(unknownA);
        AbLogic unknownAtomB = ablogFrSefo(unknownB);

        check(!sefoEqualCondition(unknownA, unknownB),
              "unselected names are not semantic meanings");
        check(!ablogEqual(unknownAtomA, unknownAtomB),
              "different unselected names have distinct atoms");
        check(!ablogImplies(unknownAtomA, unknownAtomB),
              "no implication between unselected names");
        ablogFree(unknownAtomA);
        ablogFree(unknownAtomB);
        AbSyn unknownQualifiedA = abNewQualify(SrcPos::none,
            abNewId(SrcPos::none, Symbol::intern("unselected")),
            abNewId(SrcPos::none, Symbol::intern("ProviderA")));
        AbSyn unknownQualifiedB = abNewQualify(SrcPos::none,
            abNewId(SrcPos::none, Symbol::intern("unselected")),
            abNewId(SrcPos::none, Symbol::intern("ProviderB")));
        check(!sefoEqualCondition(unknownQualifiedA, unknownQualifiedB),
              "unselected qualification retains its provider");
        unknownAtomA = ablogFrSefo(unknownQualifiedA);
        unknownAtomB = ablogFrSefo(unknownQualifiedB);
        check(!ablogEqual(unknownAtomA, unknownAtomB),
              "unselected providers have distinct atoms");
        ablogFree(unknownAtomA);
        ablogFree(unknownAtomB);

        AbSyn equivalent[] = {
                infix,
                sefoCopy(prefix),
                abNewParen(SrcPos::none, sefoCopy(prefix)),
                abNewPretendTo(SrcPos::none, sefoCopy(prefix),
                              meaning(argument)),
                abNewRestrictTo(SrcPos::none, sefoCopy(prefix),
                               meaning(argument)),
                abNewQualify(SrcPos::none, sefoCopy(prefix),
                             meaning(argument)),
                abNewDeclare(SrcPos::none, meaning(argument),
                             sefoCopy(prefix))
        };
        for (AbSyn value : equivalent) {
                check(sefoEqual(prefix, value), "normalizer equivalence");
                AbLogic same = ablogFrSefo(value);
                check(ablogEqual(atom, same), "one atom for semantic equality");
                check(ablogImplies(atom, same), "forward implication");
                check(ablogImplies(same, atom), "reverse implication");
                ablogFree(same);
        }

        AbLogic another = ablogFrSefo(distinct);
        AbLogic negated = ablogNot(ablogCopy(atom));
        AbLogic both = ablogAnd(ablogCopy(atom), ablogCopy(another));
        AbLogic either = ablogOr(ablogCopy(atom), ablogCopy(another));
        AbLogic contradiction = ablogAnd(ablogCopy(atom),
                                         ablogCopy(negated));
        AbLogic nested = ablogAnd(ablogCopy(either),
                                  ablogNot(ablogCopy(another)));

        check(!ablogEqual(atom, another), "selected meanings do not merge");
        check(!ablogImplies(atom, another), "no forward binding implication");
        check(!ablogImplies(another, atom), "no reverse binding implication");
        check(!ablogImplies(atom, negated), "positive does not imply negative");
        check(ablogIsFalse(contradiction), "contradiction remains false");
        check(ablogImplies(both, atom), "conjunction branch");
        check(ablogImplies(atom, either), "disjunction branch");
        check(ablogImplies(nested, atom), "nested logic branch");

        Syme conditional = symeNewExport(Symbol::intern("conditional"),
                                         tfUnknown, nullptr);
        AbSyn conjunction = abNewEmpty(AB_And, 2);

        abArgv(conjunction)[0] = sefoCopy(prefix);
        abArgv(conjunction)[1] = sefoCopy(distinct);
        symeAddCondition(conditional, conjunction, true);
        check(listLength<Sefo>(symeCondition(conditional)) == 2,
              "all conjunction requirements are retained");
        check(!ablogIsListImplied(atom, symeCondition(conditional)),
              "one conjunct cannot supply both requirements");
        check(ablogIsListImplied(both, symeCondition(conditional)),
              "both conjuncts supply the requirements");

        struct stabLevel outer = {}, inner = {};
        Syme outside = symeNewParam(Symbol::intern("shadowed"),
                                    tfUnknown, &outer);
        Syme inside = symeNewParam(Symbol::intern("shadowed"),
                                   tfUnknown, &inner);
        AbSyn outsideTest = application(operation, outside, false);
        AbSyn insideTest = application(operation, inside, true);
        AbLogic outsideAtom = ablogFrSefo(outsideTest);
        AbLogic insideAtom = ablogFrSefo(insideTest);

        check(!sefoEqualCondition(outsideTest, insideTest),
              "shadowed parameters retain binding scopes");
        check(!ablogEqual(outsideAtom, insideAtom),
              "shadowed parameters have distinct atoms");
        check(!ablogImplies(outsideAtom, insideAtom),
              "no implication between shadowed bindings");
        ablogFree(outsideAtom);
        ablogFree(insideAtom);

        ablogFree(nested);
        ablogFree(contradiction);
        ablogFree(either);
        ablogFree(both);
        ablogFree(negated);
        ablogFree(another);
        ablogFree(atom);
        ablogFini();
        ablogInit();
        atom = ablogFrSefo(prefix);
        check(ablogEqual(atom, ablogFrSefo(sefoCopy(prefix))),
              "fresh atom table after finalization");
        ablogFree(atom);
        ablogFini();
        std::printf("Conditional atoms: PASS=%u FAIL=%u SKIP=0\n",
                    passed, failed);
        return failed != 0;
}
