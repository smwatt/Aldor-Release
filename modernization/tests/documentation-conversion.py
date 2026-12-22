#!/usr/bin/env python3
# documentation-conversion.py: Regress actual DOC4 conversion failures
# without freezing library source.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Regress actual DOC4 conversion failures without freezing library source."""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import traceback


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compiler", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    compiler = args.compiler.resolve()
    if not compiler.is_file(): parser.error("--compiler must name an existing compiler")
    root = compiler.parent.parent
    repository = Path(__file__).resolve().parents[3]
    converter = repository / "dev/tools/doc4-convert.py"
    if args.output:
        out = args.output.resolve()
        out.mkdir(parents=True, exist_ok=False)
    else:
        testout = Path(os.environ.get("ALDOR_TEST_OUTPUT_ROOT", root / "testout"))
        testout.mkdir(parents=True, exist_ok=True)
        scratch = os.environ.get('ALDOR_GATE_SCRATCH', testout)
        out = Path(tempfile.mkdtemp(prefix="documentation-conversion-", dir=scratch))
    (out / "tmp").mkdir()
    env = dict(os.environ, ALDORROOT=str(root), ALDORTMP=str(out / "tmp"),
               ALDORARGS="", INCPATH=str(root / "include"), LIBPATH=str(root / "lib"),
               PYTHONDONTWRITEBYTECODE="1")
    # The tiny Git fixture must not inherit an enclosing checkout's index/tree.
    for key in ("GIT_DIR", "GIT_WORK_TREE", "GIT_COMMON_DIR", "GIT_INDEX_FILE", "GIT_OBJECT_DIRECTORY"):
        env.pop(key, None)
    results, commands = [], []

    def finish():
        counts = {status: sum(r["status"] == status for r in results) for status in ("PASS", "FAIL", "SKIP")}
        report = dict(counts=counts, results=results, commands=commands, compiler=str(compiler),
                      converter=str(converter), converter_sha256=hashlib.sha256(converter.read_bytes()).hexdigest() if converter.is_file() else None,
                      environment={key: env[key] for key in ("ALDORROOT", "ALDORTMP", "ALDORARGS", "INCPATH", "LIBPATH")},
                      scope="Synthetic regression cases only; no historical library baseline or source freeze")
        (out / "results.json").write_text(json.dumps(report, indent=2) + "\n")
        print("Documentation conversion: " + ", ".join(f"{key}={value}" for key, value in counts.items()) + "; artifacts=" + str(out))
        return int(bool(counts["FAIL"]))

    def check(name, ok, detail=""):
        status = "PASS" if ok else "FAIL"
        results.append(dict(name=name, status=status, detail=detail))
        if not ok: print("FAIL " + name + (": " + detail if detail else ""), flush=True)

    if not converter.is_file():
        private = (repository / "dev").is_dir() or any((repository / marker).exists() for marker in (".git", "AGENTS.md"))
        status = "FAIL" if private else "SKIP"
        detail = ("Required development converter is missing from the private checkout" if private else
                  "Standalone source package has no development converter or private-repository markers")
        results.append(dict(name="development-converter-available", status=status, detail=detail))
        print(status + " development-converter-available: " + detail, flush=True)
        return finish()
    try:
        sys.dont_write_bytecode = True
        spec = importlib.util.spec_from_file_location("doc4_conversion_under_test", converter)
        tool = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(tool)
    except Exception as error:
        (out / "converter-load.exception.txt").write_text(traceback.format_exc())
        check("development-converter-load", False, str(error))
        return finish()

    def run(name, argv, folder):
        try:
            p = subprocess.run(list(map(str, argv)), cwd=folder, env=env,
                               capture_output=True, timeout=60)
            code, stdout, stderr = p.returncode, p.stdout, p.stderr
        except subprocess.TimeoutExpired as error:
            code, stdout, stderr = 124, error.stdout or b"", error.stderr or b""
        (folder / (name + ".stdout")).write_bytes(stdout)
        (folder / (name + ".stderr")).write_bytes(stderr)
        commands.append(dict(name=name, argv=list(map(str, argv)), cwd=str(folder), exit=code))
        return code, stdout, stderr

    def scenario(name, action):
        try: action()
        except Exception as error:
            (out / (name + ".exception.txt")).write_text(traceback.format_exc())
            check(name, False, str(error))

    def convert(name, source, pages=None):
        folder = out / name
        folder.mkdir()
        (folder / "before.as").write_text(source)
        overrides = dict(repairs={}, pages=pages or {})
        (folder / "overrides.json").write_text(json.dumps(overrides, indent=2) + "\n")
        converted, records, pending = tool.convert("fixture.as", source, overrides)
        (folder / "after.as").write_text(converted)
        (folder / "records.json").write_text(json.dumps(dict(pages=records, pending=pending), indent=2) + "\n")
        return converted, folder

    def payload(source):
        return "\n".join(re.sub(r"^\s*\+\+\+? ?", "", line)
                         for line in source.splitlines() if line.lstrip().startswith("++"))

    def same_program(name, folder):
        products, clean = [], True
        for version in ("before", "after"):
            product = folder / (version + ".ap")
            code, stdout, stderr = run(version, [compiler, "-Mname", "-Fap=" + str(product),
                                                 folder / (version + ".as")], folder)
            clean = clean and code == 0 and not any(marker in stdout + stderr for marker in
                (b"(Warning)", b"(Error)", b"(Fatal Error)", b"ALDOR_W_NormNoId"))
            products.append(product.read_bytes() if product.exists() else None)
        check(name, clean and products[0] is not None and products[0] == products[1],
              "Whole-source -Fap AST byte comparison, with no diagnostics or orphan comments")

    def history():
        source = r"""#if ALDOC
\thistype{HistoryOwner}
\History{Original Author}{1994-01-01}{created with several
continuation words that must remain source comments, including a deliberately
long final clause to exercise wrapping rather than truncating provenance}
\Descr{A documented category.}
#endif
define HistoryOwner(T: Type): Category == with;
"""
        converted, folder = convert("history", source)
        ordinary = " ".join(line[3:] for line in converted.splitlines() if line.startswith("-- "))
        check("history/complete-owned-provenance", all(text in ordinary for text in
            ("HistoryOwner:", "Original Author", "1994-01-01", "several continuation words",
             "long final clause to exercise wrapping rather than truncating provenance")))
        same_program("history/no-executable-continuations", folder)

    def content():
        math = "$$\n\\begin{array}{cc}\\DocCustom{a}{b} & \\ZZ \\\\\n a & b\\end{array}\n$$"
        literal = '-- \\aldor{neverResolve} $ unmatched\nx := "a__b"; -- \\> stays source'
        source = ("#if ALDOC\n\\thistype{Content}\n\\Descr{Before.\n" + math +
                  "\n\\begin{ttyout}\n" + literal + "\n\\end{ttyout}\nAfter source.\n" +
                  "\\begin{asoutput}\n\\> 1,3 \\\\\n\\> 2,1 \\\\\n\\> -1,0 \\\\\n\\end{asoutput}\nAfter output.}\n" +
                  "#endif\ndefine Content(T: Type): Category == with;\n")
        converted, _ = convert("content", source)
        text = payload(converted)
        check("content/custom-math-and-linebreaks", math in text)
        check("content/literal-source-is-opaque", "~~~aldor\n" + literal + "\n~~~" in text)
        check("content/expected-output-controls-only", "~~~text\n1,3 \n2,1 \n-1,0 \n~~~" in text)
        boundary = payload("".join(tool.formatted("Before\n~~~aldor\nx := 1;\n~~~\nAfter", "+++", "")))
        (out / "content/fence-boundary.txt").write_text(boundary + "\n")
        check("content/fence-has-paragraph-boundaries", boundary == "Before\n\n~~~aldor\nx := 1;\n~~~\n\nAfter")
        target = next(n for n, line in enumerate(source.splitlines(), 1) if line.startswith("\\Descr"))
        try:
            tool.convert("fixture.as", source, dict(repairs={}, pages={
                "fixture.as#0.0": {"comments": [{"line": target, "text": "Must not disappear."}]}}))
            rejected = False
        except ValueError as error:
            rejected = "invalid target" in str(error)
        check("attachment/target-inside-ALDOC-is-rejected", rejected)

    def metadata():
        source = r"""+++ Author: Original Author
+++ Date Createds: 1994-01-01
+++ Redundant interface text.
define Metadata(T: Type): Category == with;
#if ALDOC
\thistype{Metadata}
\Descr{Substantive replacement.}
#endif
"""
        overrides = {"fixture.as#0.0": {"comments": [dict(line=4, text="Substantive replacement.", replace_existing=True)]}}
        converted, _ = convert("metadata", source, overrides)
        check("metadata/author-and-Date-Createds-retained", "-- Author: Original Author\n" in converted and
              "-- Date Createds: 1994-01-01\n" in converted and "Redundant interface text." not in converted and
              "+++ Substantive replacement.\n" in converted)

    def conditional():
        source = r"""define Conditional(R: Type): Category == with {
    if R has with { ordered: R -> R; } then height: % -> R;
#if ALDOC
\alpage{height}
\Descr{Returns the coefficient height.}
#endif
}
"""
        overrides = {"fixture.as#0.0": {"comments": [dict(line=2, text="Returns the coefficient height.", conditional_block=True)]}}
        converted, folder = convert("conditional", source, overrides)
        check("attachment/conditional-comment-is-inside-group", "then {\n        +++ Returns the coefficient height.\n        height: % -> R;\n    }" in converted)
        same_program("attachment/conditional-AST-and-no-orphan", folder)

    def whitespace():
        declaration = "define Whitespace(T: Type): Category == with; \t\n"
        block = "#if ALDOC\n\\thistype{Whitespace}\n\\Descr{A category.}\n#endif\n"
        after_trailing_doc, _ = convert("whitespace-trailing-doc", declaration + "\n\n" + block + "\n\n")
        after_program_tail, _ = convert("whitespace-program-tail", block + declaration + "\n\n")
        check("whitespace/EOF-cleanup-only-for-removed-tail", after_trailing_doc.endswith(declaration) and
              after_program_tail.endswith(declaration + "\n\n"))
        metadata_source = "+++ Date Created: 1994-01-01 \t\n" + declaration + block
        override = {"fixture.as#0.0": {"comments": [dict(line=2, text="A category.", replace_existing=True)]}}
        metadata, _ = convert("whitespace-retired-metadata", metadata_source, override)
        check("whitespace/retired-metadata-has-no-trailing-space", "-- Date Created: 1994-01-01\n" in metadata and
              not any(line.rstrip() != line for line in metadata.splitlines() if line.startswith("-- Date Created:")))
        mixed = " \t"
        indented, _ = convert("whitespace-new-doc-indent", block + mixed + declaration)
        tab_only = "".join(tool.formatted("A category.", "+++", "\t"))
        check("whitespace/normalize-only-new-mixed-doc-indent", (" " * 8 + "+++ A category.\n") in indented and
              (mixed + declaration) in indented and tab_only == "\t+++ A category.\n")

    def application():
        folder = out / "application"
        folder.mkdir()
        fixture = folder / "repository"
        fixture.mkdir()
        paths = ["distro/lib/aldor/src/a-valid.as", "distro/lib/aldor/src/z-invalid.as"]
        good = "#if ALDOC\n\\thistype{Valid}\n\\Descr{A complete description.}\n#endif\ndefine Valid(T: Type): Category == with;\n"
        bad = "#if ALDOC\n\\thistype{Invalid}\n\\Descr{An unclosed description.\n#endif\ndefine Invalid(T: Type): Category == with;\n"
        for path, text in zip(paths, (good, bad)):
            target = fixture / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text)
        unrelated = fixture / "unrelated.txt"
        unrelated.write_text("Unrelated working file.\n")
        for name, argv in (("init", ["git", "init", "--quiet"]),
                           ("add", ["git", "add", *paths]),
                           ("commit", ["git", "-c", "user.name=DOC4 Regression", "-c", "user.email=doc4@example.invalid",
                                       "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null",
                                       "commit", "--quiet", "-m", "Synthetic conversion fixtures"])):
            if run(name, argv, fixture)[0]: raise RuntimeError("private Git fixture setup failed: " + name)
        code, stdout, _ = run("revision", ["git", "rev-parse", "HEAD"], fixture)
        if code: raise RuntimeError("private Git fixture revision unavailable")
        revision = stdout.decode().strip()
        wrapper = folder / "invoke.py"
        wrapper.write_text("""import importlib.util
from pathlib import Path
import sys
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location('conversion_fixture', sys.argv[1])
tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tool)
tool.ROOT = Path(sys.argv[2])
tool.BASE = sys.argv[3]
sys.argv = [str(tool.__file__), *sys.argv[4:]]
raise SystemExit(tool.main())
""")

        def apply(name, base):
            output = folder / name
            code, _, _ = run(name, [sys.executable, wrapper, converter, fixture, base,
                                    "--library", "salli", "--output", output, "--apply"], folder)
            manifest = json.loads((output / "manifest.json").read_text())
            return code, manifest

        code, manifest = apply("invalid-batch", revision)
        check("apply/invalid-batch-writes-no-source", code != 0 and len(manifest["files"]) == 1 and
              any(error["path"] == paths[1] for error in manifest["errors"]) and
              (fixture / paths[0]).read_text() == good and (fixture / paths[1]).read_text() == bad)
        fixed = good.replace("Valid", "Second")
        (fixture / paths[1]).write_text(fixed)
        if run("add-fixed", ["git", "add", paths[1]], fixture)[0]: raise RuntimeError("cannot stage fixed fixture")
        code, _, _ = run("commit-fixed", ["git", "-c", "user.name=DOC4 Regression", "-c", "user.email=doc4@example.invalid",
            "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null", "commit", "--quiet", "-m", "Valid batch"], fixture)
        if code: raise RuntimeError("cannot commit fixed fixture")
        code, stdout, _ = run("fixed-revision", ["git", "rev-parse", "HEAD"], fixture)
        if code: raise RuntimeError("fixed fixture revision unavailable")
        revision = stdout.decode().strip()
        edited = fixed + "-- Unrelated source edit.\n"
        (fixture / paths[1]).write_text(edited)
        code, manifest = apply("unrelated-edit", revision)
        check("apply/unrelated-edit-blocks-whole-batch", code != 0 and
              any("unrelated uncommitted" in error["error"] for error in manifest["errors"]) and
              (fixture / paths[0]).read_text() == good and (fixture / paths[1]).read_text() == edited)
        (fixture / paths[1]).write_text(fixed)
        code, manifest = apply("valid-batch", revision)
        check("apply/valid-batch-control", code == 0 and not manifest["errors"] and len(manifest["files"]) == 2 and
              all("#if ALDOC" not in (fixture / path).read_text() and "+++ A complete description." in (fixture / path).read_text()
                  for path in paths) and unrelated.read_text() == "Unrelated working file.\n")

    def packaging():
        for name, marker in (("standalone", None), ("private-dev", "dev"),
                             ("private-git", ".git"), ("private-agents", "AGENTS.md"),
                             ("broken-tool", "broken")):
            package = out / "packaging" / name
            script = package / "distro/modernization/tests/documentation-conversion.py"
            script.parent.mkdir(parents=True)
            script.write_bytes(Path(__file__).read_bytes())
            if marker in ("dev", ".git"): (package / marker).mkdir()
            elif marker == "AGENTS.md": (package / marker).write_text("Private repository marker.\n")
            elif marker == "broken":
                broken = package / "dev/tools/doc4-convert.py"
                broken.parent.mkdir(parents=True)
                broken.write_text("def syntactically_broken(:\n")
            receipt = package / "receipts"
            code, stdout, _ = run(name, [sys.executable, script, "--compiler", compiler, "--output", receipt], package)
            report = json.loads((receipt / "results.json").read_text())
            counts = dict(PASS=0, FAIL=0 if marker is None else 1, SKIP=1 if marker is None else 0)
            check("packaging/" + name, code == (0 if marker is None else 1) and report["counts"] == counts and
                  (b"Standalone source package" in stdout if marker is None else b"FAIL development-converter" in stdout))

    def mathematical_notation():
        tool = repository / "dev/tools/doc6-algebra-notation.py"
        if not tool.is_file():
            check("notation/development-tool-available", False, str(tool))
            return
        folder = out / "notation"
        source = folder / "source/distro/lib/algebra/src/basic/sit_permut.as"
        source.parent.mkdir(parents=True)
        text = ('#include "aldor"\n' + r'''
define NotationRegression:Category == with {
    +++: Returns $(x\ y)\circ\sigma$ and $\sum\mathbbm{F}$; $\alpha\sigma$.
    compose: () -> ();
    +++: Held $\sigma\ge0$.
    held: () -> ();
    +++: Literal content follows.
    +++: ~~~aldor
    +++: x := "\sigma \aldor{notAReference} $";
    +++: ~~~
    literal: () -> ();
    +++ Plain $\sigma$.
    +++: First introducer still selects plain $\alpha$.
    plain: () -> ();
}
''')
        source.write_text(text)
        (folder / "before.as").write_text(text)
        exclusion = folder / "excluded.json"
        exclusion.write_text(json.dumps([dict(path=source.relative_to(folder / "source").as_posix(), text=r"Held $\sigma\ge0$.")]))
        argv = [sys.executable, tool, "--source", folder / "source", "--exclude", exclusion,
                "--output", folder / "notation.json", "--apply"]
        code, _, _ = run("notation-apply", argv, folder)
        converted = source.read_text()
        check("notation/control-word-delimiters", code == 0 and r"\circ σ" in converted and
              r"\sum 𝔽" in converted and "$ασ$" in converted and r"\circσ" not in converted)
        check("notation/held-literal-and-first-introducer", r"Held $\sigma\ge0$." in converted and
              r'x := "\sigma \aldor{notAReference} $";' in converted and
              r"First introducer still selects plain $\alpha$." in converted)
        (folder / "after.as").write_text(converted)
        same_program("notation/executable-AST", folder)
        digest = hashlib.sha256(source.read_bytes()).hexdigest()
        code, _, _ = run("notation-repeat", argv, folder)
        receipt = json.loads((folder / "notation.json").read_text())
        check("notation/idempotence", code == 0 and receipt["counts"]["files"] == 0 and
              hashlib.sha256(source.read_bytes()).hexdigest() == digest)
        (folder / "documented.as").write_text(converted)
        code, stdout, stderr = run("notation-documentation", [compiler, "-Mname", "-Fmd", "-Ftex", "documented.as"], folder)
        check("notation/documentary-generation", code == 0 and b"(Warning)" not in stdout + stderr)
        latex = shutil.which("lualatex")
        if not latex:
            results.append(dict(name="notation/actual-TeX-control-word", status="SKIP", detail="LuaLaTeX is unavailable"))
            return
        (folder / "render.tex").write_text('\\documentclass{article}\n\\usepackage{amsmath,amssymb}\n'
            '\\begin{document}\n\\input{documented.tex}\n\\end{document}\n')
        env["TEXMFCACHE"] = env["TEXMFVAR"] = str(folder / "tex-cache")
        code, _, _ = run("notation-LaTeX", [latex, "-interaction=nonstopmode", "-halt-on-error", "-no-shell-escape", "render.tex"], folder)
        log = (folder / "render.log").read_text(errors="replace")
        check("notation/actual-TeX-control-word", code == 0 and not any(term in log for term in
              ("Undefined control sequence", "Missing character", "Overfull")))

    for name, action in (("history", history), ("content", content), ("metadata", metadata),
                         ("conditional", conditional), ("whitespace", whitespace),
                         ("application", application), ("packaging", packaging),
                         ("mathematical-notation", mathematical_notation)):
        scenario(name, action)
    return finish()


if __name__ == "__main__":
    raise SystemExit(main())
