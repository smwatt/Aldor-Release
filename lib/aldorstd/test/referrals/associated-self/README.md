# Dependent associated-result self substitution

self-provider.as compiles a category-constrained Result(R,T), its implementation,
and Value(R,seed):Ground(R) with Builder:Result(R,%). A separate self-client.as
expects get(sample$B)$B to have the enclosing Value type. The inferred result is
literal%, so the compiler rejects it. plain-client.as constructs the same Value
without using the associated result and compiles. simple-provider/client remove
the dependent outer type/category setting and compile the associated result.

Matched sealed1.5.10 and accepted0357 LoBox compilers, identical AxlLib archive,
Q0/Q3:16 positive compilations and4 expected failing associated clients. Exact
commands, diagnostics and hashes are in dev/notes/lib1-evidence/associated-self.
The negative results establish an inherited boundary, not a new language rule or
passing builder qualification. The exact root cause is not yet assigned; removing
the result formal's Ground constraint alone did not fix an exploratory control.

This blocks the complete polynomial associated Builder interface. Its source
provider compiles, while build! in a separate client returns an unsubstituted%.
The full constructor stays unregistered. No cast, wrapper value domain or weaker
public constructor substitutes for the intended contract. REP1 acknowledges
LIB1's separate ordinary frontend diagnosis; exact shared compiler functions are
coordinated before editing. Current representation-kind and Generic lowering work
does not claim this fix.
