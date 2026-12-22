/*****************************************************************************
 *
 * docformat.cpp: Markdown and LaTeX presentation of compiler documentation.
 *
 * This file is part of Aldor.
 *
 * Aldor is licensed under the Apache License, Version 2.0.
 *
 * See legal/LICENSE in the Aldor distribution for details.
 *
 * Copyright (C) 2026 Stephen M. Watt.
 */

// Markdown and LaTeX presentation of the compiler's documentary view.
#include "axlobs.h"
#include "docformat.h"
#include "docgen.h"
#include <algorithm>
#include <set>
#include <string_view>
#include <unordered_map>

namespace aldor::documentation {
namespace {
void
put(FILE *out, std::string_view text)
{
        if (out)
                fwrite(text.data(), 1, text.size(), out);
}

// A double backslash is an Aldor operator in a plain formula but a row
// separator in TeX. Leave commands, groups, alignments and comments opaque.
// Both output formats accept the same TeX spelling of the binary operator.
void
putMath(FILE *out, std::string_view formula)
{
        constexpr std::string_view op = R"(\\)";
        auto                       first = formula.find(op);
        if (first == std::string_view::npos ||
            formula.find_first_of("{}&%\r\n") != std::string_view::npos) {
                put(out, formula);
                return;
        }
        for (auto pos = formula.find('\\'); pos != std::string_view::npos;
             pos = formula.find('\\', pos + op.size())) {
                if (formula.substr(pos, op.size()) != op) {
                        put(out, formula);
                        return;
                }
        }
        while (first != std::string_view::npos) {
                put(out, formula.substr(0, first));
                put(out, R"(\mathbin{\backslash\backslash})");
                formula.remove_prefix(first + op.size());
                first = formula.find(op);
        }
        put(out, formula);
}

std::string
html(std::string_view text, bool plain = false, bool inlineSyntax = false)
{
        std::string out;
        for (unsigned char c : text) {
                if (inlineSyntax && (c == '\n' || c == '\r'))
                        out += ' ';
                else if (c == '&')
                        out += "&amp;";
                else if (c == '<')
                        out += "&lt;";
                else if (c == '>')
                        out += "&gt;";
                else if (c == '"')
                        out += "&quot;";
                else if (plain && c < 128 && !isalnum(c) && c != ' ' &&
                         c != '\n' && c != '\t')
                        out += "&#" + std::to_string(c) + ";";
                else
                        out += char(c);
        }
        return out;
}

std::string
texText(std::string_view text, bool literal = false, bool plain = false)
{
        std::string out;
        for (char c : text) {
                switch (c) {
                case '\\':
                        out += "\\textbackslash{}";
                        break;
                case '{':
                case '}':
                case '%':
                case '#':
                case '&':
                case '_':
                case '$':
                        out += '\\';
                        out += c;
                        break;
                case '^':
                        out += "\\textasciicircum{}";
                        break;
                case '~':
                        out += "\\textasciitilde{}";
                        break;
                case ' ':
                        out += literal ? "\\ " : " ";
                        break;
                case '\t':
                        out += literal ? "\\ \\ \\ \\ " : "    ";
                        break;
                case '-':
                case '`':
                case '\'':
                case '<':
                case '>':
                case ',':
                        out += c;
                        if (literal || plain)
                                out += "{}";
                        break;
                default:
                        out += c;
                        break;
                }
        }
        return out;
}

Syme
original(Syme meaning)
{
        return meaning ? symeOriginal(meaning) : nullptr;
}

bool
container(const Entry &entry)
{
        return entry.kind != DeclarationKind::Value;
}

// This is an index of emitted locations, never a symbol table or resolver.
struct Locations {
        bool                                             enabled = true;
        std::unordered_map<const Entry *, std::string>   entries;
        std::unordered_map<Syme, std::string>            meanings;
        std::unordered_map<Syme, std::string>            exactMeanings;
        std::unordered_map<const Entry *, const Entry *> parents;
        std::unordered_map<const Entry *, std::unordered_map<Syme, std::string>>
                                                       binders;
        std::unordered_map<const Entry *, std::string> containers;
        struct Anchor {
                std::string       key;
                Syme              meaning;
                std::vector<Syme> owners;
        };
        std::unordered_map<std::string, Anchor> anchors;
        std::set<std::string>                   ambiguous;

        std::string
        add(const std::string &key, Syme meaning,
            const std::vector<Syme> &owners)
        {
                if (!enabled)
                        return "";
                auto anchor = "aldor-" + std::to_string(strHash(key.c_str()));
                auto [at, inserted] =
                        anchors.emplace(anchor, Anchor{key, meaning, owners});
                if (!inserted &&
                    (at->second.key != key || at->second.meaning != meaning))
                        ambiguous.insert(anchor);
                return anchor;
        }

        std::string
        binding(Syme meaning, const Entry *entry, bool enclosing = true) const
        {
                meaning = original(meaning);
                for (auto at = entry; at;) {
                        auto scope = binders.find(at);
                        if (scope != binders.end()) {
                                auto found = scope->second.find(meaning);
                                if (found != scope->second.end())
                                        return found->second;
                        }
                        if (!enclosing)
                                break;
                        auto parent = parents.find(at);
                        at = parent == parents.end() ? nullptr : parent->second;
                }
                return "";
        }

        void
        index(const std::vector<Entry> &view, const std::string &prefix,
              const std::vector<Syme> &owners = {},
              const std::string       &ownerAnchor = "",
              const Entry             *parent = nullptr)
        {
                for (const auto &entry : view) {
                        parents.emplace(&entry, parent);
                        if (entry.isSection()) {
                                containers.emplace(&entry, ownerAnchor);
                                continue;
                        }
                        auto key = prefix + "\n" + entry.signature + "\n" +
                                   entry.condition;
                        auto anchor = add(key, entry.meaning, owners);
                        entries.emplace(&entry, anchor);
                        auto [exact, unique] =
                                exactMeanings.emplace(entry.meaning, anchor);
                        if (!unique && exact->second != anchor)
                                exact->second.clear();
                        auto [alias, inserted] = meanings.emplace(
                                original(entry.meaning), anchor);
                        if (!inserted && alias->second != anchor)
                                alias->second.clear();
                        auto enclosing =
                                container(entry) ? anchor : ownerAnchor;
                        containers.emplace(&entry, enclosing);
                        for (const auto &span : entry.signatureReferences) {
                                Syme meaning = original(span.meaning);
                                if (!meaning ||
                                    meaning == original(entry.meaning) ||
                                    !span.declaration)
                                        continue;
                                auto target =
                                        add(key + "\nbinder:" +
                                                    std::to_string(span.begin),
                                            meaning, owners);
                                auto [at, inserted] = binders[&entry].emplace(
                                        meaning, target);
                                if (!inserted && at->second != target)
                                        at->second.clear();
                        }
                        auto nestedOwners = owners;
                        if (container(entry))
                                nestedOwners.push_back(entry.meaning);
                        index(entry.members, key, nestedOwners, enclosing,
                              &entry);
                }
        }
};

struct Renderer {
        FILE                                            *out;
        Format                                           format;
        const Locations                                 &locations;
        TargetLookup                                     lookup;
        void                                            *context;
        FileName                                         outputName;
        TargetNotice                                     notice;
        std::set<std::string>                            emitted;
        std::vector<std::pair<std::string, std::string>> companions;

        bool
        latex() const
        {
                return format == Format::Latex;
        }

        std::string
        destination(Syme meaning, const Entry *entry) const
        {
                if (!meaning)
                        return "";
                if (symeIsImport(meaning)) {
                        std::vector<Syme> owners;
                        if (docExporterOwners(meaning, owners)) {
                                std::string found;
                                for (const auto &[anchor, target] :
                                     locations.anchors) {
                                        if (original(target.meaning) !=
                                                    original(meaning) ||
                                            owners.size() !=
                                                    target.owners.size() ||
                                            locations.ambiguous.count(anchor) ||
                                            !std::equal(
                                                    owners.begin(),
                                                    owners.end(),
                                                    target.owners.begin(),
                                                    [](Syme a, Syme b) {
                                                            return original(
                                                                           a) ==
                                                                   original(b);
                                                    }))
                                                continue;
                                        if (!found.empty() && found != anchor)
                                                return "";
                                        found = anchor;
                                }
                                if (!found.empty())
                                        return "#" + found;
                        }
                }
                else {
                        // Canonical function types can share binder Symes. These are locations
                        // in the actual displayed declaration hierarchy, never a name lookup.
                        auto binder = locations.binding(meaning, entry);
                        if (!binder.empty())
                                return locations.ambiguous.count(binder)
                                               ? ""
                                               : "#" + binder;
                        if (symeIsSelf(original(meaning))) {
                                auto owner = locations.containers.find(entry);
                                if (owner != locations.containers.end() &&
                                    !owner->second.empty())
                                        return locations.ambiguous.count(
                                                       owner->second)
                                                       ? ""
                                                       : "#" + owner->second;
                        }
                        auto exact = locations.exactMeanings.find(meaning);
                        if (exact != locations.exactMeanings.end())
                                return exact->second.empty() ||
                                                       locations.ambiguous.count(
                                                               exact->second)
                                               ? ""
                                               : "#" + exact->second;
                        auto found = locations.meanings.find(original(meaning));
                        if (found != locations.meanings.end())
                                return found->second.empty() ||
                                                       locations.ambiguous.count(
                                                               found->second)
                                               ? ""
                                               : "#" + found->second;
                }
                Destination target;
                if (!lookup || !lookup(meaning, format, target, context))
                        return "";
                // The current LaTeX catalog qualifies a shared publication, not an
                // inferred PDF destination for separately rendered source fragments.
                if (latex() && !target.uri.empty() && target.uri[0] != '#')
                        return "";
                return target.uri;
        }

        void
        anchor(const std::string &value)
        {
                if (value.empty() || locations.ambiguous.count(value))
                        return;
                if (!emitted.insert(value).second)
                        return;
                const auto &target = locations.anchors.at(value);
                if (notice)
                        notice(target.meaning, target.owners, format, value,
                               outputName, context);
                if (latex())
                        put(out, "\\aldorDocAnchor{" + value + "}");
                else
                        put(out, "<a id=\"" + value + "\"></a>");
        }

        void
        begin(const std::string &uri)
        {
                if (uri.empty())
                        return;
                if (!latex())
                        put(out, "<a href=\"" + html(uri) + "\">");
                else
                        put(out,
                            "\\aldorDocLinkBegin{" +
                                    texText(std::string_view(uri).substr(1)) +
                                    "}");
        }

        void
        end(const std::string &uri)
        {
                if (uri.empty())
                        return;
                if (!latex())
                        put(out, "</a>");
                else
                        put(out, "\\aldorDocLinkEnd{}");
        }

        void
        escaped(std::string_view value, bool literal = false)
        {
                put(out, latex() ? texText(value, literal) : html(value, true));
        }

        void
        semantic(std::string_view value, const std::vector<SemanticSpan> &spans,
                 const Entry &entry)
        {
                size_t at = 0;
                for (const auto &span : spans) {
                        if (span.begin < at || span.end < span.begin ||
                            span.end > value.size())
                                continue;
                        // Syntax whitespace may wrap. Identifier spellings remain literal,
                        // including a space escaped as part of an unusual Aldor name.
                        auto gap = value.substr(at, span.begin - at);
                        put(out, latex() ? texText(gap, false, true)
                                         : html(gap, true, true));
                        auto uri = destination(span.meaning, &entry);
                        auto binder =
                                locations.binding(span.meaning, &entry, false);
                        bool declaration = span.declaration &&
                                           !binder.empty() &&
                                           !emitted.count(binder);
                        if (declaration) {
                                anchor(binder);
                                uri.clear();
                        }
                        if (span.declaration ||
                            uri == "#" + locations.entries.at(&entry))
                                uri.clear();
                        begin(uri);
                        escaped(value.substr(span.begin, span.end - span.begin),
                                latex());
                        end(uri);
                        at = span.end;
                }
                auto gap = value.substr(at);
                put(out, latex() ? texText(gap, false, true)
                                 : html(gap, true, true));
        }

        const Reference *
        reference(const Entry *entry, size_t offset) const
        {
                if (!entry)
                        return nullptr;
                for (const auto &ref : entry->references) {
                        if (ref.begin == offset)
                                return &ref;
                        if (ref.begin > offset)
                                break;
                }
                return nullptr;
        }

        void
        explicitReference(std::string_view value, const Reference *ref,
                          const Entry *entry)
        {
                auto uri = ref ? destination(ref->meaning, entry) : "";
                begin(uri);
                if (latex())
                        put(out,
                            value); // No outer argument can pre-tokenize the literal.
                else
                        put(out, "<code>" +
                                         html(value.substr(7, value.size() - 8),
                                              true) +
                                         "</code>");
                end(uri);
        }

        void
        math(std::string_view value, const Entry *entry, size_t offset)
        {
                putMath(out, value);
                if (!entry)
                        return;
                for (const auto &ref : entry->references) {
                        if (ref.begin < offset ||
                            ref.end > offset + value.size())
                                continue;
                        if (ref.meaning && !symeIsImport(ref.meaning)) {
                                auto binder =
                                        locations.binding(ref.meaning, entry);
                                if (!binder.empty() && emitted.count(binder))
                                        continue;
                        }
                        auto uri = destination(ref.meaning, entry);
                        if (uri.empty() ||
                            std::any_of(companions.begin(), companions.end(),
                                        [&](const auto &p) {
                                                return p.first == uri;
                                        }))
                                continue;
                        std::string label;
                        if (ref.explicitReference)
                                label = entry->body.substr(
                                        ref.begin + 7, ref.end - ref.begin - 8);
                        else {
                                AbSyn     id = abFrSyme(ref.meaning);
                                MutString printed = abPretty(id);
                                label = printed;
                                strFree(printed);
                                abFree(id);
                        }
                        companions.emplace_back(uri, label);
                }
        }

        void
        inlineCode(std::string_view value)
        {
                if (!latex()) {
                        put(out, value);
                        return;
                }
                size_t width = 0;
                while (width < value.size() && value[width] == '`')
                        ++width;
                put(out, "{\\ttfamily ");
                escaped(value.substr(width, value.size() - 2 * width), true);
                put(out, "}");
        }

        void
        inlineText(std::string_view value, const Entry *entry, size_t offset)
        {
                size_t plain = 0;
                for (size_t i = 0; i < value.size();) {
                        size_t stop =
                                value[i] == '`' ? docCodeEnd(value, i) : i;
                        if (stop != i) {
                                if (latex())
                                        escaped(value.substr(plain, i - plain));
                                else
                                        put(out,
                                            value.substr(plain, i - plain));
                                inlineCode(value.substr(i, stop - i));
                                i = plain = stop;
                        }
                        else if ((stop = docReferenceEnd(value, i)) != i) {
                                if (latex())
                                        escaped(value.substr(plain, i - plain));
                                else
                                        put(out,
                                            value.substr(plain, i - plain));
                                explicitReference(value.substr(i, stop - i),
                                                  reference(entry, offset + i),
                                                  entry);
                                i = plain = stop;
                        }
                        else if (value[i] == '$' &&
                                 (stop = docMathEnd(value, i)) != i) {
                                if (latex())
                                        escaped(value.substr(plain, i - plain));
                                else
                                        put(out,
                                            value.substr(plain, i - plain));
                                math(value.substr(i, stop - i), entry,
                                     offset + i);
                                i = plain = stop;
                        }
                        else if (value[i] == '\\' && i + 1 < value.size())
                                i += 2;
                        else
                                ++i;
                }
                if (latex())
                        escaped(value.substr(plain));
                else
                        put(out, value.substr(plain));
        }

        void
        code(std::string_view value, std::string_view language)
        {
                if (!latex()) {
                        size_t width = 3;
                        while (value.find(std::string(width, '~')) !=
                               std::string_view::npos)
                                ++width;
                        put(out, "\n" + std::string(width, '~') +
                                         std::string(language) + "\n");
                        put(out, value);
                        if (!value.empty() && value.back() != '\n')
                                put(out, "\n");
                        put(out, std::string(width, '~') + "\n\n");
                        return;
                }
                put(out,
                    "\\par\\begingroup\\small\\ttfamily\\parindent=0pt\\parskip=0pt\n");
                while (!value.empty()) {
                        size_t n = value.find('\n');
                        if (n == std::string_view::npos)
                                n = value.size();
                        put(out, "\\noindent\\strut ");
                        escaped(value.substr(0, n), true);
                        put(out, "\\par\n");
                        value.remove_prefix(std::min(n + 1, value.size()));
                }
                put(out, "\\endgroup\\par\n");
        }

        void
        rich(std::string_view text, const Entry *entry, size_t offset)
        {
                bool list = false;
                auto closeList = [&] {
                        if (list) {
                                put(out, latex() ? "\\end{itemize}\n" : "\n");
                                list = false;
                        }
                };
                while (!text.empty()) {
                        size_t n = text.find('\n');
                        if (n == std::string_view::npos)
                                n = text.size();
                        auto   line = text.substr(0, n);
                        size_t indent = line.find_first_not_of(" \t");
                        auto   content = indent == std::string_view::npos
                                                 ? std::string_view{}
                                                 : line.substr(indent);
                        size_t width = 0;
                        if (!content.empty() &&
                            (content[0] == '~' || content[0] == '`'))
                                while (width < content.size() &&
                                       content[width] == content[0])
                                        ++width;
                        bool sameLineCode = width >= 3 && content[0] == '`' &&
                                            docCodeEnd(content, 0) != 0;
                        if (width >= 3 && !sameLineCode) {
                                closeList();
                                char        fence = content[0];
                                std::string language(content.substr(width));
                                size_t start = std::min(n + 1, text.size()),
                                       at = start, end = text.size(),
                                       next = text.size();
                                while (at < text.size()) {
                                        size_t stop = text.find('\n', at);
                                        if (stop == std::string_view::npos)
                                                stop = text.size();
                                        auto candidate =
                                                text.substr(at, stop - at);
                                        size_t first = candidate
                                                               .find_first_not_of(
                                                                       " \t"),
                                               count = 0;
                                        if (first != std::string_view::npos) {
                                                while (first + count <
                                                               candidate
                                                                       .size() &&
                                                       candidate[first +
                                                                 count] ==
                                                               fence)
                                                        ++count;
                                                if (count >= width &&
                                                    candidate.substr(first +
                                                                     count)
                                                                    .find_first_not_of(
                                                                            " \t\r") ==
                                                            std::string_view::
                                                                    npos) {
                                                        end = at;
                                                        next = std::min(
                                                                stop + 1,
                                                                text.size());
                                                        break;
                                                }
                                        }
                                        at = std::min(stop + 1, text.size());
                                }
                                code(text.substr(start, end - start), language);
                                offset += next;
                                text.remove_prefix(next);
                                continue;
                        }
                        // Span boundaries are shared with recognition. Never inspect another
                        // line's list/fence characters while inside arbitrary TeX.
                        for (size_t i = 0; i < n;) {
                                size_t stop = text[i] == '`'
                                                      ? docCodeEnd(text, i)
                                                      : i;
                                if (stop == i)
                                        stop = docReferenceEnd(text, i);
                                if (stop == i && text[i] == '$')
                                        stop = docMathEnd(text, i);
                                if (stop != i) {
                                        if (stop > n) {
                                                n = text.find('\n', stop);
                                                if (n == std::string_view::npos)
                                                        n = text.size();
                                        }
                                        i = stop;
                                }
                                else if (text[i] == '\\' && i + 1 < n)
                                        i += 2;
                                else
                                        ++i;
                        }
                        line = text.substr(0, n);
                        if (content.substr(0, 2) == "- ") {
                                if (!list) {
                                        if (latex())
                                                put(out, "\\begin{itemize}\n");
                                        list = true;
                                }
                                put(out, latex() ? "\\item " : "- ");
                                inlineText(line.substr(indent + 2), entry,
                                           offset + indent + 2);
                        }
                        else {
                                if (content.empty())
                                        closeList();
                                inlineText(line, entry, offset);
                        }
                        put(out, "\n");
                        size_t consumed = std::min(n + 1, text.size());
                        text.remove_prefix(consumed);
                        offset += consumed;
                }
                closeList();
        }

        void
        plain(std::string_view value)
        {
                if (!latex())
                        put(out, "<div class=\"aldor-plain\">\n<p>");
                size_t at = 0;
                while (at < value.size()) {
                        size_t end = value.find('\n', at);
                        if (end == std::string_view::npos)
                                end = value.size();
                        auto line = value.substr(at, end - at);
                        if (line.find_first_not_of(" \t\r") ==
                            std::string_view::npos)
                                put(out, latex() ? "\n\\par\n" : "</p>\n<p>");
                        else {
                                put(out, latex() ? texText(line, false, true)
                                                 : html(line, true));
                                put(out, "\n");
                        }
                        at = std::min(end + 1, value.size());
                }
                if (!latex())
                        put(out, "</p>\n</div>\n");
                else
                        put(out, "\\par\n");
        }

        void
        body(std::string_view text, const std::vector<Doc::Part> &parts,
             const Entry *entry)
        {
                if (parts.empty())
                        rich(text, entry, 0);
                else
                        for (const auto &part : parts) {
                                if (part.end < part.begin ||
                                    part.end > text.size())
                                        continue;
                                if (part.interpreted)
                                        rich(text.substr(part.begin,
                                                         part.end - part.begin),
                                             entry, part.begin);
                                else
                                        plain(text.substr(part.begin,
                                                          part.end -
                                                                  part.begin));
                                put(out, "\n");
                        }
        }

        void
        companionLinks()
        {
                if (companions.empty())
                        return;
                put(out,
                    latex() ? "\\par{\\small References: " : "\nReferences: ");
                bool first = true;
                for (const auto &[uri, label] : companions) {
                        if (!first)
                                put(out, ", ");
                        begin(uri);
                        if (latex())
                                put(out, "\\aldor{" + label + "}");
                        else
                                put(out,
                                    "<code>" + html(label, true) + "</code>");
                        end(uri);
                        first = false;
                }
                put(out, latex() ? ".}\\par\n" : ".\n\n");
                companions.clear();
        }

        void
        entries(const std::vector<Entry> &view, size_t depth)
        {
                for (const auto &entry : view) {
                        if (entry.isSection()) {
                                put(out, latex() ? "\\par\\medskip\n" : "\n");
                                body(entry.body, entry.parts, &entry);
                                companionLinks();
                                continue;
                        }
                        if (latex() && depth >= 2)
                                put(out, "\\begingroup\\raggedright\n");
                        if (latex())
                                put(out,
                                    depth == 0
                                            ? "\\subsection*{\\normalfont\\raggedright\\ttfamily "
                                    : depth == 1
                                            ? "\\subsubsection*{\\normalfont\\raggedright\\small\\ttfamily "
                                            : "\\paragraph*{\\normalfont\\raggedright\\small\\ttfamily ");
                        else
                                put(out,
                                    "\n" +
                                            std::string(std::min(depth + 2,
                                                                 size_t(6)),
                                                        '#') +
                                            " <code>");
                        // Keep the destination on the heading's actual page, and avoid an
                        // empty Markdown paragraph before every declaration.
                        anchor(locations.entries.at(&entry));
                        semantic(entry.signature, entry.signatureReferences,
                                 entry);
                        put(out, latex() ? "}\n" : "</code>\n\n");
                        if (latex() && depth >= 2) {
                                // LaTeX run-in headings defer their contents until a following
                                // paragraph. An undocumented export must still be visible and
                                // emit its destination, even at the end of a source fragment.
                                put(out, "\\leavevmode\\unskip\\par");
                                if (!entry.body.empty() ||
                                    !entry.condition.empty() ||
                                    !entry.base.empty() || entry.isDefault ||
                                    container(entry))
                                        put(out, "\\nobreak");
                                put(out, "\\endgroup\n");
                        }
                        bool metadata = false;
                        auto separator = [&] {
                                if (metadata)
                                        put(out, "; ");
                                else if (latex())
                                        put(out, "{\\small\\raggedright ");
                                metadata = true;
                        };
                        if (entry.kind == DeclarationKind::Domain) {
                                separator();
                                put(out, "Domain");
                        }
                        if (!entry.condition.empty()) {
                                separator();
                                put(out, "Requires: ");
                                if (latex())
                                        put(out, "{\\ttfamily ");
                                else
                                        put(out, "<code>");
                                semantic(entry.condition,
                                         entry.conditionReferences, entry);
                                put(out, latex() ? "}" : "</code>");
                        }
                        if (entry.isDefault) {
                                separator();
                                put(out, "Default implementation");
                        }
                        if (metadata)
                                put(out,
                                    latex() ? ".\\par}\\nobreak\n" : ".\n\n");
                        if (!entry.base.empty()) {
                                put(out,
                                    latex() ? "{\\small\\raggedright Extends: {\\ttfamily "
                                            : "Extends: <code>");
                                semantic(entry.base, entry.baseReferences,
                                         entry);
                                put(out, latex() ? "}.\\par}\\nobreak\n"
                                                 : "</code>.\n\n");
                        }
                        body(entry.body, entry.parts, &entry);
                        companionLinks();
                        put(out, "\n");
                        // Consecutive display headings otherwise retain LaTeX's keep-next
                        // state indefinitely. An undocumented leaf has no body to keep.
                        if (latex() && entry.members.empty() && !metadata &&
                            entry.base.empty() &&
                            entry.body.find_first_not_of(" \t\r\n") ==
                                    std::string::npos)
                                put(out, "\\allowbreak\n");
                        entries(entry.members, depth + 1);
                }
        }
};

void
preamble(FILE *out)
{
        put(out, R"aldor(\ExplSyntaxOn
\cs_if_exist:NF \aldor {
  \cs_new_protected:Npn \aldor {
    \group_begin:
    \char_set_catcode_other:n {32}
    \char_set_catcode_other:n {35}
    \char_set_catcode_other:n {36}
    \char_set_catcode_other:n {37}
    \char_set_catcode_other:n {38}
    \char_set_catcode_other:n {92}
    \char_set_catcode_other:n {94}
    \char_set_catcode_other:n {95}
    \char_set_catcode_other:n {126}
    \__aldor_doc_read:n
  }
  \cs_new_protected:Npn \__aldor_doc_read:n #1 {
    \mode_if_math:TF {\hbox:n} {\use:n} {
      \ttfamily \tl_set:Nx \l_tmpa_tl {\tl_to_str:n {#1}}
      \tl_replace_all:Nnn \l_tmpa_tl {-} {-{}}
      \tl_replace_all:Nnn \l_tmpa_tl {<} {<{}}
      \tl_replace_all:Nnn \l_tmpa_tl {>} {>{}}
      \tl_replace_all:Nnn \l_tmpa_tl {'} {'{}}
      \tl_replace_all:Nnn \l_tmpa_tl {`} {`{}}
      \tl_replace_all:Nnn \l_tmpa_tl {~} {\ }
      \tl_use:N \l_tmpa_tl
    }
    \group_end:
  }
}
\ExplSyntaxOff
\makeatletter
\providecommand{\aldorDocAnchor}[1]{\@ifpackageloaded{hyperref}{\hypertarget{#1}{}}{}}
\providecommand{\aldorDocLinkBegin}[1]{\@ifpackageloaded{hyperref}{\hyper@linkstart{link}{#1}}{}}
\providecommand{\aldorDocLinkEnd}{\@ifpackageloaded{hyperref}{\hyper@linkend}{}}
\makeatother
)aldor");
        // Math-only active characters do not alter Unicode literals or macro
        // arguments. Unicode text fonts are the including document's responsibility.
        put(out,
            R"aldor(% Qualified LuaLaTeX mappings use ordinary TeX math; blackboard capitals need amssymb.
\ifdefined\directlua
% Use the document's turnstiles when supplied. Plain AMS fonts have
% right-facing double turnstiles and both single turnstiles.
\providecommand{\Dashv}{\mathrel{\mathord{=}\mkern-2.5mu\vert}}
\providecommand{\vDashv}{\ifdefined\DashVDash\DashVDash\else\mathrel{\Dashv\vDash}\fi}
\providecommand{\vdashv}{\ifdefined\dashVdash\dashVdash\else\mathrel{\dashv\vdash}\fi}
\providecommand{\aldorDocMathCharacter}[2]{%
  \begingroup\lccode`\~="#1%
  \lowercase{\endgroup\ifdefined~\else\def~}{#2}%
  \mathcode"#1="8000\fi
}
)aldor");
        // A bounded glyph table, not normalization of source names or styled
        // alphabets. The including document may provide other mathematical fonts.
        static constexpr struct {
                const char *scalar, *tex;
        } mappings[] = {
                {"0391", "\\mathrm{A}"},
                {"0392", "\\mathrm{B}"},
                {"0393", "\\Gamma"},
                {"0394", "\\Delta"},
                {"0395", "\\mathrm{E}"},
                {"0396", "\\mathrm{Z}"},
                {"0397", "\\mathrm{H}"},
                {"0398", "\\Theta"},
                {"0399", "\\mathrm{I}"},
                {"039A", "\\mathrm{K}"},
                {"039B", "\\Lambda"},
                {"039C", "\\mathrm{M}"},
                {"039D", "\\mathrm{N}"},
                {"039E", "\\Xi"},
                {"039F", "\\mathrm{O}"},
                {"03A0", "\\Pi"},
                {"03A1", "\\mathrm{P}"},
                {"03A3", "\\Sigma"},
                {"03A4", "\\mathrm{T}"},
                {"03A5", "\\Upsilon"},
                {"03A6", "\\Phi"},
                {"03A7", "\\mathrm{X}"},
                {"03A8", "\\Psi"},
                {"03A9", "\\Omega"},
                {"03B1", "\\alpha"},
                {"03B2", "\\beta"},
                {"03B3", "\\gamma"},
                {"03B4", "\\delta"},
                {"03B5", "\\varepsilon"},
                {"03B6", "\\zeta"},
                {"03B7", "\\eta"},
                {"03B8", "\\theta"},
                {"03B9", "\\iota"},
                {"03BA", "\\kappa"},
                {"03BB", "\\lambda"},
                {"03BC", "\\mu"},
                {"03BD", "\\nu"},
                {"03BE", "\\xi"},
                {"03BF", "o"},
                {"03C0", "\\pi"},
                {"03C1", "\\rho"},
                {"03C2", "\\varsigma"},
                {"03C3", "\\sigma"},
                {"03C4", "\\tau"},
                {"03C5", "\\upsilon"},
                {"03C6", "\\varphi"},
                {"03C7", "\\chi"},
                {"03C8", "\\psi"},
                {"03C9", "\\omega"},
                {"03D1", "\\vartheta"},
                {"03D5", "\\phi"},
                {"03D6", "\\varpi"},
                {"03F0", "\\varkappa"},
                {"03F1", "\\varrho"},
                {"03F5", "\\epsilon"},
                {"2115", "\\mathbb{N}"},
                {"2124", "\\mathbb{Z}"},
                {"211A", "\\mathbb{Q}"},
                {"211D", "\\mathbb{R}"},
                {"2102", "\\mathbb{C}"},
                {"1D53D", "\\mathbb{F}"},
                {"2200", "\\forall"},
                {"2203", "\\exists"},
                {"2202", "\\partial"},
                {"2207", "\\nabla"},
                {"2208", "\\in"},
                {"2209", "\\notin"},
                {"220B", "\\ni"},
                {"2205", "\\emptyset"},
                {"2264", "\\leq"},
                {"2265", "\\geq"},
                {"2260", "\\neq"},
                {"2248", "\\approx"},
                {"2261", "\\equiv"},
                {"223C", "\\sim"},
                {"2190", "\\leftarrow"},
                {"2192", "\\rightarrow"},
                {"2194", "\\leftrightarrow"},
                {"21A6", "\\mapsto"},
                {"21D0", "\\Leftarrow"},
                {"21D2", "\\Rightarrow"},
                {"21D4", "\\Leftrightarrow"},
                {"2227", "\\wedge"},
                {"2228", "\\vee"},
                {"00AC", "\\neg"},
                {"2229", "\\cap"},
                {"222A", "\\cup"},
                {"2282", "\\subset"},
                {"2283", "\\supset"},
                {"2286", "\\subseteq"},
                {"2287", "\\supseteq"},
                {"228F", "\\sqsubset"},
                {"2290", "\\sqsupset"},
                {"2291", "\\sqsubseteq"},
                {"2292", "\\sqsupseteq"},
                {"2293", "\\sqcap"},
                {"2294", "\\sqcup"},
                {"2295", "\\oplus"},
                {"2296", "\\ominus"},
                {"2297", "\\otimes"},
                {"2298", "\\oslash"},
                {"2299", "\\odot"},
                {"22A2", "\\vdash"},
                {"22A3", "\\dashv"},
                {"22A8", "\\vDash"},
                {"2AE4", "\\Dashv"},
                {"27DA", "\\vDashv"},
                {"27DB", "\\vdashv"},
                {"221E", "\\infty"},
                {"2211", "\\sum"},
                {"220F", "\\prod"},
                {"222B", "\\int"},
                {"222E", "\\oint"},
                {"221A", "\\surd"},
                {"00B1", "\\pm"},
                {"2213", "\\mp"},
                {"00D7", "\\times"},
                {"00F7", "\\div"},
                {"22C5", "\\cdot"},
                {"2218", "\\circ"},
                {"22A4", "\\top"},
                {"22A5", "\\bot"},
                {"2308", "\\lceil"},
                {"2309", "\\rceil"},
                {"230A", "\\lfloor"},
                {"230B", "\\rfloor"},
                {"27E8", "\\langle"},
                {"27E9", "\\rangle"},
                // Use the host's delimiters when available. Otherwise build fixed-size
                // pairs from standard math fonts, with opening and closing spacing.
                {"2987",
                 R"tex(\ifdefined\llparenthesis\llparenthesis\else\mathopen{(\mkern-3mu\vert}\fi)tex"},
                {"2988",
                 R"tex(\ifdefined\rrparenthesis\rrparenthesis\else\mathclose{\vert\mkern-3mu)}\fi)tex"},
                {"27E6",
                 R"tex(\ifdefined\llbracket\llbracket\else\mathopen{[\mkern-3mu[}\fi)tex"},
                {"27E7",
                 R"tex(\ifdefined\rrbracket\rrbracket\else\mathclose{]\mkern-3mu]}\fi)tex"},
                {"2983",
                 R"tex(\ifdefined\lBrace\lBrace\else\mathopen{\lbrace\mkern-6mu\lbrace}\fi)tex"},
                {"2984",
                 R"tex(\ifdefined\rBrace\rBrace\else\mathclose{\rbrace\mkern-6mu\rbrace}\fi)tex"}};
        for (const auto &mapping : mappings)
                put(out, "\\aldorDocMathCharacter{" +
                                 std::string(mapping.scalar) + "}{" +
                                 mapping.tex + "}\n");
        put(out, "\\fi\n");
}
} // namespace

void
docRender(const Document &document, FILE *markdown, FileName markdownName,
          FILE *latex, FileName latexName, TargetLookup lookup, void *context,
          TargetNotice notice)
{
        Locations   locations;
        const auto &view = document.entries;
        const auto &fileDescription = document.file;
        const auto &name = document.name;
        // The existing compiler file ID survives AO relocation. Distinct units in
        // one publication can use the existing -Wname/-Wprefix naming conventions.
        locations.enabled = !document.identity.empty();
        locations.index(view, document.identity);
        if (markdown) {
                put(markdown, docMarkdownHeader);
                put(markdown, "# " + html(name, true) + "\n\n");
                Renderer renderer{markdown, Format::Markdown, locations, lookup,
                                  context,  markdownName,     notice,    {},
                                  {}};
                renderer.body(fileDescription.body, fileDescription.parts,
                              &fileDescription);
                renderer.companionLinks();
                renderer.entries(view, 0);
        }
        if (latex) {
                put(latex, docLatexHeader);
                preamble(latex);
                put(latex,
                    "\\begingroup\\parindent=0pt\\parskip=.35em plus .1em\n");
                put(latex,
                    "\\ifdim\\emergencystretch=0pt\\relax\\emergencystretch=2em\\relax\\fi\n");
                put(latex, "\\section*{" + texText(name) + "}\n");
                Renderer renderer{latex,   Format::Latex, locations, lookup,
                                  context, latexName,     notice,    {},
                                  {}};
                renderer.body(fileDescription.body, fileDescription.parts,
                              &fileDescription);
                renderer.companionLinks();
                renderer.entries(view, 0);
                put(latex, "\\par\\endgroup\n");
        }
}
} // namespace aldor::documentation
