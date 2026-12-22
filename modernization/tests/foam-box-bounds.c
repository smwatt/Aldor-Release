#include <assert.h>
#include <stdint.h>
#include "foam_box.h"

int main(void)
{
        assert(foamBoxFitsUnsigned64(0, 32));
        assert(foamBoxFitsUnsigned64(UINT32_MAX, 32));
        assert(!foamBoxFitsUnsigned64(UINT64_C(0x100000000), 32));
        assert(foamBoxFitsSigned64(UINT64_C(0x000000007fffffff), 32));
        assert(foamBoxFitsSigned64(UINT64_C(0xffffffff80000000), 32));
        assert(!foamBoxFitsSigned64(UINT64_C(0x0000000080000000), 32));
        assert(!foamBoxFitsSigned64(UINT64_C(0xffffffff7fffffff), 32));
        assert(foamBoxFitsUnsigned64(UINT64_MAX, 64));
        assert(foamBoxFitsSigned64(UINT64_MAX, 64));
        assert(!foamBoxFitsUnsigned64(0, 0));
        assert(!foamBoxFitsSigned64(0, 65));
        return 0;
}
