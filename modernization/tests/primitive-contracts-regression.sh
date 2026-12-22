#!/usr/bin/env bash
# primitive-contracts-regression.sh: Aldor build and development support
# for primitive contracts regression.
#
# This file is part of Aldor.
#
# Aldor is licensed under the Apache License, Version 2.0.
#
# See legal/LICENSE in the Aldor distribution for details.
#
# Copyright (C) 2026 Stephen M. Watt.

# Copyright (C) 2026 Stephen M. Watt.
# See legal/LICENSE in the Aldor distribution for licensing terms.
set -euo pipefail
exec python3 "$(dirname "$0")/primitive-contracts-regression.py" "$@"
