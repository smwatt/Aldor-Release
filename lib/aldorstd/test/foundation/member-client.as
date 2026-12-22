#include "axllib"
#library Domain "member-domain.ao"
#library Layer "member-extension.ao"
import from Domain,Layer,SingleInteger,FoundationCounter;
foundationChecks:SingleInteger:=0;
verifyFoundation(ok:Boolean):()=={free foundationChecks;if not ok then error "AS2.1 extension mismatch";foundationChecks:=foundationChecks+1;}
forward(T:DataType with FoundationPlus,x:T):T==twice(x);
dynamic(T:DataType):Boolean==T has FoundationPlus;
verifyFoundation(FoundationCounter has FoundationPlus);
verifyFoundation(dynamic FoundationCounter);
x:=construct(17);verifyFoundation(value(twice(x))=34);
verifyFoundation(value(forward(FoundationCounter,x))=34);
print<<"PASS foundation extension "<<foundationChecks<<newline;
