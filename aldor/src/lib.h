/*****************************************************************************
 *
 * lib.h: Operations for manipulating compiler output libraries.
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

#ifndef _LIB_H_
#define _LIB_H_

#include "axlobs.h"
#include <cstdint>

/*****************************************************************************
 *
 * :: Library sections
 *
 ****************************************************************************/

/*
 * Section headers describing each section of the library header file
 * are kept in the library file header.  The enumeration LibSectName
 * provides an encoding of the name of each section.
 */

enum libSectName {
    LIB_NAME_START,
        LIB_Syme = LIB_NAME_START,      /* Symbol table. */
        LIB_Foam,                       /* Foam code. */
        LIB_FoamSyme,                   /* Foam decl symes. */
        LIB_Pos,                        /* Foam positions. */
        LIB_PosTbl,                     /* Table of positions. */
        LIB_Name,                       /* Symbol names. */
        LIB_Kind,                       /* Syme kinds. */
        LIB_File,                       /* File names. */
        LIB_Lazy,                       /* Lazy symes. */
        LIB_Type,                       /* Type forms. */
        LIB_Inline,                     /* Inlined syme lists. */
        LIB_Twins,                      /* Syme twins. */
        LIB_Extend,                     /* Extendee syme lists. */
        LIB_Doc,                        /* Documentation. */
        LIB_Id,                         /* Name of the library. */
        LIB_Macros,                     /* Macros exported */
    LIB_NAME_LIMIT
};

typedef enum libSectName  LibSectName;

struct libSect {
        BPack(LibSectName) name;        /* What is stored in this section. */
        Offset             offset;      /* Offset of section from offset0. */
        std::uint64_t      rawLength;
        std::uint32_t      checksum;
        unsigned           codec;
        Offset             length;      /* Length of section in bytes. */
};

/*
 * libSectInfo contains information about each type of section.
 */
struct _libSectInfo {
        LibSectName     tag;
        String     str;
        String     abbrev;
};

extern struct _libSectInfo libSectInfoTable[];

#define libSectInfo(x)  (libSectInfoTable[(x)-LIB_NAME_START])

DECLARE_LIST(Lib);

/*****************************************************************************
 *
 * :: Library header
 *
 ****************************************************************************/

#define LIB_INDEX_START LIB_NAME_START
#define LIB_INDEX_LIMIT LIB_NAME_LIMIT

#define LIB_HDR_LIMIT   20      /* >= LIB_NAME_LIMIT */

struct libHdr {
        UShort  magic;          /* Aldor library file magic number. */
        ULong   verMajor;       /* Library format major version number. */
        ULong   verMinor;       /* Library format minor version number. */
        UShort  numSect;        /* Number of sections in this header. */
        unsigned boxProfile;    /* Optional AO29.7 target representation requirement. */

        struct libSect  Section[LIB_HDR_LIMIT];  /* index->section map */
        UShort          Index  [LIB_HDR_LIMIT];  /* name ->index map */
};

/*****************************************************************************
 *
 * :: Library file contents
 *
 ****************************************************************************/

struct lib {
        FileName        name;
        ArEntry         arent;
        /* Bit 0: read-only; bit 1: FILE is shared/non-owning. */
        BPack(UByte)    rdOnly;
        BPack(bool)     intLoaded;      /* Already loaded by interpreter? */
        MutString          idName;         /* Name of initialiser */
        FILE *          file;
        Offset          offset;         /* Offset of hdr in file. */
        Syme            self;           /* Library syme for this lib. */
        Stab            stab;           /* Stab for symes, tforms. */

        /* Cached symbol meanings. */
        UShort          topc;           /* Number of top-level symes. */
        UShort          symec;          /* Number of symbol meanings. */
        Syme *          symev;          /* Symbol meaning section. */
        SymeList        symes;          /* Exported symbol meanings. */
        ULong *         symep;          /* Positions of type forms. */
        UShort *        codev;          /* Symes sorted by hash code. */
        SymeList        triggers;       /* Symes used to avoid lib read. */

        /* Cached type forms. */
        ULong           typec;          /* Number of type forms. */
        TForm *         typev;          /* Type form section. */
        TFormList       types;          /* Types used in symes. */
        int *           typep;          /* Positions of type forms. */
        Buffer          typeb;          /* Type form section. */

        /* Cached foam code. */
        Length          constc;         /* Number of constants. */
        Foam *          constv;         /* Foam unit constants. */
        int *           constp;         /* Positions of constants. */
        Buffer          unitb;          /* Linear foam unit. */
        Buffer          pos;            /* Linear foam position. */
        Buffer          postbl;         /* Linear position table. */
        Foam            unit;           /* Expanded foam unit. */
        Foam            formats;        /* Foam decl formats. */
        /* Cached macros */
        AbSyn           macros;

        struct libHdr   hdr;
        UShort **       localSymes;     /* Optional local import metadata by constant. */
};

/*****************************************************************************
 *
 * :: Library Statistics
 *
 ****************************************************************************/

struct libStats {
        Length          libSize;
        Length          sectSize[LIB_HDR_LIMIT];
};

typedef struct libStats *LibStats;

extern Lib      libNew                  (FileName, UByte, FILE *, Offset);
extern Offset   libExternalPayloadOffset(FILE *, Offset);
extern FILE *   libExternalMutableImage (FileName);
extern Lib      libExtract              (FileName, FILE *, Offset, Offset = -1);
extern Lib      libRead                 (FileName);
extern Lib      libWrite                (FileName);
extern void     libClose                (Lib);
extern bool     libEqual                (Lib, Lib);
extern Hash     libHash                 (Lib);

extern LibStats libStats                (FileName, LibStats);
extern LibStats libStatsClear           (LibStats);
extern LibStats libStatsIncrement       (LibStats, LibStats);

extern  Lib     libFrString             (MutString);
#define         libToString(lib)        ((lib)->name).unparse()
#define         libToStringStatic(lib)  ((lib)->name).unparseStaticWithout()
#define         libToStringShort(lib)   ((lib)->name).name()

namespace aldor::documentation { struct Document; }
extern SymeList libPutSymes             (Lib, SymeList, Foam, const aldor::documentation::Document * = nullptr);
extern aldor::documentation::Document *libGetDocumentation(Lib);
extern SymeList libGetSymes             (Lib);
extern SymeList libGetAllSymes          (Lib);
extern TForm    libGetSymeType          (Lib, int);
extern ULong    libSymeTypeNo           (Lib, Symbol, Hash);
extern Syme     libLibrarySyme          (Lib);
extern SymeList libGetLibrarySymes      (Lib);
extern bool     libIsBasicLib           (Lib);
extern bool     libSymeIsTop            (Lib, Syme);

extern Foam     libPutFoam              (Lib, Foam);
extern void     libPutFoamSymes         (Lib, Foam);
extern void     libPutPos               (Lib, Foam);
extern Foam     libGetFoam              (Lib);
extern void     libGetPos               (Lib, Foam);
extern Foam     libGetFoamFormats       (Lib);
extern Syme     libGetFormatSyme        (Lib, AInt, AInt);
extern Foam     libGetFoamConstant      (Lib, int);
extern Foam     libGetProgHdr           (Lib, int);

extern void     libPutMacros            (Lib, AbSyn);
extern void     libPrepareMacros        (Lib, AbSyn);
extern AbSyn    libGetMacros            (Lib);
extern void     libPutFileId            (Lib, MutString);
extern MutString   libGetFileId            (Lib);
extern Lib      libGetHeader            (Lib);
extern void     libGetFoamUnitBuffer    (Lib);
extern Buffer   libGetUnitBuffer        (Lib);

extern bool     libHasSyme              (Lib, Syme);
extern bool     libCheckSymeNumber      (Lib, Syme, UShort);
extern bool     libCheckTypeNumber      (Lib, TForm, ULong);

extern MutStringList       libDependencies(FileName);

extern bool     libValidateSymes        (SymeList);
#endif /* !_LIB_H_ */
