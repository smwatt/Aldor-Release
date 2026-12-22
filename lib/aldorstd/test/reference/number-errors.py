"""Small malformed-input companion to the compiled NumberSyntax test."""
from pathlib import Path
import subprocess

base = Path(__file__).resolve().parent.parent
cases = [
    ("", "missing digits"), (".", "missing digits"),
    ("1r1", "radix must be"), ("37r1", "radix must be"),
    ("2r102", "digit outside radix"), ("16rff", "missing digits"),
    ("1e", "missing exponent"), ("1e+", "missing exponent"),
    ("--1", "missing digits"), ("-16r-FF", "repeated sign"),
    ("12_", "unfinished continuation"), ("16r", "missing digits"),
]
failed = 0
for i, (source, diagnostic) in enumerate(cases):
    p = subprocess.run([str(base / "build/number-test"), source],
                       text=True, capture_output=True, timeout=10)
    log = p.stdout + p.stderr
    (base / ("build/number-invalid-" + str(i) + ".log")).write_text(log)
    ok = "number: " + diagnostic in log and "UNEXPECTED SUCCESS" not in log and "PASS " not in log
    if not ok:
        failed += 1
        print("FAIL lexical malformed input", repr(source), repr(log))
print(f"Number syntax errors: PASS {len(cases)-failed}; FAIL {failed}; SKIP 0")
raise SystemExit(bool(failed))
