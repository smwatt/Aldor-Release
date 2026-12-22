#!/usr/bin/env python3
# documentation-language.py: Focused documentary introducer/block
# regression, without a library world.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Focused documentary introducer/block regression, without a library world."""
import argparse
import hashlib
import html
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class PlainMarkup(HTMLParser):
    """Observe whether a renderer styles the flowing plain-prose sentinels."""
    def __init__(self):
        super().__init__(); self.stack = []; self.found = set(); self.reinterpreted = False

    def handle_starttag(self, tag, attrs):
        self.stack.append(tag)

    def handle_endtag(self, tag):
        if tag in self.stack:
            self.stack = self.stack[:len(self.stack) - 1 - self.stack[::-1].index(tag)]

    def handle_data(self, data):
        for marker, tag in (("PLAIN_STRONG", "strong"), ("PLAIN_EM", "em"), ("PLAIN_HEADING", "h1")):
            if marker in data:
                self.found.add(marker)
                self.reinterpreted |= tag in self.stack or "pre" in self.stack or "code" in self.stack


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("build_root", type=Path)
    parser.add_argument("source", type=Path, help="Distribution source directory")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--compiler", type=Path, help="Optional immutable compiler witness; build_root still supplies its environment")
    args = parser.parse_args()
    root, src = args.build_root.resolve(), args.source.resolve()
    if args.output:
        out = args.output.resolve(); out.mkdir(parents=True, exist_ok=False)
    else:
        base = root / "testout"; base.mkdir(exist_ok=True)
        out = Path(tempfile.mkdtemp(prefix="documentation-language-", dir=os.environ.get('ALDOR_GATE_SCRATCH', base)))
    # Keep the run stable while the development compiler is being relinked.
    private_bin = out / "bin"; private_bin.mkdir()
    compiler = private_bin / "aldor"
    compiler_source = (args.compiler or root / "bin/aldor").resolve()
    shutil.copy2(compiler_source, compiler)
    env = dict(os.environ, ALDORROOT=str(root), ALDORARGS="", ALDORTMP=str(out),
               INCPATH=str(root / "include"), LIBPATH=str(root / "lib"))
    results, commands = [], []

    def check(name, ok, detail=""):
        status = "SKIP" if ok is None else "PASS" if ok else "FAIL"
        results.append(dict(name=name, status=status, detail=detail))
        if status != "PASS": print(status + " " + name + (": " + detail if detail else ""), flush=True)

    def run(name, argv, folder=out):
        try:
            process = subprocess.run(list(map(str, argv)), cwd=folder, env=env,
                                     capture_output=True, timeout=120)
            code, stdout, stderr = process.returncode, process.stdout, process.stderr
        except subprocess.TimeoutExpired as error:
            code, stdout, stderr = 124, error.stdout or b"", error.stderr or b""
        (out / (name + ".stdout")).write_bytes(stdout)
        (out / (name + ".stderr")).write_bytes(stderr)
        commands.append(dict(name=name, argv=list(map(str, argv)), cwd=str(folder), exit=code))
        return code, (stdout + stderr).decode(errors="replace")

    def clean(code, diagnostics, warnings=0):
        return (code == 0 and diagnostics.count("(Warning)") == warnings
                and not any(s in diagnostics for s in ("(Error)", "(Fatal Error)", "Program fault")))

    def read(path):
        return path.read_text() if path.is_file() else ""

    def section(markdown, name, decode=True):
        # Both the earlier name heading + signature fence and the current
        # signature heading identify the same compiler-derived declaration.
        headings = list(re.finditer(r"(?m)^### ([^\n]+)\n", markdown))
        for index, heading in enumerate(headings):
            label = html.unescape(re.sub(r"<[^>]*>", "", heading.group(1)))
            if label == name or label.startswith(name + ":"):
                end = headings[index + 1].start() if index + 1 < len(headings) else len(markdown)
                value = markdown[heading.start():end]
                return html.unescape(value) if decode else value
        return ""

    def tex_prose(latex, name):
        heading = re.search(r"(?m)^\\subsubsection\*\{[^\n]*\b" + re.escape(name) + r"\b[^\n]*\}\n", latex)
        if not heading: return ""
        following = latex[heading.end():]
        end = re.search(r"(?m)^\\(?:subsubsection|paragraph)\*\{", following)
        value = following[:end.start()] if end else following
        # Only the old layout has a separate initial signature code group.
        # A code-formatted plain body remains detectable after this group.
        if value.lstrip().startswith(r"\par\begingroup"):
            value = value.partition("\\endgroup\\par\n")[2]
        return value

    # Same real Lang source/flags as the existing documentation acceptance.
    lang = src / "lib/axllib/src/lang.as"
    code, diag = run("bootstrap-language", [compiler, "-Mno-ALDOR_W_WillObsolete",
        "-I" + str(lang.parent), "-Fao=lang.ao", lang])
    check("bootstrap/actual-Lang-AO", clean(code, diag) and (out / "lang.ao").is_file())
    fixture = out / "documentation-language.as"
    shutil.copy2(src / "modernization/tests/documentation-language.as", fixture)
    (out / "documentation-language-header.as").write_text(
        "++++: HEADER_FILE_DESCRIPTION \\aldor{headerMustNotBeResolved}.\n")
    code, trace = run("language-fixture", [compiler, "-Y.", "-I.", "-MALDOR_R_DocReference",
        "-MALDOR_R_DocImport", "-Fmd", "-Ftex", fixture])
    md, tex = read(out / (fixture.stem + ".md")), read(out / (fixture.stem + ".tex"))
    check("fixture/two-formats-warning-only", clean(code, trace, 2) and bool(md) and bool(tex))
    top = md.partition("## <code>")[0]
    check("file/interpreted-and-mixed-level-continuation", "FILE_INTERPRETED $z$" in top and
          "<code>Enclosing</code>" in top and "FILE_CONTINUATION" in top)
    check("file/plain-first-controls-continuation", "FILE_PLAIN" in html.unescape(top) and
          r"\aldor{plainFileMissing}" in html.unescape(top) and
          r"\aldor{plainFileContinuationMissing}" in html.unescape(top))
    check("file/not-attached-to-category", "FILE_INTERPRETED" not in md.partition("## <code>")[2])
    check("file/included-header-description-does-not-leak", "HEADER_FILE_DESCRIPTION" not in md + tex and
          "headerMustNotBeResolved" not in trace)
    plain = section(md, "plain")
    raw_plain = section(md, "plain", decode=False)
    check("plain/no-reference-processing", r"\aldor{plainMissing}" in plain and
          r"\aldor{plainContinuationMissing}" in plain and "<code>plainMissing</code>" not in plain)
    check("plain/Markdown-escaping", "<&>" in plain and "$z$" in plain and
          "<&>" not in raw_plain and "$z$" not in raw_plain)
    plain_tex_body = tex_prose(tex, "plain")
    check("plain/TeX-escaping", r"\$z\$" in plain_tex_body and
          r"\textbackslash{}aldor\{plainMissing\}" in plain_tex_body and r"\_ \% \# \&" in plain_tex_body)
    check("plain/flowing-prose", "**literal**" in plain and "<pre>" not in plain and
          "PLAIN\\_BODY" in plain_tex_body and not any(s in plain_tex_body for s in
              (r"\ttfamily", r"\begingroup", r"\parbox", r"\verb")))
    pandoc = shutil.which("pandoc")
    for reader in ("commonmark", "gfm"):
        if not pandoc:
            check("plain/" + reader + "-keeps-blank-line-following-markup-literal", None, "optional Pandoc is unavailable")
            continue
        status, rendered = run("plain-render-" + reader,
            [pandoc, "-f", reader, "-t", "html", out / (fixture.stem + ".md")])
        observed = PlainMarkup(); observed.feed(rendered)
        check("plain/" + reader + "-keeps-blank-line-following-markup-literal", status == 0 and
              len(observed.found) == 3 and not observed.reinterpreted)
    interpreted = section(md, "interpreted")
    check("interpreted/post-first-mixed-level-attachment", all(s in interpreted for s in
          ("INTERPRETED_BODY", "INTERPRETED_CONTINUATION", "QUALIFIED", "DESIGNATED")) and
          "INTERPRETED_CONTINUATION" not in section(md, "interpretedAfter") and
          "INTERPRETED_CONTINUATION" not in top)
    check("interpreted/named-interface-from-compiler", "interpreted: (arg: T) -> (left: T, right: T)" in
          re.sub(r"<[^>]*>", "", interpreted))
    for name in ("arg", "left", "right"):
        check("resolution/named-" + name, "Documentary explicit reference `" + name + "': " + name + ": T [" in trace)
    check("resolution/enclosing-and-imported", "reference `Enclosing': Enclosing: Type [SYME_LexConst;" in trace and
          "reference `imported': imported: Type [SYME_Import;" in trace and
          "reference `imported$ReferenceSource': imported: Type [SYME_Import;" in trace)
    check("resolution/ordinary-overload-designation", all(s in trace for s in
          ("reference `g @ (T -> T)': g: (x: T) -> T [SYME_Export;",
           "reference `g @ ((T, T) -> T)': g: (T, T) -> T [SYME_Export;")))
    check("resolution/only-interpreted-failures-warn", trace.count("(Warning)") == 2 and
          "missingInterpreted" in trace and "2 possible types" in trace and
          not any("reference `" + name in trace for name in
                  ("plainMissing", "plainContinuationMissing", "plainFileMissing", "plainForwardMissing",
                   "plainPostMissing", "splitPlainMissing", "macroPlainMissing", "notInScope", "z")))
    opaque = r"$\DocOpaque{\int_0^1 z\,dz}{\alpha}$"
    check("interpreted/arbitrary-math-is-opaque", opaque in md and opaque in tex)
    check("interpreted/literal-examples-protected", "missingInExample" in interpreted and
          "unclosedInExample" in interpreted and "reference `missingInExample" not in trace and
          "unclosedInExample" not in trace)
    for name, tokens in (("plainForward", ("PLAIN_FORWARD", "PLAIN_FORWARD_CONTINUATION")),
                         ("interpretedForward", ("INTERPRETED_FORWARD", "INTERPRETED_FORWARD_CONTINUATION")),
                         ("plainPost", ("PLAIN_POST", "PLAIN_POST_CONTINUATION"))):
        check("block/first-attachment-" + name, all(token in section(md, name) for token in tokens))
    check("block/plain-first-interpretation", r"\aldor{plainForwardMissing}" in section(md, "plainForward") and
          r"\aldor{plainPostMissing}" in section(md, "plainPost") and
          "PLAIN_POST_CONTINUATION" not in section(md, "plainPostAfter"))
    check("block/interpreted-first-interpretation", "<code>T</code>" in section(md, "interpretedForward"))
    split = section(md, "splitParts")
    check("parts/post-then-pre-preserves-modes", r"\aldor{splitPlainMissing}" in split and
          "<code>T</code>" in split and split.find("SPLIT_PLAIN") < split.find("SPLIT_INTERPRETED"))
    for kind, prefix in (("blank", "BLANK"), ("ordinary", "ORDINARY"), ("code", "CODE")):
        previous, following = section(md, kind + "Previous"), section(md, kind + "Next")
        check("block/physical-" + kind + "-break", prefix + "_PREVIOUS" in previous and
              prefix + "_NEXT" in following and prefix + "_NEXT" not in previous and prefix + "_PREVIOUS" not in following)
    macro = section(md, "macroExpanded")
    check("parts/macro-copy-keeps-interpretation", "MACRO_PLAIN" in macro and
          r"\aldor{macroPlainMissing}" in macro and "MACRO_INTERPRETED" in macro and "<code>T</code>" in macro)

    language = '#library LangLib "lang.ao"\nimport from LangLib;\n'
    # These two layouts specifically exercise the formerly failing outdented
    # piled post-comment and the corresponding indented forward comment.
    for layout in ("braced", "piled"):
        if layout == "braced":
            source = language + '''
                    +++: LAYOUT_CATEGORY
define Layout(T:Type): Category == with {
    a: T -> T;
++: LAYOUT_A

                              +++: LAYOUT_B
    b: T -> T;
}
'''
        else:
            source = "#pile\n" + language + '''
                    +++: LAYOUT_CATEGORY
define Layout(T:Type): Category == with
    a: T -> T
++: LAYOUT_A

                              +++: LAYOUT_B
    b: T -> T
'''
        path = out / (layout + ".as"); path.write_text(source)
        code, diagnostics = run("layout-" + layout, [compiler, "-Y.", "-Fmd", "-Ftex", path])
        document = read(out / (layout + ".md"))
        check("indentation/" + layout + "-compiles", clean(code, diagnostics) and bool(document))
        check("indentation/" + layout + "-preserves-a-b-attachment", "LAYOUT_A" in section(document, "a") and
              "LAYOUT_B" in section(document, "b") and "LAYOUT_B" not in section(document, "a") and
              "LAYOUT_A" not in section(document, "b"))

    only = out / "file-only.as"
    only.write_text("++++: ONLY_FILE $z$.\n++ ONLY_FILE_CONTINUATION.\n\n++++ ONLY_PLAIN $x$.\n")
    code, diagnostics = run("file-only", [compiler, "-Fmd", "-Ftex", only])
    only_document = read(out / "file-only.md")
    check("file/documentary-only-source", clean(code, diagnostics) and "ONLY_FILE $z$" in only_document and
          "ONLY_FILE_CONTINUATION" in only_document and "ONLY_PLAIN $x$" in html.unescape(only_document) and
          "$x$" not in only_document)
    header = out / "file-site-header.as"
    header.write_text(language + "HeaderTop: Type == with;\n")
    location = out / "file-location.as"
    location.write_text('#include "file-site-header.as"\n++++: FILE_SITE \\aldor{missingFileSite}.\n')
    code, diagnostics = run("file-location", [compiler, "-Y.", "-I.", "-Fmd", location])
    check("file/warning-uses-own-source-after-include", clean(code, diagnostics, 1) and
          '"' + str(location) + '", line 2:' in diagnostics and str(header) not in diagnostics and
          "Cannot resolve documentary reference `missingFileSite'" in diagnostics)
    separated = out / "file-code-break.as"
    separated.write_text(language + '++++ FIRST_FILE_PLAIN $z$.\n' +
        'define ReviewFileBreakOwner: Category == with; ++++: SECOND_FILE_INTERPRETED \\aldor{missingSecond}.\n')
    code, diagnostics = run("file-code-break", [compiler, "-Y.", "-Fmd", separated])
    document = read(out / "file-code-break.md")
    check("file/code-between-collected-lines-starts-new-part", clean(code, diagnostics, 1) and
          "Cannot resolve documentary reference `missingSecond'" in diagnostics and
          "FIRST_FILE_PLAIN $z$" in html.unescape(document) and "$z$" not in document and
          "<code>missingSecond</code>" in document)
    # Four-plus blocks are separate items in the current declaration list.
    # The same view must survive object-only generation in both formats.
    groups = out / "regions.as"
    groups.write_text(r"""++++: IntroductoryText
#library LangLib "lang.ao"
import from LangLib;

define InitialCategory: Category == with;

++++: OuterSection
define OuterOwner(T: Type): Category == with {
    ++++: FirstSection \aldor{T}
    firstValue: T;
    secondValue: T;

    ++++: NextSection
    nestedMap: (U: Type) -> with {
        ++++: DeepSection \aldor{U} and \aldor{T}
        beforeValue: (%, U) -> T;
        ++++: AnotherSection
        afterValue: U;
    };
    resumedValue: T;
}
define OuterSibling: Category == with;

++++: FinalSection
FinalDomain: with {
    ++++: DomainSection
    exportedValue: Type;
} == add {
    ++++: PrivateSection
    exportedValue: Type == Type;
}
""")
    code, trace = run("regions", [compiler, "-Y.", "-Fao", "-Fmd", "-Ftex", groups])
    check("regions/source-and-scope", clean(code, trace), trace[:1000])
    groups.unlink()
    code, trace = run("regions-object", [compiler, "-Y.", "-Fmd=recovered.md",
                                       "-Ftex=recovered.tex", "regions.ao"])
    check("regions/object", clean(code, trace), trace[:1000])
    markers = ["IntroductoryText", "InitialCategory", "OuterSection", "OuterOwner",
               "FirstSection", "firstValue", "secondValue", "NextSection",
               "nestedMap", "DeepSection", "beforeValue", "AnotherSection",
               "afterValue", "resumedValue", "OuterSibling", "FinalSection",
               "FinalDomain", "DomainSection", "exportedValue"]
    def ordered(text, tokens):
        positions = [text.find(t) for t in tokens]
        return all(i >= 0 for i in positions) and positions == sorted(positions)
    for ext in ("md", "tex"):
        text = read(out / ("regions." + ext))
        check("regions/ordered-" + ext, ordered(text, markers))
        check("regions/once-" + ext, all(text.count(t) == 1 for t in markers if t.endswith("Section")))
        check("regions/no-private-leak-" + ext, "PrivateSection" not in text)
        check("regions/recovered-" + ext, bool(text) and text == read(out / ("recovered." + ext)))
    deep = next((line for line in read(out / "regions.md").splitlines() if "DeepSection" in line), "")
    links = re.findall(r'href="#(aldor-\d+)"><code>([TU])</code>', deep)
    check("regions/nested-binder-links", [v for _, v in links] == ["U", "T"]
          and len({target for target, _ in links}) == 2)
    pile = out / "pile-regions.as"
    pile.write_text("#pile\n" + language + """
define PiledOwner(T: Type): Category == with
    ++++: PileFirst
    oneValue: T
    ++++: PileSecond
    twoValue: T
PiledDomain: with
    ++++: PileExport
    nameValue: Type
  == add
    ++++: PilePrivate
    nameValue: Type == Type
++++: AtFileLevel
define PiledSibling: Category == with
""")
    code, trace = run("pile-regions", [compiler, "-Y.", "-Fmd", pile])
    check("regions/pile", clean(code, trace) and ordered(read(out / "pile-regions.md"),
          ["PiledOwner", "PileFirst", "oneValue", "PileSecond", "twoValue",
           "PiledDomain", "PileExport", "nameValue", "AtFileLevel", "PiledSibling"]), trace[:850])
    check("regions/pile-no-private-leak", "PilePrivate" not in read(out / "pile-regions.md"))

    for level in (0, 3):
        folders = []
        for docs in (False, True):
            folder = out / ("Q" + str(level) + ("-docs" if docs else "-ordinary")); folder.mkdir(); folders.append(folder)
            code, diagnostics = run("identity-Q" + str(level) + "-" + str(docs),
                [compiler, "-Y" + str(out), "-I" + str(out), "-Q" + str(level), "-Ffm", "-Fc", "-Fao",
                 *(["-Fmd", "-Ftex"] if docs else []), fixture], folder)
            check("identity/Q" + str(level) + "/compile-" + str(docs), clean(code, diagnostics, 2 if docs else 0))
        for suffix in ("fm", "c", "ao"):
            before, after = (p / (fixture.stem + "." + suffix) for p in folders)
            check("identity/Q" + str(level) + "/" + suffix, before.is_file() and after.is_file() and before.read_bytes() == after.read_bytes())

    counts = {key: sum(r["status"] == key for r in results) for key in ("PASS", "FAIL", "SKIP")}
    report = dict(counts=counts, results=results, commands=commands, artifacts=str(out),
                  compiler_source=str(compiler_source), compiler_sha256=digest(compiler),
                  fixture_sha256=digest(fixture), language_source=str(lang), language_sha256=digest(lang),
                  environment={key: env[key] for key in ("ALDORROOT", "ALDORARGS", "ALDORTMP", "INCPATH", "LIBPATH")})
    (out / "results.json").write_text(json.dumps(report, indent=2) + "\n")
    print("Documentation language: " + ", ".join(f"{key}={value}" for key, value in counts.items()) + "; artifacts=" + str(out), flush=True)
    return int(bool(counts["FAIL"]))


if __name__ == "__main__":
    raise SystemExit(main())
