#!/usr/bin/env python3
# foam-legacy-regression.py: Mandatory reviewed legacy profile, sharing the
# four-backend acceptance driver.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

"""Mandatory reviewed legacy profile, sharing the four-backend acceptance driver."""
import importlib.util,sys
from pathlib import Path
spec=importlib.util.spec_from_file_location('four_backend',Path(__file__).with_name('foam-hosted-scalar-regression.py'))
runner=importlib.util.module_from_spec(spec);spec.loader.exec_module(runner)
if __name__=='__main__':
    sys.argv.append('--legacy-only')
    raise SystemExit(runner.main())
