/*****************************************************************************
 *
 * hosted-ao-interface.cpp: Build 43.3: authoritative interfaces for
 * dependency-closed hosted linking.
 *
 * This file is part of Aldor.
 *
 * Aldor is licensed under the Apache License, Version 2.0.
 *
 * See legal/LICENSE in the Aldor distribution for details.
 *
 * Copyright (C) 2026 Stephen M. Watt.
 */

// Build 43.3: authoritative interfaces for dependency-closed hosted linking.
// This reads AO declarations using the compiler reader; no host code executes.
#include "axltop.h"
#include "fname.h"
#include "lib.h"
#include "stab.h"
#include "compcfg.h"
#include "aoformat.h"
#include <cstdio>
#include <cstdlib>
#include <map>
#include <sstream>
#include <stdexcept>
#include <string>

namespace {
std::string quote(const char *text) {
    std::ostringstream out;
    out << '"';
    for (const unsigned char *p = reinterpret_cast<const unsigned char *>(text); *p; ++p) {
        switch (*p) {
        case '"': out << "\\\""; break;
        case '\\': out << "\\\\"; break;
        case '\n': out << "\\n"; break;
        case '\r': out << "\\r"; break;
        case '\t': out << "\\t"; break;
        default:
            if (*p < 32) {
                char escaped[7];
                std::snprintf(escaped, sizeof escaped, "\\u%04x", unsigned(*p));
                out << escaped;
            }
            else out << char(*p);
        }
    }
    return out.str() + '"';
}

std::string carrier(AInt tag) {
    if (tag < FOAM_START || tag >= FOAM_TAG_LIMIT || tag == FOAM_LIMIT)
        throw std::runtime_error("invalid declaration carrier");
    return quote(foamStr(FoamTag(tag)));
}

void declaration(std::ostream &out, Foam decl) {
    if (!foamIsDecl(decl) && foamTag(decl) != FOAM_GDecl)
        throw std::runtime_error("invalid format declaration");
    out << "{\"identity\":" << quote(decl->foamDecl.id)
        << ",\"carrier\":" << carrier(decl->foamDecl.type)
        << ",\"carrier_id\":" << decl->foamDecl.type
        << ",\"format\":" << (foamTag(decl) == FOAM_GDecl
                                    ? decl->foamGDecl.format : decl->foamDecl.format)
        << '}';
}

void fields(std::ostream &out, Foam declarations) {
    if (foamTag(declarations) != FOAM_DDecl)
        throw std::runtime_error("invalid parameter or format declaration list");
    out << '[';
    for (int i = 0; i < foamDDeclArgc(declarations); ++i) {
        if (i) out << ',';
        declaration(out, declarations->foamDDecl.argv[i]);
    }
    out << ']';
}

// Only a literal, top-level Clos/Const binding gives a callable signature here.
// Other globals keep signature:null rather than guessing from their names.
std::map<int, Foam> directPrograms(Foam unit) {
    std::map<int, Foam> constants, globals;
    Foam defs = unit->foamUnit.defs;
    if (foamTag(defs) != FOAM_DDef) throw std::runtime_error("invalid unit definitions");
    for (int i = 0; i < foamArgc(defs); ++i) {
        Foam def = foamArgv(defs)[i].code;
        if (foamTag(def) != FOAM_Def) throw std::runtime_error("invalid top-level definition");
        if (foamTag(def->foamDef.lhs) == FOAM_Const && foamTag(def->foamDef.rhs) == FOAM_Prog)
            constants[def->foamDef.lhs->foamConst.index] = def->foamDef.rhs;
    }
    for (int i = 0; i < foamArgc(defs); ++i) {
        Foam def = foamArgv(defs)[i].code, rhs = def->foamDef.rhs;
        if (foamTag(def->foamDef.lhs) != FOAM_Glo || foamTag(rhs) != FOAM_Clos ||
            foamTag(rhs->foamClos.prog) != FOAM_Const) continue;
        auto found = constants.find(rhs->foamClos.prog->foamConst.index);
        if (found != constants.end()) globals[def->foamDef.lhs->foamGlo.index] = found->second;
    }
    return globals;
}

std::string interface(Lib lib, Foam unit) {
    if (!unit || foamTag(unit) != FOAM_Unit) throw std::runtime_error("AO has no FOAM unit");
    Foam formats = unit->foamUnit.formats;
    if (foamTag(formats) != FOAM_DFmt || foamArgc(formats) <= globalsSlot)
        throw std::runtime_error("invalid unit formats");
    Foam globals = foamUnitGlobals(unit);
    if (foamTag(globals) != FOAM_DDecl) throw std::runtime_error("invalid global declarations");
    auto programs = directPrograms(unit);
    std::ostringstream out;
    out << "{\"schema\":\"aldor-hosted-ao-interface-v1\",\"library\":{\"magic\":"
        << lib->hdr.magic << ",\"version_major\":" << lib->hdr.verMajor
        << ",\"version_minor\":" << lib->hdr.verMinor
        << ",\"reader_maximum_minor\":" << ao29::maximumMinor
        << ",\"box_profile\":" << lib->hdr.boxProfile << ",\"id\":";
    if (lib->hdr.Index[LIB_Id] < lib->hdr.numSect) out << quote(libGetFileId(lib));
    else out << "null";
    out << "},\"provenance\":{\"compiler_identity\":\"not-recorded\","
           "\"target_representation\":\"not-recorded\",\"operation_profile\":\"not-recorded\","
           "\"hosted_record_mode\":\"backend-neutral\"},\"initializers\":[";
    bool comma = false;
    for (int i = 0; i < foamDDeclArgc(globals); ++i) {
        Foam decl = globals->foamDDecl.argv[i];
        if (foamTag(decl) != FOAM_GDecl) throw std::runtime_error("invalid global declaration");
        if (decl->foamGDecl.dir == FOAM_GDecl_Export && decl->foamGDecl.protocol == FOAM_Proto_Init) {
            if (comma) out << ',';
            out << quote(decl->foamGDecl.id); comma = true;
        }
    }
    out << "],\"globals\":[";
    for (int i = 0; i < foamDDeclArgc(globals); ++i) {
        Foam decl = globals->foamDDecl.argv[i];
        int protocol = decl->foamGDecl.protocol, direction = decl->foamGDecl.dir;
        if (protocol < FOAM_PROTO_START || protocol >= FOAM_PROTO_LIMIT ||
            (direction != FOAM_GDecl_Import && direction != FOAM_GDecl_Export))
            throw std::runtime_error("invalid global protocol or direction");
        if (i) out << ',';
        out << "{\"index\":" << i << ",\"identity\":" << quote(decl->foamGDecl.id)
            << ",\"direction\":" << quote(direction == FOAM_GDecl_Import ? "import" : "export")
            << ",\"protocol\":" << quote(foamProtoStr(FoamProtoTag(protocol)))
            << ",\"protocol_id\":" << protocol << ",\"carrier\":" << carrier(decl->foamGDecl.type)
            << ",\"carrier_id\":" << decl->foamGDecl.type
            << ",\"return_carrier\":";
        // Legacy/text FOAM may explicitly leave the return carrier unknown.
        if (decl->foamGDecl.rtype == -1) out << "null";
        else out << carrier(decl->foamGDecl.rtype);
        out << ",\"format\":" << decl->foamGDecl.format << ",\"signature\":";
        auto found = programs.find(i);
        if (found == programs.end()) out << "null";
        else {
            Foam prog = found->second;
            out << "{\"source\":\"literal-top-level-closure\",\"parameters\":";
#ifdef NEW_FORMATS
            if (prog->foamProg.params < 0 || prog->foamProg.params >= foamArgc(formats))
                throw std::runtime_error("invalid program parameter format");
            fields(out, foamArgv(formats)[prog->foamProg.params].code);
#else
            fields(out, prog->foamProg.params);
#endif
            out << ",\"result_carrier\":" << carrier(prog->foamProg.retType)
                << ",\"result_format\":" << prog->foamProg.format << '}';
        }
        out << '}';
    }
    out << "],\"formats\":[";
    for (int i = 0; i < foamArgc(formats); ++i) {
        Foam format = foamArgv(formats)[i].code;
        if (i) out << ',';
        out << "{\"index\":" << i << ",\"tag\":" << quote(foamStr(foamTag(format)));
        if (foamTag(format) == FOAM_DDecl) {
            int usage = format->foamDDecl.usage;
            if (usage < 0 || usage >= FOAM_DDECL_LIMIT) throw std::runtime_error("invalid format usage");
            out << ",\"usage\":" << quote(foamDDeclInfo(usage).str) << ",\"fields\":";
            fields(out, format);
        }
        out << '}';
    }
    return out.str() + "]}";
}
}

int main(int argc, char **argv) {
    if (argc != 2) {
        std::fprintf(stderr, "usage: hosted-ao-interface extracted-module.ao\n");
        return 2;
    }
    try {
        osInit(); dbInit(); sxiInit(); foamInit(); stabInitGlobal(); stabInitFile();
        // The reader now validates persistent representation requirements.
        // Use the selected build root's target facts, like the compiler driver.
        compCfgInit(std::getenv("ALDORROOT"));
        Lib lib = libRead(FileName::parse(argv[1]));
        if (!lib) throw std::runtime_error("cannot read AO library");
        std::string result = interface(lib, libGetFoam(lib));
        std::puts(result.c_str());
        libClose(lib);
        return 0;
    }
    catch (const std::exception &error) {
        std::fprintf(stderr, "hosted AO interface: %s\n", error.what());
        return 1;
    }
}
