#include "aldormath"
define ConditionalModule(T:Type):Category==with{
    if T has Ring then Bimodule(T,T);
}
