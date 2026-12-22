++++: FILE_IMPORT_TARGET The ordinary imported type \aldor{Producer}.
#library LangLib "lang.ao"
import from LangLib;
#library ProducerLibrary "producer.ao"
import from ProducerLibrary;

+++: The actual imported type \aldor{Producer}.
define Consumer(T:Type): Category == with {
    import from Producer T;
    object: Producer T;
    nestedProbe: Type;
    ++: Real nested owners \aldor{f$(Inner$OuterAlpha)} and \aldor{f$(Inner$OuterBeta)} and \aldor{f$(Inner$OuterSilent)}.
    probe: T -> T;
    ++: Actual imported overloads \aldor{f @ (T -> T)} and \aldor{f @ ((T,T) -> T)}.
}
