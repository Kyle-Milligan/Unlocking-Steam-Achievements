"""Обёртка над steamclient64.dll для управления достижениями."""
from __future__ import annotations

import ctypes
import os
import time
from ctypes import POINTER, WINFUNCTYPE, byref, c_bool, c_char_p, c_int, c_uint32, c_uint64, c_void_p
from typing import Callable, Optional

from steam_path import get_steam_install_path

USER_STATS_RECEIVED_CALLBACK = 1101

class CallbackMessage(ctypes.Structure):
    _fields_ = [
        ("user", c_int),
        ("id", c_int),
        ("param_pointer", c_void_p),
        ("param_size", c_int),
    ]


class UserStatsReceived(ctypes.Structure):
    _fields_ = [
        ("game_id", c_uint64),
        ("result", c_int),
        ("steam_id_user", c_uint64),
    ]


class SteamClientError(Exception):
    pass


class SteamAchievementClient:
    def __init__(self, app_id: int):
        self.app_id = app_id
        self._steam_path = get_steam_install_path()
        self._module: Optional[ctypes.CDLL] = None
        self._steam_client = c_void_p()
        self._pipe = 0
        self._user = 0
        self._steam_user = c_void_p()
        self._user_stats = c_void_p()
        self._get_callback: Optional[Callable] = None
        self._free_callback: Optional[Callable] = None
        self._release_user: Optional[Callable] = None
        self._release_pipe: Optional[Callable] = None
        self._initialized = False

    def __enter__(self) -> "SteamAchievementClient":
        self.initialize()
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.shutdown()

    def initialize(self) -> None:
        if self._initialized:
            return

        os.environ["SteamAppId"] = str(self.app_id)
        os.environ["SteamGameId"] = str(self.app_id)

        kernel32 = ctypes.windll.kernel32
        kernel32.SetDllDirectoryW(f"{self._steam_path};{os.path.join(self._steam_path, 'bin')}")

        dll_name = "steamclient64.dll"
        dll_path = os.path.join(self._steam_path, dll_name)
        if not os.path.exists(dll_path):
            dll_name = "steamclient.dll"
            dll_path = os.path.join(self._steam_path, dll_name)
        if not os.path.exists(dll_path):
            raise SteamClientError("Не найден steamclient64.dll. Запустите Steam.")

        module = ctypes.CDLL(dll_path)
        create_interface = module.CreateInterface
        create_interface.argtypes = [c_char_p, POINTER(c_int)]
        create_interface.restype = c_void_p

        return_code = c_int(0)
        steam_client = create_interface(b"SteamClient018", byref(return_code))
        if not steam_client:
            steam_client = create_interface(b"SteamClient017", byref(return_code))
        if not steam_client:
            raise SteamClientError("Не удалось создать SteamClient. Steam запущен?")

        self._module = module
        self._steam_client = steam_client
        client_vtable = self._vtable(steam_client)

        create_pipe = self._func(client_vtable, 0, WINFUNCTYPE(c_int, c_void_p))
        release_pipe = self._func(client_vtable, 1, WINFUNCTYPE(c_bool, c_void_p, c_int))
        connect_user = self._func(client_vtable, 2, WINFUNCTYPE(c_int, c_void_p, c_int))
        release_user = self._func(client_vtable, 4, WINFUNCTYPE(None, c_void_p, c_int, c_int))
        get_user_stats = self._func(
            client_vtable,
            13,
            WINFUNCTYPE(c_void_p, c_void_p, c_int, c_int, c_char_p),
        )
        get_steam_user = self._func(
            client_vtable,
            5,
            WINFUNCTYPE(c_void_p, c_void_p, c_int, c_int, c_char_p),
        )

        self._get_callback = module.Steam_BGetCallback
        self._get_callback.argtypes = [c_int, POINTER(CallbackMessage), POINTER(c_int)]
        self._get_callback.restype = c_bool

        self._free_callback = module.Steam_FreeLastCallback
        self._free_callback.argtypes = [c_int]
        self._free_callback.restype = c_bool

        self._release_user = release_user
        self._release_pipe = release_pipe

        pipe = create_pipe(steam_client)
        if not pipe:
            raise SteamClientError("Не удалось создать Steam pipe.")

        user = connect_user(steam_client, pipe)
        if not user:
            release_pipe(steam_client, pipe)
            raise SteamClientError(
                "Не удалось подключиться к Steam. Запустите клиент и войдите в аккаунт."
            )

        steam_user = get_steam_user(steam_client, user, pipe, b"SteamUser012")
        user_stats = get_user_stats(
            steam_client,
            user,
            pipe,
            b"STEAMUSERSTATS_INTERFACE_VERSION013",
        )
        if not steam_user or not user_stats:
            release_user(steam_client, pipe, user)
            release_pipe(steam_client, pipe)
            raise SteamClientError("Не удалось получить интерфейсы Steam User/UserStats.")

        self._pipe = pipe
        self._user = user
        self._steam_user = steam_user
        self._user_stats = user_stats
        self._initialized = True

    def shutdown(self) -> None:
        if not self._initialized:
            return
        if self._release_user and self._release_pipe and self._steam_client:
            self._release_user(self._steam_client, self._pipe, self._user)
            self._release_pipe(self._steam_client, self._pipe)
        self._pipe = 0
        self._user = 0
        self._initialized = False
        os.environ.pop("SteamAppId", None)
        os.environ.pop("SteamGameId", None)

    def get_steam_id(self) -> int:
        user_vtable = self._vtable(self._steam_user)
        get_steam_id = self._func(
            user_vtable,
            2,
            WINFUNCTYPE(None, c_void_p, POINTER(c_uint64)),
        )
        steam_id = c_uint64()
        get_steam_id(self._steam_user, byref(steam_id))
        return int(steam_id.value)

    def wait_for_user_stats(self, timeout: float = 8.0) -> None:
        stats_vtable = self._vtable(self._user_stats)
        request_user_stats = self._func(
            stats_vtable,
            15,
            WINFUNCTYPE(c_uint32, c_void_p, c_uint64),
        )
        client_vtable = self._vtable(self._steam_client)
        run_frame = self._func(client_vtable, 19, WINFUNCTYPE(None, c_void_p))

        steam_id = self.get_steam_id()
        call_handle = request_user_stats(self._user_stats, c_uint64(steam_id))
        if call_handle == 0:
            raise SteamClientError("RequestUserStats вернул ошибку.")

        deadline = time.time() + timeout
        while time.time() < deadline:
            run_frame(self._steam_client)
            message = CallbackMessage()
            call = c_int()
            if self._get_callback and self._get_callback(self._pipe, byref(message), byref(call)):
                if message.id == USER_STATS_RECEIVED_CALLBACK and message.param_pointer:
                    payload = UserStatsReceived.from_address(message.param_pointer)
                    if payload.result != 1:
                        raise SteamClientError(f"Steam вернул ошибку stats: {payload.result}")
                    if self._free_callback:
                        self._free_callback(self._pipe)
                    return
                if self._free_callback:
                    self._free_callback(self._pipe)
            time.sleep(0.05)

        # Часто callback приходит с задержкой; после короткой паузы API всё равно отвечает.
        time.sleep(2.0)
        self._run_callbacks()

    def _run_callbacks(self) -> None:
        if not self._get_callback:
            return
        message = CallbackMessage()
        call = c_int()
        while self._get_callback(self._pipe, byref(message), byref(call)):
            if self._free_callback:
                self._free_callback(self._pipe)

    def get_achievement_state(self, achievement_id: str) -> Optional[bool]:
        stats_vtable = self._vtable(self._user_stats)
        get_achievement = self._func(
            stats_vtable,
            5,
            WINFUNCTYPE(c_bool, c_void_p, c_char_p, POINTER(c_bool)),
        )
        achieved = c_bool()
        if get_achievement(self._user_stats, achievement_id.encode("utf-8"), byref(achieved)):
            return bool(achieved.value)
        return None

    def set_achievement(self, achievement_id: str, unlocked: bool = True) -> bool:
        stats_vtable = self._vtable(self._user_stats)
        if unlocked:
            func = self._func(
                stats_vtable,
                6,
                WINFUNCTYPE(c_bool, c_void_p, c_char_p),
            )
            return bool(func(self._user_stats, achievement_id.encode("utf-8")))
        func = self._func(
            stats_vtable,
            7,
            WINFUNCTYPE(c_bool, c_void_p, c_char_p),
        )
        return bool(func(self._user_stats, achievement_id.encode("utf-8")))

    def store_stats(self) -> bool:
        stats_vtable = self._vtable(self._user_stats)
        store_stats = self._func(stats_vtable, 9, WINFUNCTYPE(c_bool, c_void_p))
        return bool(store_stats(self._user_stats))

    @staticmethod
    def _vtable(obj: c_void_p) -> int:
        return ctypes.cast(obj, POINTER(c_void_p)).contents.value

    @staticmethod
    def _func(vtable: int, index: int, proto):
        entry = ctypes.cast(vtable, POINTER(c_void_p))[index]
        return proto(entry)
