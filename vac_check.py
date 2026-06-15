"""Проверка VAC через Steam Store API с локальным кэшем."""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from typing import Dict

from paths import data_dir

VAC_CATEGORY_ID = 8
CACHE_FILE = os.path.join(data_dir(), "vac_cache.json")

# Только очевидные VAC-игры, если API недоступен.
KNOWN_VAC_APP_IDS = {
    240, 440, 550, 570, 730, 620, 105600, 252490, 304930, 359550, 578080,
    1172470, 1245620, 1938090, 271590,
}


def _load_cache() -> Dict[str, bool]:
    if not os.path.exists(CACHE_FILE):
        return {}
    try:
        with open(CACHE_FILE, "r", encoding="utf-8") as handle:
            data = json.load(handle)
        return {str(key): bool(value) for key, value in data.items()}
    except (OSError, json.JSONDecodeError):
        return {}


def _save_cache(cache: Dict[str, bool]) -> None:
    try:
        with open(CACHE_FILE, "w", encoding="utf-8") as handle:
            json.dump(cache, handle, indent=2)
    except OSError:
        pass


def has_vac(app_id: int, cache: Dict[str, bool] | None = None) -> bool:
    key = str(app_id)
    local_cache = cache if cache is not None else _load_cache()

    if key in local_cache:
        return local_cache[key]

    if app_id in KNOWN_VAC_APP_IDS:
        local_cache[key] = True
        _save_cache(local_cache)
        return True

    vac_enabled = _fetch_vac_from_store(app_id)
    if vac_enabled is None:
        vac_enabled = app_id in KNOWN_VAC_APP_IDS

    local_cache[key] = vac_enabled
    _save_cache(local_cache)
    return vac_enabled


def _fetch_vac_from_store(app_id: int) -> bool | None:
    url = f"https://store.steampowered.com/api/appdetails?appids={app_id}&l=english"
    try:
        with urllib.request.urlopen(url, timeout=12) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError):
        return None

    entry = payload.get(str(app_id), {})
    if not entry.get("success"):
        return None

    categories = entry.get("data", {}).get("categories", [])
    return any(category.get("id") == VAC_CATEGORY_ID for category in categories)
