"""Поиск пути установки Steam в Windows."""
from __future__ import annotations

import os
import winreg
from typing import Optional


def get_steam_install_path() -> str:
    registry_paths = [
        (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Valve\Steam"),
        (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Valve\Steam"),
        (winreg.HKEY_CURRENT_USER, r"SOFTWARE\Valve\Steam"),
    ]

    for hive, subkey in registry_paths:
        try:
            with winreg.OpenKey(hive, subkey) as key:
                install_path, _ = winreg.QueryValueEx(key, "InstallPath")
                if install_path and os.path.isdir(install_path):
                    return install_path
        except OSError:
            continue

    for path in (r"C:\Program Files (x86)\Steam", r"C:\Program Files\Steam"):
        if os.path.isdir(path):
            return path

    raise FileNotFoundError("Steam не найден. Установите Steam и войдите в аккаунт.")
