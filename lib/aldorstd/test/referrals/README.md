# LIB1 retained compiler referral F1

`finite-extension.as` is a separately compiled provider extending the existing
Boolean with the settled FiniteType contract. `finite-extension-client.as`
imports it and enumerates the two Boolean values. This is a valid intended
interface, not a supported membership in the production library yet.

On the sealed1.5.10 Clang/LoBox compiler, both Q0/Q3 provider compilations
succeed; both clients reject the loop variable at `if b`: rejected type `%`,
expected `Boolean`. Exact fresh results are retained in LIB1
`build/finite-referral/results.json`. Compile from a scratch directory containing
copies of both sources with the qualified Std root:

```sh
"$ALDORROOT/bin/aldor" -laldorstd -laxllib -Q0 -Fao finite-extension.as
"$ALDORROOT/bin/aldor" -laldorstd -laxllib -Q0 -Fao finite-extension-client.as
```

Repeat at Q3. The provider does not ship in Std; no finite membership is
asserted or failing client counted as PASS. Referred directly to LANG1 on
2026-12-13. A source-only same-file extension probe also fails visibility and
is not the minimal reproducer. Directly extending the inferred `Bool` alias
instead of its actual `Boolean` source identity additionally caused a distinct
Boolean/Bool identity mismatch; it is not adopted as a workaround.
