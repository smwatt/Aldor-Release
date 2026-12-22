.DEFAULT_GOAL := all
.DELETE_ON_ERROR:
SHELL := /bin/bash
ALDOR_ROOT ?= $(HOME)/bin/aldor/$(shell arch)/vCurrent
export PYTHONDONTWRITEBYTECODE := 1
export ALDORROOT := $(ALDOR_ROOT)
export PATH := $(ALDOR_ROOT)/bin:$(PATH)
ALDOR := $(ALDOR_ROOT)/bin/aldor
FLAGS := -laxllib -Q3
MINI := ../distro/modernization/tests/machine-new

# L1.10 local compatibility/poison/semantic gates; large historical curves are
# intentionally separate. All temporary products remain inside libdev/build.
.PHONY: test-bint-readiness bench-historical-bint
test: test-replacement-readiness
test-bint-readiness:
	TMPDIR="$(CURDIR)/build/L1.10-tmp" python3 test/bint-readiness.py

bench-historical-bint: test-bint-readiness
	TMPDIR="$(CURDIR)/build/L1.10-tmp" python3 bench/historical-bint.py --full --no-build

.PHONY: all test test-quick bench clean environment scalar-drafts compiler-referral
all: build/language-smoke build/mini-smoke build/number-test build/integer-test build/float16-test build/scan-errors
all: build/storage-test build/storage-errors
all: build/digit-code.ao

build/index-digit.ao: src/index-digit.as build/fixed-integer.ao
	cp "$<" build/
	cd build && "$(ALDOR)" $(FLAGS) -Fao -Fo -Fc -Ffm index-digit.as

build/new-array.ao: src/new-array.as build/index-digit.ao
	cp "$<" build/
	cd build && "$(ALDOR)" $(FLAGS) -Fao -Fo -Fc -Ffm new-array.as

build/span-rep.as: src/span-rep.as | build
	cp "$<" build/

build/span.ao: src/span.as build/new-array.ao build/span-rep.as
	cp "$<" build/
	cd build && "$(ALDOR)" $(FLAGS) -Fao -Fo -Fc -Ffm span.as

build/storage.as: src/storage.as | build
	cp "$<" build/

STORAGE_OBJECTS := access-kernel.o span.o new-array.o index-digit.o fixed-integer.o scalar-support.o number-scan.o

build/access-kernel.ao: test/access-kernel.as build/span.ao build/storage.as
	cp "$<" build/
	cd build && "$(ALDOR)" $(FLAGS) -Fao -Fo -Fc -Ffm access-kernel.as

build/storage-test: test/storage-test.as build/access-kernel.ao
	cp "$<" build/
	cd build && "$(ALDOR)" $(FLAGS) -Fao -Fc -Ffm -Fx=storage-test storage-test.as $(STORAGE_OBJECTS)

build/storage-errors: test/storage-errors.as build/access-kernel.ao
	cp "$<" build/
	cd build && "$(ALDOR)" $(FLAGS) -Fao -Fc -Ffm -Fx=storage-errors storage-errors.as $(STORAGE_OBJECTS)

build/storage-code.ao: test/storage-code.as build/access-kernel.ao
	cp "$<" build/
	cd build && "$(ALDOR)" $(FLAGS) -Fao -Fc -Ffm storage-code.as

build/digit-arithmetic.ao: src/digit-arithmetic.as build/span.ao build/storage.as
	cp "$<" build/
	cd build && "$(ALDOR)" $(FLAGS) -Fao -Fo -Fc -Ffm digit-arithmetic.as

build/arithmetic-algorithms.ao: src/arithmetic-algorithms.as build/digit-arithmetic.ao
	cp "$<" build/
	cd build && "$(ALDOR)" $(FLAGS) -Fao -Fo -Fc -Ffm arithmetic-algorithms.as

build/classical-multiplication.ao: src/classical-multiplication.as build/arithmetic-algorithms.ao
	cp "$<" build/
	cd build && "$(ALDOR)" $(FLAGS) -Fao -Fo -Fc -Ffm classical-multiplication.as

build/karatsuba-core.ao: src/karatsuba-core.as build/classical-multiplication.ao
	cp "$<" build/
	cd build && "$(ALDOR)" $(FLAGS) -Fao -Fo -Fc -Ffm karatsuba-core.as

build/karatsuba.ao: src/karatsuba.as build/karatsuba-core.ao
	cp "$<" build/
	cd build && "$(ALDOR)" $(FLAGS) -Fao -Fo -Fc -Ffm karatsuba.as

build/digit-code.ao: test/digit-code.as build/classical-multiplication.ao
	cp "$<" build/
	cd build && "$(ALDOR)" $(FLAGS) -Fao -Fo -Fc -Ffm digit-code.as

build/mini-b41-7a-client.ao: $(MINI)/mini-b41-7a-client.as build/mini-bigint.ao
	cp "$<" build/
	cd build && "$(ALDOR)" $(FLAGS) -Fao -Fo -Fc -Ffm mini-b41-7a-client.as

.PHONY: test-digit
test-digit: build/digit-code.ao
	ALDOR_ROOT="$(ALDOR_ROOT)" python3 test/digit-check.py --all

.PHONY: bench-digit
bench-digit: build/digit-bench
	ALDOR_ROOT="$(ALDOR_ROOT)" python3 bench/digit-bench.py

build/digit-bench: bench/digit-bench.py bench/digit-bench.c build/digit-code.ao build/mini-b41-7a-client.ao
	ALDOR_ROOT="$(ALDOR_ROOT)" python3 bench/digit-bench.py --build-only

.PHONY: test-digit-quality
test-digit-quality: build/digit-bench
	ALDOR_ROOT="$(ALDOR_ROOT)" python3 test/digit-quality.py

.PHONY: bench-storage
bench-storage: build/storage-code.ao
	ALDOR_ROOT="$(ALDOR_ROOT)" python3 bench/storage-bench.py

build/number-scan.ao: src/number-scan.as | build
	cp "$<" build/
	cd build && "$(ALDOR)" $(FLAGS) -Fao -Fo -Fc -Ffm number-scan.as

build/fixed-integer.ao: src/fixed-integer.as build/number-scan.ao build/scalar-support.ao
	cp "$<" build/
	cd build && "$(ALDOR)" $(FLAGS) -Fao -Fo -Fc -Ffm fixed-integer.as

build/scalars.as: src/scalars.as | build
	cp "$<" build/

build/integer-test: test/integer-test.as build/fixed-integer.ao build/fixed-float.ao build/scalars.as build/integer-cases.as
	cp "$<" build/
	cd build && "$(ALDOR)" $(FLAGS) -Fao -Fc -Ffm -Fx=integer-test integer-test.as fixed-integer.o scalar-support.o number-scan.o

build/fixed-float.ao: src/fixed-float.as build/scalar-support.ao build/number-scan.ao
	cp "$<" build/
	cd build && "$(ALDOR)" $(FLAGS) -Fao -Fo -Fc -Ffm fixed-float.as

build:
	mkdir -p build

environment: | build
	@python3 -c 'import os; print("ALDOR_ROOT=" + os.path.realpath(os.environ["ALDORROOT"]))'
	"$(ALDOR)" -V

build/language-smoke: test/language-smoke.as | build
	cp "$<" build/
	cd build && "$(ALDOR)" $(FLAGS) -Fc -Fao -Fx=language-smoke language-smoke.as

# Preserve the reference sources; compile byte-for-byte copies in our build/.
build/mini-core.ao: $(MINI)/mini-core.as | build
	cp "$<" build/
	cd build && "$(ALDOR)" $(FLAGS) -Fc -Ffm -Fao -Fo mini-core.as

build/mini-bigint.ao: $(MINI)/mini-bigint.as build/mini-core.ao
	cp "$<" build/
	cd build && "$(ALDOR)" $(FLAGS) -Fc -Ffm -Fao -Fo mini-bigint.as

build/mini-smoke: test/mini-smoke.as build/mini-bigint.ao
	cp "$<" build/
	cd build && "$(ALDOR)" $(FLAGS) -Fc -Fao -Fx=mini-smoke mini-smoke.as mini-bigint.o mini-core.o

test: test-supported supported-matrix test-storage
test: test-digit
test: test-digit-quality
	@printf '%s\n' 'Supported scalars: Int/Nat16/32/64, SInt/SNat, Float16.' 'Storage: Index, Digit, NewArray(T), Span(T), SpanRW(T) and digit span aliases.' 'Compiler-blocked APIs and floating widths are listed in STATUS.md; Int/Nat128 are deferred.'
	@printf '%s\n' 'DigitArithmetic and ClassicalMultiplication: native64; primitive shift lowering limitations are documented in doc/Integer.md.'

.PHONY: test-storage
test-storage: build/storage-test build/storage-errors
	ALDOR_ROOT="$(ALDOR_ROOT)" python3 test/storage-check.py

# Supported native64 scope; archived failure investigations remain opt-in.
test-supported: all
	SCALAR_SUPPORTED=1 python3 test/scalar-check.py
	./build/number-test > build/number-test.out 2> build/number-test.err
	cat build/number-test.out build/number-test.err
	grep -Eq '^PASS number syntax: [0-9]+; FAIL 0; SKIP 0$$' build/number-test.out
	test "$$(wc -l < build/number-test.out)" -eq 1
	test ! -s build/number-test.err
	python3 test/number-errors.py
	./build/language-smoke > build/language-smoke.out 2> build/language-smoke.err
	cat build/language-smoke.out build/language-smoke.err
	printf '%s\n' 'PASS language: 7 checks; FAIL 0; SKIP 0' | diff -u - build/language-smoke.out
	test ! -s build/language-smoke.err
	./build/mini-smoke > build/mini-smoke.out 2> build/mini-smoke.err
	cat build/mini-smoke.out build/mini-smoke.err
	printf '%s\n' 'PASS MiniBigInt: 16 checks; FAIL 0; SKIP 0' | diff -u - build/mini-smoke.out
	test ! -s build/mini-smoke.err

build/mini-bench: bench/mini-bench.as build/mini-bigint.ao
	cp "$<" build/
	cd build && "$(ALDOR)" $(FLAGS) -Fc -Fao -Fx=mini-bench mini-bench.as mini-bigint.o mini-core.o

bench: build/mini-bench build/scalar-bench bench-storage
bench: bench-digit bench-integer
	python3 bench/scalar-bench.py
	time ./build/mini-bench > build/mini-bench.out 2> build/mini-bench.err
	cat build/mini-bench.out build/mini-bench.err
	printf '%s\n' 'PASS bench: 100000 additions; checksum 200001' | diff -u - build/mini-bench.out
	test ! -s build/mini-bench.err

clean:
	python3 -c 'from pathlib import Path; import shutil; [(shutil.rmtree(p) if p.is_dir() else p.unlink()) for p in Path("build").glob("*") if not p.name.startswith("retained-")]'

# Compatibility alias for the former draft-only build target.
scalar-drafts: build/fixed-integer.ao build/fixed-float.ao build/integer-test

build/number-test: test/number-test.as build/number-scan.ao
	cp "$<" build/
	cd build && "$(ALDOR)" $(FLAGS) -Fao -Fc -Ffm -Fx=number-test number-test.as number-scan.o

compiler-referral: build/fixed-float.ao build/scalar-support.ao build/scalars.as | build
	ALDOR_ROOT="$(ALDOR_ROOT)" python3 test/compiler-referral.py

build/scalar-support.ao: src/scalar-support.as | build
	cp "$<" build/
	cd build && "$(ALDOR)" $(FLAGS) -Fao -Fo -Fc -Ffm scalar-support.as

build/float-cases.as: test/float-oracle.py | build
	python3 test/float-oracle.py

build/float-test: test/float-test.as build/fixed-float.ao build/scalars.as build/float-cases.as
	cp "$<" build/
	cd build && "$(ALDOR)" $(FLAGS) -Fc -Ffm -Fao -Fx=float-test float-test.as fixed-float.o scalar-support.o number-scan.o

build/scan-errors: test/scan-errors.as build/fixed-integer.ao build/fixed-float.ao build/scalars.as
	cp "$<" build/
	cd build && "$(ALDOR)" $(FLAGS) -Fc -Fao -Fx=scan-errors scan-errors.as fixed-integer.o fixed-float.o scalar-support.o number-scan.o

build/scalar-bench: bench/scalar-bench.as build/fixed-integer.ao build/fixed-float.ao build/scalars.as
	cp "$<" build/
	cd build && "$(ALDOR)" $(FLAGS) -Fc -Ffm -Fao -Fx=scalar-bench scalar-bench.as fixed-integer.o fixed-float.o scalar-support.o number-scan.o

.PHONY: scalar-matrix
scalar-matrix: all build/float-test
	ALDOR_ROOT="$(ALDOR_ROOT)" python3 test/scalar-matrix.py

.PHONY: test-supported supported-matrix
supported-matrix: all
	ALDOR_ROOT="$(ALDOR_ROOT)" python3 test/scalar-matrix.py --supported

# The previous full-width diagnostic corpus is preserved, outside acceptance.
test-quick: all build/float-test
	python3 test/scalar-check.py

build/integer-cases.as: test/integer-oracle.py | build
	python3 test/integer-oracle.py

build/float16-cases.as: build/float-cases.as
	@test -f "$@" || python3 test/float-oracle.py

build/float16-test: test/float16-test.as test/float-test.as build/fixed-float.ao build/scalars.as build/float16-cases.as
	cp test/float-test.as test/float16-test.as build/
	cd build && "$(ALDOR)" $(FLAGS) -Fc -Ffm -Fao -Fx=float16-test float16-test.as fixed-float.o scalar-support.o number-scan.o

build/karatsuba-code.ao: test/karatsuba-code.as build/karatsuba.ao
	cp "$<" build/
	cd build && "$(ALDOR)" $(FLAGS) -Fao -Fo -Fc -Ffm karatsuba-code.as

build/integer-rep.as: src/integer-rep.as | build
	cp "$<" build/
build/integer-core.ao: src/integer-core.as build/karatsuba.ao build/classical-division.ao build/reciprocal-division.ao build/ntt.ao build/integer-rep.as build/hybrid-multiplication.ao
	cp "$<" build/
	cd build && "$(ALDOR)" $(FLAGS) -Fao -Fo -Fc -Ffm integer-core.as

build/new-integer.ao: src/new-integer.as build/integer-core.ao
	cp "$<" build/
	cd build && "$(ALDOR)" $(FLAGS) -Fao -Fo -Fc -Ffm new-integer.as

build/bigint-producer.ao: test/bigint-producer.as build/new-integer.ao
	cp "$<" build/
	cd build && "$(ALDOR)" $(FLAGS) -Fao -Fo -Fc -Ffm bigint-producer.as

build/bigint-client.ao: test/bigint-client.as build/bigint-producer.ao
	cp "$<" build/
	cd build && "$(ALDOR)" $(FLAGS) -Fao -Fo -Fc -Ffm bigint-client.as
build/bigint-controls.ao: test/bigint-controls.as build/new-integer.ao build/integer-core.ao
	cp "$<" build/
	cd build && "$(ALDOR)" $(FLAGS) -Fao -Fo -Fc -Ffm bigint-controls.as
build/mini-compare.ao: test/mini-compare.as build/mini-bigint.ao build/new-integer.ao
	cp "$<" build/
	cd build && "$(ALDOR)" $(FLAGS) -Fao -Fo -Fc -Ffm mini-compare.as

.PHONY: test-bigint test-karatsuba test-bigint-quality bench-integer
all: build/new-integer.ao build/karatsuba-code.ao
# Configurations are compiled into independent build directories; Q0 is a
# correctness control. Q3 allocation/native-code checks are acceptance gates.
test-karatsuba: build/karatsuba.ao
	ALDOR_ROOT="$(ALDOR_ROOT)" python3 test/karatsuba-check.py --all
.PHONY: test-digit-ternary
# The shared one-pass sum/difference operations also have an independent oracle.
# Reuse the Q0/Q3 providers prepared by the ordinary multiplication gate.
test-digit-ternary: test-karatsuba
	ALDOR_ROOT="$(ALDOR_ROOT)" python3 test/l1.13-triple-check.py
test: test-digit-ternary
test-bigint: build/new-integer.ao
	ALDOR_ROOT="$(ALDOR_ROOT)" python3 test/bigint-check.py --all
test-bigint-quality: test-bigint
	python3 test/bigint-quality.py
test: test-karatsuba test-bigint-quality
bench-integer: build/bigint-client.ao build/bigint-controls.ao build/mini-compare.ao
	ALDOR_ROOT="$(ALDOR_ROOT)" python3 bench/integer-bench.py --micro

.PHONY: bench-cutoffs test-extended
# Extended experimental work is opt-in, separate from routine make test/bench.
bench-cutoffs: build/bigint-client.ao build/bigint-controls.ao build/mini-compare.ao
	ALDOR_ROOT="$(ALDOR_ROOT)" python3 bench/integer-bench.py --recursive
	ALDOR_ROOT="$(ALDOR_ROOT)" python3 bench/integer-bench.py --refine
	ALDOR_ROOT="$(ALDOR_ROOT)" python3 bench/integer-bench.py --kernel-top
	ALDOR_ROOT="$(ALDOR_ROOT)" python3 bench/integer-bench.py
	ALDOR_ROOT="$(ALDOR_ROOT)" python3 bench/integer-bench.py --crossover
	ALDOR_ROOT="$(ALDOR_ROOT)" python3 bench/integer-bench.py --holdout
	ALDOR_ROOT="$(ALDOR_ROOT)" python3 bench/integer-bench.py --verification
test-extended: build/new-integer.ao
	ALDOR_ROOT="$(ALDOR_ROOT)" python3 test/karatsuba-check.py --all --extended
	ALDOR_ROOT="$(ALDOR_ROOT)" python3 test/bigint-check.py --all --extended

build/division-core.ao: src/division-core.as build/digit-arithmetic.ao
	cp "$<" build/
	cd build && "$(ALDOR)" $(FLAGS) -Fao -Fo -Fc -Ffm division-core.as
build/classical-division.ao: src/classical-division.as build/division-core.ao build/arithmetic-algorithms.ao build/span-rep.as
	cp "$<" build/
	cd build && "$(ALDOR)" $(FLAGS) -Fao -Fo -Fc -Ffm classical-division.as

.PHONY: test-division
all: build/classical-division.ao
test-division: build/classical-division.ao
	ALDOR_ROOT="$(ALDOR_ROOT)" python3 test/division-check.py --all
test: test-division

build/arithmetic-client.ao: test/arithmetic-client.as build/new-integer.ao
	cp "$<" build/
	cd build && "$(ALDOR)" $(FLAGS) -Fao -Fo -Fc -Ffm arithmetic-client.as
build/division-code.ao: test/division-code.as build/classical-division.ao build/karatsuba.ao
	cp "$<" build/
	cd build && "$(ALDOR)" $(FLAGS) -Fao -Fo -Fc -Ffm division-code.as

.PHONY: bench-division bench-promotion
bench-division: build/division-code.ao build/bigint-client.ao build/bigint-controls.ao
	ALDOR_ROOT="$(ALDOR_ROOT)" python3 bench/division-bench.py
bench-promotion: build/mini-compare.ao
	ALDOR_ROOT="$(ALDOR_ROOT)" python3 bench/promotion-bench.py
bench: bench-division bench-promotion

.PHONY: test-arithmetic-quality
test-arithmetic-quality: test-bigint-quality
	python3 test/arithmetic-quality.py --stage=L1.13
test: test-arithmetic-quality

# L1.7 algorithms remain caller-owned; experiments are local, opt-in targets.
build/recip-core.ao: src/recip-core.as build/classical-multiplication.ao build/division-core.ao
	cp "$<" build/
	cd build && "$(ALDOR)" $(FLAGS) -Fao -Fo -Fc -Ffm recip-core.as
build/reciprocal-division.ao: src/reciprocal-division.as build/recip-core.ao build/span-rep.as
	cp "$<" build/
	cd build && "$(ALDOR)" $(FLAGS) -Fao -Fo -Fc -Ffm reciprocal-division.as
build/modular-body.as: src/modular-body.as | build
	cp "$<" build/
build/modular.ao: src/modular.as build/modular-body.as build/storage.as build/span.ao
	cp "$<" build/
	cd build && "$(ALDOR)" $(FLAGS) -Fao -Fo -Fc -Ffm modular.as
build/ntt-field.ao: src/ntt-field.as build/modular.ao build/modular-body.as
	cp "$<" build/
	cd build && "$(ALDOR)" $(FLAGS) -Fao -Fo -Fc -Ffm ntt-field.as
build/ntt-kernel.as: src/ntt-kernel.as | build
	cp "$<" build/
build/ntt.ao: src/ntt.as build/ntt-kernel.as build/ntt-field.ao build/arithmetic-algorithms.ao
	cp "$<" build/
	cd build && "$(ALDOR)" $(FLAGS) -Fao -Fo -Fc -Ffm ntt.as
all: build/reciprocal-division.ao build/ntt.ao
build/hybrid-multiplication.ao: src/hybrid-multiplication.as build/ntt.ao build/karatsuba.ao build/span-rep.as
	cp "$<" build/
	cd build && "$(ALDOR)" $(FLAGS) -Fao -Fo -Fc -Ffm hybrid-multiplication.as
.PHONY: test-reciprocal test-modular test-ntt bench-immediate
test-reciprocal: build/reciprocal-division.ao
	PYTHONDONTWRITEBYTECODE=1 python3 test/reciprocal-model.py
	ALDOR_ROOT="$(ALDOR_ROOT)" python3 test/division-check.py --reciprocal --all
test-modular: build/modular.ao
	ALDOR_ROOT="$(ALDOR_ROOT)" python3 test/modular-check.py --all
	ALDOR_ROOT="$(ALDOR_ROOT)" python3 test/modular-check.py --all --static-field
test-ntt: build/ntt.ao
	ALDOR_ROOT="$(ALDOR_ROOT)" python3 test/ntt-check.py --all
test: test-reciprocal test-modular test-ntt
.PHONY: test-ntt-composition test-immediate-referral bench-ntt bench-algorithms
test-immediate-referral: build/bigint-client.ao
	ALDOR_ROOT="$(ALDOR_ROOT)" python3 test/immediate-referral.py
test: test-immediate-referral
test-ntt-composition: build/ntt.ao build/reciprocal-division.ao
	ALDOR_ROOT="$(ALDOR_ROOT)" python3 test/division-check.py --reciprocal --ntt-multiplier
test: test-ntt-composition
bench-ntt: build/ntt.ao
	ALDOR_ROOT="$(ALDOR_ROOT)" python3 bench/ntt-bench.py
bench-algorithms: build/bigint-client.ao build/bigint-controls.ao build/arithmetic-client.ao
	ALDOR_ROOT="$(ALDOR_ROOT)" python3 bench/algorithm-bench.py --tag=broad
bench-immediate: build/new-integer.ao build/mini-compare.ao
	ALDOR_ROOT="$(ALDOR_ROOT)" python3 bench/immediate-bench.py --tag=after

.PHONY: test-hybrid test-hybrid-division
test-hybrid: build/hybrid-multiplication.ao
	ALDOR_ROOT="$(ALDOR_ROOT)" python3 test/karatsuba-check.py --hybrid --all
test-hybrid-division: build/hybrid-multiplication.ao build/reciprocal-division.ao
	ALDOR_ROOT="$(ALDOR_ROOT)" python3 test/division-check.py --reciprocal --hybrid-multiplier
test: test-hybrid test-hybrid-division

# L1.8 mathematical radix conversion; prepared algorithms own no storage.
build/radix-parameters.ao: src/radix-parameters.as build/span.ao build/storage.as
	cp "$<" build/
	cd build && "$(ALDOR)" $(FLAGS) -Fao -Fo -Fc -Ffm radix-parameters.as
build/radix-conversion.ao: src/radix-conversion.as build/radix-parameters.ao build/digit-arithmetic.ao build/span-rep.as
	cp "$<" build/
	cd build && "$(ALDOR)" $(FLAGS) -Fao -Fo -Fc -Ffm radix-conversion.as
all: build/radix-conversion.ao
build/integer-core.ao: build/radix-conversion.ao
.PHONY: test-radix
test-radix: build/radix-conversion.ao
	ALDOR_ROOT="$(ALDOR_ROOT)" python3 test/radix-check.py --all
	ALDOR_ROOT="$(ALDOR_ROOT)" python3 test/fixed-divisor-check.py
test: test-radix
build/hybrid-division.ao: src/hybrid-division.as build/classical-division.ao build/reciprocal-division.ao
	cp "$<" build/
	cd build && "$(ALDOR)" $(FLAGS) -Fao -Fo -Fc -Ffm hybrid-division.as
build/recursive-radix.ao: src/recursive-radix.as build/radix-conversion.ao build/arithmetic-algorithms.ao
	cp "$<" build/
	cd build && "$(ALDOR)" $(FLAGS) -Fao -Fo -Fc -Ffm recursive-radix.as
all: build/recursive-radix.ao build/hybrid-division.ao
build/integer-functions.ao: src/integer-functions.as build/integer-core.ao
	cp "$<" build/
	cd build && "$(ALDOR)" $(FLAGS) -Fao -Fo -Fc -Ffm integer-functions.as
build/new-integer.ao: build/integer-functions.ao
build/integer-core.ao: build/recursive-radix.ao build/hybrid-division.ao
.PHONY: test-mathematics test-radix-configured bench-radix
# Functional matrix plus actual Aldor literals/categories/character-only streams.
test-mathematics: build/new-integer.ao
	ALDOR_ROOT="$(ALDOR_ROOT)" python3 test/math-check.py --all
test-radix-configured: build/recursive-radix.ao build/hybrid-division.ao
	ALDOR_ROOT="$(ALDOR_ROOT)" python3 test/radix-check.py --configured --leaf=4
test: test-mathematics test-radix-configured
.PHONY: test-radix-public test-radix-text
test-radix-public: build/new-integer.ao
	ALDOR_ROOT="$(ALDOR_ROOT)" python3 test/radix-public-check.py
test-radix-text: build/new-integer.ao
	ALDOR_ROOT="$(ALDOR_ROOT)" python3 test/radix-text-check.py
test: test-radix-public test-radix-text
.PHONY: test-radix-quality
test-radix-quality: test-radix test-radix-configured test-arithmetic-quality
	python3 test/radix-quality.py --stage=L1.13
test: test-radix-quality
bench-radix: build/new-integer.ao
	ALDOR_ROOT="$(ALDOR_ROOT)" python3 bench/radix-bench.py modest --phase=smoke --sizes=64,1024 --bases=10 --samples=5

# L1.9 experiments are explicit opt-in targets, outside routine test/bench.
.PHONY: bench-competitive bench-radix-curves
bench-competitive: build/new-integer.ao build/mini-bigint.ao
	python3 bench/competitive-cases.py
	python3 bench/competitive.py local --cases build/L1.9-baseline/public-cases.json
bench-radix-curves: build/new-integer.ao
	python3 bench/l1.9-plans.py
	python3 bench/radix-curves.py local build/L1.9-baseline/leaf-plan.json
	python3 bench/radix-curves.py local build/L1.9-baseline/decimal-plan.json --reuse

# L1.11 source-matched compatibility/float/serialization/bootstrap qualification.
# Keep the L1.10 pre-change historical matrix opt-in and its evidence untouched.
.PHONY: test-replacement-readiness bench-replacement
test-replacement-readiness:
	TMPDIR="$(CURDIR)/build/L1.11-tmp" python3 test/replacement-readiness.py
bench-replacement: test-replacement-readiness
	TMPDIR="$(CURDIR)/build/L1.11-tmp" python3 bench/replacement-bench.py final
