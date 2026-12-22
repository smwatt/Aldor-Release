/* B41.7a: visible Box codecs and native checked arithmetic versus runtime ABI
 * and the independently exercised general numeric kernel. Generated C99. */
#include "foam_c.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static unsigned checks;
static void require(int value) {
    ++checks;
    if(!value) { fprintf(stderr,"fast-path check %u failed\n",checks);exit(1); }
}
static uint64_t state=UINT64_C(0x5a179b33e04fa921);
static uint64_t random_word(void) {
    state^=state<<13;state^=state>>7;state^=state<<17;return state;
}
static unsigned effects;
static FiBox operand(FiBox box) { ++effects;return box; }
static FiBits32 bits_operand(FiBits32 bits) { ++effects;return bits; }

static FiBox invalid_box(const char *name) {
    FoamBoxWord box;
    if(strstr(name,"upper")) {
        require(foamBoxOfIData(INT64_C(2147483648),&box)==FOAM_BOX_OK);
    } else if(strstr(name,"lower")) {
        require(foamBoxOfIData(-INT64_C(2147483649),&box)==FOAM_BOX_OK);
    } else if(strstr(name,"sdata")) {
        require(foamBoxOfSData(0,3,&box)==FOAM_BOX_OK);
    } else if(strstr(name,"rptr")||strstr(name,"mleaf")||strstr(name,"mnode")) {
        FoamBoxTag tag=strstr(name,"rptr")?FOAM_BOX_RPTR:
                       strstr(name,"mleaf")?FOAM_BOX_MLEAF:FOAM_BOX_MNODE;
        require(foamBoxOfPointer(0,tag,0,&box)==FOAM_BOX_OK);
    } else if(strstr(name,"reserved")) {
#if FOAM_BOX_REP == FOAM_BOX_LOBOX
        box=FOAM_BOX_RSVD;
#else
        box=UINT64_C(0x7ffc000000000000);
#endif
    } else if(strstr(name,"zero")) box=0;
    else require(foamBoxOfUData(1,&box)==FOAM_BOX_OK);
    require(!FI_BOX_FN_IS(Int32)(box));return box;
}

#define CHECK_BINARY(K,W,T,S) do { \
    foamc_bits128 aa=foamc_make((T)a,0),bb=foamc_make((T)b,0); \
    for(unsigned op=0;op<3;++op) { \
        T value=1;FiBits1 valid=2;foamc_arithmetic_result expected; \
        foamc_status status=op==0?foamc_integer_add(aa,bb,W,S,FOAMC_CHECKED,&expected): \
            op==1?foamc_integer_sub(aa,bb,W,S,FOAMC_CHECKED,&expected): \
                  foamc_integer_mul(aa,bb,W,S,FOAMC_CHECKED,&expected); \
        require(status==FOAMC_OK); \
        if(op==0)foamc_##K##W##_AddChk((T)a,(T)b,&value,&valid); \
        else if(op==1)foamc_##K##W##_SubChk((T)a,(T)b,&value,&valid); \
        else foamc_##K##W##_MulChk((T)a,(T)b,&value,&valid); \
        require(value==(expected.overflow?(T)0:(T)expected.value.lo)); \
        require(valid==!expected.overflow); \
        for(unsigned mode=0;mode<3;++mode) { \
            foamc_i##W##_result r=foamc_i##W##_mul((T)a,(T)b,S,(foamc_arithmetic_mode)mode); \
            require(foamc_integer_mul(aa,bb,W,S,(foamc_arithmetic_mode)mode,&expected)==FOAMC_OK); \
            require(r.overflow==expected.overflow); \
            /* Native compute returns wrapped bits for checked overflow; the \
             * public tuple adapter above returns the required zero payload. */ \
            require(r.value==(mode==FOAMC_CHECKED&&expected.overflow \
                ? (T)((uint64_t)(T)a*(T)b):(T)expected.value.lo)); \
        } \
    } \
} while(0)

int main(int argc,char **argv) {
    if(argc>1) {
        FiBox box=invalid_box(argv[1]);
        if(!strncmp(argv[1],"old",3)) (void)FI_BOX_FN_UNBOX(Int32)(box);
        else (void)fiUnboxInt32Inline(box);
        return 99;
    }
    const char *invalid[]={"tag","upper","lower","sdata","rptr","mleaf","mnode","reserved","zero"};
    for(unsigned i=0;i<sizeof(invalid)/sizeof(*invalid);++i) {
        FiBox box=invalid_box(invalid[i]);uint32_t result=37;
        effects=0;require(!fiIsBoxInt32Inline(operand(box)));require(effects==1);
        require(!foamBoxAsInt32Bits(box,&result));require(result==37);
    }
    const int64_t values[]={INT32_MIN,INT32_MIN+INT64_C(1),-1,0,1,INT32_MAX-INT64_C(1),INT32_MAX,
        INT32_MIN-INT64_C(1),INT32_MAX+INT64_C(1),-(INT64_C(1)<<47),(INT64_C(1)<<47)-1};
    for(unsigned i=0;i<sizeof(values)/sizeof(*values);++i) {
        FoamBoxWord box;int64_t x=values[i];require(foamBoxOfIData(x,&box)==FOAM_BOX_OK);
        int valid=x>=INT32_MIN&&x<=INT32_MAX;
        effects=0;require(fiIsBoxInt32Inline(operand(box))==valid);require(effects==1);
        if(valid) {
            effects=0;require(fiUnboxInt32Inline(operand(box))==(FiBits32)(uint64_t)x);require(effects==1);
            effects=0;require(fiBoxInt32Inline(bits_operand((FiBits32)(uint64_t)x))==box);require(effects==1);
        }
    }
    const uint64_t edge[]={0,1,2,UINT64_C(0x7fff),UINT64_C(0x8000),UINT64_C(0xffff),
        UINT64_C(0x7fffffff),UINT64_C(0x80000000),UINT64_C(0xffffffff),
        UINT64_C(0x7fffffffffffffff),UINT64_C(0x8000000000000000),UINT64_MAX};
    for(unsigned i=0;i<4000;++i) {
        uint64_t a=i<144?edge[i/12]:random_word();
        uint64_t b=i<144?edge[i%12]:random_word();
        CHECK_BINARY(Int,16,FiBits16,FOAMC_SIGNED);
        CHECK_BINARY(Nat,16,FiBits16,FOAMC_UNSIGNED);
        CHECK_BINARY(Int,32,FiBits32,FOAMC_SIGNED);
        CHECK_BINARY(Nat,32,FiBits32,FOAMC_UNSIGNED);
        CHECK_BINARY(Int,64,FiBits64,FOAMC_SIGNED);
        CHECK_BINARY(Nat,64,FiBits64,FOAMC_UNSIGNED);
        FiBits32 bits=(FiBits32)a;
        FiBox old=FI_BOX_FN_BOX(Int32)(bits),visible=fiBoxInt32Inline(bits);
        require(old==visible);require(fiIsBoxInt32Inline(old));
        require(FI_BOX_FN_UNBOX(Int32)(visible)==bits);
        require(fiUnboxInt32Inline(old)==bits);
        require(fiIsBoxInt32Inline((FiBox)b)==FI_BOX_FN_IS(Int32)((FiBox)b));
    }
    printf("%u fast-path checks passed\n",checks);return 0;
}
