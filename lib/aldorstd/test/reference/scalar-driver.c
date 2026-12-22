/* Independent C caller checks the exported entries, including high native bits. */
#include "scalar-code.c"
#include <assert.h>
#include <math.h>
#include <stdio.h>
#include <string.h>
int main(int argc,char **argv) {
    fiInitialiseFpu();
    INIT__0_scalar_MINUS_code();
    SCALAR_INITIALIZE;
    const char *mode=argc>1?argv[1]:"integers";
    if(!strcmp(mode,"float32")) {
        assert(scalarFloat(1.5f,2.5f)==4.0f);
        puts("PASS scalar boundary float32: 1 check");
    } else if(!strcmp(mode,"float64")) {
        assert(scalarDouble(1.5,2.5)==4.0);
        puts("PASS scalar boundary float64: 1 check");
    } else if(!strcmp(mode,"nan")) {
        assert(isnan(scalarDouble(NAN,1.0)));
        puts("PASS scalar boundary nan: 1 check");
    } else if(!strcmp(mode,"float16")) {
        assert(scalarHalf(0x3e00,0x4100)==0x4400);
        assert(scalarHalf(0x8000,0x8000)==0x8000);
        assert(scalarHalf(0x7c00,0x3c00)==0x7c00);
        FiBits16 h=scalarHalf(0x7e00,0x3c00);
        assert((h&0x7c00)==0x7c00 && (h&0x03ff)!=0);
        puts("PASS scalar boundary float16: 4 checks");
    } else {
        assert(scalarPacked(UINT32_C(0x80000000),UINT32_C(0xffffffff))==UINT32_C(0x7fffffff));
        assert(scalarPacked(UINT32_C(0x7fffffff),1)==UINT32_C(0x80000000));
        assert((uint64_t)scalarWord((FiWord)UINT64_MAX,(FiWord)2)==1);
        assert((uint64_t)scalarDigits((FiWord)"FFFFFFFFFFFFFFFF",(FiWord)1,(FiWord)17,(FiWord)16)==UINT64_MAX);
        assert(scalarInt16(0x7fff,1)==0x8000);
        assert(scalarInt16(0x8000,0xffff)==0x7fff);
        assert(scalarInt64(UINT64_C(0x7fffffffffffffff),1)==UINT64_C(0x8000000000000000));
        assert(scalarInt64(UINT64_C(0x8000000000000000),UINT64_MAX)==UINT64_C(0x7fffffffffffffff));
        assert(scalarNat16(0xffff,1)==0);
        assert(scalarNat16(0x8000,0x7fff)==0xffff);
        assert(scalarNat32(UINT32_MAX,1)==0);
        assert(scalarNat32(UINT32_C(0x80000000),UINT32_C(0x7fffffff))==UINT32_MAX);
        assert(scalarNat64(UINT64_MAX,1)==0);
        assert(scalarNat64(UINT64_C(0x8000000000000000),UINT64_C(0x7fffffffffffffff))==UINT64_MAX);
        assert((uint64_t)scalarNatW((FiWord)UINT64_MAX,(FiWord)1)==0);
        assert((uint64_t)scalarNatW((FiWord)UINT64_C(0x8000000000000000),(FiWord)UINT64_C(0x7fffffffffffffff))==UINT64_MAX);
        assert((uint64_t)scalarWord((FiWord)UINT64_C(0x7fffffffffffffff),(FiWord)1)==UINT64_C(0x8000000000000000));
        assert((uint64_t)scalarGroup((FiWord)"123FFFFFFFFFFFFFFFF!",(FiWord)4,(FiWord)20,(FiWord)16,(FiWord)20)==UINT64_MAX);
        puts("PASS scalar boundary integers: 18 checks");
    }
    return 0;
}
