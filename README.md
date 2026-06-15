# Steam Achievement Unlocker

Современное Windows-приложение для разблокировки достижений в **одиночных Steam-играх без VAC**.

![Windows](https://img.shields.io/badge/Windows-10%2F11-0078D6?style=flat-square&logo=windows&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=flat-square&logo=python&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-green?style=flat-square)

## Скриншот

Тёмный интерфейс на CustomTkinter: список безопасных игр слева, панель **ACTIVATE** справа, лог внизу.

## Возможности

- Список только **игр без VAC** с достижениями
- Фильтрация VAC через Steam Store API
- Разблокировка всех достижений одной кнопкой **ACTIVATE**
- Поиск по библиотеке
- Корректное завершение процесса (не висит в диспетчере задач)

## Быстрый старт (exe)

1. Скачай `SteamAchievementUnlocker.exe` из [Releases](https://github.com/Kyle-Milligan/Unlocking-Steam-Achievements/releases)
2. Запусти **Steam** и войди в аккаунт
3. Хотя бы раз запускал игры, для которых нужны достижения
4. Запусти программу → выбери игру → **ACTIVATE**

## Сборка из исходников

```powershell
git clone https://github.com/Kyle-Milligan/Unlocking-Steam-Achievements.git
cd Unlocking-Steam-Achievements
pip install -r requirements.txt
python build.py
```

Готовый файл: `dist/SteamAchievementUnlocker.exe`

Запуск без сборки:

```powershell
python main.py
```

## Требования

- Windows 10/11
- Установленный и запущенный Steam
- Интернет (для проверки VAC при первом запуске)

## Важно

- Используй **только в одиночных играх без VAC**
- **Не используй** в CS2, Dota 2, Rust и других VAC-играх
- Риск бана в одиночных играх **низкий**, но гарантии нет
- Программа нарушает дух честной игры в Steam — используй на свой риск

## Как это работает

Программа подключается к клиенту Steam через `steamclient64.dll` (подход аналогичен Steam Achievement Manager), читает схему достижений из кэша Steam и вызывает `SetAchievement` + `StoreStats`.

## Структура проекта

```
steam-achievement-unlocker/
├── main.py              # Точка входа
├── gui.py               # Интерфейс (CustomTkinter)
├── steam_client.py      # Работа с Steam API
├── games.py             # Сканирование библиотеки
├── vac_check.py         # Фильтр VAC-игр
├── unlocker.py          # Логика разблокировки
├── build.py             # Сборка .exe
└── dist/                # Готовый exe после сборки
```

## Публикация на GitHub

1. Создай репозиторий на GitHub
2. Залей код:

```powershell
git init
git add .
git commit -m "Initial release"
git branch -M main
git remote add origin https://github.com/Kyle-Milligan/Unlocking-Steam-Achievements.git
git push -u origin main
```

3. Собери exe: `python build.py`
4. Создай Release → прикрепи `dist/SteamAchievementUnlocker.exe`

## Лицензия

MIT — см. [LICENSE](LICENSE).
