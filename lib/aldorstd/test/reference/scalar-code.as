-- Small inline clients plus exported C entries for a real calling boundary.
#include "axllib"
#include "scalars.as"
import from Int16,Int32,Int64,Nat16,Nat32,Nat64,Int,Nat,Float16,Float32,Float64;
inline from Int16,Int32,Int64,Nat16,Nat32,Nat64,Int,Nat,Float16,Float32,Float64;
export {
 scalarPacked: (Int32,Int32) ->* Int32;
 scalarWord: (Int,Int) -> Int;
 scalarFloat: (Float32,Float32) ->* Float32;
 scalarDouble: (Float64,Float64) ->* Float64;
 scalarDigits: (String,SingleInteger,SingleInteger,SingleInteger) -> Nat;
 scalarInt16: (Int16,Int16) ->* Int16;
 scalarInt64: (Int64,Int64) ->* Int64;
 scalarNat16: (Nat16,Nat16) ->* Nat16;
 scalarNat32: (Nat32,Nat32) ->* Nat32;
 scalarNat64: (Nat64,Nat64) ->* Nat64;
 scalarNatW: (Nat,Nat) -> Nat;
 scalarHalf: (Float16,Float16) ->* Float16;
 scalarGroup: (String,SingleInteger,SingleInteger,SingleInteger,SingleInteger) -> Nat;
} to Foreign C;
scalarPacked(a:Int32,b:Int32):* Int32 == { c:Int32:=a+b; c; }
scalarWord(a:Int,b:Int):Int == a+b;
scalarFloat(a:Float32,b:Float32):* Float32 == { c:Float32:=a+b; c; }
scalarDouble(a:Float64,b:Float64):* Float64 == { c:Float64:=a+b; c; }
scalarDigits(s:String,start:SingleInteger,limit:SingleInteger,radix:SingleInteger):Nat == scanDigits(s,start,limit,radix);
scalarInt16(a:Int16,b:Int16):* Int16 == { c:Int16:=a+b; c; }
scalarInt64(a:Int64,b:Int64):* Int64 == { c:Int64:=a+b; c; }
scalarNat16(a:Nat16,b:Nat16):* Nat16 == { c:Nat16:=a+b; c; }
scalarNat32(a:Nat32,b:Nat32):* Nat32 == { c:Nat32:=a+b; c; }
scalarNat64(a:Nat64,b:Nat64):* Nat64 == { c:Nat64:=a+b; c; }
scalarNatW(a:Nat,b:Nat):Nat == { c:Nat:=a+b; c; }
scalarHalf(a:Float16,b:Float16):* Float16 == { c:Float16:=a+b; c; }
scalarGroup(s:String,start:SingleInteger,limit:SingleInteger,radix:SingleInteger,length:SingleInteger):Nat == scanDigits(s,start,limit,radix,length);
