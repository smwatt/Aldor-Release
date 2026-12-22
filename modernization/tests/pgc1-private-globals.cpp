/* Strict-root unit: incidental stack/register aliases are deliberately excluded.
 * The C99-generated unit and actual Store/root/mark/sweep implementation are used.
 * Ordinary native-state correctness is covered separately by callback/GCD gates. */
#include "axlgen.h"
#include "opsys.h"
static struct osMemMap **privateGlobalsMap(int) {
        static struct osMemMap end={OSMEM_END,nullptr,nullptr};
        static struct osMemMap *map[]={&end};return map;
}
#define osMemMap(mask) privateGlobalsMap(mask)
#include "store.cpp"
#undef osMemMap
#include "foam_c.h"
#include <cstdio>
#include <cstring>
extern "C" void privateGlobalsInit(void);
extern "C" void *privateGlobalsInteger(void);
extern "C" void *privateGlobalsFormat(void);
extern "C" FiBox privateGlobalsBox(void);
int main() {
        stoCtl(StoCtl_GcLevel,StoCtl_GcLevel_Demand);
        privateGlobalsInit();
        stoGc();
        void *integer=privateGlobalsInteger(),*format=privateGlobalsFormat();
        bool i=stoIsPointer(integer),f=stoIsPointer(format);
        if(!i || !f) {
                std::fprintf(stderr,"private caches live: BInt=%d RRFmt=%d\n",i,f);
                return 1; // Never dereference a deliberately reclaimed cache.
        }
        if(std::strcmp(fiBIntToString((FiBInt)integer),"123456789012345678901234567890"))return 2;
        auto offsets=(FiWord *)format;
        if(offsets[0]!=0 || offsets[1]!=1 || offsets[2]!=9)return 3;
        auto bits=FI_BOX_FN_UNBOX(Bits128)(privateGlobalsBox());
        if(bits.lo!=42 || bits.hi!=2)return 4;
        std::puts("PGC1 FOREIGN PASS 5");return 0;
}
