# Exact algebra and prime-field qualification prototype

Source-only working draft of the accepted algebra/module/lattice decisions in
`dev/tests/benchmark/COMPETITIVE-REQUIREMENTS.md`. Not added to modules.list or
the public installed include. Native compilation has **not** been performed.
Resolve any legacy AxlLib name collision through explicit meaning qualification,
not by silently inheriting its BasicType or exact-field membership.

The two PrimeField overloads return the same native provider when the modulus
fits and the native64 backend is supported. The Integer selector otherwise uses
the exact existing Integer operations. The ordinary native provider delegates
the existing OrdinaryResidues implementation, rather than duplicating
reduction. Its odd-prime/native64 precondition is local; characteristic two is
represented using the general provider in this experiment. Width 64 here is
an explicit admission condition of the reused existing native backend, not a
new general architecture assumption. Both constructors currently require an
externally certified prime. Before public adoption settle the admission policy
with the owner. This is not a proposal for permanent conversion names.

Compile the category module, prime-field module and separate ordinary client
against an owned installed AldorStd candidate. Qualify Q0/Q3, legacy name
resolution, signed inputs and zero inverse rejection, exact field laws, native
and larger-than-native moduli, both selector signatures and generated code.
Then separately compile the DataType probe, preserving the existing constant
and extension limitations as genuine compiler referrals. Do not replace
constant exports with function-valued lookalikes. A complete design also needs
separately compiled generic DataType clients, noncommutative bimodule tests
and actual native/GMP/C++ performance measurements. Compare the constructors
without changing the reduction algorithm or mathematical workload; separate
domain initialization from kernel costs.

Sparse and dense polynomial APIs, Euclidean/exact-division capabilities,
algebraic extension construction, and general storage representations remain
next steps; no benchmark-specific hard-coded degree or modulus is introduced
into public library sources.
