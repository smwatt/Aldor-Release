///////////////////////////////////////////////////////////////////////////////
//
// lib.cpp: Operations for manipulating compiler output libraries.
//
///////////////////////////////////////////////////////////////////////////////

// This file is part of Aldor.
//
// Aldor is licensed under the Apache License, Version 2.0.
//
//
// See legal/LICENSE in the Aldor distribution for details.
//
// Copyright (C) 1990-2026 Stephen M. Watt.

#include "axlobs.h"
#include "simpl.h"
#include "opttools.h"
#include "aoformat.h"
#include "docgen.h"
#include "optfoam.h"
#include <stdexcept>

bool    libDebug        = false;
bool    libLazyDebug    = false;
bool    libVerboseDebug = false;
bool    libConstDebug   = false;
bool    libRepDebug     = false;

#define libDEBUG(s)             DEBUG_IF(libDebug, s)
#define libLazyDEBUG(s)         DEBUG_IF(libLazyDebug, s)
#define libVerboseDEBUG(s)      DEBUG_IF(libVerboseDebug, s)
#define libConstDEBUG(s)        DEBUG_IF(libConstDebug, s)
#define libRepDEBUG(s)          DEBUG_IF(libRepDebug, s)

#define libError(lib,tag)               \
        comsgError(NULL, tag, libToStringStatic(lib))

#define LIB_SEEK(lib,pos)               \
        fseek((lib)->file, (lib)->offset + (pos), SEEK_SET)

#define LIB_OFFSET_NONE         ((Offset) 0xffffffff)


/* the fflush is not strictly needed but there are NFS bugs on AIX4.2 e.g. */
#undef FILE_PUT_CHARS
#define FILE_PUT_CHARS(fout, s, cc)                     \
        { fwrite(s, BYTE_BYTES, cc, fout); fflush(fout); }

static void
libFormatError(FileName name)
{
        comsgFatal(
                NULL, ALDOR_E_ExplicitMsg,
                strPrintf(
                        "invalid or incompatible .ao library `%s': expected ALDOAO version 2, format 29.0 through 29.%u; rebuild libraries from source",
                        name.unparseStatic(), ao29::maximumMinor));
}

// AO29.4 name provenance is ambiguous: unconditional normalization lost
// source distinctions. Do not reinterpret those byte names under L1.1.
static void
libCheckNamePolicy(Lib lib, String name)
{
        if (lib->hdr.verMinor >= 5)
                return;
        for (const unsigned char *p = (const unsigned char *) name; *p; ++p)
                if (*p >= 128)
                        comsgFatal(
                                NULL, ALDOR_E_ExplicitMsg,
                                "Unicode names in this .ao use the retired identifier policy; rebuild from source with B46-L1.1.");
}

/* Portable external .ao envelope. */
static const unsigned char libExtMagic[6] = {'A', 'L', 'D', 'O', 'A', 'O'};
static const UByte         libExtVersion = 2;
static const UByte         libExtCompression = 0;
#define libExtHdrSize 8

Offset
libExternalPayloadOffset(FILE *f, Offset pos)
{
        unsigned char h[libExtHdrSize];
        if (pos < 0 || pos > LONG_MAX - libExtHdrSize ||
            fseek(f, pos, SEEK_SET) != 0 ||
            fread(h, 1, libExtHdrSize, f) != libExtHdrSize ||
            memcmp(h, libExtMagic, 6) != 0 || h[6] != libExtVersion ||
            h[7] != libExtCompression)
                return (Offset) -1;
        return pos + libExtHdrSize;
}

/* Normalize external sections individually into a private writable image.
 * Ordinary compiler reads retain selective section access. */
FILE *
libExternalMutableImage(FileName fname)
{
        Lib   lib = libRead(fname);
        FILE *image = tmpfile();
        if (!image) {
                libClose(lib);
                return NULL;
        }
        ao29::Directory directory;
        directory.minor = unsigned(lib->hdr.verMinor);
        directory.boxProfile = lib->hdr.boxProfile;
        std::uint64_t next = ao29::headerSize;
        for (unsigned i = 0; i < lib->hdr.numSect; ++i) {
                const auto                &section = lib->hdr.Section[i];
                ao29::Section              entry{unsigned(section.name),
                                                 section.codec,
                                                 std::uint64_t(section.offset),
                                                 std::uint64_t(section.length),
                                                 section.rawLength,
                                                 section.checksum};
                std::vector<unsigned char> bytes;
                if (!ao29::readSection(lib->file, lib->offset, entry, bytes)) {
                        fclose(image);
                        libClose(lib);
                        return NULL;
                }
                entry.offset = next;
                entry.codec = 0;
                entry.storedSize = entry.rawSize;
                if (!ao29::seek(image, 0, next) ||
                    (!bytes.empty() && fwrite(bytes.data(), 1, bytes.size(),
                                              image) != bytes.size())) {
                        fclose(image);
                        libClose(lib);
                        return NULL;
                }
                next += entry.rawSize;
                directory.sections.push_back(entry);
        }
        bool ok=ao29::writeDirectory(image,0,directory) && fflush(image)==0;
        libClose(lib);
        if (!ok || fseek(image, 0, SEEK_SET) != 0) {
                fclose(image);
                return NULL;
        }
        return image;
}

local bool
libWriteExternalHeader(FILE *f)
{
        unsigned char h[libExtHdrSize];
        memcpy(h, libExtMagic, 6);
        h[6] = libExtVersion;
        h[7] = libExtCompression;
        return fwrite(h, 1, libExtHdrSize, f) == libExtHdrSize;
}

/*****************************************************************************
 *
 * :: Layout of the library file header (local macros/functions)
 *
 ****************************************************************************/

static UShort           libHdrMagic             = 0422;
static UShort           libMajorVersion         = 29;
static UShort           libMinorVersion         = 0;

#define libHdrSize ao29::headerSize

/* Macros for the section -> name -> index -> section mappings */
#define                 libIndexSect(lib,i)     ((lib)->hdr.Section[i])
#define                 libIndexName(lib,i)     ((LibSectName) ((lib)->hdr.Section[i].name))
#define                 libSetIndexName(lib,i,n) ((lib)->hdr.Section[i].name = (UByte) (n))
#define                 libNameIndex(lib,n)     ((lib)->hdr.Index[n])
#define                 libSectOffset(lib,n)    \
        (libIndexSect(lib,libNameIndex(lib,n)).offset)
#define                 libSectLength(lib,n)    \
        (libIndexSect(lib,libNameIndex(lib,n)).length)

local Lib               libRegister             (MutString, Lib);
local Lib               libGetRegistered        (MutString);
local void              libUnRegister           (Lib);
local Lib               libFrArchive            (Archive, MutString);

/* Functions for manipulating the library header. */
local Lib               libNewHeader            (Lib);
local bool              libChkHeader            (Lib);
local Lib               libPutHeader            (Lib);

/* Functions for manipulating library sections. */
local Buffer            libAddSection           (Lib, LibSectName);
local void              libPutSection           (Lib, LibSectName, Buffer);
local Buffer            libGetSection           (Lib, LibSectName, bool);
local bool              libHasSection           (Lib, LibSectName);

local void              libPutPosTbl            (Lib);
local void              libGetPosTbl            (Lib);

local List<Lib>           libGetDependencies      (Lib);
/*
 * Library section name strings.
 * These must have the same order as the elements of the enumeration.
 */
struct _libSectInfo libSectInfoTable[] = {
        {LIB_Syme,      "syme",   "syme"},
        {LIB_Foam,      "foam",   "foam"},
        {LIB_FoamSyme,  "fsyme",  "fsyme"},
        {LIB_Pos,       "pos",    "pos"},
        {LIB_PosTbl,    "postbl", "ptab"},
        {LIB_Name,      "name",   "name"},
        {LIB_Kind,      "kind",   "kind"},
        {LIB_File,      "file",   "file"},
        {LIB_Lazy,      "lazy",   "lazy"},
        {LIB_Type,      "type",   "type"},
        {LIB_Inline,    "inline", "inl"},
        {LIB_Twins,     "twins",  "twins"},
        {LIB_Extend,    "extend", "ext"},
        {LIB_Doc,       "doc",    "doc"},
        {LIB_Id,        "fileid", "id"},
        {LIB_Macros,    "macros", "macros"}
};

bool
libHasSyme(Lib lib, Syme syme)
{
        UShort  n = symeLibNum(syme);
        return  n < lib->symec && lib->symev[n] == syme;
}

bool
libCheckSymeNumber(Lib lib, Syme syme, UShort n)
{
        if (n == SYME_NUMBER_UNASSIGNED)
                bug("libCheckSymeNumber:  unassigned syme");
        if (n >= lib->symec)
                bug("libCheckSymeNumber:  syme out of range");
        if (syme && lib->symev[n] != syme)
                bug("libCheckSymeNumber:  wrong syme");

        return true;
}

bool
libCheckTypeNumber(Lib lib, TForm type, ULong n)
{
        if (n == TYPE_NUMBER_UNASSIGNED)
                bug("libCheckTypeNumber:  unassigned type");
        if (n >= lib->typec)
                bug("libCheckTypeNumber:  type out of range");
        if (type && lib->typev[n] != type)
                bug("libCheckTypeNumber:  wrong type");

        return true;
}

/*****************************************************************************
 *
 * :: Layout of the library file header (external entry points)
 *
 ****************************************************************************/

Lib
libNew(FileName fname, UByte rdOnly, FILE *f, Offset pos)
{
        Lib     lib;

        lib = (Lib) stoAlloc(OB_Lib, sizeof(*lib));

        lib->name       = fname.copy();
        lib->arent      = NULL;
        lib->rdOnly     = rdOnly;
        lib->intLoaded  = false;
        lib->idName     = NULL;
        lib->file       = f;
        lib->offset     = pos;
        lib->self       = NULL;

        if (lib->rdOnly)
                lib->stab = stabPushLevel(stabFile(), SrcPos::none, long0);

        lib->symec      = 0;
        lib->symev      = 0;
        lib->symes      = 0;
        lib->symep      = 0;
        lib->codev      = 0;
        lib->triggers   = 0;

        lib->typec      = 0;
        lib->typev      = 0;
        lib->types      = 0;
        lib->typep      = 0;
        lib->typeb      = 0;

        lib->constc     = 0;
        lib->constv     = 0;
        lib->constp     = 0;
        lib->unitb      = 0;
        lib->pos        = 0;
        lib->postbl     = 0;
        lib->unit       = 0;
        lib->formats    = 0;
        lib->localSymes = NULL;
        lib->macros     = NULL;
        libNewHeader(lib);

        return lib;
}

Lib
libExtract(FileName fname, FILE *f, Offset pos, Offset size)
{
        Offset payload = libExternalPayloadOffset(f, pos);
        if (payload == (Offset) -1)
                libFormatError(fname);
        Lib lib=libNew(fname, 2 | 1, f, payload);
        // Validate against the member boundary before the generic reader sees it.
        if (size >= 0) {
                ao29::Directory directory;
                if (size < libExtHdrSize || !ao29::readDirectory(f,payload,size-libExtHdrSize,directory))
                        libFormatError(fname);
        }
        return libGetHeader(lib);
}

Lib
libRead(FileName fname)
{
        Lib lib =  libExtract(fname, fileRbOpen(fname),  (Offset) 0);
        lib->rdOnly = 1;
        return lib;
}

Lib
libWrite(FileName fname)
{
        FILE *f = fileWubOpen(fname);
        if (!libWriteExternalHeader(f))
                comsgFatal(NULL, ALDOR_F_CantOpen, fname.unparseStaticWithout());
        return libNew(fname, false, f, (Offset) libExtHdrSize);
}

/*
 * Clear the cached syme information for lib.
 */

local void
libClearSymes(Lib lib)
{
        if (lib->symev)
                stoFree((void *) lib->symev);
        if (lib->symes)
                listFree<Syme>(lib->symes);
        if (lib->symep)
                stoFree((void *) lib->symep);
        if (lib->codev)
                stoFree((void *) lib->codev);
        if (lib->triggers)
                listFree<Syme>(lib->triggers);

        lib->symec = 0;
        lib->symev = 0;
        lib->symes = 0;
        lib->symep = 0;
        lib->codev = 0;
        lib->triggers = 0;
}

/*
 * Clear the cached type forms for lib.
 */

local void
libClearTypes(Lib lib)
{
        if (lib->typeb)
                (lib->typeb).free();
        if (lib->typev)
                stoFree((void *) lib->typev);
        if (lib->types)
                listFree<TForm>(lib->types);
        if (lib->typep)
                stoFree((void *) lib->typep);

        lib->typec = 0;
        lib->typev = 0;
        lib->typep = 0;
        lib->typeb = 0;
}

/*
 * Clear the cached foam information for lib.
 */
local void
libClearFoam(Lib lib)
{
        int     i;

        if (lib->unitb) {
                (lib->unitb).free();

                if (lib->formats)
                        foamFree(lib->formats);

                for (i = 0; i < lib->constc; i += 1)
                        if (lib->constv[i])
                                foamFree(lib->constv[i]);
        }
        if (lib->constv)
                stoFree((void *) lib->constv);
        if (lib->constp)
                stoFree((void *) lib->constp);
        if (lib->localSymes) {
                for (i = 0; i < lib->constc; ++i)
                        if (lib->localSymes[i]) stoFree(lib->localSymes[i]);
                stoFree(lib->localSymes);
        }

        lib->unitb      = 0;
        lib->localSymes = NULL;
        lib->unit       = 0;
        lib->formats    = 0;
        lib->constc     = 0;
        lib->constv     = 0;
        lib->constp     = 0;
}

local void
libClearPos(Lib lib)
{
        if (lib->pos) (lib->pos).free();
        if (lib->postbl) (lib->postbl).free();
        lib->pos = 0;
        lib->postbl = 0;
}

/*
 * The Lib structure should own its FILE *, FileName, List<Syme>, Buffer,
 * and any foam extracted from the Buffer.
 */
void
libClose(Lib lib)
{
        if (lib->rdOnly)
                stabFree(lib->stab);
        else
                libPutHeader(lib);

        if (!(lib->rdOnly & 2)) fclose(lib->file);
        libUnRegister(lib);
        (lib->name).free();

        libClearSymes(lib);
        libClearTypes(lib);
        libClearFoam(lib);
        libClearPos(lib);

        stoFree((void *) lib);
}

bool
libEqual(Lib lib1, Lib lib2)
{
        return (lib1->name).equals(lib2->name);
}

Hash
libHash(Lib lib)
{
        return strHash(libToString(lib));
}

/*****************************************************************************
 *
 * :: Finding and fudging libraries
 *
 ****************************************************************************/

/* This ought to be killed before starting a compile */

static Table<String, Lib> libLibTbl;

local Lib
libRegister(MutString name, Lib lib)
{
        if (libLibTbl == NULL)
                libLibTbl = Table<String, Lib>::create<strHash, strEqual>();

        libLibTbl.set(strCopy(name), lib);
        return lib;
}

local Lib
libGetRegistered(MutString name)
{
        if (libLibTbl == NULL)
                return NULL;

        return libLibTbl.get(name, nullptr);
}

local void
libUnRegister(Lib lib)
{
        MutString name;
        if (!libLibTbl) return;

        name =(lib->name).unparse();
        libLibTbl.drop(name);
}

Lib
libFrString(MutString name)
{
        Lib             lib;
        FileName        fn;

        libDEBUG(fprintf(dbOut, "Looking for library \"%s\"\n", name));

        if ((lib = libGetRegistered(name)) != NULL)
                return lib;

        if ((fn = fileRdFind(libSearchPath(), name, FTYPE_INTERMED)) != NULL)
                lib = libRead(fn);

        else if ((lib = arFind(arLibraryFiles(), name)) == NULL) {
                if (fintMode == FINT_LOOP)
                        comsgError(NULL, ALDOR_F_CantOpen, name);
                else
                        comsgFatal(NULL, ALDOR_F_CantOpen, name);
        }

        libRegister(name, lib);
        return lib;
}

local Lib
libFrArchive(Archive ar, MutString name)
{
        Lib lib;

        lib = arFindInArchive(ar, name);

        if (!lib)
                return libFrString(name);
        else
                return lib;
}

#define         libSymeMatch(lib,sym,code,s)    \
        (symeId(s) == (sym) && symeHash(s) == (code) && symeLib(s) == (lib))
#define         libCodeSyme(lib,i)              lib->symev[lib->codev[i]]

static Lib      libCmpLib = NULL;

int
libCmpCode(UShort *i, UShort *j)
{
        assert(libCmpLib);
        return symeHash(libCmpLib->symev[*i]) - symeHash(libCmpLib->symev[*j]);
}

local void
libCodeSort(Lib lib)
{
        UShort  i;

        /* Make sure all of the syme hash codes have been computed. */
        for (i = 0; i < lib->symec; i += 1) symeTypeCode(lib->symev[i]);

        libCmpLib = lib;
        lisort(lib->codev, lib->symec, sizeof(UShort),
               (int (*)(ConstPointer, ConstPointer)) libCmpCode);
        libCmpLib = NULL;
}

local UShort
libSymeIndex(Lib lib, Symbol sym, Hash code)
{
        UShort  lo = 0, hi = lib->symec;

        while (lo < hi) {
                UShort  mid = lo + ((hi - lo) >> 1);
                assert(lo <= mid && mid < hi);

                if (symeHash(libCodeSyme(lib, mid)) < code)
                        lo = mid + 1;
                else
                        hi = mid;
        }

        for (; lo < lib->symec && symeHash(libCodeSyme(lib, lo)) == code; ++lo)
                if (libSymeMatch(lib, sym, code, libCodeSyme(lib, lo)))
                        return lib->codev[lo];

        return lib->symec;
}

ULong
libSymeTypeNo(Lib lib, Symbol sym, Hash code)
{
        UShort  i = libSymeIndex(lib, sym, code);

        if (i < lib->symec) return lib->symep[i];

        bug("libSymeTypeNo:  cannot find '%s' in '%s'.",
            (sym).string(), libToStringShort(lib));
        return TYPE_NUMBER_UNASSIGNED;
}

local Syme
libSymeSyme(Lib nlib, Lib lib, Symbol sym, Hash code)
{
        UShort          i;
        Syme            syme = NULL;
        List<Syme>        symes;

        if (lib->codev) {
                i = libSymeIndex(lib, sym, code);
                if (i < lib->symec)
                        syme = lib->symev[i];
                else {
                        comsgFatal(NULL, ALDOR_E_ExplicitMsg,
                                   strPrintf("Required interface missing from `%s.ao' for `%s.ao'; rebuild provider and dependent objects.",
                                             libToStringShort(lib), libToStringShort(nlib)));
                        return syme;
                }
        }
        else if (lib->symes) {
                for (i = 0; i < lib->topc && !syme; i += 1)
                        if (libSymeMatch(lib, sym, code, lib->symev[i]))
                                syme = lib->symev[i];
        }

        for (symes = lib->triggers; symes && !syme; symes = cdr(symes))
                if (libSymeMatch(lib, sym, code, symes->first))
                        syme = symes->first;

        if (!syme) {
                syme = symeNewLib(SYME_Trigger, sym, (TForm) nlib, lib);
                symeSetHash(syme, code);
                listPush(Syme, syme, lib->triggers);
        }

        return syme;
}

Syme
libLibrarySyme(Lib lib)
{
        String id;

        if (strEqual(libGetFileId(lib), "axiom"))
                id = libToStringShort(lib);
        else
                id = libGetFileId(lib);

        if (lib->self == NULL) {
                MutString  name = strPrintf("%s Lib", id);
                Symbol  sym = Symbol::intern(name);
                Syme    syme = stabGetLibrary(sym);

                if (syme == NULL)
                        syme = stabDefLibrary(stabFile(), sym, tfType, lib);
                lib->self = syme;
        }
        return lib->self;
}

bool
libIsBasicLib(Lib lib)
{
        return strEqual(libToStringShort(lib), "basic");
}

/*****************************************************************************
 *
 * :: Library statistics
 *
 ****************************************************************************/

List<MutString>
libDependencies(FileName fname)
{
        List<MutString> names;
        List<Lib> libs;
        Lib     lib;

        lib = libRead(fname);
        libGetAllSymes(lib);
        libs = libGetDependencies(lib);

        names = listNil<MutString>;
        while (libs != listNil<Lib>) {
                names = listCons<MutString>(strCopy(libGetFileId(car(libs))), names);
                libs = cdr(libs);
        }

        libClose(lib);
        return names;
}

LibStats
libStats(FileName fname, LibStats libstats)
{
        Lib     lib;
        int     i;

        libstats->libSize = fileSize(fname);

        lib = libRead(fname);
        for (i = LIB_NAME_START; i < LIB_NAME_LIMIT; i++)
                libstats->sectSize[i] = libSectLength(lib, i);

        libClose(lib);

        return libstats;
}

LibStats
libStatsClear(LibStats libstats)
{
        int     i;

        libstats->libSize = 0;
        for (i = LIB_NAME_START; i < LIB_NAME_LIMIT; i++)
                libstats->sectSize[i] = 0;
        /* !! Free libstats->dependencies */

        return libstats;
}

LibStats
libStatsIncrement(LibStats libtot, LibStats libincr)
{
        int     i;

        libtot->libSize += libincr->libSize;
        for (i = LIB_NAME_START; i < LIB_NAME_LIMIT; i++)
                libtot->sectSize[i] += libincr->sectSize[i];

        return libtot;
}


/*****************************************************************************
 *
 * :: Functions for manipulating the library header.
 *
 ****************************************************************************/

local Lib
libNewHeader(Lib lib)
{
        UShort i, n;

        /* Initialize the header. */
        lib->hdr.magic       = libHdrMagic;
        lib->hdr.verMajor    = libMajorVersion;
        lib->hdr.verMinor    = libMinorVersion;
        lib->hdr.numSect     = 0;
        lib->hdr.boxProfile  = 0;

        /* Initialize the sections. */
        for( i = LIB_INDEX_START; i < LIB_HDR_LIMIT; i += 1 ) {
                libIndexSect(lib, i).name    = LIB_INDEX_LIMIT;
                libIndexSect(lib, i).offset  = 0;
                libIndexSect(lib, i).length  = 0;
                libIndexSect(lib, i).rawLength = 0;
                libIndexSect(lib, i).codec = 0;
                libIndexSect(lib, i).checksum = 0;
        }

        /* Initialize the section name -> index mapping. */
        for( n = LIB_NAME_START; n < LIB_HDR_LIMIT; n += 1 )
                libNameIndex(lib, n) = LIB_INDEX_LIMIT;

        return(lib);
}

local bool
libChkHeader(Lib lib)
{
        UShort i;
        if (!foamBoxProfileSupported(lib->hdr.boxProfile, optScalarTarget()))
                comsgFatal(
                        NULL, ALDOR_E_ExplicitMsg,
                        strPrintf(
                                "FOAM Box representation profile in `%s' does not match selected target",
                                libToStringStatic(lib)));

        /* Check magic number. */
        if( lib->hdr.magic != libHdrMagic ) {
                libError(lib, ALDOR_E_LibBadMagic);
                return false;
        }

        /* Check version numbers. */
        if( lib->hdr.verMajor != libMajorVersion ||
            lib->hdr.verMinor > ao29::maximumMinor )
                comsgFatal(NULL, ALDOR_F_LibBadVersion,
                        libToStringStatic(lib),
                        libMajorVersion, libMinorVersion,
                        lib->hdr.verMajor, lib->hdr.verMinor);

        /* Check the number of sections. */
        if( !(lib->hdr.numSect <= LIB_INDEX_LIMIT) ) {
                libError(lib, ALDOR_E_LibBadNumSect);
                return false;
        }

        /* Check the section names. */
        for( i = LIB_INDEX_START; i < lib->hdr.numSect; i += 1 ) {
                LibSectName n = libIndexName(lib, i);

                if( n >= LIB_NAME_LIMIT ) {
                        libError(lib, ALDOR_E_LibBadSectName);
                        return false;
                }
                if( libNameIndex(lib, n) != i )
                        bug( "Index[Name[i]] != i" );
        }

#if 0
        /* Check the section indices. */
        for( n = LIB_NAME_START; n < LIB_NAME_LIMIT; n += 1 ) {
                UShort i = libNameIndex(lib, n);

                if( i != LIB_INDEX_LIMIT ) {
                        if( !(i < lib->hdr.numSect) )
                                bug( "Bad section index" );
                        if( libIndexName(lib, i) != n )
                                bug( "Name[Index[n]] != n" );
                }
        }
#endif
        /* Check initial section header. */
        if( libIndexSect(lib, LIB_INDEX_START).offset != libHdrSize ) {
                libError(lib, ALDOR_E_LibBadSectHdr);
                return false;
        }

        /* Check remaining section headers. */
        for( i = LIB_INDEX_START + 1; i < lib->hdr.numSect; i += 1 )
                if( libIndexSect(lib, i).offset !=
                    libIndexSect(lib, i-1).offset +
                    libIndexSect(lib, i-1).length ) {
                        libError(lib, ALDOR_E_LibBadSectHdr);
                        return false;
                }

        return true;
}

local Lib
libPutHeader(Lib lib)
{
        ao29::Directory directory;
        directory.minor=unsigned(lib->hdr.verMinor);
        directory.boxProfile=lib->hdr.boxProfile;
        for (unsigned i=0; i<lib->hdr.numSect; ++i) {
                const auto &s=lib->hdr.Section[i];
                directory.sections.push_back({unsigned(s.name),s.codec,
                    std::uint64_t(s.offset),std::uint64_t(s.length),s.rawLength,s.checksum});
        }
        if (!ao29::writeDirectory(lib->file,lib->offset,directory))
                libFormatError(lib->name);
        return lib;
}

Lib
libGetHeader(Lib lib)
{
        ao29::Directory directory;
        if (fseek(lib->file,0,SEEK_END)!=0) goto invalid;
        {
                long end=ftell(lib->file);
                if (end<lib->offset || !ao29::readDirectory(lib->file,lib->offset,end-lib->offset,directory))
                        goto invalid;
        }
        libNewHeader(lib);
        lib->hdr.verMinor=directory.minor;
        lib->hdr.boxProfile=directory.boxProfile;
        lib->hdr.numSect=directory.sections.size();
        for (unsigned i=0; i<directory.sections.size(); ++i) {
                const auto &s = directory.sections[i];
                auto       &dst = lib->hdr.Section[i];
                if (s.offset>LONG_MAX || s.storedSize>LONG_MAX) goto invalid;
                dst.name = s.name;
                dst.offset = s.offset;
                dst.length = s.storedSize;
                dst.rawLength = s.rawSize;
                dst.codec = s.codec;
                dst.checksum = s.checksum;
                libNameIndex(lib,s.name)=i;
        }
        if (!libChkHeader(lib)) goto invalid;
        return lib;
invalid:
        libFormatError(lib->name);
        return NULL;
}

/*****************************************************************************
 *
 * :: Functions for manipulating library sections.
 *
 ****************************************************************************/

/* Add a section to the library header.
 * Return the buffer to be used to collect the section.
 */
local Buffer
libAddSection(Lib lib, LibSectName name)
{
        UShort i = lib->hdr.numSect;

        /* Make sure we have room for the new section. */
        if( i == LIB_INDEX_LIMIT ) {
                libError(lib, ALDOR_E_LibSectLimit);
                return 0;
        }

        /* Make sure we haven't written this section before. */
        assert(name < LIB_NAME_LIMIT);
        if( libNameIndex(lib, name) != LIB_INDEX_LIMIT ) {
                libError(lib, ALDOR_E_LibSectDup);
                return 0;
        }

        lib->hdr.numSect += 1;
        libNameIndex(lib, name) = i;
        libSetIndexName(lib, i, name);
        libIndexSect(lib, i).length = -1;
        if (i && libIndexSect(lib,i-1).offset > LONG_MAX-libIndexSect(lib,i-1).length)
                libFormatError(lib->name);
        libIndexSect(lib, i).offset =
                (i == 0) ? libHdrSize
                         : libIndexSect(lib, i-1).offset +
                           libIndexSect(lib, i-1).length;

        libVerboseDEBUG({
                fprintf(dbOut, "Putting %s section \"%s\":\t", FTYPE_INTERMED,
                       libSectInfo(name).str);
        });

        return Buffer::create();
}

/* Write the contents of buf to lib->file as the named section. */
local void
libPutSection(Lib lib, LibSectName name, Buffer buf)
{
        int cc=buf.position();
        if (cc<0 || std::uint64_t(cc)>ao29::maximumSectionSize)
                libFormatError(lib->name);
        auto encoded=ao29::encode(buf.chars(),cc);
        auto &section=libIndexSect(lib,libNameIndex(lib,name));
        if (!ao29::seek(lib->file,lib->offset,section.offset)) libFormatError(lib->name);
        /* Empty vectors may have null data. fwrite still requires a valid
         * buffer pointer even when the byte count is zero. */
        if (!encoded.bytes.empty() &&
            fwrite(encoded.bytes.data(),1,encoded.bytes.size(),lib->file)!=encoded.bytes.size())
                libFormatError(lib->name);
        section.length = encoded.bytes.size();
        section.rawLength = cc;
        section.codec = encoded.entry.codec;
        section.checksum = encoded.entry.checksum;
        buf.free();
        libVerboseDEBUG(fprintf(dbOut,"%12d bytes\n",cc));

        return;
}

static Buffer   LibStaticSectBuffer = 0;

local Buffer
libGetSection(Lib lib, LibSectName name, bool stat)
{
        Offset  cc;
        MutString  s;
        Buffer  buf;

        if (!libHasSection(lib, name)) return 0;

        libVerboseDEBUG(fprintf(dbOut, "Getting %s section \"%s\":\t",
                        FTYPE_INTERMED, libSectInfo(name).str));

        const auto &section=libIndexSect(lib,libNameIndex(lib,name));
        ao29::Section entry{unsigned(name),section.codec,std::uint64_t(section.offset),
            std::uint64_t(section.length),section.rawLength,section.checksum};
        std::vector<unsigned char> bytes;
        if (!ao29::readSection(lib->file,lib->offset,entry,bytes))
                libFormatError(lib->name);
        cc=bytes.size();
        if (stat) {
                if (LibStaticSectBuffer == 0) LibStaticSectBuffer=Buffer::create();
                LibStaticSectBuffer.need(cc);
                s = LibStaticSectBuffer.chars();
                buf = LibStaticSectBuffer;
        }
        else {
                s = strAlloc(cc);
                buf = Buffer::capture(s, cc);
        }
        if (cc) memcpy(s,bytes.data(),cc);
        buf.start();
        return buf;
}

local bool
libHasSection(Lib lib, LibSectName name)
{
        return libNameIndex(lib,name) < lib->hdr.numSect;
}

/*****************************************************************************
 *
 * :: Layout of id section
 *
 ****************************************************************************/

void
libPutFileId(Lib lib, MutString fileId)
{
        Buffer buf = libAddSection(lib, LIB_Id);

        if (buf) {
                buf.writeString(fileId);
        }
        libPutSection(lib, LIB_Id, buf);
}

MutString
libGetFileId(Lib lib)
{
        Buffer buf;

        if (lib->idName == NULL) {
                buf = libGetSection(lib, LIB_Id, true);
                lib->idName = buf.readString();
        }
        return lib->idName;
}


/*****************************************************************************
 *
 * :: Layout of syme section
 *
 ****************************************************************************/

#define LIB_SPECIAL_MASK        ((UByte) 0x20)  /* Special foam op? */
#define LIB_DEF_MASK            ((UByte) 0x40)  /* Has default? */
#define LIB_TOP_MASK            ((UByte) 0x80)  /* Exported at top level? */
#define LIB_BITS_MASK           \
        (LIB_DEF_MASK | LIB_TOP_MASK | LIB_SPECIAL_MASK)

#define         libGetSymeIndex(buf, i)         ((i) = buf.readUShort())

local bool              libSymeIsFile           (Lib, Syme);
local bool              libSymeIsLazy           (Lib, Syme);
local bool              libSymeIsLocal          (Lib, Syme);
local bool              libSymeWasLocal         (Lib, Syme);

bool
libSymeIsTop(Lib lib, Syme syme)
{
        if (libSymeIsFile(lib, syme))
                return true;

        while (symeExtension(syme))
                syme = symeExtension(syme);

        if (!symeTop(syme))
                return false;

        if (symeLib(syme) == NULL || symeLib(syme) == lib)
                return true;

        return false;
}

local bool
libSymeIsFile(Lib lib, Syme syme)
{
        return symeIsLibrary(syme) || symeIsArchive(syme);
}

local bool
libSymeIsLazy(Lib lib, Syme syme)
{
        return !(libSymeIsFile(lib, syme) || libSymeIsLocal(lib, syme));
}

local bool
libSymeIsLocal(Lib lib, Syme syme)
{
        if (libSymeIsFile(lib, syme))
                return false;

        /* if it is then symeCloseOverDetails is wrong! */
        assert(symeLib(syme) != lib);

        /*
         * These two lines are a hack to nuke the
         * implementation details.  Should really hang on to them.
         */
        if (symeImpl(syme) && implIsBranch(symeImpl(syme)))
                symeClrConstNum(syme);

        if (symeImpl(syme) && implIsCond(symeImpl(syme)))
                symeClrConstNum(syme);

        if (symeLib(syme) == NULL || symeLib(syme) == lib)
                return true;

        if (symeConstLib(syme) == lib)
                return true;
        if (symeIsExport(syme)
            && symeConstLib(symeOriginal(syme)) != symeConstLib(syme)
            && symeConstNum(syme) != SYME_NUMBER_UNASSIGNED)
                return true;

        if (symeIsExtend(syme) && syme->lib != NULL)
                return false;

        if (symeIsExport(syme) || symeIsParam(syme) || symeIsSelf(syme))
                return false;

        if (symeIsImport(syme) && tfIsLazyExporter(symeExporter(syme)))
                return false;

        return true;
}

local bool
libSymeWasLocal(Lib lib, Syme syme)
{
        if (libSymeIsFile(lib, syme))
                return false;

        return symeLib(syme) == NULL || symeLib(syme) == lib;
}

/*****************************************************************************
 *
 * :: libRepSymes
 *
 ****************************************************************************/

local void      libRepSymeNames         (FILE *, Lib, bool);
local void      libRepSymeKinds         (FILE *, Lib, bool);
local void      libRepSymeFiles         (FILE *, Lib, bool);
local void      libRepSymeLazys         (FILE *, Lib, bool);
local void      libRepSymeTypes         (FILE *, Lib, bool);
local void      libRepSymeSymes         (FILE *, Lib, bool);
local void      libRepSymeTwins         (FILE *, Lib, bool);
local void      libRepSymeExts          (FILE *, Lib, bool);
local void      libRepSymeDocs          (FILE *, Lib, bool);

void
libRepSymes(FILE * f, Lib lib, bool top)
{
        /*
         * This routine might be invoked when only the top-level
         * library symes have been filled in. If this happens
         * then you had better make sure that `top == true'
         * otherwise bad things will happen.
         */
        fnewline(f);
        libRepSymeNames(f, lib, top);
        fnewline(f);
        libRepSymeKinds(f, lib, top);
        fnewline(f);
        libRepSymeFiles(f, lib, top);
        fnewline(f);
        libRepSymeLazys(f, lib, top);
        fnewline(f);
        libRepSymeTypes(f, lib, top);
        fnewline(f);
        libRepSymeSymes(f, lib, top);
        fnewline(f);
        libRepSymeTwins(f, lib, top);
        fnewline(f);
        libRepSymeExts(f, lib, top);
        fnewline(f);
        libRepSymeDocs(f, lib, top);
        fnewline(f);
        fnewline(f);
}

local void
libRepSymeNames(FILE * f, Lib lib, bool top)
{
        UShort  i, symec = top ? lib->topc : lib->symec;

        (void)fprintf(f, "Names (%s):\n", top ? "top level only" : "");

        for (i = 0; i < symec; i += 1) {
                Syme    syme = lib->symev[i];
                (void)fprintf(f, "\t%s\n", symeString(syme));
        }
}

local void
libRepSymeKinds(FILE * f, Lib lib, bool top)
{
        UShort  i, symec = top ? lib->topc : lib->symec;

        (void)fprintf(f, "Kinds (%s):\n", top ? "top level only" : "");

        for (i = 0; i < symec; i += 1) {
                Syme    syme = lib->symev[i];
                (void)fprintf(f, "\t%s\n", symeTagToStr(symeKind(syme)));
        }
}

local void
libRepSymeFiles(FILE * f, Lib lib, bool top)
{
        UShort  i, symec = top ? lib->topc : lib->symec;

        (void)fprintf(f, "Files (%s):\n", top ? "top level only" : "");

        for (i = 0; i < symec; i += 1) {
                Syme    syme = lib->symev[i];
                MutString  s = NULL;

                if (!libSymeIsFile(lib, syme)) continue;

                if (symeIsLibrary(syme))
                        s = libToStringStatic(symeLibrary(syme));
                if (symeIsArchive(syme))
                        s = arToStringStatic(symeArchive(syme));

                if (s) (void)fprintf(f, "\t%s\n", s);
        }
}

local void
libRepSymeLazys(FILE * f, Lib lib, bool top)
{
        UShort  i, symec = top ? lib->topc : lib->symec;

        (void)fprintf(f, "Lazys (%s):\n", top ? "top level only" : "");

        for (i = 0; i < symec; i += 1) {
                Syme    syme = lib->symev[i];
                Hash    hash = symeTypeCode(syme);

                if (libSymeIsFile(lib, syme))
                        (void)fprintf(f, "\tFile.\n");
                else if (libSymeWasLocal(lib, syme))
                        (void)fprintf(f, "\tLocal.\n");
                else
                        (void)fprintf(f, "\tLazy:  0x%08x  %s\n",
                                (unsigned int)hash,
                                libToStringStatic(symeLib(syme)));
        }
}

local void
libRepSymeTypes(FILE * f, Lib lib, bool top)
{
        UShort  i, symec = top ? lib->topc : lib->symec;

        (void)fprintf(f, "Types (%s):\n", top ? "top level only" : "");

        /* Check that we actually have some types ... */
        if (!(lib->symep)) return;

        for (i = 0; i < symec; i += 1) {
                Syme    syme = lib->symev[i];
                ULong   n = lib->symep[i];

                if (!libSymeWasLocal(lib, syme)) continue;

                if (symeIsImport(syme))
                        (void)fprintf(f, "\t0x%08lx  (Import)\n", n);
                else if (symeIsSelf(syme))
                        (void)fprintf(f, "\t0x%08lx  (Self)\n", n);
                else
                        (void)fprintf(f, "\t0x%08lx\n", n);
        }
}

local void
libRepSymeSymes(FILE * f, Lib lib, bool top)
{
        UShort  i, symec = top ? lib->topc : lib->symec;

        (void)fprintf(f, "Symes (%s):\n", top ? "top level only" : "");

        for (i = 0; i < symec; i += 1) {
                Syme            syme = lib->symev[i];
                List<Syme>        symes = symeInlined(syme);

                /* Do we have any symes? */
                if (!symes) continue;

                (void)fprintf(f, "\t");
                for (; symes; symes = cdr(symes))
                        (void)fprintf(f, " %d", symeLibNum(car(symes)));
                (void)fprintf(f, ".\n");
        }
}

local void
libRepSymeTwins(FILE * f, Lib lib, bool top)
{
        UShort  i, symec = top ? lib->topc : lib->symec;

        (void)fprintf(f, "Twins (%s):\n", top ? "top level only" : "");

        for (i = 0; i < symec; i += 1) {
                Syme            syme = lib->symev[i];
                List<Syme>        symes = symeTwins(syme);

                /* Do we have any symes? */
                if (!symes) continue;

                (void)fprintf(f, "\t");
                for (; symes; symes = cdr(symes))
                        (void)fprintf(f, " %d", symeLibNum(car(symes)));
                (void)fprintf(f, ".\n");
        }
}

local void
libRepSymeExts(FILE * f, Lib lib, bool top)
{
        UShort  i, symec = top ? lib->topc : lib->symec;

        (void)fprintf(f, "Extendees (%s):\n", top ? "top level only" : "");

        for (i = 0; i < symec; i += 1) {
                Syme            syme = lib->symev[i];
                List<Syme>        symes;

                if (!symeIsExtend(syme)) continue;

                /* Do we have any symes? */
                if (!(symes = symeExtendee(syme))) continue;

                (void)fprintf(f, "\t");
                for (; symes; symes = cdr(symes))
                        (void)fprintf(f, " %d", symeLibNum(car(symes)));
                (void)fprintf(f, ".\n");
        }
}

local void
libRepSymeDocs(FILE * f, Lib lib, bool top)
{
        UShort  i, symec = top ? lib->topc : lib->symec;

        (void)fprintf(f, "Documentation (%s):\n", top ? "top level only" : "");

        for (i = 0; i < symec; i += 1) {
                Syme    syme = lib->symev[i];
                Doc     doc;

                if (!symeIsExport(syme)) continue;

                doc = symeComment(syme);
                if (doc != Doc::none)
                        (void)fprintf(f, "%s\n\n", doc.string());
        }
}

/*****************************************************************************
 *
 * :: Dependencies
 *
 ****************************************************************************/

local List<Lib>
libGetDependencies(Lib lib)
{
        List<Lib>  libs = listNil<Lib>;
        int i;

        for (i = 0; i < lib->symec; i++) {
                Syme syme = lib->symev[i];
                if (!symeIsArchive(syme) && !symeIsLibrary(syme)) {
                        Lib tlib;
                        tlib = symeLib(syme);
                        if (lib != tlib && !listMemq<Lib>(libs, tlib))
                                libs = listCons<Lib>(tlib, libs);
                        tlib = symeConstLib(syme);
                        if (lib != tlib && !listMemq<Lib>(libs, tlib))
                                libs = listCons<Lib>(tlib, libs);
                }
        }
        return libs;
}


/*****************************************************************************
 *
 * :: libPutSymes
 *
 ****************************************************************************/

local void      libInitSymev            (Lib);
local void      libPutSymeNames         (Lib);
local void      libPutSymeKinds         (Lib);
local void      libPutSymeFiles         (Lib);
local void      libPutSymeLazys         (Lib);
local void      libPutSymeTypes         (Lib);
local void      libPutSymeSymes         (Lib);
local void      libPutSymeTwins         (Lib);
local void      libPutSymeExts          (Lib);
local void      libPutSymeDocs          (Lib, const aldor::documentation::Document *);
local void      libPutSymev             (Lib);

extern void     libCheckSymes           (Lib);

// Scalar storage retains AO29.2; the new C/D entry/transfer contract requires
// AO29.3 so storage-only readers cannot import a callable with the wrong ABI.
local unsigned
libFoamMinor(Foam foam)
{
        if (!foam)
                return 0;
        unsigned minor = foamTag(foam) == FOAM_RepCell ? 2 : 0;
        if (foamTag(foam) == FOAM_Prog && foamProgBoxProfile(foam))
                minor = 7;
        if (foamTag(foam) == FOAM_BCall &&
            foam->foamBCall.op >= FOAM_BVal_RepCellLow &&
            foam->foamBCall.op <= FOAM_BVal_DataCall)
                minor = 3;
        // Unicode byte literals need the byte-preserving hosted constructor,
        // and names need Unicode-aware emitters. Old readers must reject early.
        if (foamTag(foam) == FOAM_Arr && foam->foamArr.baseType == FOAM_Char)
                for (int i = 0; i < foamArgc(foam) - 1; ++i)
                        if ((unsigned char) foam->foamArr.eltv[i] >= 128 ||
                            ((unsigned char) foam->foamArr.eltv[i] < 32 &&
                             i + 2 < foamArgc(foam) &&
                             foam->foamArr.eltv[i + 1] >= '0' &&
                             foam->foamArr.eltv[i + 1] <= '7'))
                                minor = std::max(minor, 4u);
        String af = foamInfo(foamTag(foam)).argf;
        for (int i = 0, fi = 0; i < foamArgc(foam); ++i, ++fi) {
                if (af[fi] == '*')
                        --fi;
                if (af[fi] == 't' && foamArgv(foam)[i].data == FOAM_RepCell)
                        minor = std::max(minor, 2u);
                if (af[fi] == 's') {
                        for (const unsigned char *s =
                                     (const unsigned char *) foamArgv(foam)[i]
                                             .str;
                             s && *s; ++s) {
                                if (*s >= 128)
                                        minor = std::max(minor, 5u);
                                else if (*s < 32 || *s == 127)
                                        minor = std::max(minor, 4u);
                        }
                }
                if (af[fi] == 'C')
                        minor = std::max(minor,
                                         libFoamMinor(foamArgv(foam)[i].code));
        }
        return minor;
}

List<Syme>
libPutSymes(Lib lib, List<Syme> symes, Foam foam,
            const aldor::documentation::Document *documentation)
{
        lib->hdr.boxProfile = foamRequireBoxProfile(foam);
        lib->hdr.verMinor =
                std::max(unsigned(lib->hdr.verMinor), libFoamMinor(foam));
        libDEBUG({
                fprintf(dbOut, "libPutSymes:");
                fnewline(dbOut);
                listPrint<Syme>(dbOut, symes, symePrint);
        });

        /* symeListClosure sets up the cached syme/type lists. */
        auto roots = listCopy<Syme>(symes);
        if (documentation)
                roots = listNConcat<Syme>(roots, aldor::documentation::docMeanings(*documentation));
        symeListClosure(lib, roots);
        listFree<Syme>(roots);
        otTransferFoamInfo(lib->symes, foam);

        /* Allocate the syme/type vectors. */
        libInitSymev(lib);
        // Semantic dependencies can carry a target-derived export even when
        // no provider body was requested for inlining in this compilation.
        auto dependencies = libGetDependencies(lib);
        for (auto ds = dependencies; ds; ds = cdr(ds))
                if (car(ds))
                        lib->hdr.boxProfile = foamRequireBoxProfile(
                                foam, lib->hdr.boxProfile
                                              ? lib->hdr.boxProfile
                                              : car(ds)->hdr.boxProfile);
        listFree<Lib>(dependencies);
        for (int i = 0; i < lib->symec; ++i)
                if (symeIsLibrary(lib->symev[i])) {
                        Lib dependency = symeLibrary(lib->symev[i]);
                        if (dependency && dependency->hdr.boxProfile)
                                lib->hdr.boxProfile = foamRequireBoxProfile(
                                        foam, dependency->hdr.boxProfile);
                }
        if (lib->hdr.boxProfile)
                lib->hdr.verMinor = std::max(unsigned(lib->hdr.verMinor), 7u);

        /* Produce the symbol name section. */
        libPutSymeNames(lib);

        /* Produce the syme kind section. */
        libPutSymeKinds(lib);

        /* Produce the file section. */
        libPutSymeFiles(lib);

        /* Produce the lazy section. */
        libPutSymeLazys(lib);

        /* Produce the type section. */
        libPutSymeTypes(lib);

        /* Produce the symes inlined section. */
        libPutSymeSymes(lib);

        /* Produce the syme twins section. */
        libPutSymeTwins(lib);

        /* Compute the extendee offset information. */
        libPutSymeExts(lib);

        /* Compute the doc offset information. */
        libPutSymeDocs(lib, documentation);

        /* Produce the constant-sized information section. */
        libPutSymev(lib);


        /* Check that all symes have valid libNums */
        assert(libValidateSymes(lib->symes));
        assert(libValidateSymes(tfType->symes));

        libRepDEBUG(libRepSymes(dbOut, lib, false));

        libConstDEBUG({
                List<Syme> tmp = lib->symes;
                Syme     syme;

                int i=0;
                while (tmp != listNil<Syme>) {
                        syme = tmp->first;
                        tmp  = tmp->rest;
                        printf("%d: %s %s %ld %s (%s %s . %ld)\n",
                               i,
                               libSymeIsLocal(lib, syme) ? "O" : "Z",
                               symeInfo[symeKind(syme)].str,
                               syme->hash,
                               syme->id.string(),
                               (symeLib(syme) == NULL || symeLib(syme) == lib )
                                 ? "Local"
                                 :  libGetFileId(symeLib(syme)),
                               symeConstLib(syme)
                                 ? libGetFileId(symeConstLib(syme))
                                 : "Local",
                               symeConstNum(syme));
                        i++;
                }
        });

        libConstDEBUG({
                int i;
                for (i = 0; i<lib->typec; i++) {
                        printf("(%d: \n", i);
                        tfPrintDb(lib->typev[i]);
                        printf(")\n");
                }
                });
        return symes;
}

local void
libInitSymev(Lib lib)
{
        List<Syme>        sl;
        List<TForm>       tl;
        UShort          i, symec = 0, topc = 0;
        ULong           typec;

        lib->symev = (Syme  *) stoAlloc(OB_Other, lib->symec * sizeof(Syme));
        lib->symep = (ULong *) stoAlloc(OB_Other, lib->symec * sizeof(ULong));
        lib->codev = (UShort*) stoAlloc(OB_Other, lib->symec * sizeof(UShort));

        /* Fill symev with the symes provided by symeListClosure. */
        for (sl = lib->symes; sl; sl = cdr(sl)) {
                i = libSymeIsTop(lib, car(sl)) ? topc++ : lib->topc + symec++;
                lib->symev[i] = car(sl);
                lib->symep[i] = TYPE_NUMBER_UNASSIGNED;
                lib->codev[i] = i;
                symeSetLibNum(car(sl), i);
        }
        assert(lib->topc == topc);
        assert(lib->symec == topc + symec);

        lib->typev = (TForm *) stoAlloc(OB_Other, lib->typec * sizeof(TForm));

        for (typec = 0, tl = lib->types; tl; typec += 1, tl = cdr(tl)) {
                lib->typev[typec] = car(tl);
                car(tl)->libNum = typec;
        }
        assert(lib->typec == typec);
}

local void
libPutSymeNames(Lib lib)
{
        Table<Symbol, ULong> tbl;
        UShort  i, symec = lib->symec, topc = lib->topc;
        Buffer  buf = libAddSection(lib, LIB_Name);

        if (!buf) return;

        BUF_PUT_HINT(buf, symec);
        BUF_PUT_HINT(buf, topc);

        /* Write the syme name positions. */

        tbl = Table<Symbol, ULong>::create();

        for (i = 0; i < symec; i += 1) {
                Syme    syme = lib->symev[i];
                Symbol  sym = symeId(syme);
                UShort  pos = (UShort) tbl.get(sym, (ULong) symec);

                if (pos == symec)
                        tbl.set(sym, (ULong) i);
                else {
                        assert(pos < i);
                        BUF_PUT_HINT(buf, i);
                        BUF_PUT_HINT(buf, pos);
                }
        }

        BUF_PUT_HINT(buf, symec);

        /* Write the symbol names. */

        for (i = 0; i < symec; i += 1) {
                Syme    syme = lib->symev[i];
                Symbol  sym = symeId(syme);
                UShort  pos = (UShort) tbl.get(sym, (ULong) symec);

                if (pos == i) {
                        String s = symeString(syme);
                        for (const unsigned char *p = (const unsigned char *) s;
                             *p; ++p)
                                if (*p<32 || *p>=127)
                                        lib->hdr.verMinor=std::max(unsigned(lib->hdr.verMinor),*p>=128 ? 5u : 4u);
                        Length  l = strLength(s) + 1;
                        buf.writeChars(l, s);
                }
        }

        tbl.free();

        libPutSection(lib, LIB_Name, buf);
}

local void
libPutSymeKinds(Lib lib)
{
        UShort  i, symec = lib->symec;
        Buffer  buf = libAddSection(lib, LIB_Kind);

        if (!buf) return;

        for (i = 0; i < symec; i += 1) {
                Syme    syme = lib->symev[i];
                UByte   kind = (UByte) SYME_LIMIT;

                if (libSymeIsLocal(lib, syme))
                        kind = (UByte) symeKind(syme);

                BUF_PUT_BYTE(buf, kind);
        }

        libPutSection(lib, LIB_Kind, buf);
}

local void
libPutSymeFiles(Lib lib)
{
        UShort  i, symec = lib->symec;
        Buffer  buf = libAddSection(lib, LIB_File);

        if (!buf) return;

        for (i = 0; i < symec; i += 1) {
                Syme    syme = lib->symev[i];
                UByte   kind = (UByte) symeKind(syme);
                MutString  s = NULL;
                Length  l;

                if (!libSymeIsFile(lib, syme)) continue;

                if (symeKind(syme) == SYME_Library)
                        s = libToStringStatic(symeLibrary(syme));
                if (symeKind(syme) == SYME_Archive)
                        s = arToStringStatic(symeArchive(syme));

                l = strLength(s) + 1;
                BUF_PUT_HINT(buf, i);
                BUF_PUT_BYTE(buf, kind);
                buf.writeChars(l, s);
        }

        BUF_PUT_HINT(buf, symec);

        libPutSection(lib, LIB_File, buf);
}

local void
libPutSymeLazys(Lib lib)
{
        UShort  i, symec = lib->symec;
        Buffer  buf = libAddSection(lib, LIB_Lazy);

        if (!buf) return;

        for (i = 0; i < symec; i += 1) {
                Syme    syme = lib->symev[i], lsyme;
                UShort  n;
                Hash    hash;

                if (!libSymeIsLazy(lib, syme)) continue;

                lsyme = libLibrarySyme(symeLib(syme));
                n     = symeLibNum(lsyme);
                hash  = symeTypeCode(syme);

                assert(libCheckSymeNumber(lib, lsyme, n));

                BUF_PUT_HINT(buf, i);
                BUF_PUT_HINT(buf, n);
                BUF_PUT_SINT(buf, hash);
        }

        BUF_PUT_HINT(buf, symec);

        libPutSection(lib, LIB_Lazy, buf);
}

local void
libPutSymev(Lib lib)
{
        UShort  i, symec = lib->symec, *symecs;
        Buffer  buf = libAddSection(lib, LIB_Syme);

        if (!buf) return;

        /* Heap allocate since cannot use enum val as size for stack alloc. */
        symecs = (UShort *) stoAlloc(OB_Other, SYME_LIMIT * sizeof(*symecs));
        for (i = 0; i < SYME_LIMIT; i += 1) symecs[i] = 0;

        libCodeSort(lib);

        for (i = 0; i < symec; i += 1) {
                Syme    syme = lib->symev[i];
                UByte   b;
                UShort  s;
                ULong   l;

                symecs[symeKind(syme)] += 1;

                b = (UByte) symeKind(syme);
                if (libSymeIsLazy(lib, syme))
                        b = (UByte) symeKind(symeOriginal(syme));
                if (symeIsSpecial(syme)) b |= LIB_SPECIAL_MASK;
                if (symeHasDefault(symeOriginal(syme))) b |= LIB_DEF_MASK;
                if (symeTop(syme)) b |= LIB_TOP_MASK;
                BUF_PUT_BYTE(buf, b);

                l = symeTypeCode(syme);
                BUF_PUT_SINT(buf, l);

                l = lib->symep[i];
                BUF_PUT_SINT(buf, l);

                s = lib->codev[i];
                BUF_PUT_HINT(buf, s);

                l = (ULong) symeConstInfo(syme);
                BUF_PUT_SINT(buf, l);

                l = symeHashNum(syme);
                BUF_PUT_SINT(buf, l);

                if (symeConstLib(syme)) {
                        Syme    lsyme = libLibrarySyme(symeConstLib(syme));
                        s = symeLibNum(lsyme);
                        assert(libCheckSymeNumber(lib, lsyme, s));
                }
                else
                        s = SYME_NUMBER_UNASSIGNED;
                BUF_PUT_HINT(buf, s);

                if (libSymeIsLocal(lib, syme) && symeExtension(syme)) {
                        Syme    xsyme = symeExtension(syme);
                        s = symeLibNum(xsyme);
                        assert(libCheckSymeNumber(lib, xsyme, s));
                        symeSetExtension(syme, NULL);
                }
                else
                        s = SYME_NUMBER_UNASSIGNED;
                BUF_PUT_HINT(buf, s);
        }

        libPutSection(lib, LIB_Syme, buf);

        libLazyDEBUG(libCheckSymes(lib));

        libVerboseDEBUG({
                fprintf(dbOut, "Number of symbols:\t\t%12d symes\n", i);
                for (i = 0; i < SYME_LIMIT; i += 1)
                        fprintf(dbOut, "\t%s:\t\t%12d symes\n",
                               symeInfo[i].str, symecs[i]);
        });
        stoFree((void *) symecs);
}

/* Check that lazy symes can be distinguished at read time. */
void
libCheckSymes(Lib lib)
{
        UShort  i, j;

        for (i = 0; i < lib->symec; i += 1) {
                Syme    syme = lib->symev[i];
                Lib     nlib = symeLib(syme);
                Symbol  sym  = symeId(syme);
                Hash    code = symeHash(syme);

                for (j = i + 1; j < lib->symec; j += 1)
                        if (libSymeMatch(nlib, sym, code, lib->symev[j]) &&
                            symeOriginal(syme) != symeOriginal(lib->symev[j]) &&
                            !symeIsTwin(syme, lib->symev[j]))
                                bugWarning("libCheckSymes:  '%s'",
                                           (sym).string());
        }
}

local void
libPutSymeTypes(Lib lib)
{
        UShort  symec;
        ULong   typec;
        Buffer  buf = libAddSection(lib, LIB_Type);

        if (!buf) return;

        BUF_PUT_SINT(buf, lib->typec);

        for (symec = 0; symec < lib->symec; symec += 1) {
                Syme    syme = lib->symev[symec];
                TForm   tf;
                ULong   n;

                /* Only put types for local symes. */
                if (!libSymeIsLocal(lib, syme)) continue;

                if (symeIsImport(syme)) {
                        tf = symeExporter(syme);
                        tfFollow(tf);
                }
                else if (symeIsSelf(syme))
                        tf = tfIsDataCategory(symeType(syme)) ? tfDataType : tfType;
                else
                        tf = symeType(syme);

                n = tf->libNum;
                assert(libCheckTypeNumber(lib, tf, n));
                lib->symep[symec] = n;
        }

        for (typec = 0; typec < lib->typec; typec += 1) {
                if (tfIsDataType(lib->typev[typec]) && lib->hdr.verMinor < 1)
                        lib->hdr.verMinor=1;
                tformToBuffer(lib, buf, lib->typev[typec]);
        }

        for (symec = 0; symec < lib->symec; ++symec)
                if (symeDataCarrier(lib->symev[symec]) != FOAM_LIMIT &&
                    lib->hdr.verMinor < 1)
                        lib->hdr.verMinor = 1;
        for (symec = 0; symec < lib->symec; ++symec)
                if (symeDataValueABI(lib->symev[symec]))
                        lib->hdr.verMinor =
                                std::max(unsigned(lib->hdr.verMinor), 8u);
        // AO29.1 adds a physical carrier per semantic binding. Private Rep and
        // category identity are not serialized as layout aliases. AO29.0 bytes
        // and its type-form stream remain unchanged.
        if (lib->hdr.verMinor)
                for (symec = 0; symec < lib->symec; ++symec)
                        BUF_PUT_HINT(buf, symeDataCarrier(lib->symev[symec]));
        if (lib->hdr.verMinor >= 8)
                for (symec = 0; symec < lib->symec; ++symec)
                        BUF_PUT_BYTE(buf, symeDataValueABI(lib->symev[symec]));

        libPutSection(lib, LIB_Type, buf);
}

local void
libPutSymeSymes(Lib lib)
{
        UShort  i, symec = lib->symec;
        Buffer  buf = libAddSection(lib, LIB_Inline);

        if (!buf) return;

        for (i = 0; i < symec; i += 1) {
                Syme            syme = lib->symev[i];
                List<Syme>        symes = symeInlined(syme);

                /* Only put symes for local symes. */
                if (!libSymeIsLocal(lib, syme)) continue;

                if (symes) {
                        BUF_PUT_HINT(buf, i);
                        symeListToBuffer(lib, buf, symes);
                }
        }

        BUF_PUT_HINT(buf, symec);

        libPutSection(lib, LIB_Inline, buf);
}

local void
libPutSymeTwins(Lib lib)
{
        UShort  i, symec = lib->symec;
        Buffer  buf = libAddSection(lib, LIB_Twins);

        if (!buf) return;

        for (i = 0; i < symec; i += 1) {
                Syme            syme = lib->symev[i];
                List<Syme>        symes = symeTwins(syme);

                /* Only put symes for local symes. */
                if (!libSymeIsLocal(lib, syme)) continue;

                if (symes) {
                        BUF_PUT_HINT(buf, i);
                        symeListToBuffer(lib, buf, symes);
                        libConstDEBUG({
                                printf("(%d:", i);
                                while (symes) {
                                        printf(" %d", symeLibNum(car(symes)));
                                        symes = cdr(symes);
                                }
                                printf(")\n");
                        })
                }
        }

        BUF_PUT_HINT(buf, symec);

        libPutSection(lib, LIB_Twins, buf);
}

local void
libPutSymeExts(Lib lib)
{
        UShort  i, symec = lib->symec;
        Buffer  buf = libAddSection(lib, LIB_Extend);

        if (!buf) return;

        for (i = 0; i < symec; i += 1) {
                Syme            syme = lib->symev[i];
                List<Syme>        symes;

                /* Only put exts for local symes. */
                if (!libSymeIsLocal(lib, syme)) continue;
                if (!symeIsExtend(syme)) continue;

                symes = symeExtendee(syme);
                if (symes) {
                        BUF_PUT_HINT(buf, i);
                        symeListToBuffer(lib, buf, symes);
                }
        }

        BUF_PUT_HINT(buf, symec);

        libPutSection(lib, LIB_Extend, buf);
}

local void
libPutSymeDocs(Lib lib, const aldor::documentation::Document *documentation)
{
        UShort  i, symec = lib->symec;
        Buffer  buf = libAddSection(lib, LIB_Doc);
        auto tbl = Table<Doc, Length>::create<Doc::tableHash, Doc::tableEqual>();

        if (!buf) return;

        for (i = 0; i < symec; i += 1) {
                Syme    syme = lib->symev[i];
                Doc     doc;

                /* Only put docs for local symes. */
                if (!libSymeIsLocal(lib, syme)) continue;
                if (!symeIsExport(syme)) continue;

                doc = symeComment(syme);

                if (doc != Doc::none) {
                        String     s = doc.string();
                        Length  l = doc.length();
                        Length  pos;

                        BUF_PUT_HINT(buf, i);
                        pos = tbl.get(doc, (Length) 0x7FFFFFFF);
                        BUF_PUT_SINT(buf, pos);
                        if (pos == 0x7FFFFFFF)
                                buf.writeChars(l, s);
#if EDIT_1_0_n1_07
                        tbl.set(doc, (Length) i);
#else
                        tbl.set(doc, (Length) i);
#endif
                }
        }

        BUF_PUT_HINT(buf, symec);
        tbl.free();
        if (documentation) {
                try { aldor::documentation::docToBuffer(lib, buf, *documentation); }
                catch (const std::runtime_error &) {
                        buf.free();
                        libFormatError(lib->name);
                }
        }
        libPutSection(lib, LIB_Doc, buf);
}

// Validate the legacy prefix before any of its historical unchecked readers.
// The trailer is optional; corpus decoding and lazy semantic reads stay separate.
static Buffer libDocSection(Lib lib, bool shared, Length *trailer = nullptr)
{
        Buffer buf = libGetSection(lib, LIB_Doc, shared);
        if (!buf) return nullptr;
        auto fail = [&]() {
                if (!shared)
                        buf.free();
                libFormatError(lib->name);
        };
        // Shared Buffer::size is capacity, possibly left over from a larger
        // section. Bounds must use this section's actual decoded length.
        const auto limit = libIndexSect(lib, libNameIndex(lib, LIB_Doc)).rawLength;
        unsigned last = 0;
        bool first = true;
        while (true) {
                if (buf.position() + 2 > limit) {
                        fail();
                        return nullptr;
                }
                unsigned i;
                BUF_GET_HINT(buf, i);
                if (i == lib->symec) break;
                if (i > lib->symec || (!first && i <= last) ||
                    buf.position() + 4 > limit) {
                        fail();
                        return nullptr;
                }
                first = false;
                last = i;
                unsigned previous;
                BUF_GET_SINT(buf, previous);
                if (previous == 0x7fffffff) {
                        auto rest = limit - buf.position();
                        auto end = static_cast<const char *>(memchr(buf.chars() + buf.position(), 0, rest));
                        if (!end) {
                                fail();
                                return nullptr;
                        }
                        buf.skip(end - (buf.chars() + buf.position()) + 1);
                }
                else if (previous >= i) {
                        fail();
                        return nullptr;
                }
        }
        if (trailer) *trailer = buf.position();
        buf.start();
        return buf;
}

aldor::documentation::Document *libGetDocumentation(Lib lib)
{
        libGetAllSymes(lib);
        // Lazy semantic getters reuse the shared section buffer. Parse an owned
        // buffer and finish decoding raw IDs before presentation asks for types.
        Length trailer = 0;
        Buffer buf = libDocSection(lib, false, &trailer);
        if (!buf) return nullptr;
        if (trailer == buf.size()) {
                buf.free();
                return nullptr;
        }
        buf.skip(trailer);
        aldor::documentation::Document *document = nullptr;
        try { document = aldor::documentation::docFromBuffer(lib, buf); }
        catch (const std::runtime_error &) {
                buf.free();
                libFormatError(lib->name);
                return nullptr;
        }
        buf.free();
        return document;
}

/*****************************************************************************
 *
 * lib0GetSymes - first pass for libGetSymes
 *
 ****************************************************************************/

local List<Syme>  lib0GetSymes            (Lib);
local void      lib0GetSymev            (Lib);
local void      lib0GetSymeNames        (Lib);
local void      lib0GetSymeKinds        (Lib);
local void      lib0GetSymeFiles        (Lib, bool);
local void      lib0GetSymeLazys        (Lib);
local void      lib0GetSymeTriggers     (Lib);
local void      lib0GetSymeExtensions   (Lib);
local void      lib0GetSymeSymes        (Lib);
local void      lib0GetSymeTwins        (Lib);
local void      lib0GetSymeExts         (Lib);
local void      lib0GetSymeDocs         (Lib);
local void      lib0FiniSymev           (Lib);

local List<Syme>
lib0GetLibrarySymes(Lib lib)
{
        UShort          i;
        List<Syme>        libs = listNil<Syme>;

        if (!lib->symes) {
                lib0GetSymeNames(lib);
                lib0GetSymeFiles(lib, true);
        }

        for (i = 0; i < lib->topc; i += 1) {
                Syme    syme = lib->symev[i];
                if (syme && symeKind(syme) == SYME_Library)
                        libs = listCons<Syme>(syme, libs);
        }
        libs = listNReverse<Syme>(libs);

        if (!lib->symes)
                libClearSymes(lib);

        return libs;
}

local List<Syme>
lib0GetSymes(Lib lib)
{
        if (lib->symes)
                return lib->symes;

        /* Retrieve the top syme symbol names. */
        /* This pass allocates a short lib->symev. */
        lib0GetSymeNames(lib);

        /* Retrieve the syme kinds. */
        /* This pass allocates top entries in lib->symev. */
        lib0GetSymeKinds(lib);

        /* Retrieve the files. */
        /* This pass allocates SYME_Library/SYME_Archive's in lib->symev. */
        lib0GetSymeFiles(lib, false);

        /* Retrive the lazy symes from other libraries. */
        /* This pass allocates lazy entries in lib->symev. */
        lib0GetSymeLazys(lib);

        /* Retrieve the constant-sized information. */
        /* This pass fills in various fields in lib->symev[i]. */
        lib0GetSymev(lib);

        /* Use any symes already lazily created. */
        /* This pass incorporates lib->triggers into lib->symev[i]. */
        lib0GetSymeTriggers(lib);

        /* This pass incorporates extensions into lib->symev[i]. */
        lib0GetSymeExtensions(lib);

        /* Retrieve the symes inlined. */
        /* This pass sets up triggers for symeInlined(lib->symev[i]). */
        lib0GetSymeSymes(lib);

        /* Retrieve the syme twins. */
        /* This pass sets up triggers for symeTwins(lib->symev[i]). */
        lib0GetSymeTwins(lib);

        /* Retrieve the extendees. */
        /* This pass sets up triggers for symeExtendee(lib->symev[i]). */
        lib0GetSymeExts(lib);

        /* Retrieve the docs. */
        /* This pass sets up triggers for symeComment(lib->symev[i]). */
        lib0GetSymeDocs(lib);

        /* Retrieve the syme list from the vector. */
        /* This pass fills in lib->symes. */
        lib0FiniSymev(lib);

        libDEBUG({
                fprintf(dbOut, "lib0GetSymes: %s", (lib->name).unparse());
                fnewline(dbOut);
                listPrint<Syme>(dbOut, lib->symes, symePrint);
        });

        libRepDEBUG(libRepSymes(dbOut, lib, true));

        return lib->symes;
}

local void
lib0GetSymeNames(Lib lib)
{
        UShort  i, symec, topc;
        Buffer  buf = libGetSection(lib, LIB_Name, true);

        /* Allocate the short lib syme vector. */

        BUF_GET_HINT(buf, symec);
        BUF_GET_HINT(buf, topc);
        lib->topc  = topc;
        lib->symec = symec;
        lib->symev = (Syme *) stoAlloc(OB_Other, topc * sizeof(Syme));

        /* Read the top syme name positions. */

        for (i = 0; i < topc; i += 1)
                lib->symev[i] = (Syme) (ULong) i;

        for (libGetSymeIndex(buf, i); i < topc; libGetSymeIndex(buf, i)) {
                UShort  pos;

                BUF_GET_HINT(buf, pos);
                assert(pos < i);
                lib->symev[i] = (Syme) (ULong) pos;
        }

        for (; i < symec; libGetSymeIndex(buf, i))
                buf.skip(HINT_BYTES);

        /* Read the top syme symbol names. */

        for (i = 0; i < topc; i += 1) {
                UShort  pos = (UShort) (ULong) lib->symev[i];
                MutString  name;

                if (pos < i)
                        lib->symev[i] = lib->symev[pos];
                else {
                        assert(pos == i);
                        name = buf.getString();
                        libCheckNamePolicy(lib, name);
                        lib->symev[i] = reinterpret_cast<Syme>(Symbol::intern(name).asPointer());
                        strFree(name);
                }
        }
}

local void
lib0GetSymeKinds(Lib lib)
{
        UShort  i, topc = lib->topc;
        Buffer  buf = libGetSection(lib, LIB_Kind, true);

        for (i = 0; i < topc; i += 1) {
                Symbol  sym = Symbol::fromPointer(reinterpret_cast<void *>(lib->symev[i]));
                SymeTag kind;
                Syme    syme;

                BUF_GET_BYTE(buf, kind);
                if (kind == SYME_LIMIT) continue;

                syme = symeNewLib(kind, sym, tfUnknown, lib);
                lib->symev[i] = syme;
        }
}

local void
lib0GetSymeFiles(Lib lib, bool wash)
{
        Stab    stab = stabFile();
        UShort  i, j, topc = lib->topc;
        Buffer  buf = libGetSection(lib, LIB_File, true);
        List<AInt> al = listNil<AInt>;

        /* Collect the archive symes. */
        for (libGetSymeIndex(buf, i); i < topc; libGetSymeIndex(buf, i)) {
                Symbol  sym = Symbol::fromPointer(reinterpret_cast<void *>(lib->symev[i]));
                UByte   kind;

                BUF_GET_BYTE(buf, kind);

                /* Library symes on the next pass. */
                if (kind == (UByte) SYME_Library)
                        buf.gets();

                if (kind == (UByte) SYME_Archive) {
                        MutString  name = buf.getString();
                        Syme    syme = stabGetArchive(sym);
                        if (syme == NULL)
                                syme = stabDefArchive(stab, sym, tfType,
                                                      arFrString(name));
                        al = listCons<AInt>(i, al);
                        assert(syme);
                        lib->symev[i] = syme;
                }
        }
        al = listNReverse<AInt>(al);

        buf.start();
        j = wash ? 0 : topc;
        for (libGetSymeIndex(buf, i); i < topc; libGetSymeIndex(buf, i)) {
                Symbol  sym = Symbol::fromPointer(reinterpret_cast<void *>(lib->symev[i]));
                UByte   kind;

                for (; j <= i; j += 1)
                        lib->symev[j] = NULL;

                BUF_GET_BYTE(buf, kind);

                if (kind == (UByte) SYME_Library) {
                        MutString  name = buf.getString();
                        Syme    syme = stabGetLibrary(sym);
                        if (syme == NULL) {
                                Lib     nlib = NULL;
                                List<AInt> l;

                                if (lib->arent)
                                        nlib = libFrArchive(lib->arent->ar,
                                                            name);

                                for (l = al; !nlib && l; l = cdr(l)) {
                                        Syme    asyme = lib->symev[car(l)];
                                        assert(symeIsArchive(asyme));
                                        nlib = arFindInArchive(symeArchive(asyme),
                                                               name);
                                }

                                if (!nlib) nlib = libFrString(name);
                                syme = stabDefLibrary(stab, sym, tfType, nlib);
                        }
                        assert(syme);
                        lib->symev[i] = syme;
                }

                /* Archive symes on the previous pass. */
                if (kind == (UByte) SYME_Archive)
                        buf.gets();
        }

        for (; j < topc; j += 1)
                lib->symev[j] = NULL;

        listFree<AInt>(al);
}

local void
lib0GetSymeLazys(Lib lib)
{
        UShort  i, topc = lib->topc;
        Buffer  buf = libGetSection(lib, LIB_Lazy, true);

        for (libGetSymeIndex(buf, i); i < topc; libGetSymeIndex(buf, i)) {
                Symbol  sym = Symbol::fromPointer(reinterpret_cast<void *>(lib->symev[i]));
                UShort  n;
                Hash    hash;
                Lib     olib;

                BUF_GET_HINT(buf, n);
                BUF_GET_SINT(buf, hash);

                olib = symeLibrary(lib->symev[n]);
                lib->symev[i] = libSymeSyme(lib, olib, sym, hash);
        }
}

local void
lib0GetSymev(Lib lib)
{
        UShort  i, topc = lib->topc;
        Buffer  buf = libGetSection(lib, LIB_Syme, true);

        for (i = 0; i < topc; i += 1) {
                Syme    syme = lib->symev[i];
                Lib     constLib;
                UByte   b;
                UShort  s;
                ULong   l, constInfo;

                if (syme->kind == SYME_Trigger) {
                        buf.skip(BYTE_BYTES);

                        BUF_GET_SINT(buf, l);
                        assert(symeHash(syme) == l);

                        buf.skip(3*SINT_BYTES + 3*HINT_BYTES);
                        continue;
                }

                BUF_GET_BYTE(buf, b);
                if (b & LIB_SPECIAL_MASK) symeSetSpecial(syme);
                if (b & LIB_DEF_MASK) symeSetDefault(syme);
                if (b & LIB_TOP_MASK) symeSetTop(syme);
                assert((UByte) symeKind(syme) == (b & ~LIB_BITS_MASK));

                BUF_GET_SINT(buf, l);
                symeSetHash(syme, l);

                BUF_GET_SINT(buf, l);
                if (l == TYPE_NUMBER_UNASSIGNED)
                        /* Do nothing */;
                else if (symeIsImport(syme)) {
                        symeSetExporter(syme, tfTrigger(syme));
                        symeSetLazy(syme);
                }
                else if (symeIsExport(syme) ||
                         symeIsParam(syme) ||
                         symeIsSelf(syme))
                        symeSetLazy(syme);
                else
                        symeSetType(syme, tfTrigger(syme));

                /* Skip lib->codev[i]. */
                buf.skip(HINT_BYTES);

                BUF_GET_SINT(buf, l);
                constInfo = l;

                BUF_GET_SINT(buf, l);
                symeSetHashNum(syme, l);

                BUF_GET_HINT(buf, s);
                if (s != SYME_NUMBER_UNASSIGNED) {
                        assert(libCheckSymeNumber(lib, NULL, s));
                        assert(s < topc);
                        constLib = symeLibrary(lib->symev[s]);
                }
                else if (!symeConstLib(syme))
                        constLib = lib;
                else
                        constLib = NULL;

                BUF_GET_HINT(buf, s);
                if (s != SYME_NUMBER_UNASSIGNED) {
                        assert(libCheckSymeNumber(lib, NULL, s));
                        assert(s < topc);
                        symeSetExtension(syme, (s<<1) | 1);
                }
                if (constLib != NULL) {
#if 0
                        if (symeConstLib(syme)) {
                                printf("Switch: \n");
                                symePrint(dbOut, syme);
                                printf(" %s -> %s\n",
                                       libToString(symeConstLib(syme)),
                                       libToString(constLib));
                        }
#endif
                        symeSetConstInfo(syme, constInfo);
                        symeSetConstLib(syme,  constLib);
                }
        }
}

local void
lib0GetSymeTriggers(Lib lib)
{
        List<Syme>        symes;
        List<Syme>        later = listNil<Syme>;

        for (symes = lib->triggers; symes; symes = cdr(symes)) {
                Syme    tsyme = car(symes);
                Symbol  sym = symeId(tsyme);
                Hash    code = symeHash(tsyme);
                UShort  i;
                Syme    syme = NULL;

                for (i = 0; i < lib->topc; i += 1)
                        if (libSymeMatch(lib, sym, code, lib->symev[i])) {
                                syme = lib->symev[i];
                                break;
                        }

                if (!syme) {
                        listPush(Syme, tsyme, later);
                        continue;
                }

                tsyme->kind     = syme->kind;
                tsyme->bits     = syme->bits;
                tsyme->type     = syme->type;
                tsyme->mask     = syme->mask;
                tsyme->fieldc   = syme->fieldc;
                tsyme->fieldv   = syme->fieldv;

                if (tfIsTriggerSyme(syme->type, syme))
                        tfSetTriggerSyme(syme->type, tsyme);

                lib->symev[i] = tsyme;
                symeFree(syme);
        }
        listFree<Syme>(lib->triggers);
        lib->triggers = later;
}

local void
lib0GetSymeExtensions(Lib lib)
{
        UShort i;

        for (i=0; i<lib->topc; i++) {
                Syme syme = lib->symev[i];
                /* symeFieldExtension --- not sre why it failed...*/
                int ext  = symeGetFieldFn(syme, SYFI_Extension);
                if (ext & 1)
                        symeSetExtension(syme, lib->symev[ ext >> 1]);
        }
}

local void
lib0GetSymeSymes(Lib lib)
{
        UShort  i, topc = lib->topc;
        Buffer  buf = libGetSection(lib, LIB_Inline, true);

        for (libGetSymeIndex(buf, i); i < topc; libGetSymeIndex(buf, i)) {
                Syme    syme = lib->symev[i];

                symeSetFieldTrigger(syme, SYFI_Inlined);
                symeListFrBuffer0(buf);
        }
}

local void
lib0GetSymeTwins(Lib lib)
{
        UShort  i, topc = lib->topc;
        Buffer  buf = libGetSection(lib, LIB_Twins, true);

        for (libGetSymeIndex(buf, i); i < topc; libGetSymeIndex(buf, i)) {
                Syme    syme = lib->symev[i];

                symeSetFieldTrigger(syme, SYFI_Twins);
                symeListFrBuffer0(buf);
        }
}

local void
lib0GetSymeExts(Lib lib)
{
        UShort  i, topc = lib->topc;
        Buffer  buf = libGetSection(lib, LIB_Extend, true);

        for (libGetSymeIndex(buf, i); i < topc; libGetSymeIndex(buf, i)) {
                Syme    syme = lib->symev[i];

                symeSetExtendee(syme, symeListFrBuffer(lib, buf));
        }
}

local void
lib0GetSymeDocs(Lib lib)
{
        UShort  i, topc = lib->topc;
        Buffer  buf = libDocSection(lib, true);
        if (!buf) return;

        for (libGetSymeIndex(buf, i); i < topc; libGetSymeIndex(buf, i)) {
                Syme    syme = lib->symev[i];
                int     dummy;
                symeSetFieldTrigger(syme, SYFI_Comment);
                BUF_GET_SINT(buf, dummy);
                if (dummy == 0x7FFFFFFF)
                        buf.gets();
        }
}

local void
lib0FiniSymev(Lib lib)
{
        UShort  i, topc = lib->topc;

        for (i = 0; i < topc; i += 1) {
                Syme    syme = lib->symev[i];
                if (symeIsTop(syme) && symeLib(syme) == lib &&
                    !symeExtension(syme))
                        lib->symes = listCons<Syme>(syme, lib->symes);
        }

        lib->symes = listNReverse<Syme>(lib->symes);
}

/*****************************************************************************
 *
 * lib1GetSymes - second pass for libGetSymes
 *
 ****************************************************************************/

local List<Syme>  lib1GetSymes            (Lib);
local void      lib1GetSymev            (Lib);
local void      lib1GetSymeNames        (Lib);
local void      lib1GetSymeKinds        (Lib);
local void      lib1GetSymeLazys        (Lib);
local void      lib1GetSymeTriggers     (Lib);
local void      lib1GetSymeExtensions   (Lib);
local void      lib1GetSymeTypes        (Lib);
local void      lib1GetSymeSymes        (Lib);
local void      lib1GetSymeTwins        (Lib);
local void      lib1GetSymeExts         (Lib);
local void      lib1GetSymeDocs         (Lib);
local void      lib1GetSymeTypec        (Lib);
local void      lib1FillTypeNumbers     (Lib, int);

local List<Syme>
lib1GetSymes(Lib lib)
{
        if (lib->typec)
                return lib->symes;

        /* Retrieve the symbol names. */
        /* This pass allocates lib->syme[vp]. */
        lib1GetSymeNames(lib);

        /* Retrieve the syme kinds. */
        /* This pass allocates local entries in lib->symev. */
        lib1GetSymeKinds(lib);

        /* Retrive the lazy symes from other libraries. */
        /* This pass allocates lazy entries in lib->symev. */
        lib1GetSymeLazys(lib);

        /* Retrieve the constant-sized information. */
        /* This pass fills in various fields in lib->symev[i]. */
        lib1GetSymev(lib);

        /* Use any symes already lazily created. */
        /* This pass incorporates lib->triggers into lib->symev[i]. */
        lib1GetSymeTriggers(lib);

        lib1GetSymeExtensions(lib);
        /* Retrieve the types. */
        /* This pass fills in symeType/symeExporter(lib->symev[i]). */
        lib1GetSymeTypes(lib);

        /* Retrieve the symes inlined. */
        /* This pass fills in symeInlined(lib->symev[i]). */
        lib1GetSymeSymes(lib);

        /* Retrieve the syme twins. */
        /* This pass fills in symeTwins(lib->symev[i]). */
        lib1GetSymeTwins(lib);

        /* Retrieve the extendees. */
        /* This pass fills in symeExtendee(lib->symev[i]). */
        lib1GetSymeExts(lib);

        /* Retrieve the docs. */
        /* This pass fills in symeComment(lib->symev[i]). */
        lib1GetSymeDocs(lib);

        libDEBUG({
                fprintf(dbOut, "lib1GetSymes: %s", (lib->name).unparse());
                fnewline(dbOut);
        });

        libConstDEBUG({
                int      i;
                Syme     syme;

                for (i=0; i< lib->symec; i++) {
                        syme = lib->symev[i];
                        printf("%d: %s %s %ld %s (%s %s . %ld)\n",
                               i,
                               libSymeIsLocal(lib, syme) ? "O" : "Z",
                               symeInfo[symeKind(syme)].str,
                               syme->hash,
                               syme->id.string(),
                               (symeLib(syme) == NULL || symeLib(syme) == lib )
                                 ? "Local"
                                 :  libGetFileId(symeLib(syme)),
                               symeConstLib(syme)
                                 ? libGetFileId(symeConstLib(syme))
                                 : "Local",
                               symeConstNum(syme));
                }
        });

        return lib->symes;
}

local void
lib1GetSymeNames(Lib lib)
{
        UShort  i, symec, topc;
        Syme *  topv = lib->symev;
        Buffer  buf = libGetSection(lib, LIB_Name, true);

        /* Allocate the syme vectors. */

        BUF_GET_HINT(buf, symec);
        BUF_GET_HINT(buf, topc);
        lib->topc  = topc;
        lib->symec = symec;
        lib->symev = (Syme   *) stoAlloc(OB_Other, symec * sizeof(Syme));
        lib->symep = (ULong  *) stoAlloc(OB_Other, symec * sizeof(ULong));
        lib->codev = (UShort *) stoAlloc(OB_Other, symec * sizeof(UShort));

        /* Read the syme name positions. */

        for (i = 0; i < symec; i += 1) {
                lib->symev[i] = (Syme) (ULong) i;
                lib->symep[i] = (ULong) 0;
                lib->codev[i] = (UShort) i;
        }

        for (libGetSymeIndex(buf, i); i < symec; libGetSymeIndex(buf, i)) {
                UShort  pos;

                BUF_GET_HINT(buf, pos);
                assert(pos < i);
                lib->symev[i] = (Syme) (ULong) pos;
        }

        /* Read the syme symbol names. */

        for (i = 0; i < symec; i += 1) {
                UShort  pos = (UShort) (ULong) lib->symev[i];
                MutString  name;

                if (pos < i)
                        lib->symev[i] = lib->symev[pos];
                else {
                        assert(pos == i);
                        name = buf.getString();
                        libCheckNamePolicy(lib, name);
                        lib->symev[i] = reinterpret_cast<Syme>(Symbol::intern(name).asPointer());
                        strFree(name);
                }
        }

        /* Move the top symes into the long syme vector. */

        for (i = 0; i < topc; i += 1)
                lib->symev[i] = topv[i];
        stoFree(topv);
}

local void
lib1GetSymeKinds(Lib lib)
{
        UShort  i, symec = lib->symec, topc = lib->topc;
        Buffer  buf = libGetSection(lib, LIB_Kind, true);

        buf.skip(topc);
        for (i = topc; i < symec; i += 1) {
                Symbol  sym = Symbol::fromPointer(reinterpret_cast<void *>(lib->symev[i]));
                SymeTag kind;
                Syme    syme;

                BUF_GET_BYTE(buf, kind);
                if (kind == SYME_LIMIT) continue;

                syme = symeNewLib(kind, sym, tfUnknown, lib);
                lib->symev[i] = syme;
        }
}

local void
lib1GetSymeLazys(Lib lib)
{
        UShort  i, symec = lib->symec, topc = lib->topc;
        Buffer  buf = libGetSection(lib, LIB_Lazy, true);

        for (libGetSymeIndex(buf, i); i < symec; libGetSymeIndex(buf, i)) {
                Symbol  sym = Symbol::fromPointer(reinterpret_cast<void *>(lib->symev[i]));
                UShort  n;
                Hash    hash;
                Lib     olib;

                if (i < topc) {
                        buf.skip(HINT_BYTES + SINT_BYTES);
                        continue;
                }

                BUF_GET_HINT(buf, n);
                BUF_GET_SINT(buf, hash);

                olib = symeLibrary(lib->symev[n]);
                lib->symev[i] = libSymeSyme(lib, olib, sym, hash);
        }
}

local void
lib1GetSymev(Lib lib)
{
        UShort  i, symec = lib->symec;
        Buffer  buf = libGetSection(lib, LIB_Syme, true);

        for (i = 0; i < symec; i += 1) {
                Syme    syme = lib->symev[i];
                Lib     constLib;
                UByte   b;
                UShort  s;
                ULong   l, constInfo;

                if (syme->kind == SYME_Trigger) {
                        buf.skip(BYTE_BYTES);

                        BUF_GET_SINT(buf, l);
                        assert(symeHash(syme) == l);

                        BUF_GET_SINT(buf, l);
                        lib->symep[i] = l;

                        BUF_GET_HINT(buf, s);
                        lib->codev[i] = s;

                        buf.skip(2*SINT_BYTES + 2*HINT_BYTES);
                        continue;
                }

                BUF_GET_BYTE(buf, b);
                if (b & LIB_SPECIAL_MASK) symeSetSpecial(syme);
                if (b & LIB_DEF_MASK) symeSetDefault(syme);
                if (b & LIB_TOP_MASK) symeSetTop(syme);
                assert((UByte) symeKind(syme) == (b & ~LIB_BITS_MASK));

                BUF_GET_SINT(buf, l);
                symeSetHash(syme, l);

                BUF_GET_SINT(buf, l);
                lib->symep[i] = l;

                BUF_GET_HINT(buf, s);
                lib->codev[i] = s;

                BUF_GET_SINT(buf, l);
                constInfo = l;

                BUF_GET_SINT(buf, l);
                symeSetHashNum(syme, l);

                BUF_GET_HINT(buf, s);
                if (s != SYME_NUMBER_UNASSIGNED) {
                        assert(libCheckSymeNumber(lib, NULL, s));
                        constLib = symeLibrary(lib->symev[s]);
                }
                else if (!symeConstLib(syme))
                        constLib = lib;
                else
                        constLib = 0;
                BUF_GET_HINT(buf, s);
                if (s != SYME_NUMBER_UNASSIGNED) {
                        assert(libCheckSymeNumber(lib, NULL, s));
                        symeSetExtension(syme, (s << 1) | 1 );
                }

                if (constLib != NULL) {
                        symeSetConstInfo(syme, constInfo);
                        symeSetConstLib(syme, constLib);
                }
        }
}

local void
lib1GetSymeTriggers(Lib lib)
{
        List<Syme>        symes;

        for (symes = lib->triggers; symes; symes = cdr(symes)) {
                Syme    tsyme = car(symes);
                Symbol  sym = symeId(tsyme);
                Hash    code = symeHash(tsyme);
                Lib     nlib = (Lib) tsyme->type;
                UShort  i = libSymeIndex(lib, sym, code);
                Syme    syme;

                if (i >= lib->symec) {
                        comsgFatal(NULL, ALDOR_E_ExplicitMsg,
                                   strPrintf("Required interface missing from `%s.ao' for `%s.ao'; rebuild provider and dependent objects.",
                                             libToStringShort(lib), libToStringShort(nlib)));
                        return;
                }
                syme = lib->symev[i];

                assert(i >= lib->topc);
                tsyme->kind     = syme->kind;
                tsyme->bits     = syme->bits;
                tsyme->type     = syme->type;
                tsyme->mask     = syme->mask;
                tsyme->fieldc   = syme->fieldc;
                tsyme->fieldv   = syme->fieldv;

                lib->symev[i] = tsyme;
                symeFree(syme);
        }
        listFree<Syme>(lib->triggers);
        lib->triggers = listNil<Syme>;
}

local void
lib1GetSymeExtensions(Lib lib)
{
        UShort i;

        for (i=0; i<lib->symec; i++) {
                Syme syme = lib->symev[i];
                Syme ext = symeExtension(syme);
#if EDIT_1_0_n1_07
                if ( ((UAInt) ext) & 1)
                        symeSetExtension(syme, lib->symev[ ((UAInt) ext) >> 1]);
#else
                if ( ((int) ext) & 1)
                        symeSetExtension(syme, lib->symev[ ((int) ext) >> 1]);
#endif
        }
}

local void
lib1GetSymeTypes(Lib lib)
{
        UShort  i;

        lib1GetSymeTypec(lib);

        for (i = 0; i < lib->symec; i += 1) {
                Syme    syme = lib->symev[i];
                ULong   n = lib->symep[i];

                if (n == TYPE_NUMBER_UNASSIGNED) continue;
                assert(libCheckTypeNumber(lib, NULL, n));

                if (symeIsImport(syme)) {
                        if (i < lib->topc)
                                tfForwardFrTrigger(symeExporter(syme),
                                                   libGetSymeType(lib, n));
                        else
                                symeSetExporter(syme, libGetSymeType(lib, n));
                        symeSetLazy(syme);
                }
                else if (symeIsExport(syme) ||
                         symeIsParam(syme) ||
                         symeIsSelf(syme))
                        symeSetLazy(syme);
                else {
                        if (i < lib->topc)
                                tfForwardFrTrigger(syme->type,
                                                   libGetSymeType(lib, n));
                        else
                                symeSetType(syme, libGetSymeType(lib, n));
                }
        }
}

local void
lib1GetSymeSymes(Lib lib)
{
        UShort  i, symec = lib->symec;
        Buffer  buf = libGetSection(lib, LIB_Inline, true);

        for (libGetSymeIndex(buf, i); i < symec; libGetSymeIndex(buf, i)) {
                Syme    syme = lib->symev[i];

                symeSetInlined(syme, symeListFrBuffer(lib, buf));
        }
}

local void
lib1GetSymeTwins(Lib lib)
{
        UShort  i, symec = lib->symec;
        Buffer  buf = libGetSection(lib, LIB_Twins, true);

        for (libGetSymeIndex(buf, i); i < symec; libGetSymeIndex(buf, i)) {
                Syme    syme = lib->symev[i];

                symeSetTwins(syme, symeListFrBuffer(lib, buf));
        }
}

local void
lib1GetSymeExts(Lib lib)
{
        UShort  i, symec = lib->symec, topc = lib->topc;
        Buffer  buf = libGetSection(lib, LIB_Extend, true);

        for (libGetSymeIndex(buf, i); i < symec; libGetSymeIndex(buf, i)) {
                Syme    syme = lib->symev[i];

                if (i < topc)
                        symeListFrBuffer0(buf);
                else
                        symeSetExtendee(syme, symeListFrBuffer(lib, buf));
        }
}

local void
lib1GetSymeDocs(Lib lib)
{
        UShort  i, symec = lib->symec;
        Buffer  buf = libDocSection(lib, true);
        if (!buf) return;

        for (libGetSymeIndex(buf, i); i < symec; libGetSymeIndex(buf, i)) {
                Syme    syme = lib->symev[i];
                Doc     doc;
                int     pos;

                BUF_GET_SINT(buf, pos);
                assert(pos < i || pos == 0x7FFFFFFF);
                if (pos == 0x7FFFFFFF)
                        doc = Doc::fromString(buf.getString());
                else
                        doc = symeComment(lib->symev[pos]);

                symeSetComment(syme,doc);
        }
}

local void
lib1GetSymeTypec(Lib lib)
{
        int     i;

        if (lib->typev != 0)
                return;

        if (lib->typeb == 0)
                lib->typeb = libGetSection(lib, LIB_Type, false);

        lib->typec = tformTypecFrBuffer(lib->typeb);
        lib->typev = (TForm *) stoAlloc(OB_Other, lib->typec * sizeof(TForm));
        lib->typep = (int   *) stoAlloc(OB_Other, lib->typec * sizeof(int));

        for (i = 0; i < lib->typec; i += 1)
                lib->typev[i] = 0;

        tformTypepFrBuffer(lib->typeb, lib->typec, lib->typep);
        if (!lib->hdr.verMinor) {
                for (i = 0; i < lib->typec; ++i)
                        if ((lib->typeb.bytes()[lib->typep[i]] & 0x3f) ==
                            TF_DataType)
                                libFormatError(lib->name);
        }
        else {
                Buffer buf = lib->typeb;
                if (buf.position() > buf.size() ||
                    buf.size() - buf.position() !=
                            lib->symec * (HINT_BYTES +
                                          (lib->hdr.verMinor >= 8 ? 1 : 0)))
                        libFormatError(lib->name);
                for (i = 0; i < lib->symec; ++i) {
                        UShort carrier;
                        BUF_GET_HINT(buf, carrier);
                        if (carrier != FOAM_LIMIT &&
                            !tfDataCarrierSupported((FoamTag) carrier))
                                libFormatError(lib->name);
                        symeSetDataCarrier(lib->symev[i], (FoamTag) carrier);
                }
                if (lib->hdr.verMinor >= 8)
                        for (i = 0; i < lib->symec; ++i) {
                                UByte contract;
                                BUF_GET_BYTE(buf, contract);
                                if (contract > 1)
                                        libFormatError(lib->name);
                                symeSetDataValueABI(lib->symev[i], contract);
                        }
        }
}

local void
lib1FillTypeNumbers(Lib lib, int num)
{
        TForm           tf = lib->typev[num];
        List<TForm>       l;
        List<TQual>       ql;
        int             i;

        /* Fill in the type form arguments using the numbers stashed
         * in the type form argv by tformFrBuffer.
         */
        for (i = 0; i < tfArgc(tf); i += 1) {
#if EDIT_1_0_n1_07
                Length  n = (Length) tfArgv(tf)[i];
#else
                int     n = (UAInt) tfArgv(tf)[i];
#endif
                assert(libCheckTypeNumber(lib, NULL, n));
                tfArgv(tf)[i] = libGetSymeType(lib, (int) n);
        }

        /* Fill in the has questions using the numbers stashed
         * in the type form list by tformFrBuffer.
         */
        for (l = tfQueries(tf); l; l = cdr(l)) {
#if EDIT_1_0_n1_07
                int     n = (UAInt) car(l);
#else
                int     n = (int) car(l);
#endif
                assert(libCheckTypeNumber(lib, NULL, n));
                setcar(l, libGetSymeType(lib, n));
        }

        /* Fill in the cascaded imports using the numbers stashed
         * in the qualified type forms by tformFrBuffer.
         */
        for (ql = tfCascades(tf); ql; ql = cdr(ql)) {
                TQual   tq = car(ql);
#if EDIT_1_0_n1_07
                int     n = (UAInt) tqBase(tq);
#else
                int     n = (int) tqBase(tq);
#endif
                assert(libCheckTypeNumber(lib, NULL, n));
                tqBase(tq) = libGetSymeType(lib, n);
                for (l = tqQual(tq); l; l = cdr(l)) {
#if EDIT_1_0_n1_07
                        n = (UAInt) car(l);
#else
                        n = (int) car(l);
#endif
                        assert(libCheckTypeNumber(lib, NULL, n));
                        setcar(l, libGetSymeType(lib, n));
                }
        }

        if (tfIsWith(tf) && tfUseCatExports(tf))
                tfHasCascades(tf) = true;

        if (tfIsThird(tf) && tfUseThdExports(tf))
                tfHasCascades(tf) = true;

        tfSetMeaning(tf);
        if (tfHasExpr(tf)) tfSetNeedsSefo(tf);
}

/*****************************************************************************
 *
 * libGetSymes
 *
 ****************************************************************************/

List<Syme>
libGetLibrarySymes(Lib lib)
{
        return lib0GetLibrarySymes(lib);
}

List<Syme>
libGetSymes(Lib lib)
{
        lib0GetSymes(lib);
        return lib->symes;
}

List<Syme>
libGetAllSymes(Lib lib)
{
        lib0GetSymes(lib);
        lib1GetSymes(lib);
        return lib->symes;
}

TForm
libGetSymeType(Lib lib, int num)
{
        if (lib->typev && lib->typev[num])
                return lib->typev[num];

        lib1GetSymeTypec(lib);

        if (!(0 <= num && num < lib->typec))
                return 0;

        (lib->typeb).setPosition(lib->typep[num]);
        lib->typev[num] = tformFrBuffer(lib, lib->typeb);
        lib1FillTypeNumbers(lib, num);

        return lib->typev[num];
}

/*****************************************************************************
 *
 * :: Layout of foam section
 *
 ****************************************************************************/

/*
 * Ensure that one of lib->unitb or lib->unit is non-zero by
 * extracting it from the library.
 */
void
libGetFoamUnitBuffer(Lib lib)
{
        if (lib->unitb == 0 && lib->unit == 0)
                lib->unitb = libGetSection(lib, LIB_Foam, false);
}

/*
 * Ensure that lib->unitb is non-zero by extracting it from the library.
 */
Buffer
libGetUnitBuffer(Lib lib)
{
        if (lib->unitb == 0)
                lib->unitb = libGetSection(lib, LIB_Foam, false);
        // Interpreter tape is private. Decode with declarations before writing
        // canonical instructions and recomputing procedure offsets.
        Buffer raw = lib->unitb;
        Length saved = raw.position();
        raw.start();
        Foam decoded = foamFrBuffer(raw);
        raw.setPosition(saved);
        if (lib->hdr.verMinor < libFoamMinor(decoded))
                libFormatError(lib->name);
        unsigned profile = foamRequireBoxProfile(decoded, lib->hdr.boxProfile);
        if (profile && profile != foamNativeBoxProfile())
                comsgFatal(
                        NULL, ALDOR_E_ExplicitMsg,
                        "FOAM Box representation profile is unsupported by this interpreter");
        decoded = foamNormalizeBuiltins(decoded);
        Buffer canonical = Buffer::create();
        foamToBuffer(canonical, decoded);
        canonical.start();
        foamFree(decoded);
        // Leave library caches and their lazy constant offsets untouched. The
        // interpreter owns this tape for the lifetime of its loaded unit.
        return canonical;
}

/*
 * If we can ensure that lib->constc is non-zero by extracting it
 * from the foam unit from the library, return true.  Otherwise return false.
 */
local void
libGetFoamConstc(Lib lib)
{
        int     i;

        if (lib->constv != 0)
                return;

        libGetFoamUnitBuffer(lib);

        if (lib->unitb)
                lib->constc = foamConstcFrBuffer(lib->unitb);
        else
                lib->constc = foamArgc(foamUnitConstants(lib->unit));

        lib->constv = (Foam *) stoAlloc(OB_Other, lib->constc * sizeof(Foam));
        lib->constp = (int  *) stoAlloc(OB_Other, lib->constc * sizeof(int));

        for (i = 0; i < lib->constc; i += 1)
                lib->constv[i] = 0;

        if (lib->unitb)
                foamConstvFrBuffer(lib->unitb, lib->constc, lib->constp);
        else
                foamConstvFrFoam(lib->unit, lib->constc, lib->constv);
}

/*
 * External entry points.
 */

void
libPrepareMacros(Lib lib, AbSyn macseq)
{
        // This must precede type emission: a nonzero minor also selects the
        // established per-syme carrier trailer. Old readers reject new syntax
        // before interpreting appended AST tags; no section layout changes.
        if (abNeedsExtendedSyntaxReader(macseq))
                lib->hdr.verMinor = std::max(unsigned(lib->hdr.verMinor), 6u);
}

void
libPutMacros(Lib lib, AbSyn macseq)
{
        if (lib->hdr.verMinor < 6 && abNeedsExtendedSyntaxReader(macseq))
                comsgFatal(NULL, ALDOR_E_ExplicitMsg,
                           "extended macro syntax must be declared before AO type emission");
        Buffer  buf = libAddSection(lib, LIB_Macros);

        if (buf) {
                abToBuffer(buf, macseq);
                libPutSection(lib, LIB_Macros, buf);
        }
}

Foam
libPutFoam(Lib lib, Foam foam)
{
        Buffer  buf = libAddSection(lib, LIB_Foam);

        if (buf) {
                foamToBuffer(buf, foam);
                libPutSection(lib, LIB_Foam, buf);
        }
        return foam;
}

void
libPutPos(Lib lib, Foam foam)
{
        Buffer  bfp = libAddSection(lib, LIB_Pos);

        if (bfp) {
                foamPosToBuffer(bfp, foam);
                libPutSection(lib, LIB_Pos, bfp);
        }
        libPutPosTbl(lib);
}

local void
libPutPosTbl(Lib lib)
{
        Buffer  buf = libAddSection(lib, LIB_PosTbl);
        if (buf) {
                SrcPos::tableToBuffer(buf);
                libPutSection(lib, LIB_PosTbl, buf);
        }
}

void
libPutFoamSymes(Lib lib, Foam foam)
{
        Foam            *fmtv, *declv, dfmt, decl;
        UShort          fmtc, declc, i, j, n;
        Syme            syme;
        Buffer          buf = libAddSection(lib, LIB_FoamSyme);

        if (!buf) return;

        assert(foamTag(foam) == FOAM_Unit);
        dfmt = foam->foamUnit.formats;

        assert(foamTag(dfmt) == FOAM_DFmt);
        fmtv = dfmt->foamDFmt.argv;
        fmtc = foamArgc(dfmt);

        for (i = 1; i < fmtc; i += 1) {
                assert(foamTag(fmtv[i]) == FOAM_DDecl);
                declv = fmtv[i]->foamDDecl.argv;
                declc = foamDDeclArgc(fmtv[i]);

                for (j = 0; j < declc; j += 1) {
                        decl = declv[j];
                        assert(foamIsDecl(decl));
                        syme = foamSyme(decl);
                        n = syme ? symeLibNum(syme) : SYME_NUMBER_UNASSIGNED;
                        BUF_PUT_HINT(buf, n);
                }
        }

        /* Optional optimization metadata. Older readers consume just the
         * format prefix; its absence leaves newer readers conservative. */
        Foam defs = foam->foamUnit.defs;
        for (Length k = 0; k < foamArgc(defs); ++k) {
                Foam def = defs->foamDDef.argv[k];
                if (foamTag(def->foamDef.lhs) != FOAM_Const ||
                    foamTag(def->foamDef.rhs) != FOAM_Prog)
                        continue;
                Foam   locals = def->foamDef.rhs->foamProg.locals;
                Length count = 0;
                for (Length j = 0; j < foamDDeclArgc(locals); ++j) {
                        Syme s = foamSyme(locals->foamDDecl.argv[j]);
                        if (s && symeIsImport(s))
                                ++count;
                }
                if (!count)
                        continue;
                if (count > MAX_HINT || foamDDeclArgc(locals) - 1 > MAX_HINT ||
                    def->foamDef.lhs->foamConst.index < 0 ||
                    def->foamDef.lhs->foamConst.index > MAX_HINT)
                        continue; /* Metadata is optional; never truncate indices. */
                BUF_PUT_HINT(buf, def->foamDef.lhs->foamConst.index);
                BUF_PUT_HINT(buf, count);
                for (Length j = 0; j < foamDDeclArgc(locals); ++j) {
                        Syme s = foamSyme(locals->foamDDecl.argv[j]);
                        if (!s || !symeIsImport(s))
                                continue;
                        assert(symeLibNum(s) != SYME_NUMBER_UNASSIGNED);
                        BUF_PUT_HINT(buf, j);
                        BUF_PUT_HINT(buf, symeLibNum(s));
                }
        }
        libPutSection(lib, LIB_FoamSyme, buf);
}

local void
libApplyLocalSymes(Lib lib, Foam prog, int number)
{
        if (!lib->localSymes)
                return;
        if (number < 0 || number >= lib->constc)
                libFormatError(lib->name);
        if (!lib->localSymes[number])
                return;
        if (foamTag(prog) != FOAM_Prog)
                libFormatError(lib->name);
        Foam    locals = prog->foamProg.locals;
        UShort *entries = lib->localSymes[number];
        for (Length j = 0; j < entries[0]; ++j) {
                UShort index = entries[1 + 2 * j], symbol = entries[2 + 2 * j];
                if (index >= foamDDeclArgc(locals) ||
                    (j && index <= entries[1 + 2 * (j - 1)]))
                        libFormatError(lib->name);
                foamSyme(locals->foamDDecl.argv[index]) = lib->symev[symbol];
        }
}

local void
libApplyUnitLocalSymes(Lib lib)
{
        if (!lib->unit || !lib->localSymes)
                return;
        Foam defs = lib->unit->foamUnit.defs;
        for (Length i = 0; i < foamArgc(defs); ++i) {
                Foam def = defs->foamDDef.argv[i];
                if (foamTag(def->foamDef.lhs) == FOAM_Const)
                        libApplyLocalSymes(lib, def->foamDef.rhs,
                                           def->foamDef.lhs->foamConst.index);
        }
}

AbSyn
libGetMacros(Lib lib)
{
        AbSyn  seq;
        Buffer buf = libGetSection(lib, LIB_Macros, true);

        if (lib->macros)
                return lib->macros;

        seq = abFrBuffer(buf);
        if (lib->hdr.verMinor < 6 && abNeedsExtendedSyntaxReader(seq)) libFormatError(lib->name);
        lib->macros = seq;
        return seq;
}

Foam
libGetFoam(Lib lib)
{
        libGetFoamUnitBuffer(lib);

        if (lib->unitb) {
                lib->unit = foamFrBuffer(lib->unitb);
                if (lib->hdr.verMinor < libFoamMinor(lib->unit)) libFormatError(lib->name);
                foamRequireBoxProfile(lib->unit,lib->hdr.boxProfile);
                (lib->unitb).free();
                lib->unitb = 0;
        }
        (void) foamValidateProgLabels(lib->unit);
        if (lib->postbl == NULL) libGetPosTbl(lib);
        if (lib->pos == NULL) libGetPos(lib, lib->unit);
        /* Code-only loading needs no semantic dependency libraries. Metadata
         * already requested by an optimizer can also annotate a whole unit. */
        libApplyUnitLocalSymes(lib);
        lib->unit = foamNormalizeBuiltins(lib->unit);
        return lib->unit;
}

void
libGetPos(Lib lib, Foam foam)
{
        lib->pos = libGetSection(lib, LIB_Pos, true);
        if (lib->pos) {
                foamPosFrBuffer(lib->pos, foam);
                lib->pos = 0;
        }
}

local void
libGetPosTbl(Lib lib)
{
        lib->postbl = libGetSection(lib, LIB_PosTbl, true);
        if (lib->postbl) {
                SrcPos::tableFromBuffer(lib->postbl);
                lib->postbl = 0;
        }
}

void
libGetFoamSymes(Lib lib)
{
        Foam            *fmtv, *declv, dfmt, decl;
        UShort          fmtc, declc, i, j, n;
        Buffer          buf = libGetSection(lib, LIB_FoamSyme, true);
        Length end = libIndexSect(lib, libNameIndex(lib, LIB_FoamSyme)).rawLength;

        dfmt = lib->formats;
        assert(foamTag(dfmt) == FOAM_DFmt);
        fmtv = dfmt->foamDFmt.argv;
        fmtc = foamArgc(dfmt);

        for (i = 1; i < fmtc; i += 1) {
                assert(foamTag(fmtv[i]) == FOAM_DDecl);
                declv = fmtv[i]->foamDDecl.argv;
                declc = foamDDeclArgc(fmtv[i]);

                for (j = 0; j < declc; j += 1) {
                        decl = declv[j];
                        assert(foamIsDecl(decl));
                        if (end - buf.position() < HINT_BYTES) libFormatError(lib->name);
                        BUF_GET_HINT(buf, n);
                        if (n != SYME_NUMBER_UNASSIGNED)
                        {
                                if (n >= lib->symec) libFormatError(lib->name);
                                foamSyme(decl) = lib->symev[n];
                        }
                }
        }
        if (buf.position() == end)
                return;
        libGetFoamConstc(lib);
        lib->localSymes =
                (UShort **) stoAlloc(OB_Other, lib->constc * sizeof(UShort *));
        for (Length k = 0; k < lib->constc; ++k)
                lib->localSymes[k] = NULL;
        while (buf.position() < end) {
                UShort number, count, index, symbol;
                if (end - buf.position() < 2 * HINT_BYTES)
                        libFormatError(lib->name);
                BUF_GET_HINT(buf, number);
                BUF_GET_HINT(buf, count);
                if (number >= lib->constc || !count ||
                    lib->localSymes[number] ||
                    end - buf.position() < 2 * count * HINT_BYTES)
                        libFormatError(lib->name);
                UShort *entries = (UShort *) stoAlloc(
                        OB_Other, (1 + 2 * count) * sizeof(UShort));
                lib->localSymes[number] = entries;
                entries[0] = count;
                for (Length k = 0; k < count; ++k) {
                        BUF_GET_HINT(buf, index);
                        BUF_GET_HINT(buf, symbol);
                        /* Do not trigger foreign symbol loading while parsing
                         * the shared section buffer. As for format entries,
                         * semantic interpretation belongs to its later user. */
                        if (symbol >= lib->symec)
                                libFormatError(lib->name);
                        entries[1 + 2 * k] = index;
                        entries[2 + 2 * k] = symbol;
                }
        }
        libApplyUnitLocalSymes(lib);
}

Foam
libGetFoamFormats(Lib lib)
{
        if (lib->formats)
                return lib->formats;

        libGetFoamUnitBuffer(lib);

        if (lib->unitb)
                lib->formats = foamFormatsFrBuffer(lib->unitb);
        else
                lib->formats = lib->unit->foamUnit.formats;

        if (lib->hdr.verMinor < libFoamMinor(lib->formats)) libFormatError(lib->name);
        libGetAllSymes(lib);
        libGetFoamSymes(lib);

        return lib->formats;
}

Syme
libGetFormatSyme(Lib lib, AInt fmt, AInt index)
{
        Foam    ddecl, decl;

        libGetFoamFormats(lib);

        assert(foamTag(lib->formats) == FOAM_DFmt);
        assert(fmt < foamArgc(lib->formats));
        ddecl = lib->formats->foamDFmt.argv[fmt];

        assert(foamTag(ddecl) == FOAM_DDecl);
        assert(index < foamDDeclArgc(ddecl));
        decl = ddecl->foamDDecl.argv[index];

        assert(foamIsDecl(decl));
        return foamSyme(decl);
}

/* Find the foam for a constant given the constant number. */
Foam
libGetFoamConstant(Lib lib, int num)
{
        libGetFoamConstc(lib);

        if (!(0 <= num && num < lib->constc))
                return 0;

        if (lib->unitb && lib->constv[num] == 0) {
                lib->constv[num] =
                        foamConstFrBuffer(lib->unitb, lib->constp[num]);
        }

        if (lib->constv[num] &&
            lib->hdr.verMinor < libFoamMinor(lib->constv[num]))
                libFormatError(lib->name);
        if (lib->constv[num])
                foamRequireBoxProfile(lib->constv[num], lib->hdr.boxProfile);
        if (lib->constv[num]) {
                Foam formats = libGetFoamFormats(lib);
                libApplyLocalSymes(lib, lib->constv[num], num);
                lib->constv[num] =
                        foamNormalizeBuiltins(lib->constv[num], formats);
        }
        return lib->constv[num];
}

Foam
libGetProgHdr(Lib lib, int num)
{
        Foam prog;

        libGetFoamConstc(lib);

        if (!(0 <= num && num < lib->constc))
                return 0;

        if (lib->unitb && lib->constv[num] == 0) {
                prog = foamGetProgHdrFrBuffer(lib->unitb, lib->constp[num]);
                if (lib->hdr.verMinor < libFoamMinor(prog))
                        libFormatError(lib->name);
                return prog;
        }
        else {
                if (foamTag(lib->constv[num]) != FOAM_Prog) return NULL;

                prog = foamCopyNode(lib->constv[num]);

                prog->foamProg.locals = NULL;
                prog->foamProg.params = NULL;
                prog->foamProg.fluids = NULL;
                prog->foamProg.levels = NULL;
                prog->foamProg.body = NULL;

                return prog;
        }
}

bool
libValidateSymes(List<Syme> symes)
{
        /* Do all the symes have a valid libNum field? */
        Syme            syme;
        List<Syme>        sl;
        UShort          lnum;

        for (sl = symes; sl; sl = cdr(sl)) {
                syme = car(sl);
                lnum = symeLibNum(syme);
                if (lnum == SYME_NUMBER_UNASSIGNED) return false;
        }

        return true;
}
