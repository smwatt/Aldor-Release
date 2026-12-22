-- Private benchmark entries; all arithmetic uses the existing shared bodies.
#include "aldorstd"
import from Integer,Natural;
inline from Natural;
export {
 nFromInteger:Integer->Natural;
 nAsInteger:Natural->Integer;
 nAdd:(Natural,Natural)->Natural;
 nSub:(Natural,Natural)->Natural;
 nMul:(Natural,Natural)->Natural;
 nQuo:(Natural,Natural)->Natural;
 nRem:(Natural,Natural)->Natural;
 nDivide:(Natural,Natural)->(Natural,Natural);
} to Foreign C;
nFromInteger(x:Integer):Natural==coerce(x)$Natural;
nAsInteger(x:Natural):Integer==coerce(x)$Natural;
nAdd(x:Natural,y:Natural):Natural==x+y;
nSub(x:Natural,y:Natural):Natural==x-y;
nMul(x:Natural,y:Natural):Natural==x*y;
nQuo(x:Natural,y:Natural):Natural==x quo y;
nRem(x:Natural,y:Natural):Natural==x rem y;
nDivide(x:Natural,y:Natural):(Natural,Natural)==divide(x,y);
