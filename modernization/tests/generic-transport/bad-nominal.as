#include "aldorstd"
#library GenericProvider "generic.ao"
macro Adapt == Generic$GenericProvider;
bad(x: Adapt(Integer)): Adapt(Natural) == x;
