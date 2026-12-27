# config.py — Настройки и локализация (RU / EN)

import json
import math
import os
from pathlib import Path

from paths import config_dir, migrate_legacy_file

from settings import DIFFICULTY_MODIFIERS

CONFIG_FILE = config_dir() / "config.json"

# Словари перевода (RU / EN)
TRANSLATIONS = {
    "ru": {
        "title": "botyaraTD",
        "subtitle": "Deluxe Edition & {levels} Уровней",
        "play": "ВЫБОР УРОВНЯ",
        "settings": "НАСТРОЙКИ",
        "quit": "ВЫХОД",
        "level_select": "ВЫБОР УРОВНЯ",
        "play_level": "ИГРАТЬ УРОВЕНЬ",
        "back": "НАЗАД",
        "back_to_menu": "НАЗАД В МЕНЮ",
        "difficulty": "Сложность",
        "diff_0": "Легко",
        "diff_1": "Нормально",
        "diff_2": "Сложно",
        "diff_3": "Эксперт",
        "diff_4": "Апокалипсис",
        "diff_desc_0": "Больше золота, меньше врагов",
        "diff_desc_1": "Стандартный баланс",
        "diff_desc_2": "Меньше золота, враги сильнее",
        "volume": "Громкость",
        "screen_shake": "Тряска экрана",
        "on": "Вкл",
        "off": "Выкл",
        "language": "Язык / Language",
        "wave": "Волна",
        "lives": "Жизни",
        "gold": "Золото",
        "towers": "БАШНИ",
        "abilities": "СПОСОБНОСТИ",
        "start_wave": "НАЧАТЬ ВОЛНУ",
        "wave_in_progress": "ВОЛНА ИДЁТ...",
        "speed": "Скорость",
        "sell": "Продать",
        "upgrade": "Улучшить",
        "max": "МАКС",
        "damage": "Урон",
        "range": "Радиус",
        "rate": "Скор.",
        "record": "🏆 Рекорд",
        "kills": "Убито",
        "locked": "🔒 ЗАБЛОКИРОВАНО",
        "pass_prev": "Пройдите предыдущий уровень!",
        "pause": "ПАУЗА",
        "resume": "ПРОДОЛЖИТЬ",
        "menu": "В МЕНЮ",
        "victory": "ПОБЕДА!",
        "defeat": "ПОРАЖЕНИЕ",
        "you_defended": "Ты защитил базу!",
        "try_again": "Попробуй другую стратегию!",
        "wave_cleared": "Волна {wave} пройдена! +{bonus} зол.",
        "airstrike_used": "АВИАУДАР!",
        "freeze_used": "ЗАМОРОЗКА!",
        "gold_used": "ЗОЛОТАЯ ЛИХОРАДКА!",
        "tower_upgraded": "УЛУЧШЕНО!",
        "life_lost": "−1 ЖИЗНЬ!",
        "ability_airstrike": "Авиаудар",
        "ability_freeze": "Заморозка",
        "ability_gold": "Лихорадка",
        "hint_upgrade": "💡 Кликни по башне на карте для меню прокачки",
        "controls": "Управление:",
        "controls_1": "1-8 — Выбор башни  |  Q, W, E — Способности",
        "controls_2": "Стрелки ЛЕВО / ПРАВО — Выбор уровня",
        "controls_3": "ESC — Пауза / Назад  |  F9 — Скрыть окно",
    },
    "en": {
        "title": "botyaraTD",
        "subtitle": "Deluxe Edition & {levels} Levels",
        "play": "SELECT LEVEL",
        "settings": "SETTINGS",
        "quit": "QUIT",
        "level_select": "SELECT LEVEL",
        "play_level": "PLAY LEVEL",
        "back": "BACK",
        "back_to_menu": "MAIN MENU",
        "difficulty": "Difficulty",
        "diff_0": "Easy",
        "diff_1": "Normal",
        "diff_2": "Hard",
        "diff_3": "Expert",
        "diff_4": "Apocalypse",
        "diff_desc_0": "More gold, fewer enemies",
        "diff_desc_1": "Balanced difficulty",
        "diff_desc_2": "Less gold, stronger enemies",
        "volume": "Volume",
        "screen_shake": "Screen shake",
        "on": "On",
        "off": "Off",
        "language": "Language / Язык",
        "wave": "Wave",
        "lives": "Lives",
        "gold": "Gold",
        "towers": "TOWERS",
        "abilities": "ABILITIES",
        "start_wave": "START WAVE",
        "wave_in_progress": "WAVE IN PROGRESS...",
        "speed": "Speed",
        "sell": "Sell",
        "upgrade": "Upgrade",
        "max": "MAX",
        "damage": "Damage",
        "range": "Range",
        "rate": "Rate",
        "record": "🏆 Best",
        "kills": "Kills",
        "locked": "🔒 LOCKED",
        "pass_prev": "Complete previous level first!",
        "pause": "PAUSED",
        "resume": "RESUME",
        "menu": "MAIN MENU",
        "victory": "VICTORY!",
        "defeat": "DEFEAT",
        "you_defended": "Base defended successfully!",
        "try_again": "Try another strategy!",
        "wave_cleared": "Wave {wave} cleared! +{bonus}g",
        "airstrike_used": "AIRSTRIKE!",
        "freeze_used": "FROZEN!",
        "gold_used": "GOLD RUSH!",
        "tower_upgraded": "UPGRADE!",
        "life_lost": "−1 HP!",
        "ability_airstrike": "Airstrike",
        "ability_freeze": "Cryo Freeze",
        "ability_gold": "Gold Rush",
        "hint_upgrade": "💡 Click tower on map to upgrade or sell",
        "controls": "Controls:",
        "controls_1": "1-8 — Select tower  |  Q, W, E — Abilities",
        "controls_2": "LEFT / RIGHT arrows — Level navigation",
        "controls_3": "ESC — Pause / Back  |  F9 — Hide window",
    }
}


class ConfigManager:
    """Управление настройками и языком"""

    def __init__(self):
        self.language = "ru"  # "ru" или "en"
        self.volume = 0.5
        self.difficulty = 1
        self.screen_shake = True
        self.load_config()

    def load_config(self):
        """Загрузка конфигурации из пользовательской папки.

        Каждый параметр проверяется отдельно: повреждённое значение не должно
        отменять загрузку остальных настроек или остановить запуск игры.
        """
        migrate_legacy_file(CONFIG_FILE)
        if not os.path.exists(CONFIG_FILE):
            return
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            if not isinstance(data, dict):
                raise ValueError("config root must be an object")
        except (OSError, ValueError, TypeError) as e:
            print(f"Ошибка загрузки config.json: {e}")
            return

        language = data.get("language", "ru")
        self.language = language if isinstance(language, str) and language in TRANSLATIONS else "ru"

        try:
            volume = float(data.get("volume", 0.5))
            if not math.isfinite(volume):
                raise ValueError("volume must be finite")
            self.volume = max(0.0, min(1.0, volume))
        except (TypeError, ValueError, OverflowError):
            self.volume = 0.5

        try:
            difficulty = int(data.get("difficulty", 1))
        except (TypeError, ValueError, OverflowError):
            difficulty = 1
        self.difficulty = difficulty if difficulty in DIFFICULTY_MODIFIERS else 1

        screen_shake = data.get("screen_shake", True)
        self.screen_shake = screen_shake if isinstance(screen_shake, bool) else True

    def save_config(self):
        """Сохранение конфигурации в файл config.json"""
        try:
            data = {
                "language": self.language,
                "volume": self.volume,
                "difficulty": self.difficulty,
                "screen_shake": self.screen_shake,
            }
            Path(CONFIG_FILE).parent.mkdir(parents=True, exist_ok=True)
            with open(CONFIG_FILE, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=4, ensure_ascii=False)
        except Exception as e:
            print(f"Ошибка сохранения config.json: {e}")

    def toggle_language(self):
        """Переключение языка RU <-> EN"""
        self.language = "en" if self.language == "ru" else "ru"
        self.save_config()

    def t(self, key):
        """Получить переведенную строку по ключу"""
        lang_dict = TRANSLATIONS.get(self.language, TRANSLATIONS["ru"])
        return lang_dict.get(key, key)


config_manager = ConfigManager()


def t(key):
    """Быстрый хелпер вызова перевода"""
    return config_manager.t(key)
