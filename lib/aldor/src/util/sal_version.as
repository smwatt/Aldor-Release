---------------------------- sal_version.as ----------------------------------
--
-- This file provides utilities for storing version info in libraries
--
-- Copyright (c) Manuel Bronstein 2001
-- Copyright (c) INRIA 1998, Version 29-10-98
-- Logiciel Salli (c) INRIA 1998, dans sa version du 29/10/1998
-----------------------------------------------------------------------------

#include "aldor"

macro {
	Z == MachineInteger;
	CPR == "Aldor Library - Copyright (c) 1998-2005, INRIA and M.Bronstein";
	VER == "Aldor Library Version 1.1.0 - April 19, 2005";
}


-- Historical documentation: AldorLibraryInformation: Manuel Bronstein; 24/9/2001; created.
-- Historical documentation: VersionInformationType: Manuel Bronstein; 24/9/2001; created.
+++: Version and author information for libaldor.
AldorLibraryInformation: VersionInformationType == add {
	name:String		== "libaldor";
	version:String		== VER;
	credits:List String	== [CPR];
	major:Z			== 1;
	minor:Z			== 2;
	patch:Z			== 0;
}



+++: Types providing version and author information.
define VersionInformationType:Category == with {
	+++: The lines crediting a library's authors.
	credits: List String;
	+++: The major version number.
	major: Z;
	+++: The minor version number.
	minor: Z;
	+++: The patch level.
	patch: Z;
	+++: The library name.
	name: String;
	+++: A string describing the current library version.
	version: String;
}

