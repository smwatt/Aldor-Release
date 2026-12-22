#include "axllib"
define Small:Category==with{0:%;}
define Rich:Category==Small with{1:%;}
define NeedsRich(R:Rich):Category==with{sample:R;}
define Conditional(R:Small):Category==with{
    if R has Rich then NeedsRich R;
}
