-- Existing FOAM BInt operations, compiled normally. Only this experimental
-- generated C translation unit is redirected by the prototype link driver.
#include "axllib"
import from Integer;
inline from Integer;
import {
 SIntToBInt:BSInt->BBInt;
 BIntPlus:(BBInt,BBInt)->BBInt;
 BIntTimes:(BBInt,BBInt)->BBInt;
 BIntDivide:(BBInt,BBInt)->(BBInt,BBInt);
 BIntEQ:(BBInt,BBInt)->BBool;
} from Builtin;
export {
 l10FWord:BSInt->BBInt;
 l10FAdd:(BBInt,BBInt)->BBInt;
 l10FMul:(BBInt,BBInt)->BBInt;
 l10FDivide:(BBInt,BBInt)->(BBInt,BBInt);
 l10FEQ:(BBInt,BBInt)->BBool;
 l10FLiteral:()->BBInt;
 l10FHold:BBInt->BPtr;
 l10FLoad:BPtr->BBInt;
} to Foreign C;
l10FWord(x:BSInt):BBInt==SIntToBInt x;
l10FAdd(x:BBInt,y:BBInt):BBInt==BIntPlus(x,y);
l10FMul(x:BBInt,y:BBInt):BBInt==BIntTimes(x,y);
l10FDivide(x:BBInt,y:BBInt):(BBInt,BBInt)==BIntDivide(x,y);
l10FEQ(x:BBInt,y:BBInt):BBool==BIntEQ(x,y);
l10FLiteral():BBInt==123456789012345678901234567890123456789@Integer pretend BBInt;
l10FHold(x:BBInt):BPtr=={import from Record(value:BBInt);r:Record(value:BBInt):=[x];r pretend BPtr;}
l10FLoad(p:BPtr):BBInt=={import from Record(value:BBInt);r:=p pretend Record(value:BBInt);r.value;}
