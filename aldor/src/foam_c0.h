/*
 * foam_c0.h: Subset of cport.h and store.h needed for foam_c.h
 *
 * This is included by foam_c.h and by the C generator for shared ABI
 * constants.
 *
 * It duplicates a small subset of the function of cport.h and store.h.
 * Care must be taken to ensure consistency with those files.
 *
 * It is included in them in the hope to generate errors if out sync,
 * but this is not guaranteed to catch errors.
 */
#ifndef _FOAMC0_H_
#define _FOAMC0_H_

/* Experimental Strategy C generic-call ABI. Changing either constant is an
 * ABI revision requiring regenerated C and a matching runtime. */
#define FI_GENERIC_ABI_N 3
/* Current uniform native ABI, independent of Box codec width and host sizeof. */
#define FI_GENERIC_ABI_WORD_BITS 64
#define FI_GENERIC_TRANSFER_WORDS 100
#define FI_GENERIC_ABI_VERSION 2
#define FI_GENERIC_ABI_GUARD_JOIN_(n, v) fiMustTailAbiN##n##V##v
#define FI_GENERIC_ABI_GUARD_JOIN(n, v) FI_GENERIC_ABI_GUARD_JOIN_(n, v)
#define FI_GENERIC_ABI_GUARD_NAME \
        FI_GENERIC_ABI_GUARD_JOIN(FI_GENERIC_ABI_N, FI_GENERIC_ABI_VERSION)
#define FI_GENERIC_ABI_STRING_(x) #x
#define FI_GENERIC_ABI_STRING(x) FI_GENERIC_ABI_STRING_(x)
#define FI_GENERIC_ABI_GUARD_STRING \
        "fiMustTailAbiN" FI_GENERIC_ABI_STRING(FI_GENERIC_ABI_N) \
        "V" FI_GENERIC_ABI_STRING(FI_GENERIC_ABI_VERSION)

#ifndef __cplusplus
# include <stdbool.h>
#endif


#ifndef CPortBasicTypedefs
#define CPortBasicTypedefs
  typedef int    CBool;
  typedef double MostAlignedType;
#endif /* CPortBasicTypedefs */

/* Persistent foreign retention. Native borrowed references need no per-call
 * registration; persistent slots obey the application-object-base contract. */
#ifndef ALDOR_STO_REFERENCE_DEFINED
#define ALDOR_STO_REFERENCE_DEFINED
typedef struct StoReferenceObj *StoReference;
#endif
extern StoReference stoExportReference(void *applicationBase);
extern int stoReleaseReference(StoReference);
extern void stoRootRegion(void *base, void *limit);
extern void stoRemoveRootRegion(void *base, void *limit);

extern CBool             stoIsPointer      (void *);
extern int              stoMarkObject     (void *);
extern MostAlignedType *stoRecode         (void *, unsigned);
extern void             stoSetAldorTracer (int, void *);
extern void             stoSetTracer      (int, void *);
extern int              stoShowArgs       (const char *);
extern void             stoShowDetail     (int);
extern int              stoWritablePointer(void *);


#endif /* _FOAMC0_H_ */
