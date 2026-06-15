"""Сканирование библиотеки Steam и загрузка схемы достижений."""
from __future__ import annotations

import os
import re
from dataclasses import dataclass
from typing import Iterable, List, Optional

from keyvalue import KeyValue, load_binary
from steam_path import get_steam_install_path


@dataclass
class SteamGame:
    app_id: int
    name: str
    has_schema: bool
    achievement_count: int = 0
    has_vac: bool = False

    @property
    def is_unlockable(self) -> bool:
        return self.has_schema and self.achievement_count > 0 and not self.has_vac


@dataclass
class AchievementDef:
    id: str
    name: str
    protected: bool


def _parse_vdf_value(text: str, key: str) -> Optional[str]:
    pattern = rf'"{re.escape(key)}"\s+"([^"]*)"'
    match = re.search(pattern, text, re.IGNORECASE)
    return match.group(1) if match else None


def _read_text(path: str) -> str:
    with open(path, "r", encoding="utf-8", errors="ignore") as handle:
        return handle.read()


def _library_paths(steam_path: str) -> List[str]:
    folders_file = os.path.join(steam_path, "steamapps", "libraryfolders.vdf")
    if not os.path.exists(folders_file):
        folders_file = os.path.join(steam_path, "config", "libraryfolders.vdf")

    paths = [os.path.join(steam_path, "steamapps")]
    if os.path.exists(folders_file):
        text = _read_text(folders_file)
        for match in re.finditer(r'"path"\s+"([^"]+)"', text, re.IGNORECASE):
            lib = match.group(1).replace("\\\\", "\\")
            steamapps = os.path.join(lib, "steamapps")
            if os.path.isdir(steamapps):
                paths.append(steamapps)

    unique: list[str] = []
    for path in paths:
        if path not in unique:
            unique.append(path)
    return unique


def count_achievements_in_schema(app_id: int, stats_dir: str) -> int:
    schema_path = os.path.join(stats_dir, f"UserGameStatsSchema_{app_id}.bin")
    if not os.path.exists(schema_path):
        return 0

    root = load_binary(schema_path)
    if root is None:
        return 0

    stats = root[str(app_id)]["stats"]
    if not stats.valid:
        return 0

    total = 0
    for stat in stats.children:
        type_name = stat["type"].as_string("")
        type_int = stat["type_int"].as_integer(stat["type"].as_integer(0))
        is_achievement = type_name.lower() in ("achievements", "groupachievements")
        if not is_achievement and type_int not in (4, 5):
            continue
        for bits in stat.children:
            if bits.name.lower() == "bits":
                total += len(bits.children)
    return total


def list_installed_games(check_vac: bool = True) -> List[SteamGame]:
    from vac_check import _load_cache, has_vac

    steam_path = get_steam_install_path()
    stats_dir = os.path.join(steam_path, "appcache", "stats")
    games: list[SteamGame] = []
    vac_cache = _load_cache() if check_vac else {}

    for steamapps in _library_paths(steam_path):
        if not os.path.isdir(steamapps):
            continue
        for filename in os.listdir(steamapps):
            if not filename.startswith("appmanifest_") or not filename.endswith(".acf"):
                continue
            manifest_path = os.path.join(steamapps, filename)
            text = _read_text(manifest_path)
            app_id_text = _parse_vdf_value(text, "appid")
            name = _parse_vdf_value(text, "name")
            if not app_id_text or not name:
                continue
            app_id = int(app_id_text)
            schema_path = os.path.join(stats_dir, f"UserGameStatsSchema_{app_id}.bin")
            has_schema = os.path.exists(schema_path)
            achievement_count = count_achievements_in_schema(app_id, stats_dir) if has_schema else 0
            vac = has_vac(app_id, vac_cache) if check_vac else False
            games.append(
                SteamGame(
                    app_id=app_id,
                    name=name,
                    has_schema=has_schema,
                    achievement_count=achievement_count,
                    has_vac=vac,
                )
            )

    games.sort(key=lambda game: game.name.lower())
    return games


def list_unlockable_games() -> List[SteamGame]:
    return [game for game in list_installed_games(check_vac=True) if game.is_unlockable]


def _localized_string(node: KeyValue, default: str) -> str:
    if not node.valid:
        return default
    for child in node.children:
        if child.valid and child.value:
            return child.as_string(default)
    return default


def load_achievement_schema(app_id: int) -> List[AchievementDef]:
    steam_path = get_steam_install_path()
    schema_path = os.path.join(
        steam_path, "appcache", "stats", f"UserGameStatsSchema_{app_id}.bin"
    )
    if not os.path.exists(schema_path):
        raise FileNotFoundError(
            f"Схема достижений не найдена для AppID {app_id}.\n"
            "Запустите игру хотя бы один раз, чтобы Steam скачал схему."
        )

    root = load_binary(schema_path)
    if root is None:
        raise RuntimeError("Не удалось прочитать схему достижений.")

    stats = root[str(app_id)]["stats"]
    if not stats.valid:
        raise RuntimeError("В схеме нет блока stats.")

    achievements: list[AchievementDef] = []
    for stat in stats.children:
        type_name = stat["type"].as_string("")
        type_int = stat["type_int"].as_integer(stat["type"].as_integer(0))
        is_achievement = type_name.lower() in ("achievements", "groupachievements")
        if not is_achievement and type_int not in (4, 5):
            continue

        for bits in stat.children:
            if bits.name.lower() != "bits":
                continue
            for bit in bits.children:
                achievement_id = bit["name"].as_string("")
                if not achievement_id:
                    continue
                display_name = _localized_string(bit["display"]["name"], achievement_id)
                permission = bit["permission"].as_integer(0)
                achievements.append(
                    AchievementDef(
                        id=achievement_id,
                        name=display_name,
                        protected=permission != 0,
                    )
                )

    if not achievements:
        raise RuntimeError("В схеме нет достижений.")
    return achievements
