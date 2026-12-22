#!/usr/bin/env python3
# documentation-object.py: Compiler file conventions and isolated AS/AO
# documentary equivalence.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Compiler file conventions and isolated AS/AO documentary equivalence."""
import argparse
import hashlib
import html
import json
import os
from pathlib import Path, PureWindowsPath
import re
import shutil
import subprocess
import sys
import tempfile
import struct
import zlib


def sections(data):
    """Test-only AO29 transport editing; no Aldor signature reconstruction."""
    assert data[:8] == b"ALDOAO\x02\x00"
    header = bytearray(data[8:536])
    result = []
    for i in range(struct.unpack_from("<H", header, 6)[0]):
        p = 16 + i * 32
        name, codec = header[p:p + 2]
        offset, stored, raw, crc = struct.unpack_from("<QQQI", header, p + 4)
        payload = data[8 + offset:8 + offset + stored]
        decoded = zlib.decompress(payload) if codec else payload
        assert len(decoded) == raw and zlib.crc32(decoded) == crc
        result.append((name, decoded))
    return header, result


def object_bytes(header, parts):
    header = bytearray(header)
    struct.pack_into("<H", header, 6, len(parts))
    header[16:] = bytes(len(header) - 16)
    output = bytearray(b"ALDOAO\x02\x00" + bytes(header))
    for i, (name, raw) in enumerate(parts):
        compressed = zlib.compress(raw)
        codec = int(len(compressed) < len(raw))
        payload = compressed if codec else raw
        p = 8 + 16 + i * 32
        output[p:p + 4] = bytes((name, codec, 0, 0))
        struct.pack_into("<QQQI", output, p + 4, len(output) - 8, len(payload), len(raw), zlib.crc32(raw))
        output.extend(payload)
    return bytes(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("build_root", type=Path)
    parser.add_argument("source", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--old-compiler", type=Path)
    parser.add_argument("--installed-root", type=Path)
    args = parser.parse_args()
    root, source = args.build_root.resolve(), args.source.resolve()
    scratch = os.environ.get('ALDOR_GATE_SCRATCH', root / "testout")
    out = args.output.resolve() if args.output else Path(tempfile.mkdtemp(prefix="documentation-object-", dir=scratch))
    out.mkdir(parents=True, exist_ok=True)
    compiler = root / "bin/aldor"
    env = dict(os.environ, ALDORROOT=str(root), ALDORARGS="", ALDORTMP=str(out),
               INCPATH=str(root / "include"), LIBPATH=str(root / "lib"))
    results, commands = [], []

    def check(name, ok, detail=""):
        status = "SKIP" if ok is None else "PASS" if ok else "FAIL"
        results.append(dict(name=name, status=status, detail=detail))
        if status != "PASS": print(status, name, detail, flush=True)

    def run(name, argv, cwd, environment=None):
        p = subprocess.run(list(map(str, argv)), cwd=cwd, env=environment or env, capture_output=True, timeout=180)
        (out / (name + ".stdout")).write_bytes(p.stdout)
        (out / (name + ".stderr")).write_bytes(p.stderr)
        commands.append(dict(name=name, argv=list(map(str, argv)), cwd=str(cwd), exit=p.returncode))
        return p

    def clean(p):
        return p.returncode == 0 and not re.search(rb"\((?:Warning|Error|Fatal Error)\)|Program fault", p.stdout + p.stderr)

    def compile_unit(name, flags, filename="unit.as", directory=None):
        directory = directory or out / name
        directory.mkdir(exist_ok=True)
        if filename.endswith(".as"):
            shutil.copyfile(source / "modernization/tests/documentation-object.as", directory / filename)
        return directory, run(name, [compiler, "-Y" + str(out), *flags, filename], directory)

    p = run("bootstrap", [compiler, "-Mno-ALDOR_W_WillObsolete", "-I" + str(source / "lib/axllib/src"),
                           "-Fao=lang.ao", source / "lib/axllib/src/lang.as"], out)
    check("bootstrap", clean(p) and (out / "lang.ao").is_file())
    source_dir, p = compile_unit("source", ["-v", "-Fao", "-Ftex", "-Fmd"])
    check("combined-AO-TeX-Markdown", clean(p) and all((source_dir / ("unit." + ext)).is_file() for ext in ("ao", "tex", "md")))
    expected = {ext: (source_dir / ("unit." + ext)).read_bytes() if (source_dir / ("unit." + ext)).exists() else b"" for ext in ("md", "tex")}
    for ext in ("md", "tex"):
        directory, p = compile_unit("source-only-" + ext, ["-WTa+all", "-F" + ext])
        check(ext + "/source-only", clean(p) and (directory / ("unit." + ext)).read_bytes() == expected[ext])
        check(ext + "/source-semantic-phases-only", b'Starting "tinfer"' in p.stdout + p.stderr and not any((directory / ("unit." + x)).exists() for x in ("ao", "fm", "c", "o")) and
              not re.search(rb'Starting "(?:genfoam|optfoam|putao|putc|putobject)"', p.stdout + p.stderr))
    isolated = out / "isolated"; isolated.mkdir(exist_ok=True)
    if (source_dir / "unit.ao").exists(): shutil.copyfile(source_dir / "unit.ao", isolated / "unit.ao")
    # The original file is unavailable throughout all AO executions.
    if (source_dir / "unit.as").exists(): (source_dir / "unit.as").unlink()
    for flags, label in ((["-Ftex"], "tex"), (["-Fmd"], "md"), (["-Ftex", "-Fmd"], "both")):
        directory = isolated / label; directory.mkdir(exist_ok=True)
        p = run("ao-" + label, [compiler, "-Y" + str(out), "-WTa+all", *flags, "../unit.ao"], directory)
        check("AO-only/" + label, clean(p))
        for ext in ("tex", "md"):
            if "-F" + ext not in flags: continue
            product = directory / ("unit." + ext)
            check("AS-AO-identical/" + label + "/" + ext, product.exists() and bool(expected[ext]) and product.read_bytes() == expected[ext])
        check("AO-no-FOAM/" + label, not re.search(rb'Starting "(?:genfoam|optfoam|putao|putc|putobject)"', p.stdout + p.stderr))
    md = html.unescape(re.sub(r"<[^>]*>", "", expected["md"].decode()))
    for marker in ("UNIT_OVERVIEW", "CATEGORY_FORWARD", "LEGACY_LITERAL", "FORWARD_BLOCK", "BACKWARD_BLOCK", "CONDITION_BODY", "NESTED_BODY", "DOMAIN_FORWARD", "DOMAIN_OPERATION", "LITERAL_PROTECTED"):
        check("content/" + marker, marker in md)
    check("anonymous-parameters", "anonymous: (T, T) -> T" in md)
    check("semantic-links", len(re.findall(rb'href="#aldor-', expected["md"])) >= 10)
    check("Unicode-math", "∀ α∈ℤ:" in md)
    check("literal-protection", r"\aldor{missingLiteral} $ unclosed" in md and r"\aldor{missingInline} $" in md)
    for kind in ("source", "object"):
        directory = out / ("naming-" + kind); directory.mkdir(exist_ok=True)
        target = directory / "outputs"; target.mkdir(exist_ok=True)
        filename = "unit.as" if kind == "source" else "unit.ao"
        shutil.copyfile(source / "modernization/tests/documentation-object.as" if kind == "source" else isolated / "unit.ao", directory / filename)
        p = run("naming-" + kind, [compiler, "-Y" + str(out), "-Routputs", "-Fmd=chosen.md", "-Ftex:chosen.tex", filename], directory)
        check("naming/" + kind, clean(p) and (directory / "chosen.md").exists() and (directory / "chosen.tex").exists())
        p = run("directory-" + kind, [compiler, "-Y" + str(out), "-Routputs", "-Fmd", "-Ftex", filename], directory)
        check("directory/" + kind, clean(p) and all((target / ("unit." + ext)).exists() for ext in ("md", "tex")))
        shutil.copyfile(directory / filename, directory / ("other." + filename.rsplit(".", 1)[1]))
        p = run("multiple-" + kind, [compiler, "-Y" + str(out), "-Mno-ALDOR_W_WillObsolete", "-Fmd", "-Ftex", filename, "other." + filename.rsplit(".", 1)[1]], directory)
        check("multiple-inputs/" + kind, clean(p) and all((directory / (name + "." + ext)).exists() for name in ("unit", "other") for ext in ("md", "tex")))
    directory = out / "mixed-inputs"; directory.mkdir(exist_ok=True)
    shutil.copyfile(source / "modernization/tests/documentation-object.as", directory / "mixed.as")
    shutil.copyfile(isolated / "unit.ao", directory / "unit.ao")
    p = run("mixed-inputs", [compiler, "-Wgcfile", "-Y" + str(out), "-Fmd", "-Ftex", "mixed.as", "unit.ao"], directory)
    check("mixed-AS-AO-inputs", clean(p) and all((directory / (name + "." + ext)).exists() for name in ("mixed", "unit") for ext in ("md", "tex")))
    # File generation itself must work with no presentation/native tools on PATH.
    with tempfile.TemporaryDirectory(dir="/tmp" if sys.platform == "cygwin" else out) as path:
        if sys.platform == "cygwin":
            # Windows also searches PATH for DLLs. Keep the original Cygwin
            # runtime identity and expose no executables from its directory.
            bindir = subprocess.check_output(["cygpath", "-w", "/usr/bin"], text=True)
            libraries = subprocess.check_output(["cygcheck", compiler], text=True)
            for line in libraries.splitlines():
                dll = PureWindowsPath(line.strip())
                if dll.parent == PureWindowsPath(bindir.strip()) and dll.suffix.lower() == ".dll":
                    os.link(Path("/usr/bin") / dll.name, Path(path) / dll.name)
        restricted = dict(env, PATH=path)
        for filename, label in (("mixed.as", "AS"), ("unit.ao", "AO")):
            base = "no-tools-" + label
            p = run(base, [compiler, "-Y" + str(out), "-Fmd=" + base + ".md",
                           "-Ftex=" + base + ".tex", filename], directory, restricted)
            check("no-presentation-tools/" + label, clean(p) and
                  all((directory / (base + "." + ext)).exists() for ext in ("md", "tex")))
    for level in (0, 3):
        products = []
        for docs in (False, True):
            directory, p = compile_unit(f"products-Q{level}-{docs}", ["-Q" + str(level), "-Fao", "-Ffm", "-Fc", *(["-Fmd", "-Ftex"] if docs else [])])
            check(f"ordinary/Q{level}/{docs}", clean(p))
            products.append(directory)
        for ext in ("ao", "fm", "c"):
            check(f"documentation-on-off/Q{level}/{ext}", (products[0] / ("unit." + ext)).read_bytes() == (products[1] / ("unit." + ext)).read_bytes())
    # Documentary reading must not decode FOAM at all: leave a deliberately
    # failing FOAM checksum while retaining valid semantic/documentary sections.
    if (isolated / "unit.ao").exists():
        payload = (isolated / "unit.ao").read_bytes()
        header, parts = sections(payload)
        poisoned = bytearray(payload)
        for i, (name, raw) in enumerate(parts):
            if name == 1: poisoned[8 + 16 + i * 32 + 28] ^= 1
        (isolated / "no-foam.ao").write_bytes(poisoned)
        p = run("no-foam", [compiler, "-Y" + str(out), "-Fmd=no-foam.md", "-Ftex=no-foam.tex", "no-foam.ao"], isolated)
        check("AO-never-decodes-FOAM", clean(p) and all((isolated / ("no-foam." + ext)).read_bytes() == expected[ext] for ext in ("md", "tex")))
        # Remove only the optional trailer, producing the exact legacy Doc
        # prefix over the same valid semantic interface. No names are invented.
        legacy_parts = []
        has_trailer = False
        for name, raw in parts:
            if name == 13:
                at = 0
                # Every legacy record starts with a 16-bit Syme index. The
                # sentinel is the total count stored at the start of LIB_Name.
                name_raw = next(r for n, r in parts if n == 5)
                symec = struct.unpack_from("<H", name_raw)[0]
                while True:
                    index = struct.unpack_from("<H", raw, at)[0]; at += 2
                    if index == symec: break
                    previous = struct.unpack_from("<I", raw, at)[0]; at += 4
                    if previous == 0x7fffffff: at = raw.index(b"\0", at) + 1
                has_trailer = raw[at:at + 8] == b"ALDORDOC"
                raw = raw[:at]
            legacy_parts.append((name, raw))
        check("AO-retains-occurrence-trailer", has_trailer)
        (isolated / "legacy.ao").write_bytes(object_bytes(header, legacy_parts))
        p = run("legacy-input", [compiler, "-Y" + str(out), "-Fmd=legacy.md", "-Ftex=legacy.tex", "legacy.ao"], isolated)
        legacy = (isolated / "legacy.md").read_text() if (isolated / "legacy.md").exists() else ""
        check("legacy-object-fallback", p.returncode == 0 and b"lacks documentary occurrence metadata" in p.stdout + p.stderr and bool(legacy))
        check("legacy-does-not-fabricate-file-comment", "UNIT_OVERVIEW" not in legacy)
        visible = html.unescape(re.sub(r"<[^>]*>", "", legacy))
        check("legacy-recovers-semantic-members", all(name in visible for name in ("identity:", "legacy:", "forward:", "own:")))
        check("legacy-recovers-conditional-availability", "Requires:" in visible and "required" in visible and "available:" in visible)
        (isolated / "no-doc-section.ao").write_bytes(object_bytes(header, [(n, r) for n, r in parts if n != 13]))
        p = run("no-doc-section", [compiler, "-Y" + str(out), "-Fmd=no-doc-section.md", "no-doc-section.ao"], isolated)
        check("missing-documentary-section", p.returncode == 0 and b"lacks documentary occurrence metadata" in p.stdout + p.stderr and (isolated / "no-doc-section.md").exists())
        # A CRC-valid truncated legacy prefix must fail before its historical
        # string readers consume it.
        prefix_parts = [(n, b"\0" if n == 13 else r) for n, r in parts]
        (isolated / "bad-prefix.ao").write_bytes(object_bytes(header, prefix_parts))
        p = run("bad-prefix", [compiler, "-Y" + str(out), "-Fmd=bad-prefix.md", "bad-prefix.ao"], isolated)
        check("invalid-legacy-prefix", p.returncode != 0 and b"Program fault" not in p.stdout + p.stderr)
        # CRC-valid truncated/unknown metadata must fail cleanly, never overread.
        for label, transform in (("truncated", lambda raw: raw[:-1]),
                                 ("version", lambda raw: raw.replace(b"ALDORDOC\x01\0\0\0", b"ALDORDOC\xff\0\0\0", 1))):
            changed = [(n, transform(raw) if n == 13 else raw) for n, raw in parts]
            (isolated / (label + ".ao")).write_bytes(object_bytes(header, changed))
            p = run("metadata-" + label, [compiler, "-Y" + str(out), "-Fmd=" + label + ".md", label + ".ao"], isolated)
            check("invalid-metadata/" + label, p.returncode != 0 and b"Program fault" not in p.stdout + p.stderr)
    # Failed references are retained too: a quiet ordinary AO build must not
    # erase warnings that a later documentation request is supposed to report.
    directory = out / "failed-references"; directory.mkdir(exist_ok=True)
    (directory / "failure.as").write_text('#library LangLib "lang.ao"\nimport from LangLib;\n' +
        'define Failure(T: Type): Category == with {\nitem: T;\n' +
        '++: Bad \\aldor{missingTarget} and unclosed \\aldor{unfinished\n' +
        '++ Also broken \\aldor{first and \\aldor{T}\n}\n')
    p = run("failure-save", [compiler, "-Y" + str(out), "-Fao", "failure.as"], directory)
    check("failed-reference/quiet-AO-retention", clean(p))
    p = run("failure-source", [compiler, "-Y" + str(out), "-Fmd=source.md", "failure.as"], directory)
    (directory / "failure.as").unlink()
    q = run("failure-object", [compiler, "-Y" + str(out), "-Fmd=object.md", "failure.ao"], directory)
    for label, response in (("source", p), ("object", q)):
        messages = response.stdout + response.stderr
        check("failed-reference/warnings/" + label, response.returncode == 0 and messages.count(b"(Warning)") == 3 and
              b"missingTarget" in messages and b"unfinished" in messages)
    check("failed-reference/output-equivalence", (directory / "source.md").exists() and (directory / "object.md").exists() and
          (directory / "source.md").read_bytes() == (directory / "object.md").read_bytes())
    directory = out / "empty-unit"; directory.mkdir(exist_ok=True)
    (directory / "empty.as").write_text('#library LangLib "lang.ao"\nimport from LangLib;\nEmpty: with == add;\n')
    p = run("empty-source", [compiler, "-Y" + str(out), "-Fao", "-Fmd=source.md", "-Ftex=source.tex", "empty.as"], directory)
    (directory / "empty.as").unlink()
    q = run("empty-object", [compiler, "-Y" + str(out), "-Fmd=object.md", "-Ftex=object.tex", "empty.ao"], directory)
    check("absent-comments/both-formats", clean(p) and clean(q) and all((directory / ("source." + ext)).read_bytes() ==
          (directory / ("object." + ext)).read_bytes() for ext in ("md", "tex")))
    for flags, label in ((["-Wgc", "-WTg+genfoam+optfoam+putc+putao"], "phases"), (["-Wgcfile"], "file")):
        directory, p = compile_unit("collection-" + label, [*flags, "-Fao", "-Fc", "-Fmd", "-Ftex"])
        check("collection/" + label, clean(p) and all((directory / ("unit." + ext)).read_bytes() == expected[ext] for ext in ("md", "tex")))
    # Actual complete library sources exercise the same source/object view;
    # the compiled source copies are removed before isolated AO recovery.
    actual_sources = ("lib/aldor/src/base/sal_copy.as", "lib/aldor/src/base/sal_otype.as",
                      "lib/aldor/src/base/ald_pfunc.as", "lib/algebra/src/categories/sit_spzble.as",
                      "lib/algebra/src/categories/sit_euclid.as", "lib/algebra/src/categories/alg_cansimp.as")
    for relative in actual_sources:
        original = source / relative
        directory = out / ("actual-" + original.stem); directory.mkdir(exist_ok=True)
        local = directory / original.name; shutil.copyfile(original, local)
        p = run("actual-source-" + original.stem, [compiler, "-Mno-ALDOR_W_OverRideLibraryFile", "-I" + str(original.parent), "-Fao", "-Fmd=source.md", "-Ftex=source.tex", local.name], directory)
        check("actual-library/source/" + original.stem, clean(p))
        local.unlink()
        recovery = directory / "isolated"; recovery.mkdir(exist_ok=True)
        if local.with_suffix(".ao").exists(): shutil.copyfile(local.with_suffix(".ao"), recovery / local.with_suffix(".ao").name)
        q = run("actual-object-" + original.stem, [compiler, "-Mno-ALDOR_W_OverRideLibraryFile", "-laldor", *(["-lalgebra"] if "algebra" in relative else []), "-Fmd=object.md", "-Ftex=object.tex", local.with_suffix(".ao").name], recovery)
        check("actual-library/AO/" + original.stem, clean(q))
        for ext in ("md", "tex"):
            before, after = directory / ("source." + ext), recovery / ("object." + ext)
            check("actual-library/equivalence/" + original.stem + "/" + ext, before.exists() and after.exists() and before.read_bytes() == after.read_bytes())
    for docs in (False, True):
        directory = out / ("interpreter-" + str(docs)); directory.mkdir(exist_ok=True)
        (directory / "control.as").write_text('++++: Interpreter arithmetic control.\n#include "aldor"\n' +
            'import from MachineInteger, TextWriter, WriterManipulator;\n' +
            'answer:MachineInteger == 40 + 2;\n++: The computed answer.\nstdout << answer << endnl;\n')
        p = run("interpreter-" + str(docs), [compiler, "-ginterp", "-laldor", *(["-Fmd", "-Ftex"] if docs else []), "control.as"], directory)
        check("interpreter/documentation-" + str(docs), clean(p) and p.stdout.strip() == b"42")
    if args.installed_root:
        installed = args.installed_root.resolve()
        archive = installed / "lib/libaldor.al"
        directory = out / "installed"; directory.mkdir(exist_ok=True)
        p = run("installed-extract", ["/usr/bin/ar", "x", archive], directory)
        objects = sorted(directory.glob("*.ao"))
        selected = next((p for p in objects if p.stem == "sal_copy"), objects[0] if objects else None)
        if selected:
            p = run("installed-object", [compiler, "-Y" + str(installed / "lib"), "-Fmd", "-Ftex", selected.name], directory)
            check("installed-library-AO", p.returncode == 0 and all(selected.with_suffix("." + ext).exists() for ext in ("md", "tex")))
        else: check("installed-library-AO", False, "No extracted AO")
    if args.old_compiler:
        directory = out / "legacy-reader"; directory.mkdir(exist_ok=True)
        shutil.copyfile(isolated / "unit.ao", directory / "unit.ao")
        p = run("legacy-reader", [args.old_compiler.resolve(), "-Y" + str(out), "-Ffm", "unit.ao"], directory)
        check("old-reader/new-object", clean(p) and (directory / "unit.fm").exists())
        (directory / "consumer.as").write_text('#library LangLib "lang.ao"\nimport from LangLib;\n' +
            '#library Docs "unit.ao"\nimport from Docs;\n' +
            'categoryUse(T:Type, D:DocumentedCategory(T), x:T):T == overloaded(x)$D;\n' +
            'identityForward(T:Type, x:T):T == identity(T,x)$DocumentedDomain;\n')
        p = run("legacy-semantic-consumer", [args.old_compiler.resolve(), "-Y" + str(out), "-Fao", "-Ffm", "-Fc", "consumer.as"], directory)
        check("old-reader/new-semantic-interface", clean(p) and all((directory / ("consumer." + ext)).exists() for ext in ("ao", "fm", "c")))

    p = run("help", [compiler, "-hF"], out)
    check("help/doc-file-types", p.returncode == 0 and b"Markdown documentation (from .as or .ao)" in p.stdout and
          b"LaTeX documentation fragment (from .as or .ao)" in p.stdout)
    p = run("invalid", [compiler, "-Fmd", "-Ftex", "missing.ao"], out)
    check("missing-input-diagnostic", p.returncode != 0 and b"missing.ao" in p.stdout + p.stderr)
    (out / "broken.ao").write_bytes(b"invalid object")
    p = run("broken", [compiler, "-Fmd", "broken.ao"], out)
    check("invalid-AO-diagnostic", p.returncode != 0 and b".ao" in p.stdout + p.stderr and b"Program fault" not in p.stdout + p.stderr)
    counts = {status: sum(r["status"] == status for r in results) for status in ("PASS", "FAIL", "SKIP")}
    (out / "results.json").write_text(json.dumps(dict(counts=counts, results=results, commands=commands, compiler_sha256=hashlib.sha256(compiler.read_bytes()).hexdigest()), indent=2) + "\n")
    print("Documentation object regression: " + " / ".join(f"{counts[s]} {s}" for s in counts))
    print("Artifacts:", out)
    return int(bool(counts["FAIL"]))


if __name__ == "__main__":
    raise SystemExit(main())
