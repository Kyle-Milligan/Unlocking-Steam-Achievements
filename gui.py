"""Современный интерфейс на CustomTkinter."""
from __future__ import annotations

import os
import threading
from typing import List, Optional

import customtkinter as ctk

from games import SteamGame, list_unlockable_games
from theme import (
    ACCENT,
    ACCENT_DARK,
    ACCENT_HOVER,
    BG,
    BORDER,
    DANGER,
    FONT_FAMILY,
    FONT_MONO,
    SUCCESS,
    SURFACE,
    SURFACE_2,
    TEXT,
    TEXT_MUTED,
)
from unlocker import UnlockResult, unlock_game_achievements


class App(ctk.CTk):
    def __init__(self) -> None:
        super().__init__()

        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        self.title("Steam Achievement Unlocker")
        self.geometry("1100x720")
        self.minsize(940, 640)
        self.configure(fg_color=BG)

        self.games: List[SteamGame] = []
        self.visible_games: List[SteamGame] = []
        self.selected_game: Optional[SteamGame] = None
        self._worker: Optional[threading.Thread] = None
        self._load_thread: Optional[threading.Thread] = None
        self._shutting_down = False
        self._game_buttons: list[ctk.CTkButton] = []

        self._build_ui()
        self.protocol("WM_DELETE_WINDOW", self._quit)
        self._load_games()

    def _build_ui(self) -> None:
        self.grid_columnconfigure(0, weight=0, minsize=360)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self._build_sidebar()
        self._build_main()

    def _build_sidebar(self) -> None:
        sidebar = ctk.CTkFrame(self, fg_color=SURFACE, corner_radius=0, width=360)
        sidebar.grid(row=0, column=0, sticky="nsew")
        sidebar.grid_propagate(False)
        sidebar.grid_rowconfigure(3, weight=1)

        brand = ctk.CTkFrame(sidebar, fg_color="transparent")
        brand.grid(row=0, column=0, sticky="ew", padx=20, pady=(24, 12))
        ctk.CTkLabel(
            brand,
            text="Achievement",
            font=ctk.CTkFont(FONT_FAMILY, 26, "bold"),
            text_color=TEXT,
            anchor="w",
        ).pack(anchor="w")
        ctk.CTkLabel(
            brand,
            text="Unlocker",
            font=ctk.CTkFont(FONT_FAMILY, 26, "bold"),
            text_color=ACCENT,
            anchor="w",
        ).pack(anchor="w")
        ctk.CTkLabel(
            brand,
            text="Безопасные игры без VAC",
            font=ctk.CTkFont(FONT_FAMILY, 12),
            text_color=TEXT_MUTED,
            anchor="w",
        ).pack(anchor="w", pady=(6, 0))

        tools = ctk.CTkFrame(sidebar, fg_color="transparent")
        tools.grid(row=1, column=0, sticky="ew", padx=20, pady=(0, 10))
        self.search_var = ctk.StringVar()
        self.search_var.trace_add("write", lambda *_: self._render_games())
        self.search_entry = ctk.CTkEntry(
            tools,
            placeholder_text="Поиск игры...",
            height=42,
            corner_radius=12,
            border_color=BORDER,
            fg_color=SURFACE_2,
            textvariable=self.search_var,
        )
        self.search_entry.pack(fill="x")

        actions = ctk.CTkFrame(sidebar, fg_color="transparent")
        actions.grid(row=2, column=0, sticky="ew", padx=20, pady=(0, 12))
        ctk.CTkButton(
            actions,
            text="Обновить",
            height=36,
            corner_radius=10,
            fg_color=SURFACE_2,
            hover_color=BORDER,
            command=self._load_games,
        ).pack(side="left")
        self.count_badge = ctk.CTkLabel(
            actions,
            text="0 игр",
            font=ctk.CTkFont(FONT_FAMILY, 12),
            text_color=TEXT_MUTED,
        )
        self.count_badge.pack(side="right", padx=8)

        self.games_scroll = ctk.CTkScrollableFrame(
            sidebar,
            fg_color="transparent",
            scrollbar_button_color=SURFACE_2,
            scrollbar_button_hover_color=BORDER,
        )
        self.games_scroll.grid(row=3, column=0, sticky="nsew", padx=12, pady=(0, 12))

        ctk.CTkButton(
            sidebar,
            text="Завершить",
            height=40,
            corner_radius=12,
            fg_color=SURFACE_2,
            hover_color=DANGER,
            command=self._quit,
        ).grid(row=4, column=0, sticky="ew", padx=20, pady=(0, 20))

    def _build_main(self) -> None:
        main = ctk.CTkFrame(self, fg_color=BG, corner_radius=0)
        main.grid(row=0, column=1, sticky="nsew")
        main.grid_rowconfigure(2, weight=1)
        main.grid_columnconfigure(0, weight=1)

        top = ctk.CTkFrame(main, fg_color=SURFACE, corner_radius=20)
        top.grid(row=0, column=0, sticky="ew", padx=24, pady=(24, 12))
        top.grid_columnconfigure(0, weight=1)

        self.selected_name = ctk.CTkLabel(
            top,
            text="Выбери игру",
            font=ctk.CTkFont(FONT_FAMILY, 28, "bold"),
            text_color=TEXT,
            anchor="w",
        )
        self.selected_name.grid(row=0, column=0, sticky="w", padx=24, pady=(24, 4))

        self.selected_meta = ctk.CTkLabel(
            top,
            text="Слева показаны только игры без VAC с достижениями",
            font=ctk.CTkFont(FONT_FAMILY, 13),
            text_color=TEXT_MUTED,
            anchor="w",
        )
        self.selected_meta.grid(row=1, column=0, sticky="w", padx=24, pady=(0, 8))

        chips = ctk.CTkFrame(top, fg_color="transparent")
        chips.grid(row=2, column=0, sticky="w", padx=24, pady=(0, 20))
        self.chip_achievements = self._chip(chips, "Достижения: —")
        self.chip_appid = self._chip(chips, "AppID: —")
        self.chip_status = self._chip(chips, "VAC: скрыт")

        buttons = ctk.CTkFrame(top, fg_color="transparent")
        buttons.grid(row=0, column=1, rowspan=3, sticky="e", padx=24, pady=24)

        self.activate_btn = ctk.CTkButton(
            buttons,
            text="ACTIVATE",
            width=180,
            height=52,
            corner_radius=14,
            font=ctk.CTkFont(FONT_FAMILY, 16, "bold"),
            fg_color=ACCENT,
            hover_color=ACCENT_HOVER,
            state="disabled",
            command=self._activate_selected,
        )
        self.activate_btn.pack(pady=(0, 8))

        self.progress = ctk.CTkProgressBar(
            buttons,
            width=180,
            height=8,
            corner_radius=4,
            fg_color=SURFACE_2,
            progress_color=ACCENT,
        )
        self.progress.pack()
        self.progress.set(0)

        self.status_var = ctk.StringVar(value="Готово")
        status_row = ctk.CTkFrame(main, fg_color="transparent")
        status_row.grid(row=1, column=0, sticky="ew", padx=28, pady=(0, 8))
        ctk.CTkLabel(
            status_row,
            textvariable=self.status_var,
            font=ctk.CTkFont(FONT_FAMILY, 12),
            text_color=TEXT_MUTED,
            anchor="w",
        ).pack(side="left")

        log_card = ctk.CTkFrame(main, fg_color=SURFACE, corner_radius=20)
        log_card.grid(row=2, column=0, sticky="nsew", padx=24, pady=(0, 24))
        log_card.grid_rowconfigure(1, weight=1)
        log_card.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            log_card,
            text="Лог",
            font=ctk.CTkFont(FONT_FAMILY, 14, "bold"),
            text_color=TEXT,
            anchor="w",
        ).grid(row=0, column=0, sticky="w", padx=20, pady=(16, 8))

        self.log = ctk.CTkTextbox(
            log_card,
            font=ctk.CTkFont(FONT_MONO, 12),
            fg_color=SURFACE_2,
            text_color=TEXT,
            corner_radius=12,
            border_width=1,
            border_color=BORDER,
            activate_scrollbars=True,
        )
        self.log.grid(row=1, column=0, sticky="nsew", padx=20, pady=(0, 20))
        self.log.configure(state="disabled")

    def _chip(self, parent, text: str) -> ctk.CTkLabel:
        chip = ctk.CTkLabel(
            parent,
            text=text,
            font=ctk.CTkFont(FONT_FAMILY, 12),
            text_color=TEXT,
            fg_color=SURFACE_2,
            corner_radius=10,
            height=32,
            padx=12,
        )
        chip.pack(side="left", padx=(0, 8))
        return chip

    def _append_log(self, message: str) -> None:
        self.log.configure(state="normal")
        self.log.insert("end", message + "\n")
        self.log.see("end")
        self.log.configure(state="disabled")

    def _safe_after(self, callback) -> None:
        if self._shutting_down:
            return
        try:
            if self.winfo_exists():
                self.after(0, callback)
        except Exception:
            pass

    def _set_busy(self, busy: bool) -> None:
        if busy:
            self.activate_btn.configure(state="disabled")
            try:
                self.progress.configure(mode="indeterminate")
                self.progress.start()
            except Exception:
                self.progress.set(0.5)
        else:
            try:
                self.progress.stop()
                self.progress.configure(mode="determinate")
            except Exception:
                pass
            self.progress.set(0)
            self.activate_btn.configure(state="normal" if self.selected_game else "disabled")

    def _load_games(self) -> None:
        if self._shutting_down:
            return
        self.status_var.set("Загрузка библиотеки и проверка VAC...")
        self.update_idletasks()

        def task() -> None:
            try:
                games = list_unlockable_games()
            except Exception as exc:
                if not self._shutting_down:
                    self._safe_after(lambda: self._show_error("Ошибка загрузки", str(exc)))
                    self._safe_after(lambda: self.status_var.set("Ошибка загрузки"))
                return
            self._safe_after(lambda: self._apply_games(games))

        self._load_thread = threading.Thread(target=task, daemon=True)
        self._load_thread.start()

    def _apply_games(self, games: List[SteamGame]) -> None:
        self.games = games
        self.selected_game = None
        self.selected_name.configure(text="Выбери игру")
        self.selected_meta.configure(
            text="Слева показаны только игры без VAC с достижениями"
        )
        self.chip_achievements.configure(text="Достижения: —")
        self.chip_appid.configure(text="AppID: —")
        self.activate_btn.configure(state="disabled")
        self.count_badge.configure(text=f"{len(games)} игр")
        self._render_games()
        self.status_var.set(f"Доступно игр: {len(games)}")

    def _render_games(self) -> None:
        query = self.search_var.get().strip().lower()
        for button in self._game_buttons:
            button.destroy()
        self._game_buttons.clear()

        self.visible_games = [
            game
            for game in self.games
            if not query or query in game.name.lower() or query in str(game.app_id)
        ]

        for game in self.visible_games:
            is_selected = self.selected_game and self.selected_game.app_id == game.app_id
            btn = ctk.CTkButton(
                self.games_scroll,
                text=f"{game.name}\n{game.achievement_count} достижений",
                height=58,
                corner_radius=12,
                anchor="w",
                font=ctk.CTkFont(FONT_FAMILY, 13),
                fg_color=ACCENT_DARK if is_selected else SURFACE_2,
                hover_color=ACCENT if is_selected else BORDER,
                text_color=TEXT,
                command=lambda g=game: self._select_game(g),
            )
            btn.pack(fill="x", pady=4)
            self._game_buttons.append(btn)

    def _select_game(self, game: SteamGame) -> None:
        self.selected_game = game
        self.selected_name.configure(text=game.name)
        self.selected_meta.configure(
            text="Нажми ACTIVATE, чтобы разблокировать все достижения"
        )
        self.chip_achievements.configure(text=f"Достижений: {game.achievement_count}")
        self.chip_appid.configure(text=f"AppID: {game.app_id}")
        self.chip_status.configure(text="VAC: нет", text_color=SUCCESS)
        self.activate_btn.configure(state="normal")
        self._render_games()

    def _activate_selected(self) -> None:
        if not self.selected_game:
            self._show_info("Выбор", "Сначала выбери игру из списка.")
            return

        game = self.selected_game
        if not self._confirm(
            "ACTIVATE",
            f"Разблокировать все достижения в «{game.name}»?",
        ):
            return

        def task() -> None:
            def progress(message: str) -> None:
                self._safe_after(lambda m=message: self._append_log(m))

            self._safe_after(lambda: self._set_busy(True))
            self._safe_after(lambda: self.status_var.set(f"ACTIVATE: {game.name}"))
            result = unlock_game_achievements(game, on_progress=progress)
            self._safe_after(lambda: self._show_result(result))

        if self._worker and self._worker.is_alive():
            self._show_info("Подождите", "Операция уже выполняется.")
            return
        self._worker = threading.Thread(target=task, daemon=True)
        self._worker.start()

    def _show_result(self, result: UnlockResult) -> None:
        self._set_busy(False)
        if result.error:
            self.status_var.set("Ошибка")
            self._show_error(result.game_name, result.error)
            return

        self.status_var.set(
            f"Готово: +{result.unlocked} достижений, пропущено {result.skipped}"
        )
        self._append_log(
            f"✓ {result.game_name}: +{result.unlocked}, пропущено {result.skipped}"
        )
        self._show_info(
            "Готово",
            f"«{result.game_name}»\n\n"
            f"Разблокировано: {result.unlocked}\n"
            f"Уже были открыты: {max(0, result.skipped - result.failed)}\n"
            f"Ошибок: {result.failed}",
        )

    def _confirm(self, title: str, message: str) -> bool:
        result = {"value": False}

        dialog = ctk.CTkToplevel(self)
        dialog.title(title)
        dialog.geometry("440x210")
        dialog.configure(fg_color=SURFACE)
        dialog.transient(self)
        dialog.grab_set()

        ctk.CTkLabel(
            dialog,
            text=message,
            font=ctk.CTkFont(FONT_FAMILY, 14),
            text_color=TEXT,
            wraplength=380,
        ).pack(expand=True, padx=24, pady=(24, 12))

        row = ctk.CTkFrame(dialog, fg_color="transparent")
        row.pack(pady=(0, 20))
        ctk.CTkButton(
            row,
            text="Отмена",
            width=120,
            fg_color=SURFACE_2,
            hover_color=BORDER,
            command=lambda: (result.update(value=False), dialog.destroy()),
        ).pack(side="left", padx=8)
        ctk.CTkButton(
            row,
            text="ACTIVATE",
            width=120,
            fg_color=ACCENT,
            hover_color=ACCENT_HOVER,
            command=lambda: (result.update(value=True), dialog.destroy()),
        ).pack(side="left", padx=8)

        self.wait_window(dialog)
        return result["value"]

    def _show_info(self, title: str, message: str) -> None:
        dialog = ctk.CTkToplevel(self)
        dialog.title(title)
        dialog.geometry("420x220")
        dialog.configure(fg_color=SURFACE)
        dialog.transient(self)
        dialog.grab_set()
        ctk.CTkLabel(
            dialog,
            text=message,
            font=ctk.CTkFont(FONT_FAMILY, 13),
            text_color=TEXT,
            justify="left",
            wraplength=360,
        ).pack(expand=True, padx=24, pady=24)
        ctk.CTkButton(
            dialog,
            text="OK",
            width=120,
            fg_color=ACCENT,
            hover_color=ACCENT_HOVER,
            command=dialog.destroy,
        ).pack(pady=(0, 20))

    def _show_error(self, title: str, message: str) -> None:
        dialog = ctk.CTkToplevel(self)
        dialog.title(title)
        dialog.geometry("460x240")
        dialog.configure(fg_color=SURFACE)
        dialog.transient(self)
        dialog.grab_set()
        ctk.CTkLabel(
            dialog,
            text=message,
            font=ctk.CTkFont(FONT_FAMILY, 13),
            text_color=DANGER,
            justify="left",
            wraplength=400,
        ).pack(expand=True, padx=24, pady=24)
        ctk.CTkButton(
            dialog,
            text="Закрыть",
            width=120,
            fg_color=DANGER,
            hover_color="#E05555",
            command=dialog.destroy,
        ).pack(pady=(0, 20))

    def _quit(self) -> None:
        self._shutting_down = True
        try:
            self.quit()
        except Exception:
            pass
        try:
            self.destroy()
        except Exception:
            pass
        os._exit(0)


def run() -> None:
    app = App()
    try:
        app.mainloop()
    finally:
        os._exit(0)
