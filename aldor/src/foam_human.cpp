/*****************************************************************************
 *
 * foam_human.cpp: Parser for human-editable structural FOAM syntax.
 *
 * This file is part of Aldor.
 *
 * Aldor is licensed under the Apache License, Version 2.0.
 *
 * See legal/LICENSE in the Aldor distribution for details.
 *
 * Copyright (C) 2026 Stephen M. Watt.
 */

/*
 * Human FOAM parser.  A small syntactic adapter, deliberately independent
 * of the Aldor source-language lexer and parser.  It does not normalize FOAM.
 *
 * The universal fallback Node(arg, ...) maps to (Node arg ...), preserving
 * nested expression trees and the exact FOAM operand order.  The unit/format/
 * defs/seq syntax and call spellings are shorthand over these constructors.
 */
#include "foam_human.h"
#include "foam.h"
#include "foamop.h"
#include <cctype>
#include <map>
#include <stdexcept>
#include <string>
#include <utility>
#include <vector>

namespace {
struct Token {
        std::string text;
        enum Kind { Name, Literal, Punct, End } kind;
        unsigned line;
        unsigned column;
};

std::string
sx(const std::string &name, const std::vector<std::string> &args)
{
        std::string out = "(" + name;
        for (const auto &a : args)
                out += " " + a;
        return out + ")";
}

std::string
quoted(const std::string &s)
{
        std::string out = "\"";
        for (char c : s) {
                if (c == '"' || c == '\\')
                        out += '\\';
                out += c;
        }
        return out + "\"";
}

std::vector<Token>
lex(const std::string &s)
{
        std::vector<Token> v;
        std::size_t        i = 0;
        unsigned           line = 1, col = 1;
        auto               advance = [&]() {
                char c = s[i++];
                if (c == '\n') {
                        ++line;
                        col = 1;
                }
                else
                        ++col;
                return c;
        };
        while (i < s.size()) {
                char c = s[i];
                if (std::isspace(static_cast<unsigned char>(c))) {
                        advance();
                        continue;
                }
                if (c == '#') {
                        while (i < s.size() && s[i] != '\n')
                                advance();
                        continue;
                }
                unsigned ln = line, cn = col;
                if (std::isalpha(static_cast<unsigned char>(c)) || c == '_') {
                        std::string word;
                        while (i < s.size() &&
                               (std::isalnum(
                                        static_cast<unsigned char>(s[i])) ||
                                s[i] == '_'))
                                word += advance();
                        v.push_back({word, Token::Name, ln, cn});
                }
                else if (c == '"') {
                        std::string word;
                        word += advance();
                        bool closed = false;
                        while (i < s.size()) {
                                char d = advance();
                                word += d;
                                if (d == '\\' && i < s.size())
                                        word += advance();
                                else if (d == '"') {
                                        closed = true;
                                        break;
                                }
                        }
                        if (!closed)
                                throw std::runtime_error(
                                        "unterminated human FOAM string at line " +
                                        std::to_string(ln));
                        v.push_back({word, Token::Literal, ln, cn});
                }
                else if (std::isdigit(static_cast<unsigned char>(c)) ||
                         (c == '-' && i + 1 < s.size() &&
                          std::isdigit(static_cast<unsigned char>(s[i + 1])))) {
                        std::string word;
                        if (c == '-')
                                word += advance();
                        while (i < s.size() &&
                               (std::isalnum(
                                        static_cast<unsigned char>(s[i])) ||
                                s[i] == '.'))
                                word += advance();
                        v.push_back({word, Token::Literal, ln, cn});
                }
                else {
                        std::string punct(1, advance());
                        if (punct == ":" && i < s.size() && s[i] == '=')
                                punct += advance();
                        v.push_back({punct, Token::Punct, ln, cn});
                }
        }
        v.push_back({"<end>", Token::End, line, col});
        return v;
}

class Parser {
        std::vector<Token>         t_;
        std::size_t                p_ = 0;
        std::map<std::string, int> consts_, globals_;
        static constexpr int       noFormat = emptyFormatSlot;
        const Token &
        peek() const
        {
                return t_[p_];
        }
        bool
        at(const std::string &s) const
        {
                return peek().text == s;
        }
        bool
        eat(const std::string &s)
        {
                if (at(s)) {
                        ++p_;
                        return true;
                }
                return false;
        }
        [[noreturn]] void
        fail(const std::string &why) const
        {
                throw std::runtime_error(
                        "human FOAM line " + std::to_string(peek().line) +
                        ", column " + std::to_string(peek().column) + ": " +
                        why + " (found '" + peek().text + "')");
        }
        void
        need(const std::string &s)
        {
                if (!eat(s))
                        fail("expected '" + s + "'");
        }
        std::string
        name()
        {
                if (peek().kind != Token::Name)
                        fail("expected identifier");
                return t_[p_++].text;
        }
        std::string
        scalar()
        {
                if (peek().kind != Token::Name && peek().kind != Token::Literal)
                        fail("expected literal or identifier");
                return t_[p_++].text;
        }
        std::string
        integer()
        {
                if (peek().kind != Token::Literal ||
                    !(std::isdigit(
                              static_cast<unsigned char>(peek().text[0])) ||
                      (peek().text[0] == '-' && peek().text.size() > 1)))
                        fail("expected integer");
                auto v = t_[p_++].text;
                if (v.find_first_not_of("-0123456789") != std::string::npos)
                        fail("expected decimal integer");
                return v;
        }
        std::vector<std::string>
        args()
        {
                std::vector<std::string> v;
                need("(");
                if (!at(")")) {
                        do {
                                v.push_back(expr());
                        } while (eat(","));
                }
                need(")");
                return v;
        }
        int
        builtinTag(const std::string &n) const
        {
                for (int op = FOAM_BVAL_START; op < FOAM_BVAL_LIMIT; ++op)
                        if (n == foamBValInfoTable[op - FOAM_BVAL_START].str)
                                return op;
                FoamOp selector;
                if (foamOpFromName(n, selector))
                        return selector;
                return -1;
        }
        void
        checkBuiltinResult(const std::string &op, const std::string &ty) const
        {
                int tag = builtinTag(op);
                if (tag < 0)
                        fail("unknown FOAM builtin '" + op + "'");
                FoamOpInfo info{};
                if (!foamOpInfo(unsigned(tag), info))
                        fail("invalid builtin selector");
                if (!ty.empty() &&
                    ty != foamStr(info.resultCount() == 1 ? info.result(0).type
                                                          : FOAM_NOp))
                        fail("builtin result type annotation does not match '" +
                             op + "'");
        }
        std::string
        namedCallee()
        {
                if (eat("(")) {
                        std::string e = expr();
                        need(")");
                        return e;
                }
                auto n = name();
                auto ci = consts_.find(n);
                if (ci != consts_.end())
                        return sx("Const", {std::to_string(ci->second)});
                auto gi = globals_.find(n);
                if (gi != globals_.end())
                        return sx("Glo", {std::to_string(gi->second)});
                fail("unknown callee '" + n +
                     "'; use a parenthesized FOAM expression");
        }
        std::string
        call(const std::string &kind)
        {
                std::string proto;
                if (kind == "pcall") {
                        need("[");
                        proto = name();
                        need("]");
                }
                need(".");
                std::string callee;
                if (kind == "bcall")
                        callee = name();
                else
                        callee = namedCallee();
                std::string ty, environment;
                if (kind == "ocall") {
                        need("{");
                        environment = expr();
                        need("}");
                }
                if (eat("[")) {
                        ty = name();
                        need("]");
                }
                else if (kind != "bcall")
                        fail("call requires [return-type]");
                auto a = args();
                if (kind == "bcall") {
                        checkBuiltinResult(callee, ty);
                        a.insert(a.begin(), callee);
                        return sx("BCall", a);
                }
                if (kind == "ccall") {
                        a.insert(a.begin(), callee);
                        a.insert(a.begin(), ty);
                        return sx("CCall", a);
                }
                if (kind == "ocall") {
                        a.insert(a.begin(), environment);
                        a.insert(a.begin(), callee);
                        a.insert(a.begin(), ty);
                        return sx("OCall", a);
                }
                a.insert(a.begin(), callee);
                a.insert(a.begin(), ty);
                a.insert(a.begin(), proto);
                return sx("PCall", a);
        }
        std::string
        statement()
        {
                if (eat("return")) {
                        auto v = expr();
                        need(";");
                        return sx("Return", {v});
                }
                if (eat("tail")) {
                        need("return");
                        (void) expr();
                        need(";");
                        // Until TailReturn is added to the IR, do not silently emit Return.
                        fail("TailReturn is reserved but not yet implemented in the FOAM IR");
                }
                if (eat("set")) {
                        auto l = expr();
                        need(":=");
                        auto r = expr();
                        need(";");
                        return sx("Set", {l, r});
                }
                if (eat("goto")) {
                        auto l = integer();
                        need(";");
                        return sx("Goto", {l});
                }
                if (eat("label")) {
                        auto l = integer();
                        need(":");
                        return sx("Label", {l});
                }
                if (eat("if")) {
                        auto c = expr();
                        need("goto");
                        auto l = integer();
                        need(";");
                        return sx("If", {c, l});
                }
                auto e = expr();
                need(";");
                return e;
        }
        std::string
        sequence()
        {
                need("{");
                std::vector<std::string> v;
                while (!at("}")) {
                        if (peek().kind == Token::End)
                                fail("unterminated seq block");
                        v.push_back(statement());
                }
                need("}");
                return sx("Seq", v);
        }
        std::string
        oneFormat(int idx)
        {
                need("format");
                std::string kind = name();
                bool        globals = kind == "Globals";
                bool        consts = kind == "Consts";
                need("(");
                std::vector<std::string> fields{kind};
                int                      n = 0;
                if (!at(")")) {
                        do {
                                auto id = name();
                                need(":");
                                auto type = name();
                                std::map<std::string, std::string> meta;
                                if (eat("[")) {
                                        do {
                                                auto key = name();
                                                need("=");
                                                meta[key] = scalar();
                                        } while (eat(","));
                                        need("]");
                                }
                                auto get = [&](const char *k, std::string d) {
                                        auto i = meta.find(k);
                                        return i == meta.end() ? d : i->second;
                                };
                                if (globals) {
                                        fields.push_back(sx(
                                                "GDecl",
                                                {type, quoted(id),
                                                 get("rtype", "-1"),
                                                 get("format",
                                                     std::to_string(noFormat)),
                                                 get("direction", "0"),
                                                 get("protocol", "Foam")}));
                                        if (!globals_.emplace(id, n).second)
                                                fail("duplicate global name");
                                }
                                else {
                                        fields.push_back(
                                                sx("Decl",
                                                   {type, quoted(id),
                                                    get("syme", "-1"),
                                                    get("format",
                                                        std::to_string(
                                                                noFormat))}));
                                        if (consts &&
                                            !consts_.emplace(id, n).second)
                                                fail("duplicate constant name");
                                }
                                ++n;
                        } while (eat(","));
                }
                need(")");
                need(";");
                (void) idx;
                return sx("DDecl", fields);
        }
        std::string
        unit()
        {
                need("{");
                need("formats");
                need("{");
                std::vector<std::string> fs;
                while (!at("}")) {
                        if (peek().kind == Token::End)
                                fail("unterminated formats section");
                        fs.push_back(oneFormat(static_cast<int>(fs.size())));
                }
                need("}");
                need("defs");
                need("{");
                std::vector<std::string> ds;
                while (!at("}")) {
                        if (peek().kind == Token::End)
                                fail("unterminated defs section");
                        need("def");
                        auto lhs = expr();
                        need(":=");
                        auto rhs = expr();
                        need(";");
                        ds.push_back(sx("Def", {lhs, rhs}));
                }
                need("}");
                need("}");
                eat(";");
                return sx("Unit", {sx("DFmt", fs), sx("DDef", ds)});
        }
        std::string
        expr()
        {
                if (peek().kind == Token::Literal)
                        return t_[p_++].text;
                if (peek().kind != Token::Name)
                        fail("expected FOAM expression");
                auto n = name();
                if (n == "unit" && at("{"))
                        return unit();
                if (n == "seq" && at("{"))
                        return sequence();
                if (n == "bcall" && at("."))
                        return call(n);
                if (n == "ccall" || n == "ocall" || n == "pcall")
                        return call(n);
                if (builtinTag(n) >= 0 && (at("(") || at("["))) {
                        std::string ty;
                        if (eat("[")) {
                                ty = name();
                                need("]");
                        }
                        checkBuiltinResult(n, ty);
                        auto v = args();
                        v.insert(v.begin(), n);
                        return sx("BCall", v);
                }
                if (at("("))
                        return sx(n, args());
                return n;
        }

      public:
        explicit Parser(const std::string &s) : t_(lex(s))
        {
        }
        std::string
        parse()
        {
                auto e = expr();
                if (peek().kind != Token::End)
                        fail("trailing input after FOAM unit");
                return e;
        }
};
} // namespace

std::string
foamHumanToSExpr(const std::string &source)
{
        return Parser(source).parse();
}
