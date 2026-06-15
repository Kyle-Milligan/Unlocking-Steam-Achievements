"""Логика разблокировки достижений."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, List, Optional

from games import AchievementDef, SteamGame, load_achievement_schema
from steam_client import SteamAchievementClient, SteamClientError


@dataclass
class UnlockResult:
    game_name: str
    app_id: int
    unlocked: int
    skipped: int
    failed: int
    error: Optional[str] = None


ProgressCallback = Callable[[str], None]


def unlock_game_achievements(
    game: SteamGame,
    on_progress: Optional[ProgressCallback] = None,
) -> UnlockResult:
    def log(message: str) -> None:
        if on_progress:
            on_progress(message)

    try:
        achievements = load_achievement_schema(game.app_id)
    except (FileNotFoundError, RuntimeError) as exc:
        return UnlockResult(
            game_name=game.name,
            app_id=game.app_id,
            unlocked=0,
            skipped=0,
            failed=0,
            error=str(exc),
        )

    unlockable = [item for item in achievements if not item.protected]
    protected_count = len(achievements) - len(unlockable)
    if not unlockable:
        return UnlockResult(
            game_name=game.name,
            app_id=game.app_id,
            unlocked=0,
            skipped=protected_count,
            failed=0,
            error="Нет доступных для разблокировки достижений.",
        )

    unlocked = 0
    skipped = 0
    failed = 0

    try:
        with SteamAchievementClient(game.app_id) as client:
            log(f"Подключение к Steam для {game.name}...")
            client.wait_for_user_stats()

            for achievement in unlockable:
                state = client.get_achievement_state(achievement.id)
                if state is True:
                    skipped += 1
                    continue

                if client.set_achievement(achievement.id, True):
                    unlocked += 1
                    log(f"  + {achievement.name}")
                else:
                    failed += 1
                    log(f"  ! Не удалось: {achievement.name}")

            if unlocked > 0 and not client.store_stats():
                raise SteamClientError("StoreStats не сохранил изменения на сервере Steam.")

    except SteamClientError as exc:
        return UnlockResult(
            game_name=game.name,
            app_id=game.app_id,
            unlocked=unlocked,
            skipped=skipped + protected_count,
            failed=failed,
            error=str(exc),
        )

    return UnlockResult(
        game_name=game.name,
        app_id=game.app_id,
        unlocked=unlocked,
        skipped=skipped + protected_count,
        failed=failed,
    )


def unlock_many_games(
    games: List[SteamGame],
    on_progress: Optional[ProgressCallback] = None,
) -> List[UnlockResult]:
    results: list[UnlockResult] = []
    for index, game in enumerate(games, start=1):
        if on_progress:
            on_progress(f"[{index}/{len(games)}] {game.name}")
        results.append(unlock_game_achievements(game, on_progress=on_progress))
    return results
