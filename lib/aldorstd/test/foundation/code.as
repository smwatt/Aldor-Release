-- Inspection controls, not a public scalar or representation API.
#include "axllib"
#library Profile "intrinsic-scalars.ao"
#library GenericCode "generic.ao"
import from Profile,GenericCode,Int64,Int128,Flo64;
inline from Profile,Int64,Int128,Flo64;
#if InlineGeneric
inline from GenericCode;
#endif
export {
    as21Direct64:(Int64,Int64)->Int64;
    as21Direct128:(Int128,Int128)->Int128;
    as21Flo:(Flo64,Flo64)->Flo64;
    as21Generic64:(Int64,Int64)->Int64;
    as21Generic128:(Int128,Int128)->Int128;
} to Foreign C;
as21Direct64(x:Int64,y:Int64):Int64==x+y;
as21Direct128(x:Int128,y:Int128):Int128==x+y;
as21Flo(x:Flo64,y:Flo64):Flo64==x+y;
-- GenericCode is deliberately separately compiled and not inlined here.
as21Generic64(x:Int64,y:Int64):Int64==polynomial(Int64,x,y);
as21Generic128(x:Int128,y:Int128):Int128==polynomial(Int128,x,y);

-- AS2.2 width/representation controls, using the same shared mathematics.
#library NativeCounts "fixed-integer.ao"
Count ==> SNat$NativeCounts;
import from Int16,Nat32,Bits8,Bits128,Flo16,Flo32,Flo128;
inline from Int16,Nat32,Bits8,Bits128,Flo16,Flo32,Flo128;
export {
 as22Narrow:(Int16,Int16)->Int16;
 as22Unsigned:(Nat32,Nat32)->Nat32;
 as22Shift:(Bits8,Count)->Bits8;
 as22Rotate:(Bits128,Count)->Bits128;
 as22Half:(Flo16,Flo16)->Flo16;
 as22Single:(Flo32,Flo32)->Flo32;
 as22Quad:(Flo128,Flo128)->Flo128;
} to Foreign C;
as22Narrow(x:Int16,y:Int16):Int16==x+y;
as22Unsigned(x:Nat32,y:Nat32):Nat32==x*y;
as22Shift(x:Bits8,n:Count):Bits8==shiftLeft(x,n)$Bits8;
as22Rotate(x:Bits128,n:Count):Bits128==rotateLeft(x,n)$Bits128;
as22Half(x:Flo16,y:Flo16):Flo16==x+y;
as22Single(x:Flo32,y:Flo32):Flo32==x+y;
as22Quad(x:Flo128,y:Flo128):Flo128==x+y;
