#!/usr/bin/env python
"""Simple test runner to work around PowerShell issues."""

import subprocess
import sys

result = subprocess.run(
    [sys.executable, "-m", "pytest", 
     "tests/test_questions.py::test_question_determinism",
     "tests/test_gate.py::test_corruption_missing_dot",
     "-v"],
    capture_output=False
)

sys.exit(result.returncode)
