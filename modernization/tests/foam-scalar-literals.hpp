// Shared, typed literal construction for registry-driven regression fixtures.
// FOAM bit literals use one eight-bit wire chunk per argument (one chunk for
// sub-byte widths); this is a FOAM encoding rule, not a native word-size rule.
#ifndef ALDOR_TEST_SCALAR_LITERALS_HPP
#define ALDOR_TEST_SCALAR_LITERALS_HPP
#include "foam.h"
#include <cstdlib>

// Independent accepted registry growth: original + typed carries + Hint + Chain.
// Not computed from the implementation being checked.
inline constexpr unsigned legacyRegistryCount = 313 + 4 + 3 + 9;
inline constexpr unsigned scalarRegistryCount = 957 + 2*8 + (2*8+10) + (2*8+6);

inline Foam scalarZero(FoamTag type)
{
    if(type==FOAM_SInt)return foamNewSInt(0);
    if(type==FOAM_SFlo)return foamNewSFlo(0);
    if(type==FOAM_DFlo)return foamNewDFlo(0);
    unsigned width=foamFixedBitWidth(type);
    if(!width)std::abort();
    Foam value=foamNewEmpty(type,width<8 ? 1 : width/8);
    for(int i=0;i<foamArgc(value);++i)foamArgv(value)[i].data=0;
    return value;
}
#endif
