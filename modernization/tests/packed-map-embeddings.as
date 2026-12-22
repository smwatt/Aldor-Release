#include "axllib"
macro SI == SingleInteger;
import from SI,Boolean,String,TextWriter;

local trace:SI:=0;
local inputs:SI:=0;
mark(n:SI):()=={free trace;trace:=(trace*10+n) rem 9973;}
resetTrace():()=={free trace,inputs;trace:=0;inputs:=0;}
readTrace():SI==trace;
readInputs():SI==inputs;

#if DEFAULT_CALLBACKS
define PackedContract: Category == with {
    RawType:%->SI; raw:%->SI; box:SI->%;
    inject:SI->%; new:SI->%; get:%->SI; bump:%->*%;
    default {
        RawType(x:%):SI==get x;
        raw(x:%):SI=={mark 1;get x;}
        box(x:SI):%=={mark 2;inject x;}
        bump(x:%):*%=={mark 3;inject(get(x)+1);}
    }
}
PackedValue: PackedContract == add {
    Rep==SI;
    inject(x:SI):%==per x;
    new(x:SI):%=={free inputs;inputs:=inputs+1;per x;}
    get(x:%):SI==rep x;
}
#else
PackedValue:with {
    RawType:%->SI; raw:%->SI; box:SI->%;
    new:SI->%; get:%->SI; bump:%->*%;
}==add {
    Rep==SI;
    RawType(x:%):SI==rep x;
    raw(x:%):SI=={mark 1;rep x;}
    box(x:SI):%=={mark 2;per x;}
    new(x:SI):%=={free inputs;inputs:=inputs+1;per x;}
    get(x:%):SI==rep x;
    bump(x:%):*%=={mark 3;per(rep(x)+1);}
}
#endif

capturedInput():PackedValue=={
 seed:SI:=39;
 factory():PackedValue=={free seed;seed:=seed+1;new seed;}
 factory();
}

-- CLIENT
import from PackedValue;
local checks:SI:=0;
verify(ok:Boolean):()=={
    free checks;
    if not ok then {
#if FORCE_FALSE
        if checks=15 then error "Packed forced verification failure";
#endif
        error "Packed embedding verification failure";
    }
    checks:=checks+1;
}

resetTrace();
a:=bump(new 40);
b:=bump(a);
verify(get(b)=42);
-- Each call executes raw(argument), box(parameter), body, raw(result),
-- box(result). The bounded trace hash avoids native SingleInteger overflow.
verify(readTrace()=5570);
verify(readInputs()=1);

resetTrace();
#if SEPARATED_CONTROL
u:=bump(new 40);
c:=bump(u);
#else
c:=bump(bump(new 40));
#endif
verify(get(c)=42);
verify(readTrace()=5570);
verify(readInputs()=1);

resetTrace();
#if SEPARATED_CONTROL
v:=bump(new 40);
w:=bump(v);
d:=bump(w);
#else
d:=bump(bump(bump(new 40)));
#endif
verify(get(d)=43);
verify(readTrace()=316);
verify(readInputs()=1);

resetTrace();
#if SEPARATED_CONTROL
g:=bump(new 40);
e:=bump(g);
#else
e:=bump((bump(new 40)));
#endif
verify(get(e)=42);
verify(readTrace()=5570);
verify(readInputs()=1);

resetTrace();
#if SEPARATED_CONTROL
f0:=capturedInput();
f1:=bump(f0);
local resultWithDefinition:PackedValue:=bump(f1);
#else
local resultWithDefinition:PackedValue:=bump((bump(factory() where {
 seed:SI:=39;
 factory():PackedValue=={free seed;seed:=seed+1;new seed;}
})));
#endif
verify(get(resultWithDefinition)=42);
verify(readTrace()=5570);
verify(readInputs()=1);

#if FORCE_FALSE
verify(false);
#endif
print << "PACKED EMBEDDINGS PASS=" << checks << " FAIL=0 SKIP=0" << newline;
