///////////////////////////////////////////////////////////////////////////////
//
// compcfg.cpp: Compiler configuration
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

#include "axlgen.h"
#include "compcfg.h"
#include "cfgfile.h"
#include "comsgdb.h"
#include "comsg.h"

/****************************************************************************
 *
 * :: Configuration files
 *
 **************************************************************************/

local FILE *         compCfgFindFile(void);
local void           compCfgSetPath(String root);
local List<ConfigItem> compCfgLoad(FILE *, String);

#if EDIT_1_0_n2_07
static char compCfgDefaultPath[] = ".%c%s/include%c%s/share/include";
static char compCfgDefaultFile[] = "aldor.conf";
static char compCfgOldDefaultFile[] = "axiomxl.conf";
static char compCfgDefaultRoot[] = "/usr/local/lib/aldor";
#else
static char *compCfgDefaultPath = ".%c%s/include%c%s/share/include";
static char *compCfgDefaultFile = "aldor.conf";
static char *compCfgOldDefaultFile = "axiomxl.conf";
static char *compCfgDefaultRoot = "/usr/local/lib/aldor";
#endif

String     compCfgFileName;
String     compCfgSysName = CONFIGSYS;
List<ConfigItem>  compCfgItems;
static List<ConfigItem> compCfgTargetItems;

void
compCfgSetConfigFile(String file)
{
        compCfgFileName = file;
}

void
compCfgSetSysName(String name)
{
        compCfgSysName = name;
}

String
compCfgGetSysName()
{
        return compCfgSysName;
}
void
compCfgInit(String root)
{
        FILE *file;
        /* Set the config file path */
        if (!root)
                root = compCfgDefaultRoot;

        compCfgSetPath(root);
        /* Find the config file */
        file = compCfgFindFile();
        if (!file)
                comsgFatal(NULL, ALDOR_F_NoConfig);

        /* Read the information */
        auto selected = compCfgLoad(file, compCfgSysName);
        // Keep separate list links: adding target facts must not change ABI,
        // compiler or linker options selected by -Nsys.
        compCfgTargetItems = listCopy<ConfigItem>(selected);
        auto defaults = cfgRead(file, "default");
        compCfgItems = listNConcat<ConfigItem>(selected, defaults);
        MutString target = cfgLookupString("foam-target", compCfgItems);
        if (target) {
                String name = strEqual(target, "native") ? CONFIGSYS : target;
                if (!strEqual(name, compCfgSysName)) {
                        rewind(file);
                        compCfgTargetItems = listNConcat<ConfigItem>(
                                compCfgTargetItems, compCfgLoad(file, name));
                }
                strFree(target);
        }
        // Explicit profile facts precede target facts, then global defaults.
        compCfgTargetItems = listNConcat<ConfigItem>(
                compCfgTargetItems, listCopy<ConfigItem>(defaults));
        /* Tidy up */
        fclose(file);
}

void
compCfgFini()
{
}

local FILE *
compCfgFindFile(void)
{
        FILE *file;
        if (compCfgFileName) {
                FileName name = FileName::parse(compCfgFileName);
                file = fileTryOpen(name, "r");
                /* NB: File may be null */
                name.free();
        }
        else {
                FileName fname = cfgFindFile(compCfgDefaultFile, "");
                if (!fname) fname = cfgFindFile(compCfgOldDefaultFile, "");
                if (!fname) return NULL;
                file = fileTryOpen(fname, "r");
        }

        return file;
}


local void
compCfgSetPath(String root)
{
        char *path;

        path = strPrintf(compCfgDefaultPath, osPathSeparator(), root,
                         osPathSeparator(), root);

        cfgSetConfPath(path);
        strFree(path);
}


local List<ConfigItem>
compCfgLoad(FILE *file, String sysName)
{
        MutString          defSection;
        List<ConfigItem>  lst, all;
        List<MutString>      errs, sections, tmp;

        all = listNil<ConfigItem>;
        sections = listSingleton<MutString>(strCopy(sysName));

        while (sections) {
                /* Read the name of the next section */
                defSection = car(sections);


                /* Remove it from the to-do list */
                sections = cdr(sections);


                /* Get all the options in the section */
                lst = cfgRead(file, defSection);


                /* Add them all to the result list */
                all = listNConcat<ConfigItem>(all, lst);


                /* Report any errors encountered */
                errs = listNReverse<MutString>(cfgReadGetErrors());
                for (;errs; errs = cdr(errs))
                {
                        MutString err = car(errs);
                        comsgWarning((AbSyn) NULL, ALDOR_W_CfgError, err);
                }


                /* Kill the error list because we've NReverse'd it */
                cfgReadClearErrors();


                /* Get the list of inherited sections */
                tmp = cfgLookupKeyNameList("inherit", lst);


                /* Place them at the front of our to-do list */
                sections = listNConcat<MutString>(tmp, sections);


                /* Back to the start of the file */
                rewind(file);
        }


        /* Return the entire list */
        return all;
}


bool
compCfgLookupBoolean(String str)
{
        return cfgLookupBoolean(str, compCfgItems);
}

MutString
compCfgLookupString(String str)
{
        return cfgLookupString(str, compCfgItems);
}

MutString
compCfgLookupTargetString(String str)
{
        return cfgLookupString(str, compCfgTargetItems);
}

bool
compCfgLookupTargetBoolean(String str)
{
        return cfgLookupBoolean(str, compCfgTargetItems);
}
