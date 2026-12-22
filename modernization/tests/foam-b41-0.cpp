// B41.0: logical Bool identity, native storage and small-Bits metadata.
#include "axltop.h"
#include "foamop.h"
#include "foam_c.h"
#include <cstdio>
#include <cstdlib>

static unsigned checks;
#define CHECK(x) do { if (!(x)) { std::fprintf(stderr, "B41.0: %s\n", #x); return 1; } ++checks; } while (0)

int main()
{
    osInit(); dbInit(); sxiInit(); foamInit();
    FoamScalarType logical{};
    CHECK(foamScalarFromName("Bool", logical));
    FoamScalarInfo info{};
    CHECK(foamScalarInfo(logical, info));
    CHECK(info.name == "Bool" && info.carrier == FOAM_Bool && info.width == 0);
    CHECK(foamScalarInfo(logical,info,sizeof(FiWord)*CHAR_BIT) && info.width==sizeof(FiWord)*CHAR_BIT);
    CHECK(info.kind == FoamScalarKind::Bool && foamScalarUsesWord(logical));
    CHECK(logical.code == 62); // Appended description; existing encodings frozen.
    CHECK(sizeof(FiBool) == sizeof(FiWord) && alignof(FiBool) == alignof(FiWord));
    CHECK(sizeof(FiBits1) == 1 && sizeof(FiBits2) == 1 && sizeof(FiBits4) == 1);
    CHECK(FOAM_Bool != FOAM_Bits1 && foamFixedBitWidth(FOAM_Bool) == 0);
    for (auto name : {"Word"}) {
        CHECK(foamScalarFromName(name, logical) && foamScalarUsesWord(logical));
    }
    for (auto name : {"Bits8", "Bits16", "Bits32", "Bits64", "Bits128", "Int64", "Nat64", "Flo64"}) {
        CHECK(foamScalarFromName(name, logical) && !foamScalarUsesWord(logical));
    }
    for (int value : {0, 1}) {
        Foam f=foamNewBool(value); bool truth=!value;
        CHECK(foamBoolConstantValue(f,truth) && truth==bool(value));
        Buffer b=Buffer::create(); foamToBuffer(b,f); b.start();
        Foam copy=foamFrBuffer(b);
        CHECK(foamTag(copy)==FOAM_Bool && foamBoolConstantValue(copy,truth) && truth==bool(value));
        foamFree(copy); foamFree(f); b.free();
    }
    for (Foam f : {foamNewBool(2), foamNew(FOAM_Bits1,1,1),
                   foamNewCast(FOAM_Bool,foamNew(FOAM_Bits1,1,1))}) {
        bool unchanged=false;
        CHECK(!foamBoolConstantValue(f,unchanged) && !unchanged);
        foamFree(f);
    }
    for (unsigned width : {1u, 2u, 4u}) {
        CHECK(foamScalarFromName("Bits" + std::to_string(width), logical));
        CHECK(foamScalarInfo(logical, info) && info.width == width);
        CHECK(info.carrier != FOAM_Bool && info.carrier != FOAM_Word);
        CHECK(!foamScalarUsesWord(logical));
        Foam f = foamNew(info.carrier, 1, 255);
        CHECK(foamArgv(f)[0].data == (1 << width) - 1);
        Buffer b=Buffer::create(); foamToBuffer(b,f); b.start();
        Foam copy=foamFrBuffer(b);
        CHECK(foamTag(copy)==info.carrier && foamEqual(copy,f));
        foamFree(copy); b.free();
        foamFree(f);
        FoamOp unsupported{};
        CHECK(!foamOpFromName("Bits"+std::to_string(width)+"_Add",unsupported));
        CHECK(!foamOpFromName("Int"+std::to_string(width)+"_Add",unsupported));
        for (const char *suffix : {"Not", "And", "Or", "Xor", "AndNot", "OrNot",
                                  "Nand", "Nor", "Xnor", "ShL", "ShR", "RotL", "RotR",
                                  "EQ", "NE", "Zero", "Ones", "Compress", "Expand", "Reverse1"}) {
            FoamOp op{}; FoamOpInfo operation{};
            CHECK(foamOpFromName("Bits" + std::to_string(width) + "_" + suffix, op));
            CHECK(foamOpInfo(op, operation));
            for (auto backend : {FoamOpBackend::C99, FoamOpBackend::Interpreter,
                                 FoamOpBackend::CommonLisp, FoamOpBackend::Scheme})
                CHECK(operation.support(backend) == FoamOpSupport::Implemented);
            CHECK(operation.result(0).type ==
                  ((std::string(suffix) == "EQ" || std::string(suffix) == "NE") ? FOAM_Bits1 : info.carrier));
        }
    }
    FoamOp invalid{}; FoamOpInfo rejected{};
    CHECK(!foamOpFromName("Int8_Add",invalid));
    CHECK(foamOpEncode(2,3,0,0,invalid) && invalid==0x1300);
    CHECK(!foamOpInfo(invalid,rejected));
    for (unsigned id = 0; id < 7; ++id) {
        FoamOpInfo op{};
        CHECK(foamOpInfo(id, op) && op.result(0).type == FOAM_Bool);
        CHECK(op.result(0).scalar.code != 0);
        for (unsigned i = 0; i < op.argumentCount(); ++i)
            CHECK(op.argument(i).type == FOAM_Bool && op.argument(i).scalar.code != 0);
    }
    for (unsigned id=0; id<313; ++id) {
        FoamOpInfo op{}; CHECK(foamOpInfo(id,op));
        for (unsigned i=0;i<op.argumentCount();++i) {
            auto s=op.argument(i);
            if (s.type==FOAM_Bool) CHECK(s.scalar.code==foamScalarBoolType.code);
        }
        for (unsigned i=0;i<op.resultCount();++i) {
            auto s=op.result(i);
            if (s.type==FOAM_Bool) CHECK(s.scalar.code==foamScalarBoolType.code);
        }
    }
    std::printf("%u\n", checks);
}
