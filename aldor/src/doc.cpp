/*****************************************************************************
 * doc.cpp: Documentary text and interpretation boundaries.
 ****************************************************************************/
#include "axlobs.h"
#include <algorithm>
#include <string>
#include <vector>

struct Doc::Rep {
        bool hasCorpus;
        AInt hash;
        List<MutString> lines;
        MutString corpus;
        Length cc;
        Length partc;
};

Doc Doc::makeNone() {
        static char empty[] = "";
        static Rep r = {true, 0, listNil<MutString>, empty, 0, 0};
        return Doc(&r);
}
const Doc Doc::none = Doc::makeNone();

Doc Doc::createEmpty(Length cc, Length partc) {
        static_assert(alignof(Part) <= alignof(Rep));
        Rep *r = (Rep *)stoAlloc((unsigned)OB_Doc, sizeof(*r) + partc * sizeof(Part) + cc);
        r->hasCorpus = true;
        r->lines = listNil<MutString>;
        r->hash = 0;
        r->partc = partc;
        r->corpus = (char *)(r + 1) + partc * sizeof(Part);
        r->cc = cc;
        return Doc(r);
}

Doc Doc::fromString(String s) {
        Length length = strLength(s);
        Doc d = createEmpty(length + 1, length ? 1 : 0);
        strcpy(d.rep_->corpus, s);
        d.rep_->hash = strHash(s);
        if (length) ((Part *)(d.rep_ + 1))[0] = {0, length, false};
        return d;
}

Doc Doc::fromTokens(List<Token> tl) {
        std::string text;
        std::vector<Part> parts;
        SrcPos previous = SrcPos::none;
        for (auto l = tl; l; l = cdr(l)) {
                Token token = car(l);
                SrcPos pos = token.position();
                bool continuation = !previous.isNone() && previous.file() == pos.file()
                                    && previous.line() + 1 == pos.line();
                if (token.documentationBlockStart() || !continuation || parts.empty())
                        parts.push_back({text.size(), text.size(), token.documentationInterpreted()});
                text += token.stringValue();
                text += '\n';
                parts.back().end = text.size();
                previous = pos;
        }
        Doc d = createEmpty(text.size() + 1, parts.size());
        memcpy(d.rep_->corpus, text.c_str(), text.size() + 1);
        d.rep_->hash = strHash(text.c_str());
        std::copy(parts.begin(), parts.end(), (Part *)(d.rep_ + 1));
        return d;
}

bool Doc::done() const noexcept { return rep_->hasCorpus; }
List<MutString> Doc::lines() const noexcept { return rep_->lines; }
String Doc::string() const noexcept { return rep_->corpus; }
Length Doc::length() const noexcept { return rep_->cc; }
Hash Doc::hash() const noexcept { return rep_->hash; }
std::span<const Doc::Part> Doc::parts() const noexcept {
        return {reinterpret_cast<const Part *>(rep_ + 1), rep_->partc};
}
Doc Doc::copy() const {
        if (!rep_->cc) return fromString("");
        Doc d = createEmpty(rep_->cc, rep_->partc);
        memcpy(d.rep_->corpus, rep_->corpus, rep_->cc);
        d.rep_->hash = rep_->hash;
        std::copy(parts().begin(), parts().end(), (Part *)(d.rep_ + 1));
        return d;
}
void Doc::free() { if (*this != none) stoFree((void *)rep_); }
Doc Doc::mergedWith(Doc other) const {
        Length offset = strLength(string());
        Doc d = createEmpty(offset + strLength(other.string()) + 1, rep_->partc + other.rep_->partc);
        strcpy(d.rep_->corpus, string());
        strcpy(d.rep_->corpus + offset, other.string());
        Part *target = (Part *)(d.rep_ + 1);
        for (const auto& part : parts()) *target++ = part;
        for (auto part : other.parts()) {
                part.begin += offset;
                part.end += offset;
                *target++ = part;
        }
        d.rep_->hash = strHash(d.string());
        return d;
}
// The legacy AO Doc prefix deduplicates corpus strings. Source occurrence modes
// are retained separately in its optional documentary trailer.
// The optional AO documentary trailer retains interpretation per occurrence.
bool Doc::equals(Doc d) const { return *this == d || strEqual(string(), d.string()); }
int Doc::print(FILE *f) const { return *this ? fprintf(f, "++%s", string()) : 0; }
Hash Doc::tableHash(Doc d) { return d.hash(); }
bool Doc::tableEqual(Doc a, Doc b) { return a.equals(b); }
