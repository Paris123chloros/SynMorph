# SPDX-License-Identifier: AGPL-3.0-or-later
"""Test package.

Puts ``src`` on the import path so tests run against the working tree without an
editable install, while CI installs the package properly.
"""

import sys
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))
