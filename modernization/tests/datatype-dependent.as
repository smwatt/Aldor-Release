-- Copyright (C) 2026 Stephen M. Watt. See legal/LICENSE.
#include "axllib"
#library Provider "provider.ao"
import from Provider;
identity(T: DataType, x: T): T == x;
apply(T: DataType, f: T -> T, x: T): T == f x;
composeApply(T: DataType, f: T -> T, g: T -> T, x: T): T == f(g x);
twiceApply(T: DataType, f: (T,T) -> T, x: T, y: T): T == f(f(x,y),x);
divideApply(T: DataType, f: (T,T) -> (T,T), x: T, y: T): (T,T) == f(x,y);
makeIdentity(T: DataType): (T -> T) == (x: T): T +-> x;
makeConstant(T: DataType, x: T): (T -> T) == (y: T): T +-> x;
categoryId(T: CarrierIdentity, x: T): T == identity(x)$T;
ordinaryResult(T: DataType, x: T, n: SingleInteger): SingleInteger == n;
wideResult(T: DataType, f: SingleInteger -> T, n: SingleInteger): T == f n;
mixed(T: DataType, known: Int128, x: T, n: Integer, b: Boolean): (Int128, T, Integer, Boolean) ==
        (known, x, n, b);
consume(T: DataType, x: T): () == ();
tailIdentity(T: DataType, x: T, n: SingleInteger): T == {
        import from SingleInteger;
        if n = 0 then return x;
        tailIdentity(T,x,n-1);
}
pair(T: DataType, U: DataType, x: T, y: U): (T, U) == (x, y);
lateKnown(known: Int128, T: DataType, x: T): T == x;
interleaved(T: DataType, x: T, U: DataType, y: U): (T,U) == (x,y);
triple(T: DataType, U: DataType, V: DataType, x: T, y: U, z: V): (T,U,V) == (x,y,z);
chooseValue(T: DataType, x: T, y: T, b: Boolean): T == {
        z: T := x;
        if b then z := y;
        z;
}

-- Equivalent dependent domains may rename every bound variable. All these
-- assignments retain the original closure, including pass/return/storage.
alphaIdentity: (U: DataType, y: U) -> U == identity;
passIdentity(f: (T: DataType, x: T) -> T): (U: DataType, y: U) -> U == f;
storedIdentity: (U: DataType, y: U) -> U := passIdentity(alphaIdentity);
storedValue(): (U: DataType, y: U) -> U == storedIdentity;
alphaPair: (A: DataType, B: DataType, x: A, y: B) -> (A,B) == pair;
alphaCategory: (U: CarrierIdentity, y: U) -> U == categoryId;
alphaMaker: (U: DataType) -> (U -> U) == makeIdentity;
alphaOrdinaryResult: (U: DataType, y: U, n: SingleInteger) -> SingleInteger == ordinaryResult;
typeIdentity(T: Type, x: T): T == x;
alphaType: (U: Type, y: U) -> U == typeIdentity;

-- Codomain covariance still applies when the mapping domain is unchanged.
define ResultBase: Category == with {
        sample: () -> %;
        number: % -> SingleInteger;
}
define ResultRefined: Category == ResultBase with { next: % -> %; }
resultSource(): ResultRefined == add {
        Rep == SingleInteger;
        import from Rep;
        sample(): % == per 41;
        number(x: %): SingleInteger == rep x;
        next(x: %): % == per(rep x + 1);
}
resultView: () -> ResultBase == resultSource;
