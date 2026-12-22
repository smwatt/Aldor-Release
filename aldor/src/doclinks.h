/*****************************************************************************
 *
 * doclinks.h: Available documentary destinations.
 *
 * This file is part of Aldor.
 *
 * Aldor is licensed under the Apache License, Version 2.0.
 *
 * See legal/LICENSE in the Aldor distribution for details.
 *
 * Copyright (C) 2026 Stephen M. Watt.
 */

// Available documentary destinations; no name lookup or import processing.
#ifndef ALDOR_DOCLINKS_H
#define ALDOR_DOCLINKS_H
#include "docformat.h"
#include <vector>
#include <unordered_map>

namespace aldor::documentation {
void        docSetTargets(const char *);
void        docSetBundle(const char *);
const char *docTargetsPath();
class TargetCatalog {
        struct Record {
                std::string origin, owner, name, output, anchor, source, bundle,
                        checksum;
                unsigned long code;
                Format        format;
        };
        std::vector<Record> records;
        std::string         source, interfaceOrigin, md, tex;
        bool                enabled = false;
        std::unordered_map<std::string, std::string> currentChecksums;
        std::string                                  origin(Syme) const;

      public:
        TargetCatalog(FileName source, FileName interfaceName, FileName md,
                      FileName tex);
        static bool lookup(Syme, Format, Destination &, void *);
        static void notice(Syme, const std::vector<Syme> &owners, Format,
                           const std::string &, FileName, void *);
        void        discardOutput(Format);
        void        save();
};
}
#endif
