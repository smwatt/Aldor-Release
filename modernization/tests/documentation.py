#!/usr/bin/env python3
# documentation.py: Source/semantic documentation acceptance without a
# built library world.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Source/semantic documentation acceptance without a built library world."""
import argparse
import hashlib
import html
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("build_root", type=Path)
    parser.add_argument("source", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    root, src = args.build_root.resolve(), args.source.resolve()
    (root / "testout").mkdir(exist_ok=True)
    if args.output:
        out = args.output.resolve()
        out.mkdir(parents=True)
    else:
        scratch = os.environ.get('ALDOR_GATE_SCRATCH', root / "testout")
        out = Path(tempfile.mkdtemp(prefix="documentation-", dir=scratch))
    compiler = root / "bin/aldor"
    (out / "tex-cache").mkdir(exist_ok=True)
    env = dict(os.environ, ALDORROOT=str(root), ALDORARGS="",
               INCPATH=str(root / "include"), LIBPATH=str(root / "lib"),
               TEXMFCACHE=str(out / "tex-cache"), TEXMFVAR=str(out / "tex-cache"))
    results, commands = [], []

    def check(name, ok, detail=""):
        status = "SKIP" if ok is None else "PASS" if ok else "FAIL"
        results.append(dict(name=name, status=status, detail=detail))
        if status != "PASS": print(status + " " + name + (": " + detail if detail else ""), flush=True)

    def run(name, argv, work=out):
        # DOC2's presentation stress cases intentionally include arbitrary,
        # unresolved Aldor text. DOC3 diagnostics have their own acceptance below.
        if str(argv[0]) == str(compiler) and not name.startswith(("semantic", "reference-", "pilot-")):
            argv = [argv[0], "-Mno-ALDOR_W_DocReference", *argv[1:]]
        p = subprocess.run(list(map(str, argv)), cwd=work, env=env,
                           capture_output=True, timeout=120)
        (out / (name + ".stdout")).write_bytes(p.stdout)
        (out / (name + ".stderr")).write_bytes(p.stderr)
        commands.append(dict(name=name, argv=list(map(str, argv)), cwd=str(work), exit=p.returncode))
        return p

    def clean(p):
        return p.returncode == 0 and not any(x in p.stdout + p.stderr for x in
            (b"(Warning)", b"(Error)", b"(Fatal Error)", b"Program fault"))

    def heading(name, level=3):
        return "#" * level + " <code>" + html.escape(name, quote=False) + "</code>\n"

    def comparable(value):
        # This semantic gate accepts both renderer generations. Keep the actual
        # products untouched; the separate format gate parses real CommonMark.
        value = html.unescape(re.sub(r'<a\b[^>]*>|</a>', '', value))
        def heading_signature(match):
            level, signature = match.groups()
            if ': ' not in signature: return match.group(0)
            name = signature.partition(': ')[0]
            return level + ' <code>' + html.escape(name, quote=False) + '</code>\n' + signature + '\n'
        return re.sub(r'^(#{2,6}) <code>(.*)</code>\n', heading_signature, value, flags=re.M)

    def text(name):
        p = out / name
        return comparable(p.read_text()) if p.exists() else ""

    p = run("language", [compiler, "-Mno-ALDOR_W_WillObsolete",
        "-I" + str(src / "lib/axllib/src"), "-Fao=lang.ao", src / "lib/axllib/src/lang.as"])
    check("language-bootstrap", clean(p) and (out / "lang.ao").exists())
    fixture = src / "modernization/tests/documentation.as"
    p = run("fixture", [compiler, "-Y.", "-Fmd", "-Ftex", fixture])
    md, tex = text("documentation.md"), text("documentation.tex")
    check("two-formats", clean(p) and bool(md) and bool(tex))
    check("documentation-only-stops-before-FOAM", not (out / "documentation.ao").exists())
    check("names-and-anonymous-slots", "named: (x: T) -> T" in md and "anonymous: (T, T) -> T" in md)
    check("named-multiple-results", "split: T -> (hi: T, lo: T)" in md and
          "divide: (x: %, y: %) -> (quotient: %, remainder: %)" in md)
    check("overloads-remain-distinct", md.count(heading("f")) == 2 and
          "f: (x: T) -> T" in md and "f: (T, T) -> T" in md)
    check("default-declaration-not-duplicated", md.count(heading("named")) == 1 and "Default implementation." in md)
    left = md.partition(heading("left"))[2].partition(heading("right"))[0]
    right = md.partition(heading("right"))[2].partition("### ")[0]
    check("group-attachment-not-propagated", "Group attachment" in left and "Group attachment" not in right)
    check("braced-attachment-order", bool(re.search(r"POST-braced\s+PRE-braced", md)))
    child = md.partition(heading("DocumentationChild", 2))[2]
    check("explicit-interfaces-only", heading("own") in child and heading("f") not in child and
          "privateIdentity" not in md and ("Base interface:" in child or "Extends:" in child))
    check("Markdown-punctuation-in-names", heading("#") in md and "#: T" in md)
    check("macro-copy", md.count(heading("macroOperation")) == 1 and "Macro documentation survives" in md)
    check("conditional-context", ("Available when:" in md or "Requires:" in md) and heading("conditional") in md)
    math = "$$\n \\begin{array}{cc}\\DocPair{a}{b} & \\mathop{\\mathrm{rank}}(A)\\\\\n a & b\\end{array}\n $$"
    commented_math = "$a % dollar in this TeX comment: $\n + b$"
    check("opaque-math-and-custom-commands", math in md and math in tex and "${gcd}$" in tex and
          commented_math in md and commented_math in tex)
    check("math-list-looking-line-is-opaque", "$$\n - a + b\n $$" in tex)
    references = [r"\aldor{_*_+ @ ((%, %, %) -> %)}", r"$\aldor{f$T} = a$", r'\aldor{f({x}, "_#%$", _if)}']
    check("literal-references-in-prose-and-math", all(x in tex for x in references) and
          "<code>_*_+ @ ((%, %, %) -> %)</code>" in md and references[1] in md)
    check("protected-literal-example", "NOT A REFERENCE; $ deliberately unmatched" in md and
          r"\textbackslash{}aldor\{NOT" in tex and r"\textbackslash{}end\{verbatim\}" in tex)
    check("literal-hyphens-no-font-ligatures", "-{}-{}" in tex)

    # Real source files, using the actual language AO. The two small category
    # sources get a deliberately minimal header, rather than a library rebuild.
    includes = out / "include"
    includes.mkdir()
    language = '#library LangLib "lang.ao"\nimport from LangLib;\n'
    (includes / "aldor.as").write_text(language)
    (out / "documentation-support.as").write_text(language + 'Boolean: with == add;\n' +
        'CommutativeRing: Category == with;\nPartialFunction(R: Type, S: Type): with == add;\n')
    p = run("support", [compiler, "-Y.", "-Fao", "documentation-support.as"])
    check("abstract-interface-prerequisites", clean(p) and (out / "documentation-support.ao").exists())
    support = '#library DocSupport "documentation-support.ao"\nimport from DocSupport;\n'
    (includes / "algebra.as").write_text(language + support)
    samples = out / "samples"; samples.mkdir()
    # Object's dependent record needs the compiler's Boolean semantic hook.
    # Supply only that prerequisite; include the complete actual source.
    (samples / "object.as").write_text(support + 'import from Boolean;\n' +
        '#include "' + str(src / "lib/axllib/src/object.as") + '"\n')
    real = [
        ("object", samples / "object.as", ["-dAssertConfig", "-dLibraryLanguage", "-dRepMacros",
                                                       "-I" + str(src / "lib/axllib/src")]),
        ("sal_copy", src / "lib/aldor/src/base/sal_copy.as", ["-I" + str(includes)]),
        ("sit_spzble", src / "lib/algebra/src/categories/sit_spzble.as", ["-I" + str(includes)]),
        ("sal_lang", src / "lib/aldor/src/lang/sal_lang.as", []),
    ]
    for name, path, flags in real:
        p = run("real-" + name, [compiler, "-Y.", *flags, "-Fmd", "-Ftex", path])
        check("actual-interface/" + name, clean(p) and bool(text(name + ".md")) and bool(text(name + ".tex")))
    check("actual-named-result", "avail: % -> (T: C, T)" in text("object.md"))
    check("actual-named-parameter", "specialization: (Image: CommutativeRing) -> PartialFunction(%, Image)" in text("sit_spzble.md"))
    check("actual-anonymous-parameters", "copy!: (%, %) -> %" in text("sal_copy.md"))
    check("actual-overloads", text("sal_lang.md").count(heading("_*_+")) == 4)

    semantic = src / "modernization/tests/documentation-references.as"
    p = run("semantic", [compiler, "-Y.", "-MALDOR_R_DocReference", "-MALDOR_R_DocImport", "-Fmd", "-Ftex", semantic])
    trace = (p.stdout + p.stderr).decode(errors="replace")
    check("semantic-reference-targets", p.returncode == 0 and "Documentary" in trace and
          "arg: T" in trace and "left: T" in trace and "right: T" in trace)
    check("semantic-explicit-warning-only", p.returncode == 0 and trace.count("(Warning)") == 3 and
          "missingExplicit" in trace and "(Error)" not in trace)
    def selected(kind, source, target):
        return "Documentary " + kind + " reference `" + source + "': " + target in trace
    check("reference/named-parameters-and-results", all(selected("explicit", n, n + ": T")
          for n in ("arg", "left", "right")))
    check("reference/category-and-domain-parameters", selected("explicit", "T", "T: Type [SYME_Param;") and
          selected("explicit", "U", "U: Type [SYME_Param;"))
    check("reference/lexical-enclosing-and-where", selected("explicit", "Enclosing", "Enclosing: Type [SYME_LexConst;") and
          selected("explicit", "Helper", "Helper: Type [SYME_LexConst;"))
    check("reference/lexical-shadowing", selected("explicit", "Enclosing", "Enclosing: Type [SYME_Param;"))
    check("reference/import-and-qualification", selected("explicit", "imported", "imported: Type [SYME_Import;") and
          selected("explicit", "imported$ReferenceSource", "imported: Type [SYME_Import;") and
          "Documentary reference imported from ReferenceSource" in trace)
    check("reference/designated-overloads", selected("explicit", "f @ (T -> T)", "f: (x: T) -> T [SYME_Export;") and
          selected("explicit", "f @ ((T, T) -> T)", "f: (T, T) -> T [SYME_Export;"))
    check("reference/Unicode-and-escapes", all(selected("explicit", n, n + ": T [SYME_Export;")
          for n in ("café", "α", "_if", "a__b")))
    check("reference/implicit-single-and-grouped", all(selected("implicit", n, n + ": ")
          for n in ("T", "arg", "left", "right", "gcd", "α")))
    check("reference/incidental-math-is-silent", "reference `z'" not in trace and "reference `notInScope'" not in trace and
          trace.count("Documentary implicit reference `gcd'") == 1 and "Documentary implicit reference `f':" not in trace)
    check("reference/literals-and-TeX-comments-protected", "reference `missingInExample'" not in trace and
          "reference `missingInMathComment'" not in trace)
    for snippet in (r"$\DocCustom{\int_0^1 z\,dz}{\alpha}$", r"$$\begin{array}{c} T & \frac{\aldor{arg}}{z} \\ \end{array}$$"):
        check("reference/opaque-math/" + str(len(snippet)), snippet in text("documentation-references.md") and
              snippet in text("documentation-references.tex"))
    check("reference/conditional-context", selected("explicit", "required$T", "required: T [SYME_Import;"))
    line = next(i for i, s in enumerate(semantic.read_text().splitlines(), 1) if "after: (arg:" in s)
    check("reference/recovery-selects-next-parameter", selected("explicit", "arg", f"arg: T [SYME_Param; scope line {line}]"))
    for docs in (False, True):
        folder = out / ("semantic-docs" if docs else "semantic-plain"); folder.mkdir()
        p = run("semantic-executable-" + str(docs), [compiler, "-Y" + str(out), "-Ffm", "-Fc", "-Fao",
                *(["-Fmd", "-Ftex"] if docs else []), semantic], folder)
        diagnostics = p.stdout + p.stderr
        check("reference/ordinary-compile-" + str(docs), p.returncode == 0 and b"(Error)" not in diagnostics and
              diagnostics.count(b"(Warning)") == (3 if docs else 0))
    for suffix in ("fm", "c", "ao"):
        a = out / "semantic-plain" / (semantic.stem + "." + suffix)
        b = out / "semantic-docs" / (semantic.stem + "." + suffix)
        check("reference/executable-and-AO-invariance/" + suffix, a.exists() and b.exists() and a.read_bytes() == b.read_bytes())
    p = run("semantic-low-limit", [compiler, "-Y.", "-Memax=1", "-Mpreview", "-Fmd=low-limit.md", semantic])
    diagnostics = p.stdout + p.stderr
    check("reference/diagnostic-limit-and-preview-contained", p.returncode == 0 and b"(Error)" not in diagnostics and
          b"(Fatal Error)" not in diagnostics and bool(text("low-limit.md")))
    p = run("semantic-suppressed", [compiler, "-Y.", "-Mno-ALDOR_W_DocReference", "-Fmd=suppressed.md", semantic])
    check("reference/ordinary-warning-selection", clean(p) and text("suppressed.md") == text("documentation-references.md"))
    p = run("reference-actual-specializable", [compiler, "-Y.", "-I" + str(includes), "-MALDOR_R_DocReference",
        "-Fmd=actual-reference.md", real[2][1]])
    check("reference/actual-library-parameter", clean(p) and
          b"Documentary implicit reference `Image': Image: CommutativeRing [SYME_Param;" in p.stdout)
    # Add documentary witnesses to an unchanged copy of the actual Object source.
    actual = (src / "lib/axllib/src/object.as").read_text()
    actual = actual.replace("(T: C, T) -> %;", "(T: C, T) -> %;\n\t++: \\aldor{T} and \\aldor{C}.")
    actual = actual.replace("% -> (T: C, T);", "% -> (T: C, T);\n\t++: \\aldor{T} and \\aldor{C}.")
    (samples / "object-references.as").write_text(support + 'import from Boolean;\n' + actual)
    p = run("reference-actual-object", [compiler, "-Y.", *real[0][2], "-MALDOR_R_DocReference",
        "-Fmd", samples / "object-references.as"])
    check("reference/actual-dependent-argument-and-result", clean(p) and
          b"reference `T': T: C [SYME_Param;" in p.stdout and
          b"reference `T': T: C [SYME_LexConst;" in p.stdout and
          b"reference `C': C: Category [SYME_Param;" in p.stdout)
    (out / "literal-names.as").write_text(language + r'''
define LiteralNames: Category == with {
    a_#b: Type; a%b: Type; a__b: Type; _if: Type;
    test: Type;
    ++: Direct: \aldor{a_#b}, \aldor{a%b}, \aldor{a__b}, \aldor{_if}.
    ++: Math: $\aldor{a%b}$ and $\frac{\aldor{a_#b}}{1}$.
}
''')
    p = run("reference-literal-names", [compiler, "-Y.", "-MALDOR_R_DocReference", "-Fmd", "-Ftex", "literal-names.as"])
    check("reference/unusual-ordinary-identifiers", clean(p) and all(
          ("reference `" + n + "': " + n + ": Type").encode() in p.stdout
          for n in ("a_#b", "a%b", "a__b", "_if")))
    (out / "brace-name.as").write_text(language + r'''
define BraceName: Category == with {
    a_}b: Type;
    ++: A valid Aldor name with an unmatched brace: \aldor{a_}b}.
}
''')
    p = run("reference-brace-name", [compiler, "-Y.", "-MALDOR_R_DocReference", "-Fmd", "-Ftex", "brace-name.as"])
    check("reference/Aldor-escaped-brace-boundary", clean(p) and b"reference `a_}b': a_}b: Type" in p.stdout and
          "<code>a_}b</code>" in text("brace-name.md"))

    # Complete actual pilot sources, including defaults. Abstract prerequisites
    # establish interface typing; they are not replacement runtime libraries.
    pilot = out / "pilot"; pilot.mkdir()
    (pilot / "support.as").write_text(language + '''
Boolean: with == add;
Integer: with == add;
TextWriter: with == add;
define AdditiveType: Category == with { +: (%, %) -> %; add!: (%, %) -> %; }
define ArithmeticType: Category == AdditiveType with;
define ExpressionType: Category == with;
define Ring: Category == ArithmeticType with { coerce: Integer -> %; }
''')
    p = run("pilot-support", [compiler, "-Y" + str(out), "-Fao", pilot / "support.as"], pilot)
    check("pilot/abstract-prerequisites", clean(p))
    pilot_header = language + '#library PilotSupport "support.ao"\nimport from PilotSupport;\nimport from Boolean;\n'
    (pilot / "aldor.as").write_text(pilot_header)
    (pilot / "algebra.as").write_text(pilot_header + '#library LC "linear.ao"\nimport from LC;\n')
    pilot_sources = [src / "lib/aldor/src/base/sal_otype.as", src / "lib/aldor/src/arith/sal_lincomb.as",
                     src / "lib/algebra/src/categories/sit_freelc.as"]
    for path in pilot_sources:
        p = run("pilot-" + path.stem, [compiler, "-Y" + str(out), "-Y.", "-I.", "-Fao", "-Fmd", "-Ftex",
                "-MALDOR_R_DocReference", path], pilot)
        check("pilot/full-source/" + path.stem, clean(p) and (pilot / (path.stem + ".md")).exists())
        if path.stem == "sal_lincomb" and (pilot / "sal_lincomb.ao").exists():
            shutil.copy2(pilot / "sal_lincomb.ao", pilot / "linear.ao")
    def pilot_text(name, suffix="md"):
        p = pilot / (name + "." + suffix)
        return comparable(p.read_text()) if p.exists() else ""
    check("pilot/overload-descriptions-and-examples", pilot_text("sal_otype").count(heading("<<")) == 2 and
          "Writes the value" in pilot_text("sal_otype") and "returns the function" in pilot_text("sal_otype") and
          "f := << 65;" in pilot_text("sal_otype"))
    check("pilot/storage-contract", "first argument may be destroyed" in pilot_text("sal_lincomb") and
          "second argument to be destroyed" in pilot_text("sal_lincomb") and "create aliases" in pilot_text("sal_lincomb"))
    check("pilot/math-and-separated-group-descriptions", "\\sum_i f(r_i) e_i" in pilot_text("sit_freelc") and
          "need not have finite support" in pilot_text("sit_freelc") and "modifying the argument in place" in pilot_text("sit_freelc"))
    check("pilot/selected-library-meanings", "reference `<< @ (% -> TextWriter -> TextWriter)': <<:" in text("pilot-sal_otype.stdout") and
          "reference `<< @ ((TextWriter, %) -> TextWriter)': <<:" in text("pilot-sal_otype.stdout") and
          "reference `times! @ ((R, %) -> %)': times!:" in text("pilot-sal_lincomb.stdout") and
          "reference `map! @ ((R -> R) -> % -> %)': map!:" in text("pilot-sit_freelc.stdout"))

    # Same sources, same options, with only documentary emission added. Exact
    # executable FOAM and generated C equality detects accidental state changes.
    for name, path, flags in [("fixture", fixture, []), *real[:2]]:
        for q in (0, 3):
            stem = name + "-Q" + str(q)
            before = out / (stem + "-plain"); before.mkdir()
            after = out / (stem + "-docs"); after.mkdir()
            base = [compiler, "-Y" + str(out), *flags, "-Q" + str(q), "-Ffm", "-Fc"]
            a = run(stem + "-plain", [*base, path], before)
            b = run(stem + "-docs", [*base, "-Fmd", "-Ftex", path], after)
            for suffix in ("fm", "c"):
                pa, pb = before / (path.stem + "." + suffix), after / (path.stem + "." + suffix)
                check("executable-invariance/" + stem + "/" + suffix,
                      clean(a) and clean(b) and pa.exists() and pb.exists() and pa.read_bytes() == pb.read_bytes())

    # Legacy semantic extraction remains supported; DOC7 also recovers the
    # common documentary occurrence view directly from its compiled object.
    p = run("save", [compiler, "-Y.", "-Fao", "-Fasy=direct.asy", fixture])
    check("existing-AO-serialization", clean(p) and "Macro documentation survives" in text("direct.asy"))
    p = run("reload", [compiler, "-Y.", "-Fasy=reloaded.asy", "documentation.ao"])
    check("existing-AO-documentary-extraction", clean(p) and all(x in text("reloaded.asy")
          for x in ("Unary overload", "Binary overload", "Group attachment")))
    p = run("saved-docs", [compiler, "-Y.", "-Fmd=recovered.md", "documentation.ao"])
    check("AO-semantic-documentation", clean(p) and all(x in text("recovered.md")
          for x in ("Unary overload", "Binary overload", "Group attachment")))

    (out / "authored.md").write_text("Handwritten documentation.\n")
    p = run("clobber", [compiler, "-Y.", "-Fmd=authored.md", fixture])
    check("authored-output-protection", p.returncode != 0 and text("authored.md") == "Handwritten documentation.\n")
    p = run("explicit-output", [compiler, "-Y.", "-Fmd=selected.md", "-Ftex=selected.tex", fixture])
    check("explicit-output-filenames", clean(p) and text("selected.md") == md and text("selected.tex") == tex)
    (out / "invalid.as").write_text(language + "invalid: MissingType;\n")
    a = run("invalid-plain", [compiler, "-Y.", "-Fao", "invalid.as"])
    b = run("invalid-docs", [compiler, "-Y.", "-Fao", "-Fmd", "-Ftex", "invalid.as"])
    check("unchanged-program-diagnostics", a.returncode == b.returncode != 0 and
          a.stdout == b.stdout and a.stderr == b.stderr and not (out / "invalid.md").exists())
    (out / "pile.as").write_text('#pile\n' + language +
        'define Pile: Category == with\n    +++: PRE-piled\n    x: Type ++: POST-piled\n')
    p = run("pile", [compiler, "-Y.", "-Fmd", "pile.as"])
    check("piled-attachment-order", clean(p) and bool(re.search(r"PRE-piled\s+POST-piled", text("pile.md"))))

    # Exercise the retained extractor on actual checked-in embedded tests.
    for name, path in [("salli", src / "lib/aldor/src/arith/sal_random.as"),
                       ("algebra", src / "lib/algebra/src/ffield/sit_zpf.as")]:
        destination = out / (name + ".test.as")
        p = run("extract-" + name, [root / "bin/extract", "-mALDORTEST", "-o", destination, path])
        expected = re.search(rb"^#if ALDORTEST\r?\n(.*?)^#endif", path.read_bytes(), re.M | re.S)
        check("ALDORTEST/" + name, clean(p) and expected is not None and
              destination.exists() and destination.read_bytes() == expected.group(1) and bool(destination.stat().st_size))

    latex = shutil.which("pdflatex")
    if not latex:
        check("LaTeX-compilation", False if env.get("ALDOR_DOCUMENTATION_REQUIRE_TEX") == "1" else None,
              "pdflatex unavailable; set ALDOR_DOCUMENTATION_REQUIRE_TEX=1 to require it")
    else:
        prefix = r'''\documentclass{article}
\usepackage[T1]{fontenc}
\setlength{\textwidth}{6.5in}
\setlength{\oddsidemargin}{0in}
\newcommand{\DocPair}[2]{\langle #1,#2\rangle}
'''
        wrappers = {
            "default": prefix + r"\begin{document}\input{documentation.tex}\end{document}",
            "libraries": prefix + r"\begin{document}\input{object.tex}\input{sal_copy.tex}\input{sit_spzble.tex}\end{document}",
            "existing": prefix + r'''\NewDocumentCommand{\aldor}{m}{\ifmmode\hbox{\ttfamily USER:\detokenize{#1}}\else{\ttfamily USER:\detokenize{#1}}\fi}
\let\savedAldor\aldor
\begin{document}\input{object.tex}\aldor{preserved} $\aldor{preserved}$
\input{sal_copy.tex}\input{sit_spzble.tex}
\ifx\savedAldor\aldor\else\errmessage{Existing aldor was overwritten}\fi
\end{document}''',
        }
        wrappers["literal-names-render"] = prefix + r'''
\newcommand{\DocOuter}[1]{#1}
\begin{document}\input{literal-names.tex}
\setbox0=\hbox{\aldor{a_#b}}
\setbox1=\hbox{\DocOuter{\aldor{a_#b}}}
\ifdim\wd1>\wd0\typeout{DOC3-KNOWN-NESTED-HASH}\else\errmessage{Review changed nested hash limitation}\fi
\setbox0=\hbox{\aldor{a_##b}}
\setbox1=\hbox{\DocOuter{\aldor{a_##b}}}
\ifdim\wd1>\wd0\else\errmessage{Review changed nested hash pair limitation}\fi
\end{document}'''
        wrappers["pilot-render"] = prefix + r"\begin{document}\input{pilot/sal_otype.tex}\input{pilot/sal_lincomb.tex}\input{pilot/sit_freelc.tex}\end{document}"
        for library in ("aldor", "algebra"):
            wrappers["legacy-" + library] = prefix + r"\usepackage{xspace}" + "\n" + \
                "\\input{" + str(src / "lib" / library / "doc/tex/macros.tex") + "}\n" + \
                r"\begin{document}\aldorlang\input{documentation.tex}\end{document}"
        for name, source in wrappers.items():
            # Migrated library comments may contain Unicode mathematics. Keep
            # the ASCII pdfLaTeX controls; use the qualified Unicode engine for
            # actual pilot sources rather than undoing their source notation.
            engine = shutil.which("lualatex") if name == "pilot-render" else latex
            if not engine:
                check("LaTeX/" + name, False if env.get("ALDOR_DOCUMENTATION_REQUIRE_TEX") == "1" else None,
                      "LuaLaTeX is required for Unicode library documentation")
                continue
            (out / (name + ".tex")).write_text(source + "\n")
            p = run("latex-" + name, [engine, "-interaction=nonstopmode", "-halt-on-error", "-no-shell-escape", name + ".tex"])
            log = text(name + ".log")
            check("LaTeX/" + name, p.returncode == 0 and (out / (name + ".pdf")).exists()
                  and "Overfull" not in log and "Missing character" not in log)
            if name == "literal-names-render":
                check("LaTeX-known-limitation/nested-hash", p.returncode == 0 and "DOC3-KNOWN-NESTED-HASH" in log)
        for name, body in {
            "nested-percent": r"$\frac{\aldor{a%b}}{1}$",
            "unbalanced-brace": r"\aldor{a_}b}",
        }.items():
            # Genuine ordinary TeX argument limitations, separate from accepted
            # direct/nested references. Keep these expected failures explicit.
            (out / (name + ".tex")).write_text(prefix + r"\begin{document}\input{literal-names.tex}" +
                body + "\n\\end{document}\n")
            p = run("latex-limitation-" + name, [latex, "-interaction=nonstopmode", "-halt-on-error", "-no-shell-escape", name + ".tex"])
            expected = ("Runaway argument", "File ended while scanning") if name == "nested-percent" else ("Too many }", "Extra }")
            check("LaTeX-known-limitation/" + name, p.returncode != 0 and any(x in text(name + ".log") for x in expected))

    # DOC4 independent source-review regressions. Malformed documentary markup
    # warns without rejecting the program; literal examples remain protected.
    (out / "review-unclosed.as").write_text(language + r'''
define ReviewUnclosed(T: Type): Category == with {
    f: (x: T) -> T;
    ++: An explicit reference with no closing brace: \aldor{notClosed
}
''')
    p = run("reference-review-unclosed", [compiler, "-Y.", "-Fmd", "review-unclosed.as"])
    diagnostics = p.stdout + p.stderr
    check("source-review/unclosed-reference-warning", p.returncode == 0 and
          diagnostics.count(b"(Warning)") == 1 and b"unclosed" in diagnostics and
          b"(Error)" not in diagnostics and bool(text("review-unclosed.md")))
    (out / "review-literal.as").write_text(language + r'''
define ReviewLiteral(T: Type): Category == with {
    f: (x: T) -> T;
    ++: ~~~aldor
    ++: \aldor{notClosedInExample
    ++: ~~~
}
''')
    p = run("reference-review-literal", [compiler, "-Y.", "-Fmd", "review-literal.as"])
    check("source-review/unclosed-literal-protected", clean(p) and
          r"\aldor{notClosedInExample" in text("review-literal.md"))
    shared = out / "review-shared.md"
    original = "<!-- Generated Aldor documentation. -->\nPreserve this generated output.\n"
    shared.write_text(original)
    p = run("reference-review-shared", [compiler, "-Y.", "-Fmd=review-shared.md",
            "-Ftex=./review-shared.md", "review-literal.as"])
    diagnostics = p.stdout + p.stderr
    check("source-review/shared-output-refused", p.returncode != 0 and b"same file" in diagnostics)
    check("source-review/shared-output-preserved", text("review-shared.md") == original)
    alias_dir = out / "review-alias"; alias_dir.mkdir()
    aliases = [("absolute", str(shared)), ("parent", "review-alias/../review-shared.md")]
    for kind, create in (("symlink", lambda p: p.symlink_to(shared.name)),
                         ("hardlink", lambda p: os.link(shared, p))):
        alias = out / ("review-" + kind + ".md")
        try:
            create(alias)
            aliases.append((kind, alias.name))
        except (OSError, NotImplementedError) as error:
            check("source-review/shared-output-" + kind, None, str(error))
    for kind, alias in aliases:
        shared.write_text(original)
        p = run("reference-review-shared-" + kind, [compiler, "-Y.", "-Fmd=review-shared.md",
                "-Ftex=" + alias, "review-literal.as"])
        check("source-review/shared-output-" + kind, p.returncode != 0 and
              b"same file" in p.stdout + p.stderr and text("review-shared.md") == original)

    counts = {s: sum(r["status"] == s for r in results) for s in ("PASS", "FAIL", "SKIP")}
    report = dict(counts=counts, results=results, commands=commands,
                  compiler_sha256=hashlib.sha256(compiler.read_bytes()).hexdigest(), artifacts=str(out))
    (out / "results.json").write_text(json.dumps(report, indent=2) + "\n")
    print("Documentation: " + ", ".join(f"{k}={v}" for k, v in counts.items()) + "; artifacts=" + str(out), flush=True)
    return int(counts["FAIL"] != 0)


if __name__ == "__main__":
    raise SystemExit(main())
