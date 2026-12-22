#include <stdlib.h>
long scalarErrorMode(void){const char *p=getenv("SCALAR_ERROR_MODE");return p?strtol(p,0,10):0;}
