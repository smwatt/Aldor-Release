#include "axllib"
define RootExports(R: Type): Category == with {
    rootAvailable?: () -> Boolean;
    if R has (with {sqrt: % -> %;}) then root: % -> R;
}
RootDomain(R: Type): RootExports R == add {
    Rep == R;
    import from R;
    rootAvailable?(): Boolean == R has (with {sqrt: % -> %;});
    if R has (with {sqrt: % -> %;}) then root(x: %): R == sqrt rep x;
}
