/*****************************************************************************
 *
 * docgen.cpp: Semantic source-documentation extraction.
 *
 * This file is part of Aldor.
 *
 * Aldor is licensed under the Apache License, Version 2.0.
 *
 * See legal/LICENSE in the Aldor distribution for details.
 *
 * Copyright (C) 2026 Stephen M. Watt.
 */

// Source documentation: shared semantic view, independent presentation.
#include "axlobs.h"
#include "axlphase.h"
#include "docgen.h"
#include "docview.h"
#include "docformat.h"
#include "doclinks.h"
#include "unicode.h"
#include <algorithm>
#include <memory>
#include <string>
#include <string_view>
#include <utility>
#include <vector>
#include <unordered_map>
#include <unordered_set>
#include <stdexcept>
#include <cstring>
#include <new>

// Canonical inference transfers semantic annotations, including Doc, between
// structurally equal types. Keep the parser's per-occurrence source attachments
// (including absence) for presentation without changing that compiler process.
struct DocSourceAttachments {
        struct Section {
                SrcPos position;
                SrcPos limit;
                Doc    text;
        };
        std::vector<Section>           sections;
        std::unordered_map<AbSyn, Doc> declarations;
        List<Doc>                      roots = nullptr;
        ~DocSourceAttachments()
        {
                for (auto &section : sections)
                        section.text.free();
                for (auto [site, doc] : declarations)
                        if (doc)
                                doc.free();
                listFree<Doc>(roots);
        }
};
// Capture comments before linearization removes them. Preserve the scanner's
// physical block boundaries and never import file prose from an included unit.
DocSourceAttachments *
docCollectSections(List<Token> tokens, FileName source)
{
        auto result = std::unique_ptr<DocSourceAttachments,
                                      decltype(&docFreeAttachments)>(
                new (stoAlloc(OB_Other, sizeof(DocSourceAttachments)))
                        DocSourceAttachments,
                docFreeAttachments);
        auto       &sections = result->sections;
        List<Token> lines = listNil<Token>;
        auto        flush = [&] {
                if (!lines)
                        return;
                lines = listNReverse<Token>(lines);
                Doc text = Doc::fromTokens(lines);
                result->roots = listCons<Doc>(text, result->roots);
                sections.push_back(
                        {car(lines).position(), SrcPos::end(), text});
                listFree<Token>(lines);
                lines = listNil<Token>;
        };
        for (auto l = tokens; l; l = cdr(l)) {
                Token t = car(l);
                if (t.is(TK_Comment) && t.documentationLevel() &&
                    t.position().file() == source) {
                        if (t.documentationBlockStart())
                                flush();
                        lines = listCons<Token>(t, lines);
                }
        }
        flush();
        return result.release();
}

// Associate each block with its lexical closing delimiter. Linearization
// inserts SetTab before the first token of a pile and BackTab at the last.
// Private bodies and trailing comments cannot escape into an outer list.
void
docLimitSections(DocSourceAttachments *source, List<Token> tokens)
{
        if (!source || source->sections.empty())
                return;
        auto                            &sections = source->sections;
        std::vector<std::vector<size_t>> blocks;
        size_t                           next = 0;
        for (auto l = tokens; l; l = cdr(l)) {
                Token t = car(l);
                if (t.is(KW_SetTab)) {
                        blocks.emplace_back();
                        continue;
                }
                if (!t.position().isNone()) {
                        while (next < sections.size() &&
                               sections[next].position.compare(t.position()) <
                                       0) {
                                if (!blocks.empty())
                                        blocks.back().push_back(next);
                                ++next;
                        }
                }
                if (t.is(KW_OCurly))
                        blocks.emplace_back();
                else if ((t.is(KW_CCurly) || t.is(KW_BackTab)) &&
                         !blocks.empty()) {
                        for (auto i : blocks.back())
                                sections[i].limit = t.position();
                        blocks.pop_back();
                }
        }
}
void
docPreserveAttachments(DocSourceAttachments *result, AbSyn syntax)
{
        if (!result)
                return;
        auto names = [&](auto &&self, AbSyn id) -> void {
                if (abTag(id) == AB_Id) {
                        Doc doc = abComment(id);
                        auto [at, inserted] =
                                result->declarations.emplace(id, nullptr);
                        if (inserted && doc) {
                                at->second = doc.copy();
                                result->roots = listCons<Doc>(at->second,
                                                              result->roots);
                        }
                }
                else if (abTag(id) == AB_Comma)
                        for (Length i = 0; i < abArgc(id); ++i)
                                self(self, abArgv(id)[i]);
        };
        auto visit = [&](auto &&self, AbSyn ab) -> void {
                if (abTag(ab) == AB_Declare)
                        names(names, ab->abDeclare.id);
                if (!abIsLeaf(ab))
                        for (Length i = 0; i < abArgc(ab); ++i)
                                self(self, abArgv(ab)[i]);
        };
        visit(visit, syntax);
}
void
docFreeAttachments(DocSourceAttachments *value)
{
        if (!value)
                return;
        value->~DocSourceAttachments();
        stoFree(value);
}

namespace aldor::documentation {
static Syme
docSelectedMeaning(AbSyn syntax)
{
        while (syntax) {
                if (Syme meaning = abSyme(syntax))
                        return meaning;
                switch (abTag(syntax)) {
                case AB_Paren:
                        syntax = syntax->abParen.expr;
                        break;
                case AB_RestrictTo:
                        syntax = syntax->abRestrictTo.expr;
                        break;
                case AB_PretendTo:
                        syntax = syntax->abPretendTo.expr;
                        break;
                case AB_CoerceTo:
                        syntax = syntax->abCoerceTo.expr;
                        break;
                case AB_Qualify:
                        syntax = syntax->abQualify.what;
                        break;
                case AB_Apply:
                        syntax = abApplyOp(syntax);
                        break;
                default:
                        return nullptr;
                }
        }
        return nullptr;
}

size_t
docCodeEnd(std::string_view s, size_t start)
{
        if (s[start] != '`' || (start && s[start - 1] == '`'))
                return start;
        size_t width = 1;
        while (start + width < s.size() && s[start + width] == '`')
                ++width;
        for (size_t i = start + width; i < s.size();) {
                if (s[i] != '`') {
                        ++i;
                        continue;
                }
                size_t end = i + 1;
                while (end < s.size() && s[end] == '`')
                        ++end;
                if (end - i == width)
                        return end;
                i = end;
        }
        return start;
}

size_t
docReferenceEnd(std::string_view s, size_t start)
{
        if (s.substr(start, 7) != "\\aldor{")
                return start;
        size_t i = start + 7;
        int    depth = 1;
        bool   string = false;
        for (; i < s.size(); ++i) {
                if (s[i] == '_' && i + 1 < s.size()) {
                        ++i;
                        continue;
                }
                if (s[i] == '"')
                        string = !string;
                if (string)
                        continue;
                if (s[i] == '{')
                        ++depth;
                if (s[i] == '}' && --depth == 0)
                        return i + 1;
        }
        return start;
}

size_t
docMathEnd(std::string_view s, size_t start)
{
        size_t           width = s.substr(start, 2) == "$$" ? 2 : 1;
        std::string_view delimiter = s.substr(start, width);
        size_t           depth = 0;
        for (size_t i = start + width; i < s.size();) {
                size_t end = docReferenceEnd(s, i);
                if (end != i)
                        i = end; // Qualification dollars are inside the literal.
                else if (s[i] == '%') {
                        i = s.find(
                                '\n',
                                i); // A TeX comment may contain delimiter-looking text.
                        if (i == std::string_view::npos)
                                break;
                }
                // A raw group may contain text with its own mathematics. Delimiters
                // inside it belong to that opaque argument, regardless of its macro.
                else if (!depth && s.substr(i, width) == delimiter)
                        return i + width;
                else if (s[i] == '\\' && i + 1 < s.size())
                        i += 2;
                else if (s[i] == '{') {
                        ++depth;
                        ++i;
                }
                else if (s[i] == '}' && depth) {
                        --depth;
                        ++i;
                }
                else
                        ++i;
        }
        return start;
}

}

namespace {
using namespace aldor::documentation;
const DocSourceAttachments *sourceAttachments = nullptr;
size_t                      nextSection = 0;
Document                   *retainedDocument = nullptr;
void
pin(void *p)
{
        if (p && retainedDocument)
                retainedDocument->roots =
                        listCons<void *>(p, retainedDocument->roots);
}
void
retain(const Entry &entry)
{
        pin(entry.site);
        pin(entry.meaning);
        pin(entry.scope);
        pin(entry.conditions.get());
        for (const auto *spans :
             {&entry.signatureReferences, &entry.conditionReferences,
              &entry.baseReferences})
                for (const auto &span : *spans)
                        pin(span.meaning);
        for (const auto &reference : entry.references) {
                pin(reference.syntax);
                pin(reference.meaning);
        }
}
Doc
attachedDocumentation(AbSyn id)
{
        if (sourceAttachments) {
                auto found = sourceAttachments->declarations.find(id);
                if (found != sourceAttachments->declarations.end())
                        return found->second;
        }
        return abComment(id);
}

// The declaration walk is in source order, including nested interfaces.
// Place each block once, in the containing list, before entering the next
// declaration's own binders. No four-plus text is copied onto a declaration.
void
sectionsBefore(SrcPos position, std::vector<Entry> &out, Stab scope)
{
        if (!sourceAttachments || position.isNone())
                return;
        const auto &sections = sourceAttachments->sections;
        while (nextSection < sections.size()) {
                const auto &block = sections[nextSection];
                if (block.position.compare(position) >= 0)
                        break;
                ++nextSection;
                if (block.limit.compare(position) < 0)
                        continue;
                auto &document = *retainedDocument;
                bool  preamble = &out == &document.entries && out.empty() &&
                                 !document.file.site;
                auto &section = preamble ? document.file : out.emplace_back();
                section.site = abNewNothing(block.position);
                section.scope = preamble ? stabFile() : scope;
                section.conditions.reset(!preamble && abCondKnown
                                                 ? ablogCopy(abCondKnown)
                                                 : ablogTrue());
                section.body = block.text.string();
                section.parts.assign(block.text.parts().begin(),
                                     block.text.parts().end());
                retain(section);
        }
}

std::string
pretty(AbSyn ab)
{
        MutString   s = abPretty(ab);
        std::string result(s);
        strFree(s);
        return result;
}

void
display(AbSyn syntax, std::string &text, std::vector<SemanticSpan> &spans,
        bool elide = false)
{
        MutString printed = abPrettyObserved(
                syntax,
                [](AbSyn id, Length begin, Length end, bool declaration,
                   void *context) {
                        if (Syme meaning = abSyme(id))
                                static_cast<std::vector<SemanticSpan> *>(
                                        context)
                                        ->push_back({begin, end, meaning,
                                                     declaration});
                },
                &spans, elide);
        text = printed;
        strFree(printed);
}

void declarations(AbSyn, std::vector<Entry> &, Stab, const std::string & = "",
                  bool = false, const std::vector<SemanticSpan> & = {});

Stab
environment(AbSyn ab, Stab scope)
{
        if (abStab(ab))
                scope = abStab(ab);
        if (abTag(ab) == AB_Paren)
                return environment(ab->abParen.expr, scope);
        if (abTag(ab) == AB_Label)
                return environment(ab->abLabel.expr, scope);
        if (abTag(ab) == AB_Where)
                return environment(ab->abWhere.expr, scope);
        if (abIsAnyLambda(ab))
                return environment(ab->abLambda.body, scope);
        if (abIsAnyMap(ab))
                return environment(abMapRet(ab), scope);
        return scope;
}

// Only explicit interfaces. In particular, do not enumerate inherited exports
// from a TForm, or visit an add body's implementation/local declarations.
void
interfaces(AbSyn ab, Entry &entry)
{
        if (abTag(ab) == AB_With) {
                if (!abIsNothing(ab->abWith.base))
                        display(ab->abWith.base, entry.base,
                                entry.baseReferences);
                declarations(ab->abWith.within, entry.members,
                             abStab(ab) ? abStab(ab) : entry.scope);
        }
        else if (abTag(ab) == AB_Paren) {
                interfaces(ab->abParen.expr, entry);
        }
        else if (abTag(ab) == AB_Label) {
                interfaces(ab->abLabel.expr, entry);
        }
        else if (abTag(ab) == AB_Where) {
                interfaces(ab->abWhere.expr, entry);
        }
        else if (abTag(ab) == AB_Lambda || abTag(ab) == AB_PLambda) {
                interfaces(ab->abLambda.body, entry);
        }
        else if (abTag(ab) == AB_Apply && abApplyArgc(ab) == 2 &&
                 (abIsTheId(abApplyOp(ab), ssymArrow) ||
                  abIsTheId(abApplyOp(ab), ssymPackedArrow))) {
                interfaces(abApplyArg(ab, 1), entry);
        }
}

void
declaration(AbSyn site, AbSyn decl, AbSyn id, AbSyn value,
            std::vector<Entry> &out, Stab scope, const std::string &condition,
            bool                             isDefault,
            const std::vector<SemanticSpan> &conditionReferences)
{
        if (abTag(id) == AB_Comma) {
                for (Length i = 0; i < abArgc(id); ++i)
                        declaration(site, decl, abArgv(id)[i], value, out,
                                    scope, condition, isDefault,
                                    conditionReferences);
                return;
        }
        if (abTag(id) != AB_Id)
                return;
        Syme meaning = abSyme(id);
        if (!meaning || (!symeIsExport(meaning) && !symeIsExtend(meaning)))
                return;
        for (const auto &existing : out)
                if (existing.meaning == meaning)
                        return;
        sectionsBefore(abPos(id), out, scope);
        // A private declaration node borrows typed children for the ordinary printer.
        // Only that node is freed; no source syntax or semantics are copied/mutated.
        AbSyn shown = abNewDeclare(abPos(id), id, decl->abDeclare.type);
        Doc   doc = attachedDocumentation(
                id); // Source occurrence, never an ancestor or canonical type.
        scope = environment(decl->abDeclare.type, scope);
        if (value && !abStab(decl->abDeclare.type))
                scope = environment(value, scope);
        Entry entry;
        entry.site = site;
        entry.meaning = meaning;
        entry.kind =
                tfIsCategoryMap(symeType(meaning)) ? DeclarationKind::Category
                : tfIsDomainMap(symeType(meaning)) ? DeclarationKind::Domain
                                                   : DeclarationKind::Value;
        entry.scope = scope;
        entry.conditions.reset(abCondKnown ? ablogCopy(abCondKnown)
                                           : ablogTrue());
        display(shown, entry.signature, entry.signatureReferences, true);
        entry.body = doc ? doc.string() : "";
        if (doc)
                entry.parts.assign(doc.parts().begin(), doc.parts().end());
        entry.condition = condition;
        entry.conditionReferences = conditionReferences;
        entry.isDefault = isDefault || symeHasDefault(meaning);
        abFreeNode(shown);
        interfaces(decl->abDeclare.type, entry);
        // Category bodies live on the RHS, domain interfaces on the declared type.
        if (entry.members.empty() && value)
                interfaces(value, entry);
        retain(entry);
        out.push_back(std::move(entry));
}

void
declarations(AbSyn ab, std::vector<Entry> &out, Stab scope,
             const std::string &condition, bool isDefault,
             const std::vector<SemanticSpan> &conditionReferences)
{
        if (abStab(ab))
                scope = abStab(ab);
        switch (abTag(ab)) {
        case AB_Sequence:
        case AB_Default:
                for (Length i = 0; i < abArgc(ab); ++i)
                        declarations(abArgv(ab)[i], out, scope, condition,
                                     isDefault || abTag(ab) == AB_Default,
                                     conditionReferences);
                break;
        case AB_Define:
                if (abTag(ab->abDefine.lhs) == AB_Declare)
                        declaration(ab, ab->abDefine.lhs,
                                    ab->abDefine.lhs->abDeclare.id,
                                    ab->abDefine.rhs, out, scope, condition,
                                    isDefault, conditionReferences);
                break;
        case AB_Declare:
                declaration(ab, ab, ab->abDeclare.id, nullptr, out, scope,
                            condition, isDefault, conditionReferences);
                break;
        case AB_Extend:
                declarations(ab->abExtend.body, out, scope, condition,
                             isDefault, conditionReferences);
                break;
        case AB_If: {
                std::string               test;
                std::vector<SemanticSpan> testReferences;
                display(ab->abIf.test, test, testReferences);
                std::string prefix =
                        condition.empty() ? "" : "(" + condition + ") and ";
                auto branchReferences = [&](size_t testOffset) {
                        std::vector<SemanticSpan> result = conditionReferences;
                        if (!condition.empty())
                                for (auto &span : result) {
                                        ++span.begin;
                                        ++span.end;
                                }
                        for (auto span : testReferences) {
                                span.begin += testOffset;
                                span.end += testOffset;
                                result.push_back(span);
                        }
                        return result;
                };
                AbLogic saved;
                ablogAndPush(&abCondKnown, &saved, ab->abIf.test, true);
                declarations(ab->abIf.thenAlt, out, scope,
                             prefix + "(" + test + ")", isDefault,
                             branchReferences(prefix.size() + 1));
                ablogAndPop(&abCondKnown, &saved);
                ablogAndPush(&abCondKnown, &saved, ab->abIf.test, false);
                declarations(ab->abIf.elseAlt, out, scope,
                             prefix + "not (" + test + ")", isDefault,
                             branchReferences(prefix.size() + 5));
                ablogAndPop(&abCondKnown, &saved);
                break;
        }
        default:
                break;
        }
}

// The reference syntax is private. Its selected Symes are retained in the view;
// presentation consumes the selected meaning without rewriting mathematics.
void
resolve(Entry &e, size_t begin, size_t end, bool explicitReference,
        std::string_view text)
{
        Fluid saveConditions(abCondKnown);
        abCondKnown = ablogCopy(e.conditions.get());
        struct Query {
                Entry      *entry;
                std::string text;
                AbSyn       syntax = nullptr;
                bool        explicitRef;
        };
        Query     query{&e, std::string(text), nullptr, explicitReference};
        MutString failure = comsgProbe(
                [](void *context) {
                        auto &q = *static_cast<Query *>(context);
                        auto  line = SrcLine::create(
                                abPos(q.entry->site), 0,
                                strCopy((q.text + "\n").c_str()));
                        auto lines = listCons<SrcLine>(line, listNil<SrcLine>);
                        auto tokens = linearize(scan(lines));
                        q.syntax = parse(&tokens);
                        line.free();
                        listFree<SrcLine>(lines);
                        if (!q.syntax || comsgErrorCount())
                                return;
                        q.syntax = abNormal(q.syntax, true);
                        if (!q.explicitRef && !abIsId(q.syntax)) {
                                abFree(q.syntax);
                                q.syntax = nullptr;
                                return;
                        }
                        abCheck(q.syntax);
                        abPutUse(q.syntax, AB_Use_Value);
                        // Use an ordinary child scope, with inherited imports and lookup rules.
                        // The binder/inference may add private type forms, never program syntax.
                        Stab scope = stabPushLevel(q.entry->scope,
                                                   abPos(q.entry->site), 0);
                        scopeBind(scope, q.syntax, false);
                        if (!comsgErrorCount())
                                typeInfer(scope, q.syntax);
                },
                &query);
        ablogFree(abCondKnown);
        abCondKnown = nullptr;
        if (failure || !query.syntax ||
            abState(query.syntax) != AB_State_HasUnique) {
                if (explicitReference)
                        e.references.push_back(
                                {begin, end, true, nullptr, nullptr,
                                 failure ? failure : "no unique meaning",
                                 query.text});
                strFree(failure);
                return;
        }
        e.references.push_back({begin, end, explicitReference, query.syntax,
                                docSelectedMeaning(query.syntax)});
        pin(query.syntax);
        // Opt-in ordinary remarks make selected meanings inspectable without a new
        // output format or hyperlink schema. Default generation remains quiet.
        if (!comsgOkRemark(ALDOR_R_DocReference))
                return;
        auto report = [&](auto &&self, AbSyn ab) -> void {
                if (Syme target = abSyme(ab)) {
                        AbSyn id = abFrSyme(target);
                        AbSyn decl =
                                abNewDeclare(abPos(ab), id,
                                             tfToAbSynPretty(symeType(target)));
                        std::string signature = pretty(decl);
                        // Only the private leaf and wrapper are owned here; the type AST
                        // returned by tfToAbSynPretty may be shared compiler syntax.
                        abFree(id);
                        abFreeNode(decl);
                        comsgRemark(e.site, ALDOR_R_DocReference,
                                    explicitReference ? "explicit" : "implicit",
                                    query.text.c_str(), signature.c_str(),
                                    symeTagToStr(symeKind(target)),
                                    symeDefLevel(target)->spos.line());
                        if (symeIsImport(target)) {
                                std::string exporter = pretty(
                                        tfToAbSynPretty(symeExporter(target)));
                                comsgRemark(e.site, ALDOR_R_DocImport,
                                            exporter.c_str());
                        }
                }
                if (!abIsLeaf(ab))
                        for (Length i = 0; i < abArgc(ab); ++i)
                                self(self, abArgv(ab)[i]);
        };
        report(report, query.syntax);
}

void
references(Entry &entry)
{
        for (const auto &part : entry.parts) {
                if (!part.interpreted)
                        continue;
                std::string_view s(entry.body.data() + part.begin,
                                   part.end - part.begin);
                size_t           mathStop = 0;
                size_t           mathWidth = 0;
                char             fence = 0;
                size_t           fenceWidth = 0;
                for (size_t i = 0; i < s.size();) {
                        if (mathStop && i >= mathStop) {
                                i = mathStop + mathWidth;
                                mathStop = 0;
                                continue;
                        }
                        if (!mathStop && (i == 0 || s[i - 1] == '\n')) {
                                size_t n = s.find('\n', i);
                                if (n == std::string_view::npos)
                                        n = s.size();
                                auto   line = s.substr(i, n - i);
                                size_t indent = line.find_first_not_of(" \t");
                                auto content = indent == std::string_view::npos
                                                       ? std::string_view{}
                                                       : line.substr(indent);
                                size_t width = 0;
                                if (!content.empty() &&
                                    (content[0] == '~' || content[0] == '`'))
                                        while (width < content.size() &&
                                               content[width] == content[0])
                                                ++width;
                                bool inlineCode = width >= 3 &&
                                                  content[0] == '`' &&
                                                  docCodeEnd(content, 0) != 0;
                                if (!fence && width >= 3 && !inlineCode) {
                                        fence = content[0];
                                        fenceWidth = width;
                                }
                                else if (fence && width >= fenceWidth &&
                                         content[0] == fence &&
                                         content.substr(width)
                                                         .find_first_not_of(
                                                                 " \t\r") ==
                                                 std::string_view::npos) {
                                        fence = 0;
                                        i = std::min(n + 1, s.size());
                                        continue;
                                }
                                if (fence) {
                                        i = std::min(n + 1, s.size());
                                        continue;
                                }
                        }
                        size_t end =
                                !mathStop && s[i] == '`' ? docCodeEnd(s, i) : i;
                        if (end != i) {
                                i = end;
                                continue;
                        }
                        end = docReferenceEnd(s, i);
                        if (end != i) {
                                resolve(entry, part.begin + i, part.begin + end,
                                        true, s.substr(i + 7, end - i - 8));
                                i = end;
                                continue;
                        }
                        if (s.substr(i, 7) == "\\aldor{") {
                                size_t      lineEnd = s.find('\n', i + 7);
                                std::string partial(s.substr(
                                        i + 7, lineEnd == std::string_view::npos
                                                       ? lineEnd
                                                       : lineEnd - i - 7));
                                entry.references.push_back(
                                        {part.begin + i, part.begin + i + 7,
                                         true, nullptr, nullptr,
                                         "unclosed \\aldor{...} argument",
                                         partial});
                                i += 7;
                                continue;
                        }
                        if (!mathStop && s[i] == '$') {
                                end = docMathEnd(s, i);
                                if (end != i) {
                                        size_t width =
                                                s.substr(i, 2) == "$$" ? 2 : 1;
                                        mathWidth = width;
                                        mathStop = end - width;
                                        i += width;
                                        continue;
                                }
                        }
                        if (mathStop && s[i] == '%') {
                                i = std::min(s.find('\n', i), s.size());
                                continue;
                        }
                        if (s[i] == '\\') {
                                ++i;
                                // Skip only the control word itself, without interpreting its
                                // arguments, expansion or mathematical binding behaviour.
                                if (i < s.size() &&
                                    ((s[i] >= 'A' && s[i] <= 'Z') ||
                                     (s[i] >= 'a' && s[i] <= 'z')))
                                        while (i < s.size() &&
                                               ((s[i] >= 'A' && s[i] <= 'Z') ||
                                                (s[i] >= 'a' && s[i] <= 'z')))
                                                ++i;
                                else if (i < s.size())
                                        ++i;
                                continue;
                        }
                        if (mathStop && s[i] == '{') {
                                end = s.find('}', i + 1);
                                if (end != std::string_view::npos &&
                                    end < mathStop &&
                                    aldor::unicode::ordinaryIdentifier(
                                            s.substr(i + 1, end - i - 1))) {
                                        resolve(entry, part.begin + i,
                                                part.begin + end + 1, false,
                                                s.substr(i + 1, end - i - 1));
                                        i = end + 1;
                                        continue;
                                }
                        }
                        if (mathStop &&
                            aldor::unicode::identifierAtom(s.substr(i))) {
                                end = i;
                                size_t atoms = 0, width;
                                while ((width = aldor::unicode::identifierAtom(
                                                s.substr(end)))) {
                                        end += width;
                                        ++atoms;
                                }
                                // Ungrouped multi-letter words do not acquire an implicit meaning.
                                if (atoms == 1)
                                        resolve(entry, part.begin + i,
                                                part.begin + end, false,
                                                s.substr(i, end - i));
                                i = end;
                                continue;
                        }
                        ++i;
                }
        }
        for (auto &member : entry.members)
                references(member);
}

} // namespace

namespace aldor::documentation {
Document *
docExtract(AbSyn ab, FileName source, String unitId,
           const DocSourceAttachments *attachments)
{
        Fluid savedSourceAttachments(sourceAttachments, attachments);
        Fluid savedSection(nextSection, size_t(0));
        Fluid savedConditions(abCondKnown, ablogTrue());
        auto  result = std::unique_ptr<Document, decltype(&docFree)>(
                new (stoAlloc(OB_Other, sizeof(Document))) Document, docFree);
        Fluid savedDocument(retainedDocument, result.get());
        result->name = source.name();
        result->identity = unitId;
        declarations(ab, result->entries, stabFile());
        sectionsBefore(SrcPos::end(), result->entries, stabFile());
        return result.release();
}
void
docResolve(Document &document)
{
        Fluid savedDocument(retainedDocument, &document);
        for (auto &entry : document.entries)
                references(entry);
        if (document.file.site)
                references(document.file);
}
void
docDiagnostics(const Document &document)
{
        auto visit = [&](auto &&self, const Entry &entry) -> void {
                for (const auto &ref : entry.references)
                        if (!ref.failure.empty())
                                comsgWarning(entry.site, ALDOR_W_DocReference,
                                             ref.diagnosticText.c_str(),
                                             ref.failure.c_str());
                for (const auto &member : entry.members)
                        self(self, member);
        };
        for (const auto &entry : document.entries)
                visit(visit, entry);
        visit(visit, document.file);
}
void
docFree(Document *document)
{
        if (!document)
                return;
        auto releaseSites = [](auto &&self, Entry &entry) -> void {
                if (entry.isSection() && entry.site)
                        abFree(entry.site);
                for (auto &member : entry.members)
                        self(self, member);
        };
        releaseSites(releaseSites, document->file);
        for (auto &entry : document->entries)
                releaseSites(releaseSites, entry);
        listFree<void *>(document->roots);
        document->~Document();
        stoFree(document);
}
SymeList
docMeanings(const Document &document)
{
        SymeList                 result = listNil<Syme>;
        std::unordered_set<Syme> seen;
        auto                     add = [&](Syme meaning) {
                if (meaning && seen.insert(meaning).second)
                        result = listCons<Syme>(meaning, result);
        };
        auto visit = [&](auto &&self, const Entry &entry) -> void {
                add(entry.meaning);
                for (const auto *spans :
                     {&entry.signatureReferences, &entry.conditionReferences,
                      &entry.baseReferences})
                        for (const auto &span : *spans)
                                add(span.meaning);
                for (const auto &reference : entry.references)
                        add(reference.meaning);
                for (const auto &member : entry.members)
                        self(self, member);
        };
        for (const auto &entry : document.entries)
                visit(visit, entry);
        visit(visit, document.file);
        return listNReverse<Syme>(result);
}

// Only occurrence information absent from the semantic tables is retained here:
// source spelling/observer offsets, comment parts, explicit hierarchy and order.
// The versioned trailer follows LIB_Doc's legacy sentinel; old readers stop there.
// No syntax is reparsed and no semantic graph is duplicated on recovery.
namespace {
constexpr unsigned docVersion = 1;
struct Writer {
        Lib    lib;
        Buffer buffer;
        void
        number(unsigned n)
        {
                BUF_PUT_SINT(buffer, n);
        }
        void
        text(const std::string &s)
        {
                number(s.size());
                buffer.addn(s.data(), s.size());
        }
        void
        meaning(Syme syme)
        {
                if (!syme) {
                        number(lib->symec);
                        return;
                }
                unsigned n = symeLibNum(syme);
                if (n >= lib->symec || lib->symev[n] != syme)
                        throw std::runtime_error(
                                "unretained documentary meaning");
                number(n);
        }
        void
        spans(const std::vector<SemanticSpan> &spans)
        {
                number(spans.size());
                for (const auto &s : spans) {
                        number(s.begin);
                        number(s.end);
                        meaning(s.meaning);
                        number(s.declaration);
                }
        }
        void
        entry(const Entry &e)
        {
                meaning(e.meaning);
                text(e.signature);
                text(e.body);
                text(e.condition);
                text(e.base);
                number(static_cast<unsigned>(e.kind));
                number(e.isDefault);
                number(e.parts.size());
                for (const auto &p : e.parts) {
                        number(p.begin);
                        number(p.end);
                        number(p.interpreted);
                }
                spans(e.signatureReferences);
                spans(e.conditionReferences);
                spans(e.baseReferences);
                number(e.references.size());
                for (const auto &r : e.references) {
                        number(r.begin);
                        number(r.end);
                        number(r.explicitReference);
                        meaning(r.meaning);
                        text(r.failure);
                        text(r.diagnosticText);
                }
                number(e.members.size());
                for (const auto &member : e.members)
                        entry(member);
        }
};
// Buffer's historical primitive readers are unchecked. Validate the documentary
// trailer independently before allocating vectors or reading any semantic IDs.
struct Reader {
        Lib              lib;
        std::string_view data;
        void
        require(bool ok)
        {
                if (!ok)
                        throw std::runtime_error(
                                "invalid documentary metadata");
        }
        unsigned
        number()
        {
                require(data.size() >= 4);
                auto p = reinterpret_cast<const unsigned char *>(data.data());
                unsigned n = unsigned(p[0]) | unsigned(p[1]) << 8 |
                             unsigned(p[2]) << 16 | unsigned(p[3]) << 24;
                data.remove_prefix(4);
                return n;
        }
        unsigned
        count(unsigned minimum)
        {
                unsigned n = number();
                require(n <= data.size() / minimum);
                return n;
        }
        bool
        flag()
        {
                unsigned n = number();
                require(n <= 1);
                return n;
        }
        std::string
        text()
        {
                unsigned    n = count(1);
                std::string s(data.substr(0, n));
                data.remove_prefix(n);
                return s;
        }
        Syme
        meaning()
        {
                unsigned n = number();
                require(n <= lib->symec);
                return n == lib->symec ? nullptr : lib->symev[n];
        }
        void
        spans(std::vector<SemanticSpan> &spans, const std::string &text)
        {
                unsigned n = count(16);
                size_t   previous = 0;
                for (unsigned i = 0; i < n; ++i) {
                        size_t begin = number(), end = number();
                        require(begin >= previous && end >= begin &&
                                end <= text.size());
                        previous = end;
                        Syme syme = meaning();
                        bool declaration = flag();
                        spans.push_back({begin, end, syme, declaration});
                }
        }
        Entry
        entry(unsigned depth = 0)
        {
                require(depth < 256);
                Entry e;
                e.meaning = meaning();
                e.signature = text();
                e.body = text();
                e.condition = text();
                e.base = text();
                unsigned kind = number();
                require(kind <= 2);
                e.kind = static_cast<DeclarationKind>(kind);
                e.isDefault = flag();
                unsigned n = count(12);
                size_t   previous = 0;
                for (unsigned i = 0; i < n; ++i) {
                        size_t begin = number(), end = number();
                        bool   interpreted = flag();
                        require(begin >= previous && end >= begin &&
                                end <= e.body.size());
                        previous = end;
                        e.parts.push_back({begin, end, interpreted});
                }
                spans(e.signatureReferences, e.signature);
                spans(e.conditionReferences, e.condition);
                spans(e.baseReferences, e.base);
                n = count(24);
                previous = 0;
                for (unsigned i = 0; i < n; ++i) {
                        size_t begin = number(), end = number();
                        bool   explicitRef = flag();
                        Syme   syme = meaning();
                        require(begin >= previous && end >= begin &&
                                end <= e.body.size());
                        previous = end;
                        std::string failure = text(), diagnosticText = text();
                        e.references.push_back({begin, end, explicitRef,
                                                nullptr, syme,
                                                std::move(failure),
                                                std::move(diagnosticText)});
                }
                n = count(44);
                for (unsigned i = 0; i < n; ++i)
                        e.members.push_back(entry(depth + 1));
                retain(e);
                return e;
        }
};
}
void
docToBuffer(Lib lib, Buffer buffer, const Document &document)
{
        buffer.addn("ALDORDOC", 8);
        Writer w{lib, buffer};
        w.number(docVersion);
        w.text(document.name);
        w.text(document.identity);
        w.entry(document.file);
        w.number(document.entries.size());
        for (const auto &entry : document.entries)
                w.entry(entry);
}
Document *
docFromBuffer(Lib lib, Buffer buffer)
{
        Reader r{lib, std::string_view(buffer.chars() + buffer.position(),
                                       buffer.size() - buffer.position())};
        r.require(r.data.substr(0, 8) == "ALDORDOC");
        r.data.remove_prefix(8);
        r.require(r.number() == docVersion);
        auto document = std::unique_ptr<Document, decltype(&docFree)>(
                new (stoAlloc(OB_Other, sizeof(Document))) Document, docFree);
        Fluid savedDocument(retainedDocument, document.get());
        document->name = r.text();
        document->identity = r.text();
        document->file = r.entry();
        unsigned n = r.count(44);
        for (unsigned i = 0; i < n; ++i)
                document->entries.push_back(r.entry());
        r.require(r.data.empty());
        return document.release();
}

Document *
docFromLibrary(Lib lib)
{
        auto document = std::unique_ptr<Document, decltype(&docFree)>(
                new (stoAlloc(OB_Other, sizeof(Document))) Document, docFree);
        Fluid savedDocument(retainedDocument, document.get());
        document->name = libGetFileId(lib);
        document->identity = document->name;
        std::unordered_set<TForm> active;
        auto recover = [&](auto &&self, Syme meaning) -> Entry {
                Entry entry;
                entry.meaning = meaning;
                entry.kind = tfIsCategoryMap(symeType(meaning))
                                     ? DeclarationKind::Category
                             : tfIsDomainMap(symeType(meaning))
                                     ? DeclarationKind::Domain
                                     : DeclarationKind::Value;
                AbSyn id = abFrSyme(meaning);
                AbSyn shown = abNewDeclare(SrcPos::none, id,
                                           tfToAbSynPretty(symeType(meaning)));
                display(shown, entry.signature, entry.signatureReferences,
                        true);
                abFree(id);
                abFreeNode(shown);
                Doc doc = symeComment(meaning);
                if (doc && doc != Doc::none) {
                        entry.body = doc.string();
                        entry.parts.assign(doc.parts().begin(),
                                           doc.parts().end());
                }
                entry.isDefault = symeHasDefault(meaning);
                for (auto conditions = symeCondition(meaning); conditions;
                     conditions = cdr(conditions)) {
                        std::string               text;
                        std::vector<SemanticSpan> spans;
                        display(car(conditions), text, spans);
                        if (!entry.condition.empty())
                                entry.condition += " and ";
                        size_t offset = entry.condition.size() + 1;
                        entry.condition += "(" + text + ")";
                        for (auto span : spans) {
                                span.begin += offset;
                                span.end += offset;
                                entry.conditionReferences.push_back(span);
                        }
                }
                retain(entry);
                TForm type = symeType(meaning);
                if (tfIsAnyMap(type))
                        type = tfMapRet(type);
                if (!symeIsSelfSelf(meaning) && active.insert(type).second) {
                        // The same authoritative export projection as symeSExprAList.
                        // It unwraps semantic Define/Declare forms and retains conditions.
                        auto exports = tfSatCat(type)   ? tfGetThdExports(type)
                                       : tfSatDom(type) ? tfGetCatExports(type)
                                                        : listNil<Syme>;
                        for (; exports; exports = cdr(exports))
                                entry.members.push_back(
                                        self(self, car(exports)));
                        active.erase(type);
                }
                return entry;
        };
        for (auto symes = libGetSymes(lib); symes; symes = cdr(symes)) {
                Syme meaning = car(symes);
                if (!symeIsExport(meaning) && !symeIsExtend(meaning))
                        continue;
                document->entries.push_back(recover(recover, meaning));
        }
        return document.release();
}
} // namespace aldor::documentation
