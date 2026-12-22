# Category-valued parent export boundary

parent.as defines WithMarker(C:Category)==C with marker. client.as supplies a
category containing read and implements it, but read is absent from the resulting
candidate interface. The equivalent direct-parent positive client compiles.
Current compiler Q0/Q3 fails both same-file and separate-provider forms; this is
not limited to AO or inferred aliases. Exact controls/diagnostics/compiler hash
are in dev/notes/lib1-evidence/category-parent/results.json.

The matched LoBox follow-up runs these checked-in local.as, positive.as, parent.as
and client.as files with the immutable installed1.5.10 compiler and the accepted
0357-profile compiler, using identical AxlLib archive hashes. At Q0 and Q3 both
compilers accept provider/direct-parent controls and reject local/separate
transformed-parent read. matched-results.json preserves all16 commands,
diagnostics and source/compiler/archive hashes. This failure is inherited;
the negative controls are not counted as successful Pretend qualification.

This blocks the frozen Pretend(C)==C with lie:String contract. Its canonical
intended source remains aldorstd/src/base/pretend.as, unregistered. Compile that
source to pretend.ao in a scratch directory, then pretend-candidate.as for the
actual cyclic-order witness. Neither a source macro changing marker identity
nor weakened inherited exports is shipped as a substitute.

Private follow-up after5ec40c24: the registered category-parent runner restores
parent exports/self binding in the narrow trial. See dev/notes/lib1-category-parent.md
for151 unconditional ClangLo controls, the separate inherited dynamic category
marker referral and pending four-world/Std qualification. The original red
receipts above remain historical evidence.

## Accepted follow-up and historical scope

The554ff current-only failure and matched sealed/current16-control comparison
above remain historical red receipts. Later qualified code9a87e1cb, published
93faab8e, restores the ordinary category-valued parent exports and receiver-self
dependencies. Std Pretend is registered with C's exports and its distinct lie
marker intact. The earlier unregistered/private status is superseded; the
contract is not weakened or replaced by a marker-changing macro.

[Checkpoint03](../../../../../../dev/notes/coordination/LIB1-checkpoint-03.md) and
[memo07](../../../../../../dev/notes/coordination/LIB1-update-07.md) retain actual
four-world175 parent controls, rebuilt producer boundaries and corrected Q3
qualification. LANG1's later source-only ACK is recorded at11:58:28UTC in its
canonical status; no new LANG test/build follows from reading it. Compound/
anonymous dynamic has, inferred-kind aliases and finite-extension F1 remain
separate referrals. No new compiler work or LANG restart is requested here.
