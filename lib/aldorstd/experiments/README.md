# Mathematical experiments

Accepted arithmetic is maintained only in `../src`. These small, separately
named prototypes preserve useful algorithm and abstraction investigations; they
are not another library source tree or ordinary dispatch choices.

- `multiplication/l1.13-natural-karatsuba.as`: natural span recursion with the
  accepted difference-product mathematics. Descriptor allocation remains.
- `multiplication/l1.13-toom.as`: compositional Toom-3 with supplied multiplication;
  mathematically tested, still allocates descriptors.
- `multiplication/l1.13-ntt-pairs.as`: rejected paired-stage transform control.
- `classical-multiplication/`: original scalar, Comba, partial-product, four-digit
  and masked four-digit alternatives, with proofs and historical results.

Run the shared installed-provider diagnostic, for example:

```sh
python3 distro/lib/aldorstd/experiments/check.py \
  --root /absolute/qualified/installation \
  --output /absolute/owned/experiment-output --kind natural --q 3
```

Kinds are `natural`, `toom`, `masked`, `four`, `rows`, `comba`, `direct`; Q0 and
Q3 are supported controls. The runner reuses current generic multiplication
fixtures and Python integer oracles, compiles only the experimental source and
links accepted providers from the selected AldorStd archive. It preserves exact
workspace/guards and reports allocations rather than claiming these prototypes
meet production acceptance. No old flat library snapshot or private compiler is
required. Extensive original timing campaigns remain historical, not a second
benchmark infrastructure.

Original bodies are associated with AS1 commit
`b83f1ab978adec5a603c6f3c0aebeb5084fce520`. Only private include prefixes change
on relocation. Original source hashes and destinations are in
`dev/history/arithmetic-l1/relocation-manifest.json`; unpublished raw evidence
uses that history directory's verified external archive receipt.
