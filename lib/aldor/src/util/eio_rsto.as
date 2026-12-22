-------------------------------------------------------------------------
--
-- eio_rsto.as
--
-------------------------------------------------------------------------

#include "aldor"

+++ RuntimeStorage provides functions for Aldor's memory
+++ management.
+++  This packages provides two functions. One function 
+++  (printMemoryOverview) is used to print an overview of the
+++  used memory at runtime while the other function 
+++  (invokeGarbageCollector) is used to invoke Aldor's Carbage
+++  Collector explcitely.
RuntimeStorage: with {

    +++ invokes Aldor's garbage collector explictely.
    +++  Calling invokeGarbageCollector forces collection of garbage. This function is used
    +++  typically, when Aldor by itself is too lazy to collect garbage.
    invokeGarbageCollector: () -> ();
    
    
    +++ prints an overview of currently allocated memory
    +++ to stderr.
    +++  This overview contains detailed information about allocated pages of
    +++  memory and objects.
    printMemoryOverview: () -> ();

} == add {
    
    -----------------------------------------

    import { 
	stoGc: () -> (); 
	stoShow: () -> ();
    } from Foreign C;
    
    -----------------------------------------

    invokeGarbageCollector(): () == {
	stoGc();
    }

    -----------------------------------------

    printMemoryOverview(): () == {
	stoShow();
    }
    
    -----------------------------------------

}