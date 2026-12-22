// The runtime value header must preserve the compiler IR's existing name.
#include "foam.h"
#include "foamc_boxflo.h"
#include <type_traits>
static_assert(std::is_pointer_v<FoamBox>);
static_assert(sizeof(FoamBoxWord) == 8);
