#!/usr/bin/env python3
# test-census.py: Reconcile primary test registrations with their recorded
# outcomes.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Reconcile primary test registrations with their recorded outcomes."""
from collections import Counter, defaultdict
import contextlib
import csv
import io
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile


def fail(message):
    raise ValueError(message)


def array_body(text, name):
    match = re.search(r"^" + re.escape(name) + r"=\(\n(.*?)^\)",
                      text, re.M | re.S)
    if not match:
        if name == "ErrErr":
            return []
        fail("missing test array " + name)
    return re.sub(r"#.*", "", match.group(1)).split()


def marker_cases(path, category):
    text = path.read_text(errors="replace")
    directives = re.findall(
        r"^[ \t]*-->[ \t]*(test[a-z]*)([^\r\n]*)", text, re.M)
    result = []
    for command, args in directives:
        if category == "phase" and command == "testphase":
            result.append("phase " + args.strip())
        elif category == "gen" and command.startswith("testgen"):
            suffix = command[len("testgen"):]
            rest = args.lstrip()
            code = suffix or (rest.split(None, 1)[0] if rest else "?")
            # These are Aldor generation selectors, not literal file suffixes.
            # In particular, FOAM `f` emits .fm, Lisp `l` emits .lsp, and
            # abstract syntax `y` emits .asy.
            extension = {"f": "fm", "l": "lsp", "y": "asy",
                         "a": "ax", "i": "ai"}.get(code, code)
            result.append("generation ." + extension)
        elif category == "comp" and command == "testcomp":
            result.append("compilation")
        elif ((category == "int" and command == "testint") or
              (category == "run" and command == "testrun")):
            result.append("execution")
        elif category == "errs" and command == "testerrs":
            result.append("error report")
    return result


def collect(srcroot):
    srcroot = pathlib.Path(srcroot).resolve()
    expected = Counter()
    counts = Counter()
    references = set()
    selected_axllib = 0
    axllib_no_directive = []
    axllib_groups = []

    compiler_build = (srcroot / "aldor/test/build.sh").read_text()
    for list_name, group in (("OK_FILES", "ok"), ("DIFF_FILES", "diff")):
        for test in array_body(compiler_build, list_name):
            expected[("compiler", group, test, "script")] += 1
    counts["compiler"] = sum(v for k, v in expected.items() if k[0] == "compiler")

    axdir = srcroot / "lib/axllib/test"
    axbuild = (axdir / "build.sh").read_text()
    categories = (("Script", "script"), ("Phase", "phase"), ("Gen", "gen"),
                  ("Comp", "comp"), ("Int", "int"), ("Run", "run"),
                  ("Err", "errs"))
    classes = (("Ok", "ok"), ("Fix", "fix"), ("Diff", "diff"),
               ("Err", "err"))
    seen_groups = set()
    for prefix, category in categories:
        for suffix, group in classes:
            for name in array_body(axbuild, prefix + suffix):
                group_id = (group, category, name)
                if group_id in seen_groups:
                    fail("duplicate AxlLib selection: " + repr(group_id))
                seen_groups.add(group_id)
                axllib_groups.append((category, name, group))
                selected_axllib += 1
                source = axdir / name
                if not source.is_file():
                    fail("registered AxlLib input is missing: " + name)
                if category == "script":
                    kinds = ["script"]
                else:
                    kinds = marker_cases(source, category)
                    if not kinds:
                        axllib_no_directive.append(name)
                for kind in kinds:
                    expected[("axllib", group, name, kind)] += 1
                if group == "ok":
                    suffix_ref = {"script": "R", "phase": ".R",
                                  "int": ".out", "run": ".out",
                                  "errs": ".E"}.get(category)
                    if suffix_ref:
                        refname = name + suffix_ref if category == "script" \
                            else name[:-3] + suffix_ref
                        references.add(refname)
    counts["axllib-selection-groups"] = selected_axllib
    counts["axllib"] = sum(v for k, v in expected.items() if k[0] == "axllib")

    for suite, directory, variants in (
        ("libaldor", srcroot / "lib/aldor/src", ("regularAldor", "debugAldor")),
        ("algebra", srcroot / "lib/algebra/src", ("aldorStd", "aldorDebug", "aldorGmp")),
    ):
        tests = sorted(p for p in directory.rglob("*.as")
                       if "ALDORTEST" in p.read_text(errors="replace"))
        names = [p.stem for p in tests]
        if len(names) != len(set(names)):
            fail("duplicate " + suite + " test basename")
        for variant in variants:
            for name in names:
                expected[(suite, variant, name, "execution")] += 1
        counts[suite + "-source-files"] = len(names)
        counts[suite] = sum(v for k, v in expected.items() if k[0] == suite)

    counts["primary-total"] = sum(counts[s] for s in
                                  ("compiler", "axllib", "libaldor", "algebra"))
    counts["axllib-active-references"] = len(references)
    return expected, counts, references, axllib_no_directive, axllib_groups


def manifest_rows(expected):
    for key in sorted(expected):
        for _ in range(expected[key]):
            yield key


def write_selection_map(srcroot, output):
    _, _, _, _, groups = collect(srcroot)
    path = pathlib.Path(output)
    path.write_text("".join("%s\t%s\t%s\n" % group
                             for group in sorted(groups)))
    print("AxlLib selected file/category groups: %d" % len(groups))


def describe(srcroot):
    expected, counts, references, no_directive, _ = collect(srcroot)
    print("Primary test registrations (current source):")
    print("  compiler self-test cases: %d" % counts["compiler"])
    print("  AxlLib selected file/category groups: %d" %
          counts["axllib-selection-groups"])
    print("  AxlLib directive-level result cases: %d" % counts["axllib"])
    print("  AxlLib expected reference outputs for OK selections: %d" %
          counts["axllib-active-references"])
    print("  libaldor: %d source files, %d variant cases" %
          (counts["libaldor-source-files"], counts["libaldor"]))
    print("  Algebra: %d source files, %d variant cases" %
          (counts["algebra-source-files"], counts["algebra"]))
    print("  registered primary result cases: %d" % counts["primary-total"])
    if no_directive:
        print("  selected AxlLib files without matching directives: %s" %
              ", ".join(sorted(set(no_directive))))


def check_references(srcroot):
    _, _, references, _, _ = collect(srcroot)
    srcroot = pathlib.Path(srcroot).resolve()
    reference_root = srcroot / "lib/axllib/testout"
    missing = sorted(name for name in references if not (reference_root / name).is_file())
    if missing:
        fail("missing active AxlLib references: " + ", ".join(missing))
    project = srcroot.parent
    probe = subprocess.run(["git", "-C", str(project), "rev-parse", "--show-toplevel"],
                           text=True, capture_output=True)
    if probe.returncode == 0 and pathlib.Path(probe.stdout.strip()).resolve() == project:
        tracked = subprocess.run(
            ["git", "-C", str(project), "ls-files", "-z", "--",
             "distro/lib/axllib/testout/"], check=True, capture_output=True
        ).stdout.decode().split("\0")
        tracked_names = {pathlib.PurePosixPath(path).name for path in tracked if path}
        untracked = sorted(references - tracked_names)
        if untracked:
            fail("untracked active AxlLib references: " + ", ".join(untracked))
    print("active AxlLib references verified: %d" % len(references))


def read_result_tsv(path, suite, group_col, test_col, kind_col, status_col):
    path = pathlib.Path(path)
    rows = []
    with path.open(newline="") as stream:
        reader = csv.DictReader(stream, delimiter="\t")
        if reader.fieldnames != ["suite", "class", "test", "kind", "status"]:
            fail("unexpected result header in " + str(path))
        for line, row in enumerate(reader, 2):
            if None in row or any(value is None for value in row.values()):
                fail("malformed result row %s:%d" % (path, line))
            if row.get("suite") != suite:
                fail("wrong suite in %s:%d: %s" % (path, line, row.get("suite")))
            status = row.get(status_col)
            if status not in ("OK", "DIFFERENT", "ERROR", "ERROR_COMPILE", "ERROR_RUN"):
                fail("unexpected or incomplete status in %s:%d: %s" %
                     (path, line, status))
            rows.append((suite, row[group_col], row[test_col], row[kind_col], status))
    return rows


def read_actual(root):
    root = pathlib.Path(root)
    testout = pathlib.Path(os.environ.get('ALDOR_TEST_OUTPUT_ROOT') or root/'testout')
    rows = []
    compiler_dir = testout / "aldor"
    for group, logname in (("ok", "tout-ok.log"), ("diff", "tout-diff.log")):
        path = compiler_dir / logname
        if not path.is_file():
            fail("missing compiler result log: " + str(path))
        for number, line in enumerate(path.read_text(errors="replace").splitlines(), 1):
            if not line.startswith(">> "):
                continue
            match = re.fullmatch(r">> (.*): \(script\) (OK|DIFFERENT|ERROR)", line)
            if not match:
                fail("unrecognized compiler result at %s:%d: %s" %
                     (path, number, line))
            rows.append(("compiler", group, match.group(1), "script", match.group(2)))

    axfile = testout / "lib/axllib/results.tsv"
    rows.extend(read_result_tsv(axfile, "axllib", "class", "test", "kind", "status"))
    for suite in ("libaldor", "algebra"):
        result_dir = "aldor" if suite == "libaldor" else suite
        path = testout / "lib" / result_dir / "results.tsv"
        with path.open(newline="") as stream:
            reader = csv.DictReader(stream, delimiter="\t")
            if reader.fieldnames != ["suite", "variant", "test", "status", "reference", "actual"]:
                fail("unexpected result header in " + str(path))
            for line, row in enumerate(reader, 2):
                if None in row or any(value is None for value in row.values()):
                    fail("malformed result row %s:%d" % (path, line))
                if row.get("suite") != suite:
                    fail("wrong suite in %s:%d" % (path, line))
                status = row.get("status")
                if status not in ("OK", "DIFFERENT", "ERROR", "ERROR_COMPILE", "ERROR_RUN"):
                    fail("unexpected or incomplete status in %s:%d: %s" %
                         (path, line, status))
                rows.append((suite, row["variant"], row["test"], "execution", status))
    return rows


def compare(expected, actual, report=True):
    want = Counter(expected)
    got = Counter(row[:4] for row in actual)
    errors = []
    for row in actual:
        if row[4] not in ("OK", "DIFFERENT", "ERROR", "ERROR_COMPILE", "ERROR_RUN"):
            errors.append("unexpected or incomplete status: " + repr(row))
    for key in sorted(want.keys() | got.keys()):
        if key not in want:
            errors.append("unknown result: " + repr(key) + " x%d" % got[key])
        elif got[key] < want[key]:
            errors.append("missing result: " + repr(key) + " x%d" % (want[key] - got[key]))
        elif got[key] > want[key]:
            errors.append("duplicate result: " + repr(key) + " x%d" % (got[key] - want[key]))
    suites = ("compiler", "axllib", "libaldor", "algebra")
    actual_counts = Counter(row[0] for row in actual)
    for suite in suites:
        expected_count = sum(n for key, n in want.items() if key[0] == suite)
        if actual_counts[suite] != expected_count:
            errors.append("inconsistent %s suite total: expected %d, recorded %d" %
                          (suite, expected_count, actual_counts[suite]))
    if report:
        for suite in suites:
            n = sum(v for k, v in want.items() if k[0] == suite)
            print("%s registered=%d recorded=%d" % (suite, n, actual_counts[suite]))
        print("primary registered=%d recorded=%d" % (sum(want.values()), len(actual)))
        if errors:
            for error in errors:
                print("CENSUS ERROR: " + error, file=sys.stderr)
            return False
        print("primary test census: complete")
    return not errors


def check_root(root, srcroot):
    expected, _, _, _, _ = collect(srcroot)
    actual = read_actual(root)
    return compare(list(manifest_rows(expected)), actual)


def count_registered(srcroot, suite, group=None):
    expected, _, _, _, _ = collect(srcroot)
    print(sum(n for key, n in expected.items()
              if key[0] == suite and (group is None or key[1] == group)))


def self_test(srcroot):
    expected, counts, _, _, _ = collect(srcroot)
    if counts["compiler"] != 29 or counts["axllib-selection-groups"] != 688 \
            or counts["axllib"] != 762 or counts["libaldor"] != 12 \
            or counts["algebra"] != 72 or counts["primary-total"] != 875 \
            or counts["axllib-active-references"] != 397:
        fail("current registration census changed: " + repr(counts))
    rows = list(manifest_rows(expected))
    complete = [(suite, group, test, kind, "OK") for suite, group, test, kind in rows]
    def write_root(root, records):
        compiler = root / "testout/aldor"
        ax = root / "testout/lib/axllib"
        sal = root / "testout/lib/aldor"
        alg = root / "testout/lib/algebra"
        for directory in (compiler, ax, sal, alg):
            directory.mkdir(parents=True, exist_ok=True)
        logs = {"ok": [], "diff": []}
        table = defaultdict(list)
        for suite, group, test, kind, status in records:
            if suite == "compiler":
                logs[group].append(">> %s: (script) %s" % (test, status))
            elif suite == "axllib":
                table[suite].append((suite, group, test, kind, status))
            else:
                table[suite].append((suite, group, test, status, "-", "-"))
        for group, name in (("ok", "tout-ok.log"), ("diff", "tout-diff.log")):
            (compiler / name).write_text("\n".join(logs[group]) + "\n")
        (ax / "results.tsv").write_text(
            "suite\tclass\ttest\tkind\tstatus\n" +
            "".join("\t".join(row) + "\n" for row in table["axllib"]))
        header = "suite\tvariant\ttest\tstatus\treference\tactual\n"
        for suite, directory in (("libaldor", sal), ("algebra", alg)):
            (directory / "results.tsv").write_text(
                header + "".join("\t".join(row) + "\n" for row in table[suite]))

    def result(root, records):
        write_root(root, records)
        with contextlib.redirect_stdout(io.StringIO()), \
             contextlib.redirect_stderr(io.StringIO()):
            try:
                return check_root(root, srcroot)
            except ValueError:
                return False

    with tempfile.TemporaryDirectory(prefix="aldor-test-census-") as temp:
        base = pathlib.Path(temp)
        marker = base / "generation-markers.as"
        marker.write_text("\n".join(
            "--> testgen " + code for code in ("c", "f", "l", "y", "a", "i")))
        expected_generations = ["generation ." + suffix for suffix in
                                ("c", "fm", "lsp", "asy", "ax", "ai")]
        if marker_cases(marker, "gen") != expected_generations:
            fail("generation selector to output suffix mapping changed")
        if not result(base / "complete", complete):
            fail("complete synthetic suite rejected")
        previous=os.environ.get('ALDOR_TEST_OUTPUT_ROOT')
        try:
            # A complete saved census cannot satisfy a missing redirected run.
            os.environ['ALDOR_TEST_OUTPUT_ROOT']=str(base/'missing-current/testout')
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                try:accepted=check_root(base/'complete',srcroot)
                except ValueError:accepted=False
            if accepted:fail('stale canonical census substituted for redirected current output')
        finally:
            if previous is None:os.environ.pop('ALDOR_TEST_OUTPUT_ROOT',None)
            else:os.environ['ALDOR_TEST_OUTPUT_ROOT']=previous
        probes = (
            ("missing", complete[1:]),
            ("duplicate", complete + [complete[0]]),
            ("unknown", complete + [("algebra", "wrong", "ghost", "execution", "OK")]),
            ("skip", complete[:-1] + [complete[-1][:-1] + ("SKIP",)]),
        )
        for name, records in probes:
            if result(base / name, records):
                fail(name + " synthetic records unexpectedly passed")
    print("census scopes: compiler 29, AxlLib 688 selections/762 cases, "
          "libaldor 12, Algebra 72; total 875; OK-selection references 397")
    print("synthetic completeness probes: complete/missing/duplicate/unknown/skip/redirected-stale PASS")


def main(argv):
    if len(argv) < 2:
        fail("usage: test-census.py describe SRCROOT | selection-map SRCROOT OUT | "
             "references SRCROOT | count SRCROOT SUITE [GROUP] | "
             "check ROOT SRCROOT | self-test SRCROOT")
    action = argv[1]
    if action == "selection-map" and len(argv) == 4:
        write_selection_map(argv[2], argv[3])
        return 0
    if action == "describe" and len(argv) == 3:
        describe(argv[2])
        return 0
    if action == "references" and len(argv) == 3:
        check_references(argv[2])
        return 0
    if action == "count" and len(argv) in (4, 5):
        count_registered(argv[2], argv[3], argv[4] if len(argv) == 5 else None)
        return 0
    if action == "check" and len(argv) == 4:
        return 0 if check_root(argv[2], argv[3]) else 1
    if action == "self-test" and len(argv) == 3:
        self_test(argv[2])
        return 0
    fail("invalid test-census.py arguments")


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv))
    except (OSError, ValueError, KeyError, csv.Error) as error:
        print("test census error: " + str(error), file=sys.stderr)
        sys.exit(1)
