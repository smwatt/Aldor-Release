#include "axllib"
#library Provider "alias-provider.ao"
#library Extension "alias-extension.ao"
import from Provider, Extension, IntContainer, SingleInteger;
x := new()$IntContainer;
if value x ~= 42 then error "alias value";
