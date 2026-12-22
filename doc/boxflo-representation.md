# BoxFlo numerical representation

BoxFlo uses the target's declared precision:50 normal significand bits under
LoBox64 and53 under NaNBox64, with the native binary64 exponent range. The
shared representation specification supplies these parameters; library code
queries them rather than maintaining its own profile constants.

The numerical rule is binary64 arithmetic followed by nearest-even precision
reduction. Double rounding is permitted. Construction/conversion and arithmetic
apply that rule even when representation transports are eliminated. Signed
zeros and infinities retain their signs.

Application NaNs have one positive quiet representation,
`0x7ff8000000000000`. Canonicalization discards their original sign and payload.
Consequently sgn returns +1 for every BoxFlo NaN, including after numerical
negation. NaNBox encodings used for other logical classes retain their meanings.
Full Flo64 keeps its separate existing numerical and representation contract.

Boxing and unboxing are lossless for valid BoxFlo values. They neither round
nor allocate. The internal checked codec rejects unreduced/noncanonical values;
numerical conversion must precede transport. The internal Special codec uses
exactly a Nat16 secondary code and Nat32 payload and exposes no public Aldor
value domain.

The shared C core is implemented and tested in both profiles and C99/C++20.
Public Aldor BoxFlo/BoxType/Generic/BoxUnion support is still in progress.
Arithmetic tests cover the nearest binary64 environment; public ambient-mode
and floating exception-status interfaces remain unsettled. Core code inspection
and tests are distinct from future public adaptation/GC/performance qualification.
