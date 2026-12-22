#include "aldorstd"
#library V "boxvalue.ao"
#library A "boxaccess.ao"
import from V,A;
D == BoxAccess(BoxValue);
roundBox(x:BoxValue):BoxValue == pass(x)$D;
roundGeneric(x:BoxValue):BoxValue == genericRound(x)$D;
roundPartial(x:BoxValue):BoxValue == partialRound(x)$D;
G == Generic(BoxValue); import from G;
boxAdapt(x:BoxValue):G == coerce x;
boxExtract(x:G):BoxValue == retract x;
