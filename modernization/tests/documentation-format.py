#!/usr/bin/env python3
# documentation-format.py: Focused semantic presentation and available
# cross-file destination witnesses.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Focused semantic presentation and available cross-file destination witnesses."""
import argparse
import hashlib
import html
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import re
import shutil
import shlex
import signal
import subprocess
import sys
import tempfile
try:
    import resource
except ImportError:
    resource = None


class Page(HTMLParser):
    def __init__(self):
        super().__init__(); self.headings = []; self.links = []; self.codes = []
        self.heading = None; self.link = None; self.code = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if re.fullmatch(r"h[1-6]", tag): self.heading = dict(level=int(tag[1]), text="", anchors=[], body="")
        if tag == "code": self.code = ""
        if self.heading is not None and "id" in attrs: self.heading["anchors"].append(attrs["id"])
        if tag == "a" and "href" in attrs:
            self.link = dict(uri=attrs["href"], text="", in_heading=self.heading is not None,
                             section=self.heading if self.heading is not None else self.headings[-1] if self.headings else None)

    def handle_endtag(self, tag):
        if tag == "code" and self.code is not None:
            self.codes.append(" ".join(self.code.split())); self.code = None
        if self.heading is not None and re.fullmatch(r"h[1-6]", tag):
            self.heading["text"] = " ".join(self.heading["text"].split())
            self.headings.append(self.heading); self.heading = None
        if tag == "a" and self.link is not None:
            self.link["text"] = " ".join(self.link["text"].split())
            self.links.append(self.link); self.link = None

    def handle_data(self, data):
        if self.heading is not None: self.heading["text"] += data
        elif self.headings: self.headings[-1]["body"] += data
        if self.link is not None: self.link["text"] += data
        if self.code is not None: self.code += data

    def heading_for(self, uri):
        anchor = uri.partition("#")[2]
        return next((h for h in self.headings if anchor in h["anchors"]), None)


def typesetting_warning(log):
    # TeX can split a warning's word at its fixed transcript line width.
    forms = (log, log.replace("\n", ""), " ".join(log.split()))
    markers = ("Missing character", "Overfull", "Undefined control sequence",
               "has been referenced but does not exist", "unreferenced destination",
               "duplicate destination", "destination with the same identifier")
    return any(marker in form for marker in markers for form in forms)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("build_root", type=Path)
    parser.add_argument("source", type=Path, help="Distribution source directory")
    parser.add_argument("--compiler", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--local-only", action="store_true", help="Run local rendering while cross-file support is unavailable")
    args = parser.parse_args()
    root, source = args.build_root.resolve(), args.source.resolve()
    runner_hash = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    if args.output:
        out = args.output.resolve(); out.mkdir(parents=True, exist_ok=False)
    else:
        (root / "testout").mkdir(exist_ok=True)
        scratch = os.environ.get('ALDOR_GATE_SCRATCH', root / "testout")
        out = Path(tempfile.mkdtemp(prefix="documentation-format-", dir=scratch))
    (out / "bin").mkdir()
    compiler = out / "bin/aldor"
    shutil.copy2((args.compiler or root / "bin/aldor").resolve(), compiler)
    env = dict(os.environ, ALDORROOT=str(root), ALDORARGS="", ALDORTMP=str(out),
               INCPATH=str(root / "include"), LIBPATH=str(root / "lib"))
    results, commands, fixture_hashes, actual_library_inputs = [], [], {}, {}

    def check(name, ok, detail=""):
        status = "SKIP" if ok is None else "PASS" if ok else "FAIL"
        results.append(dict(name=name, status=status, detail=detail))
        if status != "PASS": print(status + " " + name + (": " + detail if detail else ""), flush=True)

    def run(name, argv, work=out, *, extra_env=None, file_limit=None):
        def limit_output():
            resource.setrlimit(resource.RLIMIT_FSIZE, (file_limit, file_limit))
        try:
            process = subprocess.run(list(map(str, argv)), cwd=work, env=dict(env, **(extra_env or {})),
                                     capture_output=True, timeout=120,
                                     preexec_fn=limit_output if file_limit is not None else None)
            code, stdout, stderr = process.returncode, process.stdout, process.stderr
        except subprocess.TimeoutExpired as error:
            code, stdout, stderr = 124, error.stdout or b"", error.stderr or b""
        (out / (name + ".stdout")).write_bytes(stdout)
        (out / (name + ".stderr")).write_bytes(stderr)
        command = dict(name=name, argv=list(map(str, argv)), cwd=str(work), exit=code)
        if extra_env: command["environment"] = extra_env
        if file_limit is not None: command["file_limit_bytes"] = file_limit
        commands.append(command)
        return code, (stdout + stderr).decode(errors="replace")

    def clean(code, diagnostics):
        return code == 0 and not any(x in diagnostics for x in ("(Warning)", "(Error)", "(Fatal Error)", "Program fault"))

    def read(name):
        path = out / name
        return path.read_text() if path.is_file() else ""

    language = source / "lib/axllib/src/lang.as"
    code, diag = run("language", [compiler, "-Mno-ALDOR_W_WillObsolete", "-I" + str(language.parent),
                                  "-Fao=lang.ao", language])
    check("prerequisites/actual-language", clean(code, diag) and (out / "lang.ao").is_file())
    fixtures = source / "modernization/tests"
    for fixture, local in (("documentation-format", "format"),
                           ("documentation-format-producer", "producer"),
                           ("documentation-format-consumer", "consumer"),
                           ("documentation-format-absence", "absence")):
        shutil.copy2(fixtures / (fixture + ".as"), out / (local + ".as"))
        fixture_hashes[fixture + ".as"] = hashlib.sha256((out / (local + ".as")).read_bytes()).hexdigest()
    code, diag = run("format", [compiler, "-Y.", "-MALDOR_R_DocReference", "-Fmd", "-Ftex", "format.as"])
    check("format/ordinary-compiler-clean", clean(code, diag))
    md, tex = read("format.md"), read("format.tex")
    visible = html.unescape(re.sub(r"<[^>]*>", "", md))
    check("format/both-products", bool(md) and bool(tex))
    check("format/signatures-are-headings", bool(re.search(r"^### .*<code>", md, re.M)) and
          "~~~aldor\ng: T -> T\n~~~" not in md)
    signature_headings = re.findall(r"^#{2,6} <code>.*$", md, re.M)
    check("format/signature-heading-on-one-physical-line", bool(signature_headings) and
          all(line.endswith("</code>") for line in signature_headings))
    check("format/named-results-and-anonymous-slots", "left:" in visible and "right:" in visible and
          "anonymous: (T, T) -> T" in visible)
    check("format/math-macro-arguments-opaque", r"$\DocOpaque{argument}{left}$" in md and
          r"$\DocOpaque{argument}{left}$" in tex)
    check("format/unicode-math-opaque", "$∀ α∈T,\\ α≤α$" in md and "$∀ α∈T,\\ α≤α$" in tex)
    check("format/literal-example-protected", "LITERAL_EXAMPLE" in md and "missingIn" not in diag and
          "unclosedInLiteral" not in diag and "missing`" not in diag)
    check("format/inline-literals-protected", all(name not in diag for name in
          ("missingInline", "missingMulti", "missingTriple", "missingAcross")) and
          r"\textbackslash{}aldor\{missingInline\}\ \$" in tex)
    check("format/compact-conditions", "Requires:" in tex and "Available when:\n" not in tex)
    check("format/substantive-conditional-requirement", "required:" in visible)
    check("format/paragraph-alignment-scoped", "\\begingroup\\parindent=0pt" in tex and "\\par\\endgroup" in tex)
    check("format/raw-macro-not-nested-in-link-argument", r"\hyperlink{" not in tex and r"\href{" not in tex)

    pandoc = shutil.which("pandoc")
    parsed = {}
    def parse(name, reader="commonmark"):
        if not pandoc: return None
        code, diag = run(name + "-" + reader, [pandoc, "-f", reader, "-t", "html", name + ".md", "-o", name + "-" + reader + ".html"])
        check("Markdown/" + name + "/" + reader, code == 0, diag if code else "")
        page = Page(); page.feed(read(name + "-" + reader + ".html")); parsed[(name, reader)] = page
        return page

    page = parse("format")
    if page:
        wrapped = [h for h in page.headings if h["text"].startswith("conditionalDomain:")]
        check("format/CommonMark/complete-conditional-signature", len(wrapped) == 1 and
              "if (U has" in wrapped[0]["text"] and "then DocumentationFormat(U)) with )" in wrapped[0]["text"])
        for literal in (r"\aldor{missingInline} $", r"\aldor{missingMulti} ` $",
                        r"\aldor{missingTriple} $", r"\aldor{missingAcross} $ unmatched"):
            check("format/CommonMark/literal/" + literal, literal in page.codes)
        check("format/hierarchy", any(h["level"] == 2 and h["text"].startswith("DocumentationFormat:") for h in page.headings) and
              any(h["level"] == 4 and h["text"].startswith("operation:") for h in page.headings))
        check("format/with-body-elision", sum(h["text"].startswith("operation:") for h in page.headings) == 1 and
              all("operation:" not in h["text"] for h in page.headings if h["text"].startswith("nested:")))
        for label, signature in (("g @ (T -> T)", "g: T -> T"), ("g @ ((T,T) -> T)", "g: (T, T) -> T")):
            matching = [link for link in page.links if link["text"] == label]
            check("format/selected-overload/" + signature, bool(matching) and
                  all(page.heading_for(link["uri"]) and page.heading_for(link["uri"])["text"] == signature for link in matching))
        for label in ("argument", "left", "right"):
            matching = [link for link in page.links if link["text"] == label]
            check("format/binder-target/" + label, bool(matching) and
                  all(page.heading_for(link["uri"]) and page.heading_for(link["uri"])["text"].startswith("named:") for link in matching))
        for label in ("_∀", "_if", "a__b", "_`tick_`"):
            matching = [link for link in page.links if link["text"] == label]
            check("format/escaped-target/" + label, bool(matching) and
                  all(page.heading_for(link["uri"]) and page.heading_for(link["uri"])["text"] == label + ": T" for link in matching))
        matching = [link for link in page.links if link["text"] == "_*_+ @ ((T,T,T) -> T)"]
        check("format/fused-operator-render-and-target", bool(matching) and all(page.heading_for(link["uri"]) and
              page.heading_for(link["uri"])["text"] == "_*_+: (T, T, T) -> T" for link in matching))
        for owner in ("sameFirst", "sameSecond"):
            for label in ("sharedArgument", "sharedResult", "T"):
                matching = [link for link in page.links if not link["in_heading"] and link["section"] and
                            link["section"]["text"].startswith(owner + ":") and link["text"] == label]
                expected = "DocumentationFormat:" if label == "T" else owner + ":"
                check("format/contextual-binder/" + owner + "/" + label, bool(matching) and all(
                      page.heading_for(link["uri"]) and page.heading_for(link["uri"])["text"].startswith(expected)
                      for link in matching))
        for owner, label, expected in (("operation", "U", "nested:"), ("operation", "T", "DocumentationFormat:"),
                                       ("operation", "%", "nested:"), ("conditional", "T", "DocumentationFormat:"),
                                       ("conditional", "value", "conditional:")):
            matching = [link for link in page.links if link["section"] and
                        link["section"]["text"].startswith(owner + ":") and link["text"] == label]
            check("format/enclosing-or-conditional/" + owner + "/" + label, bool(matching) and all(
                  page.heading_for(link["uri"]) and page.heading_for(link["uri"])["text"].startswith(expected)
                  for link in matching))
        check("format/no-fabricated-lexical-default-target", not any(link["text"] == "Enclosing" for link in page.links))
        one = next((h for h in page.headings if h["text"].startswith("groupOne:")), {})
        two = next((h for h in page.headings if h["text"].startswith("groupTwo:")), {})
        check("format/group-attachment", "GROUPED_DESCRIPTION" in one.get("body", "") and "GROUPED_DESCRIPTION" not in two.get("body", ""))
        check("format/math-prose-links", r"$\DocOpaque{argument}{left}$" in md and
              any(link["text"] == "argument" and link["uri"].startswith("#") for link in page.links))
    else: check("Markdown/actual-renderer", None, "pandoc is unavailable")
    gfm = parse("format", "gfm")
    if gfm:
        wrapped = [h for h in gfm.headings if h["text"].startswith("conditionalDomain:")]
        check("format/GFM/complete-conditional-signature", len(wrapped) == 1 and
              "if (U has" in wrapped[0]["text"] and "then DocumentationFormat(U)) with )" in wrapped[0]["text"])
        check("format/GFM/inline-literals", all(literal in gfm.codes for literal in
              (r"\aldor{missingInline} $", r"\aldor{missingMulti} ` $", r"\aldor{missingTriple} $",
               r"\aldor{missingAcross} $ unmatched")))
        for label, signature in (("_*_+ @ ((T,T,T) -> T)", "_*_+: (T, T, T) -> T"),
                                 ("_`tick_`", "_`tick_`: T")):
            matching = [link for link in gfm.links if link["text"] == label]
            check("format/gfm-literal-code-label/" + signature, bool(matching) and all(
                  gfm.heading_for(link["uri"]) and gfm.heading_for(link["uri"])["text"] == signature
                  for link in matching))

    # Canonical signatures can share binder Symes. The displayed declaration
    # hierarchy already identifies these names; mathematical prose must not add
    # repetitive References paragraphs for parameters and named results.
    (out / "companions.as").write_text('#library LangLib "lang.ao"\nimport from LangLib;\n' + r'''
define CompanionReview(T:Type): Category == with {
    related: (T,T) -> T;
    choose: T -> T;
    choose: (T,T) -> T;
    named: (argument:T) -> (left:T, right:T);
    ++: LOCAL_BINDERS ${argument}$, ${left}$, ${right}$ and $T$.
    ++ Direct prose still links \aldor{argument}.
    mixed: (argument:T) -> T;
    ++: MIXED_REFERENCES ${argument}$ uses ${related}$ and $\aldor{choose @ (T -> T)}$.
}
''')
    code, diag = run("companions", [compiler, "-Y.", "-MALDOR_R_DocReference", "-Fmd", "-Ftex", "companions.as"])
    check("format/companion-meanings-clean", clean(code, diag) and all(
          "reference `" + name + "':" in diag for name in ("argument", "left", "right", "T", "related", "choose @ (T -> T)")))
    companion_md, companion_tex = read("companions.md"), read("companions.tex")
    local_md = companion_md.partition("LOCAL_BINDERS")[2].partition("\n### ")[0]
    local_tex = companion_tex.partition(r"LOCAL\_BINDERS")[2].partition(r"\subsubsection*")[0]
    check("format/no-redundant-binder-companions", bool(local_md) and bool(local_tex) and
          "References:" not in local_md and "References:" not in local_tex)
    check("format/companion-math-opaque", all(fragment in companion_md and fragment in companion_tex for fragment in
          ("${argument}$, ${left}$, ${right}$ and $T$", r"${argument}$ uses ${related}$ and $\aldor{choose @ (T -> T)}$")))
    companion_page = parse("companions")
    if companion_page:
        check("format/prose-binder-link-retained", any(link["text"] == "argument" and link["section"] and
              link["section"]["text"].startswith("named:") and companion_page.heading_for(link["uri"]) and
              companion_page.heading_for(link["uri"])["text"].startswith("named:") for link in companion_page.links))
        mixed = [link for link in companion_page.links if link["section"] and link["section"]["text"].startswith("mixed:")]
        check("format/mixed-binder-companion-omitted", bool(mixed) and not any(link["text"] == "argument" for link in mixed))
        for label, target in (("related", "related: (T, T) -> T"), ("choose @ (T -> T)", "choose: T -> T")):
            matching = [link for link in mixed if link["text"] == label]
            check("format/substantive-math-companion/" + label, bool(matching) and all(
                  companion_page.heading_for(link["uri"]) and companion_page.heading_for(link["uri"])["text"] == target
                  for link in matching))

    # The accepted stream pilot uses a literal ellipsis; prime-table notation
    # needs the actual blackboard F already written as \mathbbm{F}_p in Algebra.
    # Keep both mathematical payloads opaque while exercising real PDF glyphs.
    (out / "unicode-symbols.as").write_text('#library LangLib "lang.ao"\nimport from LangLib;\n' + r'''
define UnicodeSymbols: Category == with {
    field: Type;
    ++: Prime-field notation $𝔽_p$ and integer notation $ℤ$.
    orbit: Type;
    ++: Creates the stream $[t,f(t),f^2(t),…]$.
    compose: Type;
    ++: Composition $f ∘ g$ and bounds $a ⊓ b$, $a ⊔ b$.
    compare: Type;
    ++: Relations $a ⊏ b$, $a ⊑ b$, $a ⊐ b$, $a ⊒ b$.
    backslashes: Type;
    ++: $a \\ b$ and $a\\b\\c$.
    ++: A column $\begin{matrix}a\\b\end{matrix}$.
    circles: Type;
    ++: $a ⊕ b$, $a ⊖ b$, $a ⊗ b$, $a ⊘ b$ and $a ⊙ b$.
    turnstiles: Type;
    ++: $p ⊢ q$, $p ⊣ q$, $p ⊨ q$, $p ⫤ q$, $p ⟚ q$ and $p ⟛ q$.
    ++: $p \vdash q$, $p \dashv q$, $p \vDash q$, $p \Dashv q$,
    ++: $p \vDashv q$ and $p \vdashv q$.
    delimit: Type;
    ++: A triple $⦇P⦈ C ⦇Q⦈$, a denotation $⟦C⟧$ and $⦃x⦄$.
    bounds: Type;
    ++: The bounds $⌊x⌋$, $⌈x⌉$ and a mean $⟨x⟩$.
}
''')
    code, diag = run("unicode-symbols", [compiler, "-Y.", "-Fmd", "-Ftex", "unicode-symbols.as"])
    check("format/actual-mathematical-symbols-clean", clean(code, diag))
    symbol_md, symbol_tex = read("unicode-symbols.md"), read("unicode-symbols.tex")
    check("format/actual-mathematical-symbols-opaque", all(fragment in symbol_md and fragment in symbol_tex
          for fragment in ("$𝔽_p$", "$ℤ$", "$[t,f(t),f^2(t),…]$", "$f ∘ g$", "$a ⊓ b$", "$a ⊔ b$",
                           "$a ⊏ b$", "$a ⊑ b$", "$a ⊐ b$", "$a ⊒ b$", "$⦇P⦈ C ⦇Q⦈$", "$⟦C⟧$",
                           "$⦃x⦄$", "$⌊x⌋$", "$⌈x⌉$", "$⟨x⟩$")))
    def math_mapping(glyph):
        return r"\aldorDocMathCharacter{%04X}" % ord(glyph)
    check("format/operator-mappings", all(math_mapping(glyph) + "{\\" + macro + "}" in symbol_tex
          for glyph, macro in zip("∘⊏⊐⊑⊒⊓⊔", ("circ", "sqsubset", "sqsupset", "sqsubseteq",
                                                   "sqsupseteq", "sqcap", "sqcup"))))
    double_backslash = r"\mathbin{\backslash\backslash}"
    check("format/double-backslash-and-matrix", all(
        "$a " + double_backslash + " b$" in text and
        "$a" + double_backslash + "b" + double_backslash + "c$" in text and
        r"$\begin{matrix}a\\b\end{matrix}$" in text for text in (symbol_md, symbol_tex)))
    circled = dict(zip("⊕⊖⊗⊘⊙", ("oplus", "ominus", "otimes", "oslash", "odot")))
    turnstiles = dict(zip("⊢⊣⊨⫤⟚⟛", ("vdash", "dashv", "vDash", "Dashv", "vDashv", "vdashv")))
    check("format/circled-and-turnstile-mappings", all(
        symbol_tex.count(math_mapping(glyph) + "{\\" + macro + "}") == 1
        for glyph, macro in {**circled, **turnstiles}.items()))
    check("format/circled-and-turnstile-formulas", all(
        all("$a " + g + " b$" in text for g in circled) and
        all("$p " + g + " q$" in text and "$p \\" + m + " q$" in text for g, m in turnstiles.items())
        for text in (symbol_md, symbol_tex)))
    check("format/paired-punctuation", all(math_mapping(glyph) in symbol_tex for glyph in "⦇⦈⟦⟧⦃⦄⌈⌉⌊⌋⟨⟩"))
    check("format/no-guillemet-mappings", all(math_mapping(glyph) not in symbol_tex for glyph in "«»"))
    check("format/quantifier-mappings", math_mapping("∃") in symbol_tex and math_mapping("∄") not in symbol_tex)

    # Ordinary TeX permits nested mathematics in a macro's text argument. Its
    # inner dollars must not expose fraction/subscript syntax to prose escaping.
    nested_math = (r"$\text{a quotient $\frac{x_1}{x_2}$ is defined}$",
                   r"$$\boxed{\text{the ratio $\frac{a}{b}$ exists}}$$",
                   "$\\{x\\} + {\\aldor{item}} % ignored } $\n + {y}$")
    (out / "nested-math.as").write_text('#library LangLib "lang.ao"\nimport from LangLib;\n' + r'''
define NestedMath: Category == with {
    item: Type;
    ++: $\text{a quotient $\frac{x_1}{x_2}$ is defined}$
    ++ $$\boxed{\text{the ratio $\frac{a}{b}$ exists}}$$
    ++ $\{x\} + {\aldor{item}} % ignored } $
    ++ + {y}$
    ++ Literal `$ { $\aldor{missingLit}` stays literal.
}
''')
    code, diag = run("nested-math", [compiler, "-Y.", "-Fmd", "-Ftex", "nested-math.as"])
    check("format/nested-text-mathematics-clean", clean(code, diag) and "missingLit" not in diag)
    for extension in ("md", "tex"):
        check("format/nested-text-mathematics-opaque/" + extension,
              all(fragment in read("nested-math." + extension) for fragment in nested_math))

    # Machine's long undocumented interface must paginate, not become one giant
    # heading-only vertical box. The plain paragraphs reproduce actual parser /
    # polynomial prose that needs ordinary TeX paragraph stretch, not rewriting.
    parser_prose = ("Sets the precedence of op to n and returns the new parser. op must be one of\n"
                    "PARSER__PLUS, PARSER__MINUS, PARSER__TIMES, PARSER__DIVIDE or PARSER__POWER.")
    derivative_prose = ("`differentiate(p, lv, ln)' returns `p' if `lv' or `ln'\n"
                        "are empty otherwise returns\n"
                        "`differentiate(differentiate(p,lv.1,ln.1),rest lv, rest ln)'.")
    layout_source = '#library LangLib "lang.ao"\nimport from LangLib;\ndefine LongUndocumented(T:Type): Category == with {\n'
    layout_source += "".join("entry%03d: T;\n" % number for number in range(120)) + "}\n"
    layout_source += "define PlainParagraphs: Category == with {\nparser: Type;\n"
    layout_source += "".join("++ " + line + "\n" for line in parser_prose.splitlines())
    layout_source += "derivative: Type;\n" + "".join("++ " + line + "\n" for line in derivative_prose.splitlines())
    layout_source += "stretch: Type;\n++: $\\DocStretchProbe$\n}\n"
    (out / "layout.as").write_text(layout_source)
    code, diag = run("layout", [compiler, "-Y.", "-Fmd", "-Ftex", "layout.as"])
    check("layout/compiler-clean", clean(code, diag))
    layout_page = parse("layout")
    if layout_page:
        check("layout/all-undocumented-signatures-present", all(any(
              heading["text"] == "entry%03d: T" % number for heading in layout_page.headings) for number in range(120)))
        for name, prose in (("parser", parser_prose), ("derivative", derivative_prose)):
            heading = next((heading for heading in layout_page.headings if heading["text"] == name + ": Type"), None)
            check("layout/author-plain-prose-preserved/" + name, bool(heading) and
                  " ".join(heading["body"].split()) == " ".join(prose.split()))

    # Refuse documentary aliases before any executable product is opened. Use
    # actual generated products, with a retained trailer proving no rewrite.
    collision_source = '#library LangLib "lang.ao"\nimport from LangLib;\ndefine CollisionReview: Category == with { item: Type; }\n'
    (out / "collision-program.as").write_text(collision_source)
    code, diag = run("collision-products", [compiler, "-Y.", "-Fc=collision-original.c", "-Fao=collision-original.ao", "collision-program.as"])
    collision_ready = clean(code, diag) and all((out / ("collision-original." + suffix)).is_file() for suffix in ("c", "ao"))
    check("output-collision/actual-products-control", collision_ready)
    if collision_ready:
        for documentation, product, alias in (("md", "c", "direct"), ("md", "c", "absolute"),
                ("md", "c", "dotdot"), ("md", "c", "symlink"), ("tex", "ao", "direct"),
                ("tex", "ao", "hardlink"), ("md", "source", "direct"), ("tex", "source", "symlink"),
                ("md", "tex", "direct"), ("md", "tex", "dotdot")):
            stem = "output-collision-" + documentation + "-" + product + "-" + alias
            directory = out / stem; directory.mkdir()
            src = directory / "program.as"; src.write_text(collision_source)
            target = src if product == "source" else directory / ("shared." + product)
            if product != "source":
                target.write_bytes((out / ("format.tex" if product == "tex" else "collision-original." + product)).read_bytes())
            docname = Path(target.name)
            if alias == "absolute": docname = target.resolve()
            elif alias == "dotdot":
                (directory / "sub").mkdir(); docname = Path("sub") / ".." / target.name
            elif alias in ("symlink", "hardlink"):
                docname = directory / ("alias." + documentation)
                try:
                    if alias == "symlink": docname.symlink_to(target.name)
                    else: os.link(target, docname)
                except (OSError, NotImplementedError) as error:
                    check(stem, None, str(error)); continue
            early_kind = "c" if product == "ao" else "ao"
            early = directory / ("early." + early_kind)
            early.write_bytes((out / ("collision-original." + early_kind)).read_bytes() + b"\nPRESERVE_EXISTING_TRAILER\n")
            before, source_before, early_before = target.read_bytes(), src.read_bytes(), early.read_bytes()
            argv = [compiler, "-Y" + str(out), "-F" + documentation + "=" + str(docname),
                    "-F" + early_kind + "=" + early.name]
            if product != "source": argv += ["-F" + product + "=" + target.name]
            code, diag = run(stem, argv + [src.name], directory)
            check(stem, code != 0 and "same file" in diag and target.read_bytes() == before and
                  src.read_bytes() == source_before and early.read_bytes() == early_before)

    def output_failure_checks():
        # Preserve a real archived source origin. Interpose only in the test
        # child: ignore SIGXFSZ to expose ordinary EFBIG, and independently make
        # one successful fclose report EIO to exercise the close-only path.
        cc = shlex.split(env.get("HOST_CC", "cc"))
        archiver = root / "bin/uniar"
        if (sys.platform not in ("darwin", "linux") or resource is None or not hasattr(signal, "SIGXFSZ") or
                not cc or not shutil.which(cc[0]) or not archiver.is_file()):
            check("output-failure/controlled-streams", None, "Requires POSIX resource limits, native C compiler and uniar on Darwin/Linux")
            return
        directory = out / "output-failure"; directory.mkdir()
        shim_source = directory / "fault.c"
        shim_source.write_text(r'''
#define _GNU_SOURCE 1
#define _DARWIN_C_SOURCE 1
#include <dlfcn.h>
#include <errno.h>
#include <fcntl.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
static int fail_close(FILE *file) {
    const char *target = getenv("ALDOR_TEST_CLOSE_TARGET");
    char path[4096];
    if (!target) return 0;
#ifdef __APPLE__
    if (fcntl(fileno(file), F_GETPATH, path) < 0) return 0;
#else
    char descriptor[64];
    snprintf(descriptor, sizeof(descriptor), "/proc/self/fd/%d", fileno(file));
    ssize_t size = readlink(descriptor, path, sizeof(path) - 1);
    if (size < 0) return 0;
    path[size] = 0;
#endif
    return strcmp(path, target) == 0;
}
#ifdef __APPLE__
static int test_sigaction(int number, const struct sigaction *action, struct sigaction *old) {
#else
int sigaction(int number, const struct sigaction *action, struct sigaction *old) {
    static int (*original)(int, const struct sigaction *, struct sigaction *);
    if (!original) original = dlsym(RTLD_NEXT, "sigaction");
#endif
    if (number == SIGXFSZ && action) {
        struct sigaction ignored = *action;
        ignored.sa_handler = SIG_IGN; ignored.sa_flags = 0; sigemptyset(&ignored.sa_mask);
#ifdef __APPLE__
        return sigaction(number, &ignored, old);
#else
        return original(number, &ignored, old);
#endif
    }
#ifdef __APPLE__
    return sigaction(number, action, old);
#else
    return original(number, action, old);
#endif
}
#ifdef __APPLE__
static int test_fclose(FILE *file) {
    int fail = fail_close(file), result = fclose(file);
#else
int fclose(FILE *file) {
    static int (*original)(FILE *);
    if (!original) original = dlsym(RTLD_NEXT, "fclose");
    int fail = fail_close(file), result = original(file);
#endif
    if (fail && !result) { errno = EIO; return EOF; }
    return result;
}
#ifdef __APPLE__
__attribute__((used)) static const struct { const void *replacement; const void *original; }
hooks[] __attribute__((section("__DATA,__interpose"))) = {
    {(const void *)test_sigaction, (const void *)sigaction},
    {(const void *)test_fclose, (const void *)fclose}
};
#endif
''')
        shim = directory / ("fault.dylib" if sys.platform == "darwin" else "fault.so")
        flags = ["-dynamiclib"] if sys.platform == "darwin" else ["-shared", "-fPIC", "-ldl"]
        code, diag = run("output-failure-shim", cc + ["-std=c99", *flags, str(shim_source), "-o", str(shim)])
        check("output-failure/shim-build", code == 0 and shim.is_file(), diag if code else "")
        if code: return
        source_name = directory / "stream.as"
        body = 'define StreamFailureReview: Category == with;\n'
        language_import = '#library LangLib "lang.ao"\nimport from LangLib;\n'
        source_name.write_text(language_import + body)
        code, diag = run("output-failure-interface", [compiler, "-Y" + str(out), "-Fao", source_name.name], directory)
        ready = clean(code, diag)
        code, diag = run("output-failure-archive", [archiver, "rc", "stream.al", "stream.ao"], directory)
        ready = ready and code == 0
        source_name.write_text(language_import + '#library Own "stream.al"\nimport from Own;\n' + body)
        options = [compiler, "-Y" + str(out), "-Y.", "-Mname", "-Mno-ALDOR_W_OverRideLibraryFile", "-Fmd", "-Ftex",
                   "-Wdoc-targets=targets.catalog", "-Wdoc-bundle=stream-test", source_name.name]
        code, diag = run("output-failure-seed", options, directory)
        ready = ready and clean(code, diag) and all((directory / name).is_file() for name in ("stream.md", "stream.tex", "targets.catalog"))
        check("output-failure/actual-archive-control", ready, diag if not ready else "")
        if not ready: return
        original_md = (directory / "stream.md").read_bytes()
        original_tex = (directory / "stream.tex").read_bytes()
        def formats():
            return {shlex.split(line)[4] for line in (directory / "targets.catalog").read_text().splitlines()[1:]
                    if shlex.split(line)[2] == "StreamFailureReview"}
        check("output-failure/seed-registers-both-formats", formats() == {"0", "1"})
        injection = {"DYLD_INSERT_LIBRARIES" if sys.platform == "darwin" else "LD_PRELOAD": str(shim)}
        limit = 2048
        check("output-failure/control-sizes", len(original_md) < limit < len(original_tex))
        code, diag = run("output-failure-limit", options, directory, extra_env=injection, file_limit=limit)
        check("output-failure/flush-warns-without-program-error", code == 0 and diag.count("(Warning)") == 1 and
              "ALDOR_W_DocOutput" in diag and "stream.tex" in diag and "(Error)" not in diag)
        check("output-failure/failed-format-old-and-new-records-discarded", formats() == {"0"} and
              (directory / "stream.md").read_bytes() == original_md and (directory / "stream.tex").stat().st_size == limit)
        code, diag = run("output-failure-restore", options, directory)
        check("output-failure/normal-regeneration-restores-both-formats", clean(code, diag) and formats() == {"0", "1"} and
              (directory / "stream.md").read_bytes() == original_md and (directory / "stream.tex").read_bytes() == original_tex)
        code, diag = run("output-failure-close", options, directory,
                        extra_env=dict(injection, ALDOR_TEST_CLOSE_TARGET=str((directory / "stream.md").resolve())))
        check("output-failure/close-only-error-warns", code == 0 and diag.count("(Warning)") == 1 and
              "ALDOR_W_DocOutput" in diag and "stream.md" in diag)
        check("output-failure/close-failure-discard-keeps-successful-format", formats() == {"1"} and
              (directory / "stream.md").read_bytes() == original_md and (directory / "stream.tex").read_bytes() == original_tex)
    output_failure_checks()
    if page:
        original_source = read("format.as")
        (out / "format.as").write_text(original_source.replace("    +++: UNARY_OVERLOAD", "    unrelated: T;\n    +++: UNARY_OVERLOAD", 1))
        code, diag = run("format-reordered", [compiler, "-Y.", "-Fmd=reordered.md", "format.as"])
        check("format/reordered-clean", clean(code, diag))
        reordered = parse("reordered")
        before = {h["text"]: h["anchors"][0] for h in page.headings if h["anchors"]}
        after = {h["text"]: h["anchors"][0] for h in reordered.headings if h["anchors"]} if reordered else {}
        check("format/anchors-independent-of-source-order", bool(before) and all(after.get(key) == value for key, value in before.items()))
        (out / "format.as").write_text(original_source)

    code, diag = run("local-owner-absence", [compiler, "-Y.", "-MALDOR_R_DocReference", "-Fmd", "-Ftex", "absence.as"])
    check("format/qualified-unavailable-owners-resolve-cleanly", clean(code, diag) and all(
          "reference `f$(Inner$" + owner + ")': f: Boolean -> Boolean" in diag for owner in ("Hidden", "Other")))
    absent = parse("absence")
    if absent:
        for owner in ("Hidden", "Other"):
            label = "f$(Inner$" + owner + ")"
            check("format/qualified-unavailable-owner/" + owner, label in absent.codes and
                  not any(link["text"] == label for link in absent.links))

    same_source = '#library LangLib "lang.ao"\nimport from LangLib;\n' + \
        'define SameName(T:Type): Category == with {\nitem: T;\n++: Same-name origin \\aldor{T}.\n}\n'
    same_pages = []
    for directory in ("same-name-one", "same-name-two"):
        (out / directory).mkdir()
        (out / directory / "same.as").write_text(same_source)
        code, diag = run(directory, [compiler, "-Y.", "-Wname=" + directory, "-Fmd=" + directory + "/same.md",
            "-Ftex=" + directory + "/same.tex", directory + "/same.as"])
        check("format/" + directory + "/compiler-clean", clean(code, diag))
        rendered = parse(directory + "/same")
        same_pages.append({anchor for h in rendered.headings for anchor in h["anchors"]
                           if anchor.startswith("aldor-")} if rendered else set())
    if pandoc:
        check("format/same-basename-origins-have-distinct-anchors", all(same_pages) and same_pages[0].isdisjoint(same_pages[1]))

    (out / "unmatched-code.as").write_text('#library LangLib "lang.ao"\nimport from LangLib;\n' +
        'define UnmatchedCode: Category == with {\nitem: Type;\n' +
        '++: Unmatched code delimiter ` and \\aldor{missingAfterUnmatched}.\n' +
        'other: Type;\n++: An unmatched longer run `` \\aldor{missingLonger} then `.\n}\n')
    code, diag = run("unmatched-code", [compiler, "-Y.", "-Fmd", "unmatched-code.as"])
    check("format/unmatched-code-does-not-hide-diagnostics", code == 0 and diag.count("(Warning)") == 2 and
          all("Cannot resolve documentary reference `" + name + "'" in diag
              for name in ("missingAfterUnmatched", "missingLonger")) and "(Error)" not in diag)

    def catalog_checks():
        catalog = "targets.catalog"
        code, diag = run("producer", [compiler, "-Y.", "-Fao", "-Fmd", "-Ftex",
            "-Wdoc-targets=" + catalog, "-Wdoc-bundle=publication", "producer.as"])
        ready = clean(code, diag) and bool(read(catalog)) and all((out / ("producer." + suffix)).is_file()
                                                                 for suffix in ("ao", "md", "tex"))
        check("catalog/producer-clean-and-registered", ready, diag if not ready else "")
        if not ready: return
        code, diag = run("consumer", [compiler, "-Y.", "-MALDOR_R_DocReference", "-Fmd", "-Ftex",
            "-Wdoc-targets=" + catalog, "-Wdoc-bundle=publication", "consumer.as"])
        check("catalog/consumer-clean", clean(code, diag), diag if not clean(code, diag) else "")
        if not clean(code, diag): return
        check("catalog/ordinary-import-overload-meanings", "reference `f @ (T -> T)': f: T -> T" in diag and
              "reference `f @ ((T,T) -> T)': f: (T, T) -> T" in diag)
        producer, consumer = parse("producer"), parse("consumer")
        if producer and consumer:
            check("catalog/declaration-labels-not-crosslinked", not any(link["in_heading"] and link["section"] and
                  link["text"] == link["section"]["text"].partition(":")[0] for link in producer.links))
            for label, signature in (("f @ (T -> T)", "f: T -> T"), ("f @ ((T,T) -> T)", "f: (T, T) -> T")):
                matching = [link for link in consumer.links if link["text"] == label]
                check("catalog/crossfile-overload/" + signature, bool(matching) and all(
                    link["uri"].partition("#")[0] == "producer.md" and producer.heading_for(link["uri"]) and
                    producer.heading_for(link["uri"])["text"] == signature for link in matching))
            for owner in ("Alpha", "Beta", "Silent"):
                matching = [link for link in consumer.links if link["text"] == "f$(Inner$Outer" + owner + ")"]
                check("catalog/full-nested-owner/" + owner, bool(matching) and all(
                      link["uri"].partition("#")[0] == "producer.md" and producer.heading_for(link["uri"]) and
                      ((not producer.heading_for(link["uri"])["body"].strip()) if owner == "Silent" else
                       "NESTED_" + owner.upper() + "_F" in producer.heading_for(link["uri"])["body"])
                      for link in matching))
            for owner in ("Alpha", "Beta"):
                matching = [link for link in producer.links if link["text"] == "f$(Inner$Outer" + owner + ")"]
                check("catalog/local-qualified-owner/" + owner, bool(matching) and all(
                      link["uri"].startswith("#") and producer.heading_for(link["uri"]) and
                      "NESTED_" + owner.upper() + "_F" in producer.heading_for(link["uri"])["body"]
                      for link in matching))
            for label, inside_heading, section in (("file-description", False, "consumer"),
                                                    ("imported-signature-type", True, "object:")):
                check("catalog/" + label + "-target", any(link["text"] == "Producer" and
                      link["in_heading"] == inside_heading and link["section"] and
                      link["section"]["text"].startswith(section) and
                      link["uri"].partition("#")[0] == "producer.md" and producer.heading_for(link["uri"]) and
                      producer.heading_for(link["uri"])["text"].startswith("Producer:") for link in consumer.links))
        # Cross-format catalog checks need only the HTML anchors emitted
        # directly in Markdown. A failed renderer still fails its own gate.
        if not pandoc:
            consumer = Page()
            consumer.feed(read("consumer.md"))
        remote = {link["uri"].partition("#")[2] for link in consumer.links
                  if link["uri"].partition("#")[0] == "producer.md"} if consumer else set()
        check("catalog/shared-publication-TeX", bool(remote) and
              all("\\aldorDocLinkBegin{" + anchor + "}" in read("consumer.tex") for anchor in remote) and
              "producer.pdf" not in read("consumer.tex"))
        code, diag = run("consumer-other-bundle", [compiler, "-Y.", "-Fmd=other.md", "-Ftex=other.tex",
            "-Wdoc-targets=" + catalog, "-Wdoc-bundle=other-publication", "consumer.as"])
        check("catalog/other-publication-clean", clean(code, diag))
        check("catalog/no-guessed-external-PDF", bool(remote) and
              all("\\aldorDocLinkBegin{" + anchor + "}" not in read("other.tex") for anchor in remote) and
              "producer.pdf" not in read("other.tex"))
        saved = read(catalog)
        def provider_checksums(contents):
            groups = {}
            for line in contents.splitlines()[1:]:
                fields = shlex.split(line)
                if len(fields) == 10 and fields[5] in (str(out / "producer.md"), str(out / "producer.tex")):
                    groups.setdefault(fields[5], []).append(fields[9])
            return groups
        initial_checksums = provider_checksums(saved)
        check("catalog/emitted-output-checksums-consistent", len(initial_checksums) == 2 and all(
              len(values) > 1 and len(set(values)) == 1 and bool(values[0]) for values in initial_checksums.values()))
        # Per-save checksum reuse must still observe freshly written bytes on a
        # later invocation. Refresh both actual formats, then restore the source
        # and publication artifacts before exercising the remaining fault cases.
        provider_source = read("producer.as")
        originals = {suffix: (out / ("producer." + suffix)).read_bytes() for suffix in ("md", "tex")}
        (out / "producer.as").write_text("++++ REFRESHED_OUTPUT_CHECKSUM\n" + provider_source)
        code, diag = run("catalog-refresh", [compiler, "-Y.", "-Mno-ALDOR_W_WillObsolete", "-Fao", "-Fmd", "-Ftex",
            "-Wdoc-targets=" + catalog, "-Wdoc-bundle=publication", "producer.as"])
        refreshed = provider_checksums(read(catalog))
        check("catalog/checksums-refresh-with-output", clean(code, diag) and refreshed.keys() == initial_checksums.keys() and all(
              len(values) == len(initial_checksums[filename]) and len(set(values)) == 1 and bool(values[0]) and
              values[0] != initial_checksums[filename][0] for filename, values in refreshed.items()))
        (out / "producer.as").write_text(provider_source)
        code, diag = run("catalog-restore", [compiler, "-Y.", "-Mno-ALDOR_W_WillObsolete", "-Fao", "-Fmd", "-Ftex",
            "-Wdoc-targets=" + catalog, "-Wdoc-bundle=publication", "producer.as"])
        check("catalog/checksum-refresh-restores-original-products", clean(code, diag) and all(
              (out / ("producer." + suffix)).read_bytes() == content for suffix, content in originals.items()) and
              provider_checksums(read(catalog)) == initial_checksums)
        (out / catalog).write_text(saved)
        if (out / "producer.md").exists():
            (out / "producer.md").rename(out / "producer-saved.md")
            code, diag = run("consumer-unavailable", [compiler, "-Y.", "-Fmd=unavailable.md",
                "-Wdoc-targets=" + catalog, "consumer.as"])
            check("catalog/unavailable-output-clean", clean(code, diag))
            check("catalog/unavailable-output-unlinked", "producer.md#" not in read("unavailable.md"))
            (out / "producer-saved.md").rename(out / "producer.md")
            (out / catalog).write_text(saved)


        # Fault controls mutate only private scratch files and restore the actual
        # successful provider before later publication rendering.
        original_md = (out / "producer.md").read_bytes()
        (out / "producer.md").write_bytes(original_md + b"\n<!-- changed after catalog registration -->\n")
        code, diag = run("catalog-stale", [compiler, "-Y.", "-Fmd=stale.md", "-Wdoc-targets=" + catalog, "consumer.as"])
        check("catalog/stale-output-unlinked", clean(code, diag) and "producer.md#" not in read("stale.md"))
        (out / "producer.md").write_bytes(original_md)
        (out / catalog).write_text(saved)

        copy_name = out / "producer-copy.md"
        copy_name.write_bytes(original_md)
        duplicates = []
        for line in saved.splitlines()[1:]:
            fields = shlex.split(line)
            if len(fields) == 10 and fields[4] == "0":
                fields[5] = str(copy_name)
                def quote(value): return '"' + value.replace('\\', '\\\\').replace('"', '\\"') + '"'
                duplicates.append(" ".join(value if i in (3, 4) else quote(value) for i, value in enumerate(fields)))
        (out / catalog).write_text(saved + "\n".join(duplicates) + "\n")
        code, diag = run("catalog-ambiguous", [compiler, "-Y.", "-Fmd=ambiguous.md", "-Wdoc-targets=" + catalog, "consumer.as"])
        check("catalog/duplicate-identity-unlinked", bool(duplicates) and clean(code, diag) and
              "producer.md#" not in read("ambiguous.md") and "producer-copy.md#" not in read("ambiguous.md"))
        (out / catalog).write_text(saved)

        invalids = {"header": "unsupported catalog\n", "malformed": saved.splitlines()[0] + "\nnot a record\n"}
        for kind, contents in invalids.items():
            filename = "invalid-" + kind + ".catalog"
            (out / filename).write_text(contents)
            code, diag = run("catalog-invalid-" + kind, [compiler, "-Y.", "-Fmd=invalid-" + kind + ".md",
                "-Wdoc-targets=" + filename, "consumer.as"])
            check("catalog/invalid-" + kind + "-warns-and-preserves", code == 0 and diag.count("(Warning)") == 1 and
                  "catalog" in diag and "(Error)" not in diag and read(filename) == contents and
                  "producer.md#" not in read("invalid-" + kind + ".md"))

        # An option alone must not inspect or rewrite a catalog in an ordinary
        # compiler invocation. The unsupported header would warn if read.
        before = read("invalid-header.catalog")
        code, diag = run("catalog-no-documentary-output", [compiler, "-Y.", "-Fao=no-doc.ao",
            "-Wdoc-targets=invalid-header.catalog", "consumer.as"])
        check("catalog/no-doc-does-not-read-or-write", clean(code, diag) and read("invalid-header.catalog") == before and
              (out / "no-doc.ao").is_file())

        source_bytes = (out / "consumer.as").read_bytes()
        for product in ("md", "ao", "ap", "source"):
            for alias in (False, True):
                stem = "catalog-collision-" + product + ("-alias" if alias else "-direct")
                target = "consumer.as" if product == "source" else stem + "." + product
                if product != "source": (out / target).write_bytes(b"preserve existing product\n")
                before = (out / target).read_bytes()
                catalog_name = target
                if alias:
                    catalog_name = stem + ".link"
                    try: (out / catalog_name).symlink_to(target)
                    except (OSError, NotImplementedError) as error:
                        check("catalog/collision/" + product + "/alias", None, str(error)); continue
                argv = [compiler, "-Y.", "-Fmd=" + (target if product == "md" else stem + ".md")]
                if product in ("ao", "ap"): argv += ["-F" + product + "=" + target]
                code, diag = run(stem, argv + ["-Wdoc-targets=" + catalog_name, "consumer.as"])
                check("catalog/collision/" + product + ("/alias" if alias else "/direct"), code != 0 and
                      (out / target).read_bytes() == before and (out / "consumer.as").read_bytes() == source_bytes and
                      "same file" in diag and (not alias or (out / catalog_name).is_symlink()))

    def actual_library_catalog_checks():
        # Real archived interfaces are loaded in a different compiler context
        # from these full source declarations. Internal scope-serial cache hashes
        # are not suitable target identities; use the compiler's ABI type hash.
        pairs = (("salli", ("aldor.as", "libaldor.al"),
                  ("lib/aldor/src/base/sal_tstream.as", "lib/aldor/src/base/sal_otype.as"), "TextWriter"),
                 ("algebra", ("aldor.as", "libaldor.al", "algebra.as", "libalgebra.al"),
                  ("lib/algebra/src/categories/sit_gcd.as", "lib/algebra/src/categories/sit_euclid.as"), "GcdDomain"))
        for collection, prerequisites, relative_sources, label in pairs:
            files = [root / ("lib" if name.endswith(".al") else "include") / name for name in prerequisites]
            samples = [source / relative for relative in relative_sources]
            if not all(path.is_file() for path in files + samples):
                check("actual-library/" + collection, None, "Complete private library prerequisites are unavailable")
                continue
            before = {str(path): hashlib.sha256(path.read_bytes()).hexdigest() for path in files + samples}
            actual_library_inputs.update(before)
            directory = out / "actual-library" / collection; directory.mkdir(parents=True)
            catalog = directory / "targets.catalog"
            ready = True
            for iteration in (1, 2):
                for sample in samples:
                    stem = sample.stem
                    code, diag = run("actual-" + collection + "-" + stem + "-pass" + str(iteration),
                        [compiler, "-Mname", "-MALDOR_R_DocReference", "-Wdoc-targets=" + str(catalog),
                         "-Wdoc-bundle=actual-" + collection, "-Fmd=" + str(directory / (stem + ".md")),
                         "-Ftex=" + str(directory / (stem + ".tex")), sample], directory)
                    warnings = re.findall(r"\{(ALDOR_[A-Za-z0-9_]+)\}[^\n]*\(Warning\)", diag)
                    ready = ready and code == 0 and diag.count("(Warning)") == len(warnings) and all(
                        warning == "ALDOR_W_OverRideLibraryFile" for warning in warnings) and not any(
                        marker in diag for marker in ("(Error)", "(Fatal Error)", "Program fault")) and all(
                        (directory / (stem + suffix)).is_file() for suffix in (".md", ".tex"))
            check("actual-library/" + collection + "/full-source-generation", ready)
            check("actual-library/" + collection + "/inputs-and-archives-preserved", all(
                  hashlib.sha256(Path(path).read_bytes()).hexdigest() == digest for path, digest in before.items()))
            if not ready: continue
            provider = parse("actual-library/" + collection + "/" + samples[0].stem)
            consumer = parse("actual-library/" + collection + "/" + samples[1].stem)
            if provider and consumer:
                matching = [link for link in consumer.links if link["text"] == label and
                            (collection != "salli" or link["in_heading"])]
                check("actual-library/" + collection + "/compiler-selected-type-target", bool(matching) and all(
                      link["uri"].partition("#")[0] == samples[0].stem + ".md" and
                      provider.heading_for(link["uri"]) and provider.heading_for(link["uri"])["text"].startswith(label + ":")
                      for link in matching))

    if not args.local_only:
        catalog_checks()
        actual_library_catalog_checks()

    # Four bounded compiler invocations emit twelve actual products. Compare
    # six raw pairs, including AO; never normalize locations or discard bytes.
    comparisons = []
    for optimization in (0, 3):
        variants = {}
        for variant in ("ordinary", "documentary"):
            directory = out / "preservation" / ("Q" + str(optimization)) / variant
            directory.mkdir(parents=True)
            shutil.copy2(out / "producer.as", directory / "producer.as")
            argv = [compiler, "-Y" + str(out), "-Q" + str(optimization), "-Ffm", "-Fc", "-Fao"]
            if variant == "documentary": argv += ["-Fmd", "-Ftex"]
            code, diag = run("preservation-Q" + str(optimization) + "-" + variant, argv + ["producer.as"], directory)
            variants[variant] = (directory, clean(code, diag))
        for suffix in ("fm", "c", "ao"):
            before = variants["ordinary"][0] / ("producer." + suffix)
            after = variants["documentary"][0] / ("producer." + suffix)
            ready = all(value[1] for value in variants.values()) and before.is_file() and after.is_file()
            same = ready and before.read_bytes() == after.read_bytes()
            item = dict(optimization=optimization, format=suffix, identical=same,
                        ordinary=str(before.relative_to(out)), documentary=str(after.relative_to(out)))
            if ready:
                item.update(ordinary_sha256=hashlib.sha256(before.read_bytes()).hexdigest(),
                            documentary_sha256=hashlib.sha256(after.read_bytes()).hexdigest())
            comparisons.append(item)
            check("preservation/Q" + str(optimization) + "/" + suffix, same,
                  "Exact bytes, twelve actual products across six compared pairs")

    latex = shutil.which("lualatex")
    if latex:
        env["TEXMFVAR"] = env["TEXMFCACHE"] = str(out / "tex-cache")
        (out / "tex-cache").mkdir()
        wrapper = r'''\documentclass{article}
\usepackage{fontspec,amsmath,amssymb,hyperref}
\hypersetup{hidelinks}
\setmonofont{DejaVu Sans Mono}
\newcommand{\DocOpaque}[2]{\typeout{DOC-OPAQUE-ARGS: \detokenize{#1}|\detokenize{#2}}#1+#2}
\begin{document}
\input{format.tex}
\clearpage\input{unicode-symbols.tex}
\clearpage\input{nested-math.tex}
\clearpage\input{producer.tex}\clearpage\input{consumer.tex}
\clearpage\input{same-name-one/same.tex}\clearpage\input{same-name-two/same.tex}
\end{document}
'''
        if args.local_only or not all((out / (name + ".tex")).is_file() for name in ("producer", "consumer")):
            wrapper = wrapper.replace(r"\clearpage\input{producer.tex}\clearpage\input{consumer.tex}", "")
        (out / "render.tex").write_text(wrapper)
        code, diag = run("latex", [latex, "-interaction=nonstopmode", "-halt-on-error", "-no-shell-escape", "render.tex"])
        log = read("render.log")
        check("LaTeX/qualified-Unicode-engine", code == 0 and (out / "render.pdf").is_file())
        check("LaTeX/no-font-overflow-or-target-warnings", not typesetting_warning(log))
        check("LaTeX/opaque-custom-arguments", "DOC-OPAQUE-ARGS: argument|left" in log)
        layout_wrapper = r'''\documentclass[letterpaper]{article}
\usepackage{fontspec,amsmath,amssymb,hyperref}
\hypersetup{hidelinks}
\setmainfont{Latin Modern Roman}
\setmonofont{DejaVu Sans Mono}
\setlength{\textwidth}{6.5in}\setlength{\oddsidemargin}{0pt}
\newcommand{\DocStretchProbe}{\typeout{DOC-INSIDE-STRETCH: \the\emergencystretch}}
\begin{document}
\input{layout.tex}
\typeout{DOC-AFTER-STRETCH: \the\emergencystretch}
\end{document}
'''
        (out / "layout-render.tex").write_text(layout_wrapper)
        code, diag = run("latex-layout", [latex, "-interaction=nonstopmode", "-halt-on-error", "-no-shell-escape", "layout-render.tex"])
        layout_log = read("layout-render.log")
        check("LaTeX/layout-no-overflows", code == 0 and not typesetting_warning(layout_log))
        pages = re.search(r"Output written on layout-render\.pdf \((\d+) pages?", layout_log)
        check("LaTeX/undocumented-interface-paginates", bool(pages) and int(pages[1]) >= 3)
        check("LaTeX/default-stretch-scoped", "DOC-INSIDE-STRETCH: 20.0pt" in layout_log and
              "DOC-AFTER-STRETCH: 0.0pt" in layout_log)
        (out / "layout-configured.tex").write_text(layout_wrapper.replace(r"\begin{document}",
              "\\emergencystretch=5em\n" + r"\begin{document}"))
        code, diag = run("latex-layout-configured", [latex, "-interaction=nonstopmode", "-halt-on-error",
                                                    "-no-shell-escape", "layout-configured.tex"])
        configured_log = read("layout-configured.log")
        check("LaTeX/explicit-stretch-preserved", code == 0 and "DOC-INSIDE-STRETCH: 50.0pt" in configured_log and
              "DOC-AFTER-STRETCH: 50.0pt" in configured_log)
        guards = r"""\documentclass{article}
\usepackage{fontspec,amsmath,amssymb,hyperref}
\hypersetup{hidelinks}
\setmonofont{DejaVu Sans Mono}
\newcommand{\DocOpaque}[2]{#1+#2}
\newcommand{\aldor}[1]{\ifmmode\hbox{\ttfamily\detokenize{#1}}\else{\ttfamily\detokenize{#1}}\fi}
\let\DocExistingAldor\aldor
\newcount\DocForallCount
\begingroup\lccode`\~="2200
\lowercase{\endgroup\def~}{\global\advance\DocForallCount1 \forall}
\mathcode"2200="8000
\begin{document}
\input{format.tex}
\ifx\aldor\DocExistingAldor\typeout{DOC-ALDOR-DEFINITION: preserved}\else\typeout{DOC-ALDOR-DEFINITION: changed}\fi
\typeout{DOC-USER-MATH-MAPPING-COUNT: \the\DocForallCount}
\end{document}
"""
        (out / "guards.tex").write_text(guards)
        code, diag = run("latex-guards", [latex, "-interaction=nonstopmode", "-halt-on-error", "-no-shell-escape", "guards.tex"])
        guard_log = read("guards.log")
        check("LaTeX/existing-aldor-definition-preserved", code == 0 and "DOC-ALDOR-DEFINITION: preserved" in guard_log)
        check("LaTeX/existing-math-mapping-preserved-and-literals-opaque", code == 0 and
              "DOC-USER-MATH-MAPPING-COUNT: 1" in guard_log)
    else:
        check("LaTeX/qualified-Unicode-engine", False if env.get("ALDOR_DOCUMENTATION_REQUIRE_TEX") == "1" else None,
              "LuaLaTeX is unavailable")
    pdftex = shutil.which("pdflatex")
    if pdftex:
        (out / "duplicate-target.tex").write_text(r"""\documentclass{article}
\usepackage[T1]{fontenc}\usepackage{hyperref}
\begin{document}
\input{same-name-one/same.tex}\clearpage\input{same-name-one/same.tex}
\end{document}
""")
        code, diag = run("latex-duplicate-target", [pdftex, "-interaction=nonstopmode", "-halt-on-error",
                                                   "-no-shell-escape", "duplicate-target.tex"])
        log = read("duplicate-target.log")
        check("LaTeX/actual-wrapped-duplicate-warning-detected", code == 0 and typesetting_warning(log) and
              "duplicate ignored" in " ".join(log.split()))
    else: check("LaTeX/actual-wrapped-duplicate-warning-detected", None, "pdfLaTeX is unavailable")

    counts = {status: sum(result["status"] == status for result in results) for status in ("PASS", "FAIL", "SKIP")}
    (out / "results.json").write_text(json.dumps(dict(counts=counts, checks=results, commands=commands,
        compiler_sha256=hashlib.sha256(compiler.read_bytes()).hexdigest(), runner_sha256=runner_hash,
        fixture_sha256=fixture_hashes, preservation=comparisons, actual_library_inputs=actual_library_inputs,
        scope=("Local presentation/source-only semantics; cross-file checks explicitly excluded" if args.local_only else
               "Focused presentation/source-only semantics; cross-file LaTeX qualified only within an explicit shared publication")), indent=2) + "\n")
    print(str(out) + " " + json.dumps(counts))
    return bool(counts["FAIL"])


if __name__ == "__main__": raise SystemExit(main())
