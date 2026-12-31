"""Use only this portable folder's packages and reader."""

import runpy
import sys
from pathlib import Path

root = Path(__file__).resolve().parent
sys.path[:0] = [str(root), str(root / "packages")]
try:
    runpy.run_path(str(root / "server.py"), run_name="__main__")
except KeyboardInterrupt:
    print("Stillroom stopped.")
