/*****************************************************************************
 *
 * store.h: Storage management.
 *
 * This file is part of Aldor.
 *
 * Aldor is licensed under the Apache License, Version 2.0.
 *
 *
 * See legal/LICENSE in the Aldor distribution for details.
 *
 * Copyright (C) 1990-2026 Stephen M. Watt.
 */

#ifndef _STORE_H_
#define _STORE_H_


# include "axlport.h"

ALDOR_C_BEGIN

# define STO_CODE_LIMIT 32
/* Reserved whole-payload scalar storage; outside compiler codes0..27. */
# define STO_SCALAR_CODE 28
/* Native BInt user areas contain inline headers/digits, never managed refs. */
# define STO_INTEGER_FORMAT_CODE 2
/* Code7 is byte Strings in the compiler and numeric raw formats at runtime. */
# define STO_STRING_FORMAT_CODE 7

extern ULong            stoBytesOwn;
extern ULong            stoBytesAlloc;
extern ULong            stoBytesFree;
extern ULong            stoBytesGc;
extern ULong            stoPiecesGc[STO_CODE_LIMIT];


#ifndef STO_DEBUG_ALLOCATOR
#  define  stoAlloc        __stoAlloc
#  define  stoFree         __stoFree
#  define  stoSize         __stoSize
#  define  stoResize       __stoResize
#else
#  define  __stoSrcLine(e)  (__stoLine = __LINE__, __stoFile = __FILE__, (e))

#  define  stoAlloc(c,n)   __stoSrcLine(__stoAllocDebug(c,n))
#  define  stoFree(p)      __stoSrcLine(__stoFreeDebug(p))
#  define  stoSize(p)      __stoSrcLine(__stoSizeDebug(p))
#  define  stoResize(p,n)  __stoSrcLine(__stoResizeDebug(p,n))
#endif

/* Alternative entry points for use by debug support . */
extern MostAlignedType* __stoAlloc      (unsigned code, ULong size);
extern MostAlignedType* __stoResize     (void * p, ULong size);
extern ULong            __stoSize       (void * p);
extern void             __stoFree       (void * p);

extern int              __stoLine;
extern String     __stoFile;

extern MostAlignedType* __stoAllocDebug (unsigned code, ULong size);
extern MostAlignedType* __stoResizeDebug(void * p, ULong size);
extern ULong            __stoSizeDebug  (void * p);
extern void             __stoFreeDebug  (void * p);

extern CBool             stoIsPointer    (void * p);
extern unsigned         stoCode         (void * p);
extern MostAlignedType* stoRecode       (void * p, unsigned code);

/*
 * A storage manager may support garbage collection.
 * If it doesn't, make gc and stoXxxxRegion no-ops.
 *
 * 'stoRootRegion' registers persistent base references (ordinary or Box).
 * Native execution-state roots are scanned separately and conservatively.
 *
 * 'stoWeakRegion' declares any pointers in a region are weak.
 *    That is, any pointer from this region does not keep an object alive on gc.
 *    If an object is pointed to only by weak pointers, then it is collected and
 *    'collectOneAction' is called on the (address of) the (potential) pointer.
 *    After the registered 'collectOneAction' has been called on all (potential)
 *    weak pointer locations, 'collectDoneAction' is called.
 *
 *    LIMITATION: Can be applied only to non-heap regions.
 */

/* The collector actually compiled into this runtime, independent of integers. */
extern int              stoUsesBdw      (void);
extern void             stoGc           (void);
/* Controlled slots store application-object bases (ordinary or Box encoded).
 * Remove movable foreign transport regions before their memory is released. */
extern void             stoRootRegion(void *base, void *limit);
extern void             stoRemoveRootRegion(void *base, void *limit);
/* Storage-domain exits: each successful export is an independent retention.
 * The object must be an allocated application-visible base. NULL/invalid bases
 * return NULL. Release each token once; it is invalid after release. */
#ifndef ALDOR_STO_REFERENCE_DEFINED
#define ALDOR_STO_REFERENCE_DEFINED
typedef struct StoReferenceObj *StoReference;
#endif
extern StoReference     stoExportReference(void *applicationBase);
extern int              stoReleaseReference(StoReference);
extern void             stoWeakRegion   (void * base, void * limit,
                                         void (*collectOneAction) (void * *),
                                         void (*collectDoneAction)(void));

extern void             stoTune         (void);
extern void             stoAudit        (void);
extern void             stoShow         (void);
extern void             stoShowDetail   (int);

extern void             stoRegister     (int code, CBool hasPtrs);
extern int              stoShowArgs     (const char *);

/*
 * User programs can make limited checks on pointers to ensure
 * that they do not attempt to write to areas of memory that
 * are writable. Although we could give the user a much more
 * precise result (such as this object is a free object on the
 * heap) we choose not to.
 */
extern int              stoWritablePointer      (void *);
#  define POINTER_IS_INVALID              (-1)
#  define POINTER_IS_UNKNOWN              ( 0)
#  define POINTER_IS_VALID                ( 1)

extern void             stoSetAldorTracer       (int, void *);
extern void             stoSetTracer            (int, void *);
/* Creator tracers report application-object bases; recursive scanning is base-only. */
extern int              stoMarkObject           (void *);

/*
 * Control storage management behaviour.
 */
extern int              stoCtl          (int cmd, ...);
                        /*
                         * 0 => success, -1 => failure.
                         */

# define StoCtl_GcLevel 1
                        /* Control GC activity (when available).
                         * Arg 1 int: See values above.
                         *
                         * Once StoCtl_GcLevel_Never has been called, the
                         * demand and automatic gc support is forever disabled.
                         */
# define StoCtl_GcLevel_Never     0
# define StoCtl_GcLevel_Demand    1
# define StoCtl_GcLevel_Automatic 2

# define StoCtl_GcFile  2
                        /* Place for gc messages.
                         * Arg 1 FILE *: NULL => quiet.
                         */

# define StoCtl_Wash    3
                        /* Control filling of new+freed pieces for debugging.
                         * Arg 1 Bool: true/false => do/don't fill.
                         */

/*
 * Install handler for error situations; NULL restores the default. The default
 * terminates on exhaustion. Nonzero allocations and replacement allocations
 * for resize are required: an OOM handler must terminate, recover nonlocally,
 * or supply suitable non-null replacement storage. A returned NULL falls back
 * to the fatal default. CantBuild cannot recover by returning storage.
 * Internal provider attempts remain fallible; zero-size behavior is unchanged.
 */
typedef MostAlignedType*        (*StoErrorFun)  (int errnum);

extern  StoErrorFun             stoSetHandler   (StoErrorFun);


# define StoErr_OutOfMemory     1  /* Cannot get any more storage. */
# define StoErr_UsedNonalloc    2  /* Given pointer to non-allocated store. */
# define StoErr_CantBuild       3  /* Can't build internal structure. */
# define StoErr_FreeBad         4  /* asked to free something not allocated */

/*
 * Martin's experimental stuff
 */
typedef int (*StoTraceFun)(void * *, void * *);

ALDOR_C_END

#ifdef __cplusplus
#include <cstring>
#include <memory>
#include <type_traits>
#include <vector>

/* Native container storage is not recursively traced by Store. Register its
 * backing ranges explicitly when elements contain persistent managed bases.
 * Rebinding also covers associative-container nodes. No managed layout changes. */
template<class T> struct StoRootAllocator {
        using value_type = T;
        using is_always_equal = std::true_type;
        StoRootAllocator() = default;
        template<class U> StoRootAllocator(const StoRootAllocator<U>&) {}
        T *allocate(std::size_t n) {
                T *p = std::allocator<T>{}.allocate(n);
                std::memset(static_cast<void *>(p), 0, n * sizeof(T));
                stoRootRegion(p, reinterpret_cast<char *>(p) + n * sizeof(T));
                return p;
        }
        void deallocate(T *p, std::size_t n) {
                stoRemoveRootRegion(p, reinterpret_cast<char *>(p) + n * sizeof(T));
                std::allocator<T>{}.deallocate(p, n);
        }
};
template<class T, class U>
bool operator==(const StoRootAllocator<T>&, const StoRootAllocator<U>&) { return true; }
template<class T> using StoRootVector = std::vector<T, StoRootAllocator<T>>;
#endif

#endif /* !_STORE_H_ */
