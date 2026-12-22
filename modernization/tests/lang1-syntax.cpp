// Syntax provenance is separate from the ordinary application selected later.
#include "axltop.h"
#include "abnorm.h"
#include "parseby.h"
#include <cstdio>
#include <cstdlib>
#include <cstring>

static unsigned checks;
static void check(bool ok, const char *what)
{
        if (!ok) { std::fprintf(stderr, "FAIL %s\n", what); std::exit(1); }
        ++checks;
}
static AbSyn id(const char *s) { return abNewId(SrcPos::none, Symbol::intern(s)); }
static AbSyn infix(AbSyn a, AbSyn b)
{
        return abNewInfix(SrcPos::none, id("+"), a, b);
}
int main()
{
        osInit(); dbInit(); sxiInit(); ssymInit(); keyInit();
        AbSyn source = infix(infix(id("a"), id("b")), id("c"));
        AbSyn candidate = abNaryApplication(source);
        check(candidate && abApplyArgc(candidate) == 3, "three immediate operands");
        check(abApplyArg(source, 0)->abHdr.infixInterior, "whole-chain fallback");
        check(!abNaryApplication(abApplyArg(source, 0)), "no shorter alternative");
        AbSyn copy = abCopy(source);
        check(copy->abHdr.infix, "copy retains infix provenance");
        check(abNaryApplication(copy) != NULL, "copied chain remains eligible");
        AbSyn grouped = infix(abNewParen(SrcPos::none, infix(id("a"), id("b"))), id("c"));
        check(!abNaryApplication(grouped), "grouping boundary");
        AbSyn prefix = abNewApply2(SrcPos::none, id("+"), id("a"), id("b"));
        check(!abNaryApplication(infix(prefix, id("c"))), "prefix boundary");
        check(!abEqual(prefix, infix(id("a"), id("b"))), "structural provenance differs");
        check(abHash(prefix) != abHash(infix(id("a"), id("b"))), "structural provenance hash");
        Buffer buffer = Buffer::create();
        abToBuffer(buffer, source); buffer.start();
        AbSyn restored = abFrBuffer(buffer);
        check(abIsApply(restored) && restored->abHdr.infix, "macro AO provenance");
        check(abNaryApplication(restored) && abApplyArgc(abNaryApplication(restored)) == 3,
              "macro AO n-ary eligibility");
        buffer.free();
        buffer = Buffer::create(); abToBuffer(buffer, prefix); buffer.start();
        restored = abFrBuffer(buffer);
        check(!restored->abHdr.infix && !abNaryApplication(restored), "ordinary old Apply remains prefix");
        buffer.free();
        restored = abFrSExpr(abToSExpr(source));
        check(restored->abHdr.infix && abApplyArgc(abNaryApplication(restored)) == 3,
              "executable AP provenance");
        check(!abEqualModDeclares(source, infix(abNewParen(SrcPos::none,
            infix(id("a"), id("b"))), id("c"))), "pending same-infix boundary");
        check(abEqualModDeclares(abNewInfix(SrcPos::none, id("->"), id("A"), id("B")),
            abNewApply2(SrcPos::none, id("->"), id("A"), id("B"))),
            "mapping syntax has no n-ary provenance distinction");
        MutString pretty = abPretty(prefix);
        check(std::strstr(pretty, "(+)") != NULL, "prefix pretty-print remains prefix");
        strFree(pretty);
        AbSyn pairs = parseMakeTypedPairs(SrcPos::none,
            abNewComma2(SrcPos::none, id("x"), id("y")));
        check(abHasTag(pairs, AB_Paren), "typed delimiter nesting boundary");
        AbSyn comma = pairs->abParen.expr;
        check(abArgc(comma) == 2, "two immediate pair components");
        check(abHasTag(abArgv(comma)[0], AB_TypedPair) &&
              abHasTag(abArgv(comma)[1], AB_TypedPair), "unconditional wrapping");
        AbSyn selected = id("chosen");
        abSetState(selected, AB_State_HasUnique); abTUnique(selected) = nullptr;
        abElaborate(source, selected);
        check(abArgc(source) == 1 && abArgv(source)[0] == selected, "selected expression retained");
        check(!abArgv(source)[1] && !abArgv(source)[2], "inactive managed slots cleared");
        check(!abElaboration(source), "losing alternatives detached");
        check(abNeedsExtendedSyntaxReader(abNewApply1(SrcPos::none,
            id("TypeOf"), id("x"))), "unnormalized TypeOf macro reader floor");
        check(!abNeedsExtendedSyntaxReader(prefix), "ordinary prefix needs no extended reader");
        AbSyn query = parseMakeJuxtapose(id("TypeOf"), abNewParen(SrcPos::none,
            abNewComma2(SrcPos::none, id("x"), id("y"))));
        check(abApplyArgc(query) == 1 && abHasTag(abApplyArg(query, 0), AB_Paren),
              "TypeOf preserves its comma-valued operand boundary");
        // Execute the actual pretty-printed spellings through the source
        // parser in the existing runner, rather than only comparing text.
        FILE *roundtrip = std::fopen("pretty-roundtrip.as", "w");
        check(roundtrip != nullptr, "pretty roundtrip output");
        std::fputs("#include \"axllib\"\n#include \"lang1-verify.as\"\nimport from SingleInteger;\n"
            "a: SingleInteger == 1; b: SingleInteger == 2; c: SingleInteger == 3;\n"
            "+(a: SingleInteger,b: SingleInteger,c: SingleInteger): SingleInteger == ((100*a)+(10*b))+c;\n"
            "pair(T: Type,x: T): T == x;\n", roundtrip);
        std::fprintf(roundtrip, "lang1Verify(%s = 123);\n", abPretty(infix(infix(id("a"), id("b")), id("c"))));
        std::fprintf(roundtrip, "lang1Verify(%s = 6);\n", abPretty(infix(abNewParen(SrcPos::none,
            infix(id("a"), id("b"))), id("c"))));
        std::fprintf(roundtrip, "lang1Verify(%s = 6);\n", abPretty(abNewApply2(SrcPos::none,
            id("+"), prefix, id("c"))));
        std::fprintf(roundtrip, "T == %s; v: T := 42; lang1Verify(v = 42);\n",
            abPretty(abNew(AB_TypeOf, SrcPos::none, 1, id("a"))));
        std::fprintf(roundtrip, "w: SingleInteger := %s; lang1Verify(w = 1);\n",
            abPretty(abNew(AB_TypedPair, SrcPos::none, 2, id("pair"), id("a"))));
        std::fputs("lang1Report(5);\n", roundtrip);
        check(std::fclose(roundtrip) == 0, "pretty roundtrip written");
        std::printf("LANG1 SYNTAX PASS=%u FAIL=0 SKIP=0\n", checks);
}
