// B41.0a: target-width metadata models, not executable 16/32-bit Aldor ports.
#include "foamop.h"
#include <cstdio>

static unsigned checks;
#define CHECK(x) do { if (!(x)) { std::fprintf(stderr,"B41.0a: %s\n",#x); return 1; } ++checks; } while (0)

int main()
{
    for (unsigned target : {0u,16u,32u,64u}) {
        for (auto tag : {FOAM_Word,FOAM_Bool}) {
            CHECK(foamIsWordRepresentation(tag));
            CHECK(foamRepresentationWidth(tag,{target})==target);
        }
        for (auto name : {"Word","Bool"}) {
            FoamScalarType type{}; FoamScalarInfo info{};
            CHECK(foamScalarFromName(name,type));
            CHECK(foamScalarInfo(type,info,target) && info.width==target);
            CHECK(foamScalarUsesWord(type));
            CHECK(info.carrier==(info.kind==FoamScalarKind::Bool ? FOAM_Bool : FOAM_Word));
        }
        for (unsigned width : {1u,2u,4u,8u,16u,32u,64u,128u}) {
            FoamScalarType type{}; FoamScalarInfo info{};
            CHECK(foamScalarFromName("Bits"+std::to_string(width),type));
            CHECK(foamScalarInfo(type,info,target) && info.width==width);
            CHECK(foamIntrinsicWidth(info.carrier)==width);
            CHECK(!foamScalarUsesWord(type) && !foamIsWordRepresentation(info.carrier));
        }
    }
    unsigned descriptions=0;
    for (unsigned code=0;code<=UINT16_MAX;++code) {
        FoamScalarInfo plain{};
        if (!foamScalarInfo({std::uint16_t(code)},plain)) continue;
        ++descriptions;
        FoamScalarType decoded{};
        CHECK(foamScalarFromName(plain.name,decoded) && decoded.code==code);
        for (unsigned target : {16u,32u,64u}) {
            FoamScalarInfo configured{};
            CHECK(foamScalarInfo(decoded,configured,target));
            CHECK(configured.carrier==plain.carrier && configured.kind==plain.kind);
            CHECK(configured.width==(foamScalarUsesWord(decoded) ? target : plain.width));
        }
    }
    CHECK(descriptions==31);
    FoamScalarType type{}; FoamScalarInfo info{};
    CHECK(foamScalarFromName("Word",type) && type.code==0x36);
    CHECK(foamScalarInfo(type,info) && info.width==0 && info.carrier==FOAM_Word);
    CHECK(foamScalarFromName("Bool",type) && type.code==0x3e);
    CHECK(foamScalarInfo(type,info) && info.width==0 && info.carrier==FOAM_Bool);
    CHECK(!foamScalarFromName("Word16",type));
    CHECK(!foamScalarFromName("Word32",type));
    CHECK(!foamScalarFromName("Word64",type));
    CHECK(!foamScalarFromName("Bool64",type));
    CHECK(foamRepresentationWidth(FOAM_SInt,{64})==0);
    CHECK(foamRepresentationWidth(FOAM_SInt,{64,32})==32);
    CHECK(foamIntrinsicWidth(FOAM_SFlo)==32);
    CHECK(foamIntrinsicWidth(FOAM_DFlo)==64);
    CHECK(foamIntrinsicWidth(FOAM_HInt)==16);
    CHECK(foamIntrinsicWidth(FOAM_Char)==8);
    // Equal extents do not merge tagged/reference carriers with numerical bits.
    CHECK(FOAM_Box!=FOAM_Bits64 && !foamScalarFromName("Box",type));
    for (auto name : {"Box","Pair"}) CHECK(foamMachineCarrier(name,64)==FOAM_Box);
    CHECK(foamMachineCarrier("Rec",64)==FOAM_Rec);
    CHECK(foamMachineCarrier("Arr",64)==FOAM_Arr);
    CHECK(foamMachineCarrier("Het",64)==FOAM_RRec);
    CHECK(foamMachineCarrier("Gar",64)==FOAM_TR);
    for (auto tag : {FOAM_Rec,FOAM_Arr,FOAM_RRec,FOAM_TR,FOAM_Clos,FOAM_Env,FOAM_Ptr,FOAM_Prog}) {
        CHECK(tag!=FOAM_Box && tag!=FOAM_Word);
        CHECK(foamIsReferenceCarrier(tag));
        CHECK(foamRepresentationWidth(tag,{64})==0); // Not numerical scalar metadata.
    }
    CHECK(foamIsReferenceCarrier(FOAM_Nil) && foamIsReferenceCarrier(FOAM_BInt));
    CHECK(!foamIsReferenceCarrier(FOAM_Box) && !foamIsReferenceCarrier(FOAM_Bits64));
    // Independent word, pointer and Box dimensions; no target/host conflation.
    for (unsigned word : {16u,32u,64u,128u})
      for (unsigned pointer : {32u,64u,128u})
        for (unsigned box : {0u,32u,64u,128u}) {
            aldor::scalar::Target model{word,32,false,64,pointer,box};
            CHECK(foamRepresentationWidth(FOAM_Word,model)==word);
            CHECK(foamRepresentationWidth(FOAM_Box,model)==box);
            CHECK(foamRepresentationWidth(FOAM_Ptr,model)==pointer);
            CHECK(foamRepresentationWidth(FOAM_SInt,model)==32);
        }
    CHECK(!foamIsWordRepresentation(FOAM_Box));
    CHECK(!foamIntrinsicWidth(FOAM_Box) && !foamIntrinsicWidth(FOAM_Word));
    CHECK(!foamFixedBitWidth(FOAM_Box) && !foamIsFixedBitType(FOAM_Box));
    CHECK(!foamIsPointerFreeRepresentation(FOAM_Box));
    CHECK(!foamIsPointerFreeRepresentation(FOAM_Word));
    CHECK(foamRepresentationWidth(FOAM_Bits1,{64})==BYTE_BITS);
    const FoamTag bits[]={FOAM_Bits1,FOAM_Bits2,FOAM_Bits4,FOAM_Bits8,FOAM_Bits16,FOAM_Bits32,FOAM_Bits64,FOAM_Bits128};
    const FoamTag integers[]={FOAM_Int8,FOAM_Int16,FOAM_Int32,FOAM_Int64,FOAM_Int128};
    for(int tag=0;tag<FOAM_TAG_LIMIT;++tag) {
        bool isBits=false,isInteger=false,scalar=false;
        for(auto t:bits)if(t==tag)isBits=true;
        for(auto t:integers)if(t==tag)isInteger=true;
        for(auto t:{FOAM_Bool,FOAM_Byte,FOAM_Char,FOAM_HInt,FOAM_SInt,FOAM_SFlo,FOAM_DFlo})if(t==tag)scalar=true;
        CHECK(foamIsBitsType(tag)==isBits);
        CHECK(foamIsFixedIntegerType(tag)==isInteger);
        CHECK(foamIsFixedBitType(tag)==(isBits||isInteger));
        CHECK(foamIsPointerFreeRepresentation(tag)==(isBits||isInteger||scalar));
    }
    std::printf("%u\n",checks);
}
