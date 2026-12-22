#include "axllib"
#library Domain "member-domain.ao"
import from Domain,SingleInteger,Boolean,FoundationCounter;
checks:SingleInteger:=0;
verify(ok:Boolean):()=={free checks;if not ok then error "AS2.1 extension leaked";checks:=checks+1;}
verify(not(FoundationCounter has FoundationPlus));
verify(value(construct(17))=17);
print<<"PASS foundation unextended "<<checks<<newline;
