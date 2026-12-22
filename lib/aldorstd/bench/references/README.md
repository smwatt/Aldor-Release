# C/C++ reference programs

These sources retain their original bytes; they are references, not arithmetic
called by AldorStd. `ntt_constexpr_zmod.cpp` is the supplied standalone improved
generic NTT reference. `montgomery-reference.cpp` is the matched reduction
control. The two older C++ comparison clients require the archived arbitrary
precision headers at revision `89ea1b04:tmp/bigint-v2p/bigint-v2p/`.

Extract required headers into an owned benchmark output directory when running
those historical clients. Do not create another maintained C++ library tree or
depend on obsolete local build products. Original conditions, exact source
hashes and results are recorded in the archived L1 reports and current relocation
manifest. Current competitive benchmarking is maintained separately under the parent bench directory.
