#!/usr/bin/env python3
# release-source-regression.py: Source-only release checks, including real
# rejected-input controls.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Source-only release checks, including real rejected-input controls."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


SOURCE = Path(sys.argv.pop(1)).resolve() if len(sys.argv) > 1 else Path(__file__).resolve().parents[2]


class ReleaseSourceChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temporary = tempfile.TemporaryDirectory(prefix='aldor source checks ')
        cls.work = Path(cls.temporary.name)
        cls.distro = cls.work / 'export' / 'distro'
        shutil.copytree(SOURCE, cls.distro)
        cls.env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1')
        cls.env.pop('ALDORROOT', None)

    @classmethod
    def tearDownClass(cls):
        cls.temporary.cleanup()

    def run_command(self, argv):
        return subprocess.run(list(map(str, argv)), env=self.env,
                              text=True, capture_output=True, timeout=180)

    def test_current_junk_inventory(self):
        result = self.run_command(['bash', self.distro / 'build.sh', 'junk'])
        self.assertEqual((result.returncode, result.stdout, result.stderr), (0, '', ''))

    def test_unknown_artifacts_are_reported(self):
        for directory in ('aldor/src', 'aldor/lib/libfoam',
                          'lib/axllib/test', 'lib/aldor/src/regression'):
            with self.subTest(directory=directory):
                artifact = self.distro / directory / 'release-unknown.tmp'
                artifact.write_text('not a distribution input\n')
                try:
                    result = self.run_command(['bash', self.distro / 'build.sh', 'junk'])
                    self.assertEqual(result.returncode, 0)
                    self.assertIn(directory + '/release-unknown.tmp', result.stdout)
                finally:
                    artifact.unlink()

    def test_required_legal_notices(self):
        for relative in ('legal/LICENSE-APACHE2', 'legal/history/LICENSE-APL1',
                         'legal/history/LICENSE-APL2', 'lib/algebra/COPYRIGHT',
                         'aldor/contrib/frisco/cmm/Copyright'):
            with self.subTest(relative=relative):
                path = self.distro / relative
                data = path.read_bytes()
                path.unlink()
                try:
                    result = self.run_command(['bash', self.distro /
                        'modernization/release/check-standalone-distro.sh'])
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn('missing required path: ' + relative, result.stderr)
                finally:
                    path.write_bytes(data)

    def test_standalone_harness(self):
        result = self.run_command(['bash', self.distro /
            'modernization/tests/harness-smoke.sh', self.distro])
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn('Harness layout: standalone', result.stdout)

    def test_repository_harness(self):
        if not (SOURCE.parent / 'build.sh').is_file():
            self.skipTest('repository wrapper is not in the standalone distribution')
        result = self.run_command(['bash', SOURCE /
            'modernization/tests/harness-smoke.sh', SOURCE.parent])
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn('Harness layout: repository', result.stdout)

    def test_invalid_harness_layout(self):
        directory = self.work / 'not a package'
        directory.mkdir()
        result = self.run_command(['bash', self.distro /
            'modernization/tests/harness-smoke.sh', directory])
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('not this distribution or its repository', result.stderr)

    def test_missing_repository_wrapper_is_rejected(self):
        marker = self.distro.parent / '.git'
        marker.mkdir()
        try:
            result = self.run_command(['bash', self.distro /
                'modernization/tests/harness-smoke.sh', self.distro.parent])
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('repository build.sh is missing', result.stderr)
        finally:
            marker.rmdir()

    def test_portability_boundary(self):
        header = (self.distro / 'aldor/src/foamc_float.h').read_text()
        examples = [
            ('qualified', 'aldor/src/foamc_float.h', header, True),
            ('other-header', 'aldor/src/other.h', header, False),
            ('extra-guard', 'aldor/src/foamc_float.h',
             header + '\n#if defined(__clang__)\n#endif\n', False),
            ('raw-code', 'aldor/src/foamc_float.h',
             header + '\nint release_macro = __GNUC__;\n', False),
            ('wider-target', 'aldor/src/foamc_float.h',
             header.replace('defined(__CYGWIN__) && defined(__x86_64__)',
                            'defined(__CYGWIN__) || defined(__linux__)'), False),
            ('other-function', 'aldor/src/foamc_float.h',
             header.replace('foamc_f64_fma_native(', 'unreviewed_native('), False),
            ('moved-target', 'aldor/src/foamc_float.h',
             header.replace('#include <stdio.h>', '#endif\n#include <stdio.h>'), False),
        ]
        scanner = self.distro / 'modernization/tests/portability-macro-scan.py'
        for name, relative, text, accepted in examples:
            with self.subTest(name=name):
                root = self.work / name
                path = root / relative
                path.parent.mkdir(parents=True)
                path.write_text(text)
                result = self.run_command([sys.executable, scanner, root])
                self.assertEqual(result.returncode, 0 if accepted else 1,
                                 result.stdout + result.stderr)
                if not accepted:
                    self.assertIn('raw compilation-environment macro', result.stderr)

    def test_private_release_input_is_rejected(self):
        revision = self.distro / 'SOURCE-REVISION'
        original = revision.read_bytes()
        notice = self.distro / 'legal/LICENSE-APACHE2'
        legal = notice.read_bytes()
        directory = self.distro / 'lib/aldorstd/doc'
        existed = directory.exists()
        directory.mkdir(exist_ok=True)
        probe = directory / 'private-release-control.txt'
        probe.write_text('Private development evidence, not a release input.\n')
        try:
            revision.write_text('0' * 40 + '\n')
            # A second fence prevents a broken admission check from invoking
            # this suite recursively through the normal standalone checker.
            notice.unlink()
            result = self.run_command(['bash', self.distro /
                'modernization/release/check-standalone-distro.sh'])
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('private development material is not a release input',
                          result.stderr)
        finally:
            revision.write_bytes(original)
            notice.write_bytes(legal)
            probe.unlink()
            if not existed:
                directory.rmdir()

    def test_packaging_requires_committed_revision(self):
        revision = self.distro / 'SOURCE-REVISION'
        original = revision.read_bytes()
        notice = self.distro / 'legal/LICENSE-APACHE2'
        legal = notice.read_bytes()
        try:
            revision.write_text('$Format:%H$\n')
            # Retain the same early-failure fence if the revision gate breaks.
            notice.unlink()
            result = self.run_command(['bash', self.distro /
                'modernization/release/make-distro-tgz.sh',
                self.work / 'not-a-release.tgz'])
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('requires a committed source export', result.stderr)
        finally:
            revision.write_bytes(original)
            notice.write_bytes(legal)


if __name__ == '__main__':
    unittest.main(testRunner=unittest.TextTestRunner(stream=sys.stdout))
