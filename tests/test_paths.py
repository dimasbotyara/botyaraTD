import json
from pathlib import Path

import config
import highscores
import paths


def test_config_locations(monkeypatch, tmp_path):
    monkeypatch.setattr(paths.sys, "platform", "linux")
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    assert paths.config_dir() == tmp_path / "botyaraTD"
    monkeypatch.setenv("XDG_CONFIG_HOME", "relative")
    assert paths.config_dir() == Path.home() / ".config" / "botyaraTD"
    monkeypatch.setattr(paths.sys, "platform", "win32")
    monkeypatch.setenv("APPDATA", str(tmp_path))
    assert paths.config_dir() == tmp_path / "botyaraTD"
    monkeypatch.setattr(paths.sys, "platform", "darwin")
    assert paths.config_dir() == Path.home() / "Library/Application Support/botyaraTD"


def test_migration_and_saves(tmp_path, monkeypatch):
    legacy = tmp_path / "old"
    legacy.mkdir()
    destination = tmp_path / "user" / "botyaraTD"
    (legacy / "config.json").write_text('{"language": "en"}', encoding="utf-8")
    (legacy / "highscores.json").write_text('{"0": {"best_wave": 5, "best_kills": 2, "completed": true}}', encoding="utf-8")
    monkeypatch.setattr(paths, "LEGACY_DIR", legacy)
    monkeypatch.setattr(config, "CONFIG_FILE", destination / "config.json")
    monkeypatch.setattr(highscores, "HIGHSCORES_FILE", destination / "highscores.json")
    settings = config.ConfigManager()
    scores = highscores.HighscoreManager()
    assert settings.language == "en"
    assert scores.is_level_unlocked(1)
    settings.language = "ru"
    settings.save_config()
    scores.update_score(0, 6, 3)
    assert json.loads((destination / "config.json").read_text(encoding="utf-8"))["language"] == "ru"
    assert highscores.HighscoreManager().get_score(0)["best_wave"] == 6
    assert (legacy / "config.json").read_text(encoding="utf-8") == '{"language": "en"}'
    assert config.ConfigManager().language == "ru"
