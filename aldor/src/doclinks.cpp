/*****************************************************************************
 *
 * doclinks.cpp: Persistent index of emitted documentary anchors.
 *
 * This file is part of Aldor.
 *
 * Aldor is licensed under the Apache License, Version 2.0.
 *
 * See legal/LICENSE in the Aldor distribution for details.
 *
 * Copyright (C) 2026 Stephen M. Watt.
 */

// Persistent index of anchors actually emitted for ordinary compiler meanings.
#include "axlobs.h"
#include "doclinks.h"
#include <algorithm>
#include <cstdint>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <sstream>

namespace aldor::documentation {
namespace {
std::string targetPath, bundle;
std::string
path(const char *value)
{
        std::error_code error;
        // Outputs need absolute catalog identities even before they exist.
        auto absolute = std::filesystem::absolute(value, error);
        if (error)
                return "";
        auto result = std::filesystem::weakly_canonical(absolute, error);
        return error ? "" : result.generic_string();
}
std::string
path(FileName value)
{
        if (!value)
                return "";
        MutString name = value.unparse();
        auto      result = path(name);
        strFree(name);
        return result;
}
std::string
libraryOrigin(Lib lib)
{
        if (!lib)
                return "";
        if (lib->arent) {
                auto archive = path(lib->arent->ar->name);
                if (archive.empty())
                        return "";
                return std::to_string(archive.size()) + ":" + archive +
                       lib->arent->name;
        }
        return path(lib->name);
}
std::string
checksum(const std::string &filename)
{
        std::ifstream input(filename, std::ios::binary);
        if (!input)
                return "";
        std::uint64_t hash = 14695981039346656037ULL;
        char          data[8192];
        while (input.read(data, sizeof(data)) || input.gcount())
                for (std::streamsize i = 0; i < input.gcount(); ++i) {
                        hash ^= static_cast<unsigned char>(data[i]);
                        hash *= 1099511628211ULL;
                }
        if (!input.eof())
                return "";
        return std::to_string(hash);
}
std::string
uri(const std::string &value)
{
        constexpr char hex[] = "0123456789ABCDEF";
        std::string    result;
        for (unsigned char c : value) {
                if (isalnum(c) || c == '/' || c == '.' || c == '-' ||
                    c == '_' || c == '~')
                        result += c;
                else {
                        result += '%';
                        result += hex[c >> 4];
                        result += hex[c & 15];
                }
        }
        return result;
}
void
warning(const char *reason)
{
        comsgWarning(NULL, ALDOR_W_DocTargets, reason);
}
// Qualification is retained from already inferred exporter syntax. This walks
// selected compiler meanings; it does not parse spellings or look up a name.
bool
exporterPath(AbSyn syntax, std::vector<Syme> &owners)
{
        switch (abTag(syntax)) {
        case AB_Paren:
                return exporterPath(syntax->abParen.expr, owners);
        case AB_Apply:
                return exporterPath(abApplyOp(syntax), owners);
        case AB_Qualify:
                return exporterPath(syntax->abQualify.origin, owners) &&
                       exporterPath(syntax->abQualify.what, owners);
        case AB_Id:
                if (Syme meaning = abSyme(syntax)) {
                        meaning = symeOriginal(meaning);
                        if (symeIsExport(meaning) || symeIsExtend(meaning))
                                owners.push_back(meaning);
                        else if (!symeIsLibrary(meaning) &&
                                 !symeIsArchive(meaning))
                                return false;
                        return true;
                }
                return false;
        default:
                return false;
        }
}
// Structural type hashes are the compiler's global/ASY ABI identities.
// symeTypeCode is a lookup-cache hash and includes process-local scope serials;
// it cannot identify the same declaration across independent compilations.
std::string
ownerIdentity(const std::vector<Syme> &owners, const std::string &fallback)
{
        std::string result;
        for (Syme owner : owners) {
                owner = symeOriginal(owner);
                auto origin = libraryOrigin(symeLib(owner));
                if (origin.empty())
                        origin = fallback;
                auto component = origin + ":" + symeString(owner) + ":" +
                                 std::to_string(tfHash(symeType(owner)));
                result += std::to_string(component.size()) + ":" + component;
        }
        return result;
}
constexpr char header[] = "Aldor documentation targets 1";
}
bool
docExporterOwners(Syme meaning, std::vector<Syme> &owners)
{
        return !symeIsImport(meaning) ||
               exporterPath(tfExpr(symeExporter(meaning)), owners);
}
void
docSetTargets(const char *value)
{
        targetPath = value;
}
void
docSetBundle(const char *value)
{
        bundle = value;
}
const char *
docTargetsPath()
{
        return targetPath.empty() ? nullptr : targetPath.c_str();
}

TargetCatalog::TargetCatalog(FileName src, FileName interfaceName,
                             FileName markdown, FileName latex)
{
        if (targetPath.empty())
                return;
        source = path(src);
        md = path(markdown);
        tex = path(latex);
        // Archive filtering already identifies the exact interface being replaced.
        interfaceOrigin = libraryOrigin(arReplacedLibrary());
        if (interfaceOrigin.empty())
                interfaceOrigin = path(interfaceName);
        enabled = true;
        std::error_code error;
        if (!std::filesystem::exists(targetPath, error) && !error)
                return;
        std::ifstream input(targetPath);
        std::string   line;
        if (!input || !std::getline(input, line) || line != header) {
                warning("unreadable or unsupported catalog; existing file preserved");
                enabled = false;
                return;
        }
        while (std::getline(input, line)) {
                if (line.empty())
                        continue;
                std::istringstream fields(line);
                Record             r;
                unsigned int       format;
                if (!(fields >> std::quoted(r.origin) >> std::quoted(r.owner) >>
                      std::quoted(r.name) >> r.code >> format >>
                      std::quoted(r.output) >> std::quoted(r.anchor) >>
                      std::quoted(r.source) >> std::quoted(r.bundle) >>
                      std::quoted(r.checksum)) ||
                    format > 1 || (fields >> std::ws, !fields.eof()) ||
                    r.origin.empty() || r.output.empty() || r.anchor.empty() ||
                    r.anchor.find_first_not_of(
                            "abcdefghijklmnopqrstuvwxyz0123456789-") !=
                            std::string::npos) {
                        warning("malformed catalog; existing file preserved");
                        records.clear();
                        enabled = false;
                        return;
                }
                r.format = static_cast<Format>(format);
                records.push_back(std::move(r));
        }
        if (!input.eof()) {
                warning("cannot read catalog; existing file preserved");
                records.clear();
                enabled = false;
        }
}
std::string
TargetCatalog::origin(Syme meaning) const
{
        if (!meaning)
                return "";
        meaning = symeOriginal(meaning);
        return libraryOrigin(symeLib(meaning));
}
bool
TargetCatalog::lookup(Syme meaning, Format format, Destination &destination,
                      void *context)
{
        auto &catalog = *static_cast<TargetCatalog *>(context);
        if (!catalog.enabled || !meaning)
                return false;
        // Keep the compiler-selected exporter before following the original export.
        std::vector<Syme> owners;
        if (!docExporterOwners(meaning, owners))
                return false;
        meaning = symeOriginal(meaning);
        auto origin = catalog.origin(meaning);
        auto ownerKey = ownerIdentity(owners, origin);
        if (origin.empty())
                return false;
        const Record *found = nullptr;
        for (const auto &record : catalog.records) {
                if (record.origin != origin || record.owner != ownerKey ||
                    record.name != symeString(meaning) ||
                    record.code != static_cast<unsigned long>(
                                           tfHash(symeType(meaning))) ||
                    record.format != format)
                        continue;
                if (format == Format::Latex &&
                    (bundle.empty() || record.bundle != bundle))
                        continue;
                auto [current, inserted] =
                        catalog.currentChecksums.try_emplace(record.output);
                if (inserted)
                        current->second = checksum(record.output);
                if (record.checksum.empty() ||
                    current->second != record.checksum)
                        continue;
                if (found && (found->output != record.output ||
                              found->anchor != record.anchor))
                        return false;
                found = &record;
        }
        if (!found)
                return false;
        if (format == Format::Latex)
                destination.uri = "#" + found->anchor;
        else {
                std::error_code error;
                auto            relative = std::filesystem::relative(
                        found->output,
                        std::filesystem::path(catalog.md).parent_path(), error);
                if (error)
                        return false;
                destination.uri =
                        uri(relative.generic_string()) + "#" + found->anchor;
        }
        return true;
}
void
TargetCatalog::notice(Syme meaning, const std::vector<Syme> &owners,
                      Format format, const std::string &anchor, FileName output,
                      void *context)
{
        auto &catalog = *static_cast<TargetCatalog *>(context);
        if (!catalog.enabled || !meaning)
                return;
        meaning = symeOriginal(meaning);
        // Named binders stay local. Their containing declaration is not an external
        // identity for the binder itself. Exported members retain their own hashes.
        if (!symeIsExport(meaning) && !symeIsExtend(meaning))
                return;
        std::string origin = catalog.origin(meaning);
        if (origin.empty())
                origin = catalog.interfaceOrigin;
        if (origin.empty())
                return;
        auto filename = path(output);
        catalog.records.push_back(
                {origin, ownerIdentity(owners, origin), symeString(meaning),
                 filename, anchor, catalog.source, bundle, "",
                 static_cast<unsigned long>(tfHash(symeType(meaning))),
                 format});
}
void
TargetCatalog::discardOutput(Format format)
{
        const auto &output = format == Format::Markdown ? md : tex;
        records.erase(std::remove_if(records.begin(), records.end(),
                                     [&](const Record &record) {
                                             return record.format == format &&
                                                    record.output == output;
                                     }),
                      records.end());
}
void
TargetCatalog::save()
{
        if (!enabled)
                return;
        // Replace only records for this source and actual output formats.
        records.erase(
                std::remove_if(records.begin(), records.end(),
                               [&](const Record &r) {
                                       return !r.checksum.empty() &&
                                              r.source == source &&
                                              ((r.format == Format::Markdown &&
                                                r.output == md) ||
                                               (r.format == Format::Latex &&
                                                r.output == tex));
                               }),
                records.end());
        // Each freshly flushed output has one checksum, however many exported
        // anchors it contains. Keep this separate from earlier lookup checksums.
        std::unordered_map<std::string, std::string> savedChecksums;
        for (auto &record : records)
                if (record.checksum.empty()) {
                        auto [current, inserted] =
                                savedChecksums.try_emplace(record.output);
                        if (inserted)
                                current->second = checksum(record.output);
                        record.checksum = current->second;
                }
        // Use the compiler's existing unique-name facility in the destination
        // directory. A failed write/close/rename must leave the old index intact.
        auto     destination = path(targetPath.c_str());
        FileName destinationName = FileName::parse(destination.c_str());
        FileName temporary = FileName::temp(destinationName.dir(), "dc", "tmp");
        destinationName.free();
        if (!temporary) {
                warning("cannot find temporary catalog filename");
                return;
        }
        auto temporaryPath = path(temporary);
        temporary.free();
        std::ofstream output(temporaryPath, std::ios::trunc);
        if (!output) {
                warning("cannot write temporary catalog");
                return;
        }
        output << header << '\n';
        for (const auto &r : records)
                output << std::quoted(r.origin) << ' ' << std::quoted(r.owner)
                       << ' ' << std::quoted(r.name) << ' ' << r.code << ' '
                       << static_cast<unsigned int>(r.format) << ' '
                       << std::quoted(r.output) << ' ' << std::quoted(r.anchor)
                       << ' ' << std::quoted(r.source) << ' '
                       << std::quoted(r.bundle) << ' '
                       << std::quoted(r.checksum) << '\n';
        output.close();
        std::error_code error;
        if (output)
                std::filesystem::rename(temporaryPath, destination, error);
        if (!output || error) {
                std::filesystem::remove(temporaryPath, error);
                warning("cannot replace catalog; existing file preserved");
        }
}
}
