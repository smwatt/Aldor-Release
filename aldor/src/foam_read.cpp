/*****************************************************************************
 *
 * foam_read.cpp: Dual-syntax FOAM text reader.  This is an input adapter,
 * not a new IR.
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
 * Dual-syntax FOAM text reader.  This is an input adapter, not a new IR.
 */
#include "foam_read.h"
#include "foam_human.h"
#include "comsg.h"
#include "comsgdb.h"
#include <cctype>
#include <cstdio>
#include <stdexcept>
#include <string>

namespace {
[[noreturn]] void
fail(const std::string &message)
{
        comsgFatal(NULL, ALDOR_E_ExplicitMsg, message.c_str());
        throw std::runtime_error(message);
}

void
putBack(int c, FILE *f)
{
        if (std::ungetc(c, f) == EOF)
                fail("FOAM reader could not preserve lookahead on input stream");
}
}

Foam
foamRdText(FILE *source, FileName *name, int *line)
{
        if (!source)
                fail("FOAM reader received a null input stream");
        int c = std::fgetc(source);
        if (c == 0xef) {
                int b1 = std::fgetc(source);
                int b2 = std::fgetc(source);
                if (b1 != 0xbb || b2 != 0xbf)
                        fail("invalid UTF-8 BOM at start of FOAM input");
                c = std::fgetc(source);
        }

        std::string prefix;
        while (c != EOF && std::isspace(static_cast<unsigned char>(c))) {
                prefix.push_back(static_cast<char>(c));
                c = std::fgetc(source);
        }
        if (c == EOF)
                fail("empty or whitespace-only FOAM input");

        if (c == '(' || c == ';') {
                putBack(c, source);
                int startLine = line ? *line : 1;
                for (char ch : prefix)
                        if (ch == '\n')
                                ++startLine;
                if (line)
                        *line = startLine;
                return foamRdSExpr(source, name, line);
        }
        if (c != '#' && !(c >= 'A' && c <= 'Z') && !(c >= 'a' && c <= 'z'))
                fail("FOAM input must begin with '(', ';', '#', or an ASCII letter");

        std::string input = prefix;
        input.push_back(static_cast<char>(c));
        while ((c = std::fgetc(source)) != EOF)
                input.push_back(static_cast<char>(c));

        std::string translated;
        try {
                translated = foamHumanToSExpr(input);
        }
        catch (const std::exception &e) {
                fail(e.what());
        }

        FILE *intermediate = std::tmpfile();
        if (!intermediate)
                fail("cannot create temporary FOAM S-expression stream");
        if (std::fwrite(translated.data(), 1, translated.size(),
                        intermediate) != translated.size()) {
                std::fclose(intermediate);
                fail("cannot write temporary FOAM S-expression stream");
        }
        std::rewind(intermediate);
        // This first milestone retains the established FOAM S-expression
        // constructor and diagnostics.  Position remapping is follow-up work.
        Foam result = foamRdSExpr(intermediate, name, NULL);
        std::fclose(intermediate);
        if (line) {
                for (char ch : input)
                        if (ch == '\n')
                                ++*line;
        }
        return result;
}
