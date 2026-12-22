-- B41.6d: Q0 clients must consume a freshly rebuilt historical SingleFloat.
#include "axllib"
export { b416dLegacySFlo: () -> SFlo$Machine; } to Foreign C;
b416dLegacySFlo(): SFlo$Machine == {
    import from Machine, SingleFloat;
    x: SingleFloat := 3.14;
    x::SFlo;
}
