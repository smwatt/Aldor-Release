"""Close the accepted59-row inventory without inventing additional operations."""
from pathlib import Path
import json
base=Path(__file__).resolve().parent.parent;rows=json.loads((base/'build/L1.10-inventory/operations.json').read_text());assert len(rows)==59
mapping={
'BInt0':'canonical Box zero','BInt1':'canonical Box one','BIntIsZero':'NewInteger zero predicate','BIntIsNeg':'NewInteger negative predicate','BIntIsPos':'NewInteger positive predicate','BIntIsEven':'low magnitude bit parity','BIntIsOdd':'low magnitude bit parity','BIntIsSingle':'BIntCompatibility.isSingle? (full SInt including minimum)',
'BIntEQ':'NewInteger.compare=0','BIntNE':'NewInteger.compare~=0','BIntLT':'NewInteger.compare<0','BIntLE':'NewInteger.compare<=0','BIntNegate':'IntegerCore.negate','BIntPrev':'subtract canonical one','BIntNext':'add canonical one','BIntPlus':'thin public NewInteger.+','BIntMinus':'thin public NewInteger.-','BIntTimes':'thin public NewInteger.*','BIntTimesPlus':'IntegerCore.timesPlus (fused unpublished product)',
'BIntMod':'IntegerCore.modulus in [0,abs(y))','BIntQuo':'IntegerCore.quotient (truncating)','BIntRem':'IntegerCore.remainder (dividend sign)','BIntDivide':'IntegerCore.divide (two results once)','BIntGcd':'IntegerCore.gcd (three-array loop)','BIntSIPower':'BIntCompatibility.power(SInt)','BIntBIPower':'BIntCompatibility.power(BValue)','BIntPowerMod':'BIntCompatibility.powerMod','BIntLength':'BIntCompatibility.length (magnitude; zero=1)','BIntShiftUp':'signed-count magnitude shift adapter','BIntShiftDn':'reversed signed-count magnitude shift, safe extreme handling','BIntShiftRem':'Core.magnitudeLow / bits (unsigned magnitude; retirement candidate)','BIntBit':'Core.bits(abs(x),k,1), negative position false',
'FormatBInt':'fiFormatBInt bounded decimal+NUL caller-buffer adapter','ScanBInt':'fiScanBInt / BIntCompatibility.scanDecimal / shared NumberSyntax.decimalPrefix','SIntToBInt':'IntegerCore.fromSigned','BIntToSInt':'checked IntegerCore.toSigned; separate diagnostic lowSInt wrapping','BIntToSFlo':'IntegerFloat.toBits explicit nearest-even + native packed leaf','BIntToDFlo':'IntegerFloat.toBits explicit nearest-even + native packed leaf','ArrToBInt':'full existing Aldor literal scanner',
'SFloTruncate':'IntegerFloat.fromBits32 mode0','SFloRound':'IntegerFloat.fromBits32 explicit legacy modes','DFloTruncate':'IntegerFloat.fromBits64 mode0','DFloRound':'IntegerFloat.fromBits64 explicit legacy modes','TypeBInt':'preserve FOAM type identity6; select native carrier separately','SizeOfBInt':'one selected carrier word; sizeof does not establish ABI compatibility',
'fiBIntFrPlacev':'direct Core.fromU16, sign/LSF-U16/count unchanged','fiBIntFrInt':'Core.fromSigned; pre-ready fitting constants only TryBoxIData','fiBIntNew':'native constructor adapter','fiBIntFree':'managed immutable no-op; DOES NOT fix Builtin BIntDispose','fiBIntToString':'Core.format decimal managed String','fiBIntInit':'early no-op hook; separate idempotent provider initialization','fiBIntMake':'unused unsafe raw-pointer injection; omit/retire, no dummy implementation','fiBIntIsEven':'explicit facade parity entry (old header-only service)','fiBIntIsOdd':'explicit facade parity entry (old header-only service)',
'fiSFloExponent':'IntegerFloat.exponentBits32; exact foreign signature','fiSFloMantissa':'IntegerFloat.mantissaBits32; exact foreign signature','fiDFloExponent':'IntegerFloat.exponentBits64; exact foreign signature','fiDFloMantissa':'IntegerFloat.mantissaBits64; exact foreign signature','formatBInt':'actual output.o forwarding to selected fiBIntToString'}
assert set(mapping)=={r['operation']for r in rows}
floatScoped={'SFloTruncate','SFloRound','DFloTruncate','DFloRound','fiSFloExponent','fiSFloMantissa','fiDFloExponent','fiDFloMantissa'}
for i,r in enumerate(rows):
 name=r['operation'];r['L111equivalent']=mapping[name]
 r['L111status']='validated native compatibility adapter; production carrier/cohort integration remains external'
 r['L111validation']='replacement-provider.py Q3/Q0-client/noinline-client: Python/GMP values, entry mappings, input preservation, errors and forced GC'
 if name in floatScoped:
  r['L111status']='implemented and validated Integer-side functionality plus scoped native ABI; global foam_c.o service selection external'
  r['L111validation']='replacement-check.py Q3/Q0/noinline:15,712 exact U16/float cases; actual packed ABI; provider raw foreign parts controls'
 elif name in ['BIntToSFlo','BIntToDFlo']:
  r['L111validation']='exact Python precision/bit-pattern oracle, actual native float output; old SFlo double-rounding counterexample; provider explicit nearest-even output controls'
 elif name=='fiBIntFrPlacev':
  r['L111validation']='U16 boundary/padding/sign/guard/round-trip oracle; actual FOAM -> AO -> C sign/U16 literal arrays; matched focused benchmark'
 elif name in ['TypeBInt','SizeOfBInt']:
  r['L111status']='concrete external integration requirement: retain wire identity, update selected carrier/layout/root/ABI guards'
  r['L111validation']='actual registry/source and native fixture carrier transport; not claimed as a completed production type transition'
 elif name=='fiBIntMake':
  r['L111status']='concrete external retirement/unsupported-pointer decision; no ordinary caller found; no replacement constructor accepts arbitrary old pointer'
  r['L111validation']='L1.10 definition/caller inventory; no fabricated mathematical equivalent'
 elif name=='fiBIntInit':
  r['L111status']='Q3 cold/warm provider adapter validated; full Q0/noinline provider cold bootstrap BLOCKED by SingleInteger cardinality cycle'
  r['L111validation']='counted initialization, repeated independent consumer init, exact retained full-unoptimized rejection stack/map'
 elif name=='BIntShiftRem':
  r['L111status']='user-approved low-magnitude adapter validated; no ordinary interface/synthesizing compiler caller found; retirement candidate (reserve AO ordinal)'
  r['L111validation']='signed/word/allocated low-bit oracle; complete local source/generator audit; not added to permanent NewInteger API'
 elif name=='fiBIntFree':
  r['L111validation']='shared alias preserved after disposal; GC carrier controls; actual Builtin BIntDispose -> Free/fiFree compiled blocker'
 r['L111integration']='See L1.11-integration.md H1-H6; selected native64/NanBox island only. Hosted and compiler-internal arithmetic transitions are separate.'
out=base/'build/L1.11-quality';out.mkdir(exist_ok=True);(out/'disposition.json').write_text(json.dumps(rows,indent=2)+'\n')
md=['# L1.11 disposition of the accepted45 operations and14 auxiliary services','', 'This updates the accepted L1.10 inventory, rather than recounting declarations. Qualified means the stated library/native-island boundary. It does not mean production FOAM representation, interpreter or hosted integration is complete. All remaining external work is specified in L1.11-integration.md. Exact original signatures/implementations/call sites remain in the retained operations.json; the updated machine-readable disposition preserves those fields.','', '| Operation | Actual new implementation / adapter | Disposition | Validation |','|---|---|---|---|']
for r in rows:md.append('| `'+r['operation']+'` | '+r['L111equivalent']+' | '+r['L111status']+' | '+r['L111validation']+' |')
md+=['','No remaining mathematical semantic question is silently settled: user-approved native magnitude/shift/ShiftRem and float-to-integer policies are explicit. Native output uses separately validated nearest-even; ambient-fenv output and exact legacy error-payload/text identity are not claimed. Numeric error conditions use documented library errors. Unsupported raw-pointer injection is not a dummy implementation.','', 'BIntDispose is not an additional registry operation in this45-row set; its generic Free lowering is an independent concrete compiler blocker. Four native-word helpers extracted verbatim from bigint.cpp remain explicitly permitted, without historical arbitrary-precision arithmetic. Full unoptimized cold bootstrap is a recorded rejection, not a successful qualification.']
(base/'doc/L1.11-disposition.md').write_text('\n'.join(md)+'\n');print('PASS disposition',len(rows),'rows; no extra operation counted')
