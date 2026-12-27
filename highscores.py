# highscores.py — Сохранение и загрузка рекордов игрока по уровням

import json
import os
from pathlib import Path

from paths import config_dir, migrate_legacy_file

from map_data import LEVEL_DATA

HIGHSCORES_FILE = config_dir() / "highscores.json"


def _default_score():
    return {"best_wave": 0, "best_kills": 0, "completed": False}


def _normalize_score(raw):
    """Привести запись рекорда к безопасному формату, не теряя лишние поля."""
    if not isinstance(raw, dict):
        return None
    for key in ("best_wave", "best_kills"):
        value = raw.get(key, 0)
        if isinstance(value, bool):
            value = 0
        try:
            value = max(0, int(value))
        except (TypeError, ValueError, OverflowError):
            value = 0
        raw[key] = value
    if not isinstance(raw.get("completed", False), bool):
        raw["completed"] = False
    else:
        raw["completed"] = raw.get("completed", False)
    return raw


class HighscoreManager:
    """Управление рекордами для всех уровней кампании"""
    
    def __init__(self):
        self.scores = self.load_scores()

    def load_scores(self):
        """Загрузить рекорды из JSON файла и проигнорировать повреждённые записи."""
        migrate_legacy_file(HIGHSCORES_FILE)
        if os.path.exists(HIGHSCORES_FILE):
            try:
                with open(HIGHSCORES_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                if not isinstance(data, dict):
                    raise ValueError("highscores root must be an object")
            except (OSError, ValueError, TypeError) as e:
                print(f"Ошибка загрузки рекордов: {e}")
                return {str(i): _default_score() for i in range(len(LEVEL_DATA))}

            scores = {}
            for key, raw in data.items():
                normalized = _normalize_score(raw)
                if normalized is not None:
                    scores[str(key)] = normalized
            return scores

        # Дефолтные рекорды
        return {str(i): _default_score() for i in range(len(LEVEL_DATA))}

    def save_scores(self):
        """Сохранить рекорды в JSON файл"""
        try:
            Path(HIGHSCORES_FILE).parent.mkdir(parents=True, exist_ok=True)
            with open(HIGHSCORES_FILE, "w", encoding="utf-8") as f:
                json.dump(self.scores, f, indent=4, ensure_ascii=False)
        except Exception as e:
            print(f"Ошибка сохранения рекордов: {e}")

    def get_score(self, level_idx):
        """Получить рекорд для уровня, в том числе для неполной старой записи."""
        key = str(level_idx)
        score = _normalize_score(self.scores.get(key))
        if score is None:
            self.scores.pop(key, None)
            return _default_score()
        self.scores[key] = score
        return score

    def is_level_unlocked(self, level_idx):
        """Открыт ли уровень для игры (уровень 0 открыт всегда, остальные открываются после прохождения предыдущего)"""
        if level_idx <= 0:
            return True
        prev = self.get_score(level_idx - 1)
        return prev.get("completed", False)

    def update_score(self, level_idx, wave_num, kills, won=False):
        """Обновить рекорд если результат лучше предыдущего"""
        key = str(level_idx)
        current = self.get_score(level_idx)
        
        updated = False
        if wave_num > current["best_wave"]:
            current["best_wave"] = wave_num
            updated = True
        if kills > current["best_kills"]:
            current["best_kills"] = kills
            updated = True
        if won and not current["completed"]:
            current["completed"] = True
            updated = True

        if updated:
            self.scores[key] = current
            self.save_scores()
        return updated

highscore_manager = HighscoreManager()
