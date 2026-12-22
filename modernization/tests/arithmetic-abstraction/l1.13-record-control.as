-- Unrelated positive/negative controls for private record parameter lowering.
#include "axllib"
import from SingleInteger,Boolean,String;
Pair==Record(a:SingleInteger,b:SingleInteger);
ObjectPair==Record(text:String,value:SingleInteger);
import from Pair,ObjectPair;
local retained:Pair:=[1,2];
local walk(r:Pair,n:SingleInteger):SingleInteger=={
 if n=0 then r.a+r.b else walk([r.a+1,r.b+1],n-1)+1;
}
local mutate(r:Pair,n:SingleInteger):SingleInteger=={
 r.a:=r.a+1;if n=0 then r.a+r.b else mutate(r,n-1)+1;
}
local mutateAlias(r:Pair,n:SingleInteger):SingleInteger=={
 q:Pair:=r;q.a:=q.a+1;if n=0 then r.a+r.b else mutateAlias(r,n-1)+1;
}
local retain(r:Pair,n:SingleInteger):SingleInteger=={
 free retained;
 if n=0 then {retained:=r;r.a+r.b;}else retain([r.a+1,r.b],n-1)+1;
}
import {fiStoForceGC:()->();}from Foreign C;
local objectWalk(r:ObjectPair,n:SingleInteger):SingleInteger=={
 fiStoForceGC();if n=0 then #r.text+r.value else objectWalk([r.text,r.value+1],n-1)+1;
}
export {r13Walk:SingleInteger->SingleInteger;r13Mutate:SingleInteger->SingleInteger;
 r13Alias:SingleInteger->SingleInteger;r13Escape:SingleInteger->SingleInteger;
 r13Object:SingleInteger->SingleInteger;}to Foreign C;
r13Walk(n:SingleInteger):SingleInteger==walk([4,7],n);
r13Mutate(n:SingleInteger):SingleInteger=={r:Pair:=[1,2];v:=mutate(r,n);v+r.a;}
r13Alias(n:SingleInteger):SingleInteger=={r:Pair:=[1,2];v:=mutateAlias(r,n);v+r.a;}
r13Escape(n:SingleInteger):SingleInteger=={
 v:=retain([1,2],n);retained.a:=retained.a+7;v+retained.a;
}
r13Object(n:SingleInteger):SingleInteger==objectWalk([new(10)$String,0],n);
