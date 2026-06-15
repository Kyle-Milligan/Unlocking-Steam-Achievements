"""Сборка .exe через PyInstaller."""
from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / "assets"
DIST = ROOT / "dist"
BUILD = ROOT / "build"


def main() -> None:
    ASSETS.mkdir(exist_ok=True)
    icon_script = ROOT / "make_icon.py"
    subprocess.check_call([sys.executable, str(icon_script)], cwd=ROOT)

    icon = ASSETS / "icon.ico"
    if not icon.exists():
        raise SystemExit("icon.ico not found")

    if DIST.exists():
        shutil.rmtree(DIST)
    if BUILD.exists():
        shutil.rmtree(BUILD)

    cmd = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--onefile",
        "--windowed",
        "--name",
        "SteamAchievementUnlocker",
        f"--icon={icon}",
        "--add-data",
        f"{ASSETS / 'icon.ico'};assets",
        "--hidden-import",
        "customtkinter",
        "--collect-all",
        "customtkinter",
        str(ROOT / "main.py"),
    ]
    subprocess.check_call(cmd, cwd=ROOT)
    exe = DIST / "SteamAchievementUnlocker.exe"
    if not exe.exists():
        raise SystemExit("Build failed: exe not found")
    print(f"\nГотово: {exe}")


if __name__ == "__main__":
    main()
