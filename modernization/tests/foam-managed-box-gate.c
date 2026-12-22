/* Milestone 1: supported immediate Boxes and explicit managed-reference gate. */
#include "foam_c.h"
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

static FiBox
managed_word(void *pointer, unsigned code)
{
        FoamBoxWord word;
        assert(foamBoxOfPointer((uintptr_t)pointer, FOAM_BOX_MNODE, code, &word) == FOAM_BOX_OK);
        return word;
}

int
main(int argc, char **argv)
{
        FiBits128 wide = {UINT64_C(0x123456789abcdef0), UINT64_C(0xfedcba9876543210)};
        FiBox b;
        FiWord *memory;
        const char *name;
        assert(argc == 2);
        fiInitialiseFpu();
        name = argv[1];
        if (!strcmp(name, "immediates")) {
                b = FI_BOX_FN_BOX(Bits32)(UINT32_MAX);
                assert(FI_BOX_FN_IS(Bits32)(b) && FI_BOX_FN_UNBOX(Bits32)(b) == UINT32_MAX);
                b = FI_BOX_FN_BOX(Int32)(UINT32_C(0x80000000));
                assert(FI_BOX_FN_IS(Int32)(b) && FI_BOX_FN_UNBOX(Int32)(b) == UINT32_C(0x80000000));
                b = FI_BOX_FN_BOX(Flo32)(1.25f);
                assert(FI_BOX_FN_IS(Flo32)(b) && FI_BOX_FN_UNBOX(Flo32)(b) == 1.25f);
                b = FI_BOX_FN_BOX(Bits64)(UINT32_MAX);
                assert(FI_BOX_FN_IS(Bits64)(b) && FI_BOX_FN_UNBOX(Bits64)(b) == UINT32_MAX);
                b = FI_BOX_FN_BOX(Int64)(UINT64_MAX);
                assert(FI_BOX_FN_IS(Int64)(b) && FI_BOX_FN_UNBOX(Int64)(b) == UINT64_MAX);
                b = FI_BOX_FN_BOX(Nat64)(42);
                assert(FI_BOX_FN_IS(Nat64)(b) && FI_BOX_FN_UNBOX(Nat64)(b) == 42);
                wide.lo = 42; wide.hi = 0;
                b = FI_BOX_FN_BOX(Box32Bits128)(wide);
                assert(FI_BOX_FN_IS(Bits128)(b) && FI_BOX_FN_UNBOX(Bits128)(b).lo == 42);
                b = FI_BOX_FN_BOX(Box64Bits128)(wide);
                assert(FI_BOX_FN_IS(Bits128)(b) && FI_BOX_FN_UNBOX(Bits128)(b).hi == 0);
#if FOAM_BOX_REP == FOAM_BOX_NANBOX
                b = FI_BOX_FN_BOX(Flo64)(1.25);
                assert(FI_BOX_FN_IS(Flo64)(b) && FI_BOX_FN_UNBOX(Flo64)(b) == 1.25);
#endif
                puts("IMMEDIATE BOXES PASS");
                return 0;
        }
        memory = (FiWord *)fi0Alloc(8*sizeof(FiWord), CENSUS_Rec);
        memset(memory, 0, 8*sizeof(FiWord));
        if (!strcmp(name,"bits128")) (void)FI_BOX_FN_BOX(Bits128)(wide);
        else if (!strcmp(name,"bits64")) (void)FI_BOX_FN_BOX(Bits64)(UINT64_C(1)<<40);
        else if (!strcmp(name,"int64")) (void)FI_BOX_FN_BOX(Int64)(UINT64_C(1)<<40);
        else if (!strcmp(name,"nat64")) (void)FI_BOX_FN_BOX(Nat64)(UINT64_C(1)<<40);
        else if (!strcmp(name,"flo64")) (void)FI_BOX_FN_BOX(Flo64)(fiDFloFromBits64(UINT64_C(0x7ff9000000000001)));
        else if (!strcmp(name,"unbox-bits128")) (void)FI_BOX_FN_UNBOX(Bits128)(managed_word(memory,4));
        else if (!strcmp(name,"unbox-bits64")) (void)FI_BOX_FN_UNBOX(Bits64)(managed_word(memory,6));
        else if (!strcmp(name,"unbox-int64")) (void)FI_BOX_FN_UNBOX(Int64)(managed_word(memory,7));
        else if (!strcmp(name,"unbox-nat64")) (void)FI_BOX_FN_UNBOX(Nat64)(managed_word(memory,0));
        else if (!strcmp(name,"unbox-flo64")) (void)FI_BOX_FN_UNBOX(Flo64)(managed_word(memory,1));
        else if (!strcmp(name,"isbox-cell")) (void)FI_BOX_FN_IS(Bits128)(managed_word(memory,4));
        else if (!strcmp(name,"rec")) (void)FI_BOX_FN_BOX(Rec)((FiWord)(uintptr_t)memory);
        else if (!strcmp(name,"unbox-rec")) (void)FI_BOX_FN_UNBOX(Rec)(managed_word(memory,5));
        else if (!strcmp(name,"pair")) (void)FI_PAIR_FN(Pair_New)(0,0);
        else if (!strcmp(name,"pair-car")) (void)FI_PAIR_FN(Pair_Car)(managed_word(memory,6));
        else if (!strcmp(name,"pair-cdr")) (void)FI_PAIR_FN(Pair_Cdr)(managed_word(memory,6));
        else if (!strcmp(name,"pair-setcar")) FI_PAIR_FN(Pair_SetCar)(managed_word(memory,6),0);
        else if (!strcmp(name,"pair-setcdr")) FI_PAIR_FN(Pair_SetCdr)(managed_word(memory,6),0);
        else if (!strcmp(name,"box-pair")) (void)FI_PAIR_FN(BoxPair)(managed_word(memory,6));
        else if (!strcmp(name,"unbox-pair")) (void)FI_PAIR_FN(UnboxPair)(managed_word(memory,6));
        else if (!strcmp(name,"arr")) (void)FI_ARRBOX_FN(BoxArr)((FiArr)memory);
        else if (!strcmp(name,"unbox-arr")) (void)FI_ARRBOX_FN(UnboxArr)(managed_word(memory,7));
        else if (!strcmp(name,"het")) (void)FI_HETBOX_FN(BoxHet)((FiRRec)memory);
        else if (!strcmp(name,"unbox-het")) (void)FI_HETBOX_FN(UnboxHet)(managed_word(memory,4));
        else if (!strcmp(name,"gar")) (void)FI_GARBOX_FN(BoxGar)((FiWord)(uintptr_t)memory);
        else if (!strcmp(name,"unbox-gar")) (void)FI_GARBOX_FN(UnboxGar)(managed_word(memory,3));
        else return 2;
        fputs("UNSUPPORTED MANAGED OPERATION WAS EXPOSED\n", stderr);
        return 3;
}
