"""Пути для обычного запуска и собранного .exe."""
from __future__ import annotations

import os
import sys


def is_frozen() -> bool:
    return getattr(sys, "frozen", False)


def app_dir() -> str:
    if is_frozen():
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


def data_dir() -> str:
    base = os.path.join(os.environ.get("LOCALAPPDATA", app_dir()), "SteamAchievementUnlocker")
    os.makedirs(base, exist_ok=True)
    return base


def resource_path(name: str) -> str:
    if is_frozen():
        bundle = getattr(sys, "_MEIPASS", app_dir())
        return os.path.join(bundle, name)
    return os.path.join(app_dir(), name)
