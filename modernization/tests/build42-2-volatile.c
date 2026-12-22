/* Build42.2 native Foreign boundary: no pure annotation or hidden adapter. */
#include "foam_c.h"
#include <stdio.h>
#include <stdlib.h>
static volatile FiSInt state;
FiSInt observeVolatile(FiSInt digit) { state = state * 10 + digit; return state; }
FiSInt volatileState(void) { return state; }
void verifyVolatile(void) { if (state != 12) exit(86); puts("VOLATILE PASS"); }
