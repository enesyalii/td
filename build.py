#!/usr/bin/env python3
"""Cross-platform build helper for Tkinter GUI Builder."""

from __future__ import annotations

import platform
import shutil
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent


def run(command: list[str]) -> None:
    print("$", " ".join(command))
    subprocess.run(command, check=True, cwd=ROOT)


def main() -> int:
    print("Installing dependencies...")
    run([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])
    run([sys.executable, "-m", "pip", "install", "pyinstaller"])

    print("Building executable...")
    run([sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "gui_builder.spec"])

    dist_exe = ROOT / "dist" / "TkinterGuiBuilder"
    if platform.system() == "Windows":
        dist_exe = dist_exe.with_suffix(".exe")

    if not dist_exe.exists():
        print(f"Expected build output not found: {dist_exe}")
        return 1

    makensis = shutil.which("makensis")
    if not makensis:
        print("NSIS (makensis) not found. Executable built without installer.")
        print(f"Standalone app: {dist_exe}")
        return 0

    print("Building NSIS installer...")
    run([makensis, "installer.nsi"])
    setup = ROOT / "dist" / "TkinterGuiBuilder-Setup.exe"
    if setup.exists():
        print(f"Installer created: {setup}")
    else:
        print("NSIS completed but installer file was not found.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
