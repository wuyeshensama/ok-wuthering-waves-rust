"""Build the Windows one-folder EXE with the project's virtual environment.

PyInstaller is installed in the base interpreter while the application
dependencies live in the project virtual environment. This runner keeps the
application interpreter as sys.executable and exposes the base PyInstaller
package through PYTHONPATH for this process only.
"""
from __future__ import annotations

import os
import runpy
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
BASE_PYINSTALLER = Path(sys.base_prefix) / "Lib" / "site-packages"
PYINSTALLER_MAIN = Path(sys.prefix) / "Lib" / "site-packages" / "PyInstaller" / "__main__.py"

if not PYINSTALLER_MAIN.is_file():
    candidate = BASE_PYINSTALLER / "PyInstaller" / "__main__.py"
    if candidate.is_file():
        PYINSTALLER_MAIN = candidate
    else:
        raise SystemExit(f"PyInstaller not found at {PYINSTALLER_MAIN}")

sys.path.insert(0, str(BASE_PYINSTALLER))
os.environ["PYTHONPATH"] = os.pathsep.join(
    part for part in (str(BASE_PYINSTALLER), os.environ.get("PYTHONPATH", "")) if part
)
sys.argv[0] = str(PYINSTALLER_MAIN)
runpy.run_path(str(PYINSTALLER_MAIN), run_name="__main__")
