/* Actual production-runtime values complement the explicit-root Store test. */
#include "foam_c.h"
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

static unsigned passed;
#define CHECK(x) do { assert(x); ++passed; } while (0)
#if defined(__GNUC__) || defined(__clang__)
# define NOINLINE __attribute__((noinline))
#else
# define NOINLINE
#endif
static volatile FiBox global_box;
static NOINLINE FiBox make_record(FiWord value)
{
        FiWord *p=(FiWord *)fi0Alloc(sizeof(FiWord),CENSUS_Rec);
        *p=value;
        return FI_BOX_FN_BOX(Rec)((FiWord)(uintptr_t)p);
}
static NOINLINE void collect(void)
{
        volatile uintptr_t scrub[4096];
        for (unsigned i=0;i<4096;++i) scrub[i]=0;
        fiStoForceGC();
}
int main(int argc, char **argv)
{
        fiInitialiseFpu();
        stoRootRegion((void *)&global_box,(char *)(void *)&global_box+sizeof(global_box));
        CHECK(FI_NATIVE_MANAGED_BOXES && fiNativeManagedBoxesSupported());
        if (argc>1) {
                FoamBoxWord invalid;
                if (!strcmp(argv[1], "wrong-type"))
                        (void)FI_BOX_FN_UNBOX(Rec)(FI_BOX_FN_BOX(Bits32)(42));
                else if (!strcmp(argv[1], "misaligned-record"))
                        (void)FI_BOX_FN_BOX(Rec)((FiWord)3);
                else if (!strcmp(argv[1], "bad-cell")) {
                        FoamBoxCell *cell=(FoamBoxCell *)fi0Alloc(sizeof(FoamBoxCell),CENSUS_Rec);
                        memset(cell,0,sizeof(*cell));
                        assert(foamBoxOfPointer((uintptr_t)cell,FOAM_BOX_MLEAF,4,&invalid)==FOAM_BOX_OK);
                        (void)FI_BOX_FN_UNBOX(Bits128)(invalid);
                }
                else if (!strcmp(argv[1], "outside-array")) {
                        assert(foamBoxOfPointer((uintptr_t)0x1000,FOAM_BOX_MNODE,7,&invalid)==FOAM_BOX_OK);
                        (void)FI_ARRBOX_FN(UnboxArr)(invalid);
                }
                else return 3;
                fputs("INVALID BOX WAS ACCEPTED\n",stderr);
                return 4;
        }
        /* Rec is a direct typed address encoding (D072B1), not an allocation
         * membership predicate. Do not dereference this non-heap address.
         * The scanner's separate explicit-root test must reject it as a root. */
        FoamBoxWord address_only;
        assert(foamBoxOfPointer((uintptr_t)0x1000,FOAM_BOX_MNODE,5,&address_only)==FOAM_BOX_OK);
        CHECK(FI_BOX_FN_UNBOX(Rec)(address_only)==(FiWord)0x1000);
        FiBits128 wide={UINT64_C(0x123456789abcdef0),UINT64_C(0xfedcba9876543210)};
        volatile FiBox big=FI_BOX_FN_BOX(Bits128)(wide);
        /* Force collection before introducing any other persistent alias. */
        global_box=make_record(1234567);
        collect();CHECK(*(FiWord *)(uintptr_t)FI_BOX_FN_UNBOX(Rec)(global_box)==1234567);
        global_box=0;
        volatile FiBox local=make_record(7654321);
        collect();CHECK(*(FiWord *)(uintptr_t)FI_BOX_FN_UNBOX(Rec)(local)==7654321);
        global_box=make_record(1234567);
        volatile FiBox pair=FI_PAIR_FN(Pair_New)(global_box,local);
        volatile FiBox heap_only=FI_PAIR_FN(Pair_New)(make_record(241357),make_record(97531));
        collect();
        CHECK(*(FiWord *)(uintptr_t)FI_BOX_FN_UNBOX(Rec)(FI_PAIR_FN(Pair_Car)(heap_only))==241357);
        CHECK(*(FiWord *)(uintptr_t)FI_BOX_FN_UNBOX(Rec)(FI_PAIR_FN(Pair_Cdr)(heap_only))==97531);
        for (unsigned i=0;i<12;++i) {
                collect();
                CHECK(FI_BOX_FN_IS(Bits128)(big));
                FiBits128 got=FI_BOX_FN_UNBOX(Bits128)(big);
                CHECK(got.lo==wide.lo && got.hi==wide.hi);
                CHECK(*(FiWord *)(uintptr_t)FI_BOX_FN_UNBOX(Rec)(global_box)==1234567);
                CHECK(*(FiWord *)(uintptr_t)FI_BOX_FN_UNBOX(Rec)(local)==7654321);
                CHECK(FI_PAIR_FN(Pair_Car)(pair)==global_box);
                CHECK(FI_PAIR_FN(Pair_Cdr)(pair)==local);
                FiWord *alias=(FiWord *)(uintptr_t)FI_BOX_FN_UNBOX(Rec)(local);
                *alias+=1;CHECK(*(FiWord *)(uintptr_t)FI_BOX_FN_UNBOX(Rec)(FI_PAIR_FN(Pair_Cdr)(pair))==7654322);
                *alias-=1;
        }
        /* Null is the historical empty-Arr identity, with no allocation. */
        FiArr empty=fiArrNew_Word(0);
        CHECK(empty==NULL);
        FiBox boxed_empty=FI_ARRBOX_FN(BoxArr)(empty);
        CHECK(FI_ARRBOX_FN(IsBoxArr)(boxed_empty));
        CHECK(FI_ARRBOX_FN(UnboxArr)(boxed_empty)==empty);
        collect();
        CHECK(FI_ARRBOX_FN(UnboxArr)(boxed_empty)==NULL);
        FiArr array=fiArrNew_Word(2);
        ((FiWord *)array)[0]=17;((FiWord *)array)[1]=29;
        volatile FiBox boxed_array=FI_ARRBOX_FN(BoxArr)(array);
        CHECK(FI_ARRBOX_FN(UnboxArr)(boxed_array)==array);
        ((FiWord *)FI_ARRBOX_FN(UnboxArr)(boxed_array))[1]=31;
        CHECK(((FiWord *)array)[1]==31);
        array=NULL;collect();
        CHECK(((FiWord *)FI_ARRBOX_FN(UnboxArr)(boxed_array))[0]==17);
        CHECK(((FiWord *)FI_ARRBOX_FN(UnboxArr)(boxed_array))[1]==31);
        FiBox scalar=FI_BOX_FN_BOX(Bits64)(UINT64_C(0xfedcba9876543210));
        collect();CHECK(FI_BOX_FN_UNBOX(Bits64)(scalar)==UINT64_C(0xfedcba9876543210));
        printf("MANAGED BOX CAPABILITY PASS %u\n",passed);
        return 0;
}
