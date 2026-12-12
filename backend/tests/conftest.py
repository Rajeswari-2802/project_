"""
Shared test setup. pytest loads this file before any test module, so every
test runs against ONE throwaway database and never touches sumatex.db.
"""

import os
import sys
import tempfile
from pathlib import Path

_TMP_DIR = tempfile.mkdtemp(prefix="sumatex_tests_")
os.environ["DATABASE_URL"] = "sqlite:///" + os.path.join(_TMP_DIR, "test.db").replace("\\", "/")

# Make "import main", "import models..." work no matter where pytest is started from.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
