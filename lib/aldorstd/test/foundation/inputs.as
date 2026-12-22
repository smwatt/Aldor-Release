-- Test-only bit-pattern input, not a public scalar conversion API.
-- Primitive signed/unsigned integer carriers share the corresponding BitsN
-- layout (128-bit carriers are FiBits128). Flo inputs use primitive bitcasts.
-- No operation under test is used to assemble its expected answer.
    import from SingleInteger, String, Character, Boolean;
    import {
        Bits128__Zero: () -> Bits128$MachineNew;
        Bits128__Or: (Bits128$MachineNew,Bits128$MachineNew) -> Bits128$MachineNew;
        Bits128__ShL: (Bits128$MachineNew,Nat64$MachineNew) -> Bits128$MachineNew;
        Convert128__ZeroExtend64: Bits64$MachineNew -> Bits128$MachineNew;
    } from Builtin;
    smallCount(n:SingleInteger):Nat64$MachineNew == n pretend Nat64$MachineNew;
    pattern(s:String):Bits128$MachineNew == {
        x:=Bits128__Zero();
        for c in s repeat {
            if c~=char "0" and c~=char "1" then error "AS2.1 invalid test pattern";
            x:=Bits128__ShL(x,smallCount(1));
            if c=char "1" then
                x:=Bits128__Or(x,Convert128__ZeroExtend64(1@SingleInteger pretend Bits64$MachineNew));
        }
        x;
    }
