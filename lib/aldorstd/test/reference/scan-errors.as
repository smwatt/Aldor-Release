#include "axllib"
#include "scalars.as"
import from CommandLine,Array String,SingleInteger,String;
faili16(text:String):()=={ import from Int16; x:Int16:=scan(text); }
faili32(text:String):()=={ import from Int32; x:Int32:=scan(text); }
faili64(text:String):()=={ import from Int64; x:Int64:=scan(text); }
failn16(text:String):()=={ import from Nat16; x:Nat16:=scan(text); }
failn32(text:String):()=={ import from Nat32; x:Nat32:=scan(text); }
failn64(text:String):()=={ import from Nat64; x:Nat64:=scan(text); }
failiw(text:String):()=={ import from Int; x:Int:=scan(text); }
failnw(text:String):()=={ import from Nat; x:Nat:=scan(text); }
failf16(text:String):()=={ import from Float16; x:Float16:=scan(text); }
failf32(text:String):()=={ import from Float32; x:Float32:=scan(text); }
failf64(text:String):()=={ import from Float64; x:Float64:=scan(text); }
faildigit(text:String):()=={ import from Nat; x:Nat:=scanDigits(text,1,#text+1,16); }
failempty(text:String):()=={ import from Nat; x:Nat:=scanDigits(text,1,1,16); }
failbadlim(text:String):()=={ import from Nat; x:Nat:=scanDigits(text,1,#text+2,16); }
failnarrow(text:String):()=={ import from Nat64; x:Nat64:=scan(text); y:SingleInteger:=toSingle(x); }
failcoerce(text:String):()=={ import from Int16; n:SingleInteger:=32768; x:Int16:=coerce(n)$Int16; }
faildivzero(text:String):()=={ import from Int16; x:Int16:=3; y:Int16:=0; z:=x quo y; }
faildivmin(text:String):()=={ import from Int16; x:Int16:=min; y:Int16:= -1; z:=x quo y; }
checkremmin(text:String):()=={ import from Int16; x:Int16:=min; y:Int16:= -1; z:=x rem y; if z~=0 then error "invalid minimum remainder"; print<<"PASS exact minimum remainder: 0"<<newline; }
failliteralmin(text:String):()=={ import from Int16; x:Int16:= -32768; }
failcachedlim(text:String):()=={ import from Nat; x:Nat:=scanDigits(text,1,3,16,1); }
failcachedrange(text:String):()=={ import from Nat; n:SingleInteger:=#text; x:Nat:=scanDigits(text,1,n+1,16,n); }
args := arguments$CommandLine;
mode := args.1; text := args.2;
if mode="i16" then faili16(text)
else if mode="i32" then faili32(text)
else if mode="i64" then faili64(text)
else if mode="n16" then failn16(text)
else if mode="n32" then failn32(text)
else if mode="n64" then failn64(text)
else if mode="iw" then failiw(text)
else if mode="nw" then failnw(text)
else if mode="f16" then failf16(text)
else if mode="f32" then failf32(text)
else if mode="f64" then failf64(text)
else if mode="digit" then faildigit(text)
else if mode="empty" then failempty(text)
else if mode="badlim" then failbadlim(text)
else if mode="narrow" then failnarrow(text)
else if mode="coerce" then failcoerce(text)
else if mode="divzero" then faildivzero(text)
else if mode="divmin" then faildivmin(text)
else if mode="remmin" then checkremmin(text)
else if mode="literalmin" then failliteralmin(text)
else if mode="cachedlim" then failcachedlim(text)
else if mode="cachedrange" then failcachedrange(text)
else error "unknown error test mode";
if mode~="remmin" then print << "UNEXPECTED SUCCESS" << newline;
