# Dependent alias after external extension

Compile alias-provider.as and alias-extension.as to separate AO/native objects
with -laxllib -Q0 -Fao -Fo; compile/link alias-client.as with both objects.
The combined compiler at private54914a4a accepts all providers/client then the
native process exits -11. The provider defines IntContainer==Container(SI);
the extension adds one export to Container(T). Client requests a different
IntContainer global type hash from the unchanged provider. This is the reduced
boundary that originally broke existing DigitSpan arithmetic clients.

The production aggregate interface is declared in original constructors,
coordinated with REP1; no external storage extension is registered. Matched
sealed/current qualification and compiler-cause analysis are still pending.

The retained symbol excerpt normalizes indentation/trailing whitespace only;
symbol spelling is unchanged. The original generated C is retained privately
at build/alias-referral/alias-client.c.
