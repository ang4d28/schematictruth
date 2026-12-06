"""Test runner for phase 2."""
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

import pytest

if __name__ == '__main__':
    sys.exit(pytest.main([
        'tests/test_layout.py',
        'tests/test_render.py',
        '-v'
    ]))
