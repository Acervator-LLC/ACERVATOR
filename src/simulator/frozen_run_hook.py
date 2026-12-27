"""PyInstaller run-time hook: an executable started with ``RUN_FLAG`` runs ``serve`` and exits before ``main.py``."""

import sys

from src.simulator import run_process

run_process.FROZEN_HOOK_LOADED = True
if len(sys.argv) > 1 and sys.argv[1] == run_process.RUN_FLAG:
    sys.exit(run_process.serve())
