import sys
import os
import traceback as _tb

_backend_dir = os.path.join(os.path.dirname(__file__), '..', 'backend')
sys.path.insert(0, _backend_dir)

import app as _backend_module

app = _backend_module.app
