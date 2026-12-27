import json
import random
from types import SimpleNamespace
from unittest.mock import Mock

import pygame
import pytest

import config
import highscores
from enemy import Enemy
from map_data import LEVEL_DATA, _generate_path_from_grid, get_map, get_path
from projectile import Projectile
from settings import CELL_SIZE, GAME_HEIGHT, MAX_WAVES


def test_all_campaign_maps_have_complete_connected_paths():
    for level in range(len(LEVEL_DATA)):
        grid = get_map(level)
        road = {(col, row) for row, cells in enumerate(grid)
                for col, value in enumerate(cells) if value in (1, 2, 3)}
        path = [(int(x // CELL_SIZE), int(y // CELL_SIZE)) for x, y in get_path(level)]

        assert path, level
        assert set(path) == road, level
        assert len(path) == len(road), level
        assert all(abs(a[0] - b[0]) + abs(a[1] - b[1]) == 1
                   for a, b in zip(path, path[1:])), level


def test_enemies_reach_the_base_on_every_campaign_map():
    for level in range(len(LEVEL_DATA)):
        path = get_path(level)
        enemy = Enemy("fast", path)
        for _ in range(len(path) * 100):
            enemy.update()
            if not enemy.alive:
                break
        assert enemy.reached_end, level
        assert enemy.x == pytest.approx(path[-1][0]), level
        assert enemy.y == pytest.approx(path[-1][1]), level


def test_pathfinder_recovers_from_a_dead_end_branch():
    # Жадный обход сначала выбирает правый тупик.
    grid = [
        [2, 1, 0],
        [1, 0, 1],
        [1, 1, 3],
    ]
    path = _generate_path_from_grid(grid)
    assert path[0] == (20, 20)
    assert path[-1] == (100, 100)


def test_enemy_carries_remaining_speed_through_turn():
    enemy = Enemy("basic", [(0, 0), (10, 0), (10, 10)])
    enemy.speed = enemy.base_speed = 6
    enemy.update()
    enemy.update()
    assert enemy.x == pytest.approx(10)
    assert enemy.y == pytest.approx(2)
    assert enemy.path_index == 1


def test_enemy_reaches_exact_base_before_leak():
    enemy = Enemy("basic", [(0, 0), (5, 0)])
    enemy.speed = enemy.base_speed = 10
    enemy.update()
    assert enemy.reached_end
    assert not enemy.alive
    assert enemy.x == pytest.approx(5)
    assert enemy.y == pytest.approx(0)


def test_poison_death_stops_movement_and_healing():
    healer = Enemy("healer", [(0, 0), (100, 0)])
    other = Enemy("basic", [(10, 0), (100, 0)])
    other.hp = 1
    healer.apply_poison(healer.max_hp * 60 * 2, 60)

    healer.update([healer, other])

    assert not healer.alive
    assert healer.x == pytest.approx(0)
    assert other.hp == pytest.approx(1)


def test_reapplying_same_slow_refreshes_its_duration():
    enemy = Enemy("basic", [(0, 0), (100, 0)])
    enemy.apply_slow(0.4, 10)
    enemy.slow_timer = 4
    enemy.apply_slow(0.4, 20)
    assert enemy.slow_amount == pytest.approx(0.4)
    assert enemy.slow_timer == 20
    enemy.apply_slow(0.2, 100)
    assert enemy.slow_amount == pytest.approx(0.4)
    assert enemy.slow_timer == 20
    enemy.apply_slow(0, 100)
    assert enemy.slow_timer == 20


def test_dead_enemy_cannot_take_more_damage():
    enemy = Enemy("basic", [(0, 0), (100, 0)])
    enemy.alive = False
    hp = enemy.hp
    assert enemy.take_damage(10) == 0
    assert enemy.hp == hp


def test_damage_flash_is_not_advanced_by_rendering():
    enemy = Enemy("basic", [(0, 0), (100, 0)])
    enemy.take_damage(1)
    assert enemy.flash_timer == 6
    enemy.draw(pygame.Surface((100, 100)))
    assert enemy.flash_timer == 6
    enemy.update()
    assert enemy.flash_timer == 5


def test_expired_projectile_does_not_create_phantom_splash(game):
    target = Enemy("basic", [(0, 0), (1000, 0)])
    target.alive = False
    other = Enemy("basic", [(20, 0), (1000, 0)])
    other.speed = other.base_speed = 0
    game.enemies = [other]
    game.wave_active = False
    projectile = Projectile(0, 0, target, 25, speed=5, proj_type="cannonball")
    projectile.splash_radius = 50
    game.projectiles = [projectile]
    initial_hp = other.hp

    game._game_tick()

    assert not projectile.did_hit
    assert other.hp == pytest.approx(initial_hp)
    assert not game.effects.shockwaves


def test_actual_projectile_hit_still_applies_splash(game):
    target = Enemy("basic", [(0, 0), (1000, 0)])
    other = Enemy("basic", [(20, 0), (1000, 0)])
    target.speed = target.base_speed = 0
    other.speed = other.base_speed = 0
    game.enemies = [target, other]
    game.wave_active = False
    projectile = Projectile(0, 0, target, 10, speed=5, proj_type="cannonball")
    projectile.splash_radius = 50
    game.projectiles = [projectile]
    initial_hp = other.hp

    game._game_tick()

    assert projectile.did_hit
    assert other.hp < initial_hp
    assert game.effects.shockwaves


def test_sidebar_right_click_does_not_activate_actions(game):
    game.state = "playing"
    game.wave_active = False
    game.wave_num = 0
    game.gold = 1000
    start_button = game.sidebar.start_wave_btn
    game.sidebar.update(start_button.rect.center, game.gold)
    game.handle_game_click(start_button.rect.center, 3)
    assert game.wave_num == 0
    assert not game.wave_active

    game.wave_active = True
    gold_button = game.sidebar.ability_gold
    game.sidebar.update(gold_button.rect.center, game.gold)
    game.handle_game_click(gold_button.rect.center, 3)
    assert game.gold == 1000
    assert game.cd_gold == 0


def test_tower_menu_stays_inside_game_field(game):
    tower = SimpleNamespace(x=100, y=GAME_HEIGHT - 20)
    rect = game.in_world_menu.get_rect(tower)
    assert rect.top >= 0
    assert rect.bottom <= GAME_HEIGHT
    upgrade, sell = game.in_world_menu.get_buttons_rects(rect)
    assert upgrade.bottom <= rect.bottom
    assert sell.bottom <= rect.bottom


def test_defeat_stops_tower_updates_in_the_same_tick(game):
    enemy = Enemy("basic", [(0, 0), (1, 0)])
    enemy.speed = enemy.base_speed = 10
    tower = Mock()
    game.lives = 1
    game.enemies = [enemy]
    game.towers = [tower]
    game.wave_active = False

    game._game_tick()

    assert game.state == "game_over"
    tower.update.assert_not_called()


def test_victory_stops_tower_updates_in_the_same_tick(game):
    tower = Mock()
    game.wave_num = MAX_WAVES
    game.wave_active = True
    game.wave_queue = []
    game.enemies = []
    game.towers = [tower]

    game._game_tick()

    assert game.game_won
    assert game.state == "game_over"
    tower.update.assert_not_called()


def test_map_rendering_does_not_reseed_gameplay_random(game):
    random.seed(12345)
    expected = random.random()
    random.seed(12345)
    game.reset_game()
    assert random.random() == expected


def test_config_values_are_validated_independently(tmp_path, monkeypatch):
    path = tmp_path / "config.json"
    path.write_text(json.dumps({
        "language": "de", "volume": "bad", "difficulty": 999, "screen_shake": 0,
    }), encoding="utf-8")
    monkeypatch.setattr(config, "CONFIG_FILE", path)
    settings = config.ConfigManager()
    assert settings.language == "ru"
    assert settings.volume == 0.5
    assert settings.difficulty == 1
    assert settings.screen_shake is True

    path.write_text(json.dumps({"volume": -4}), encoding="utf-8")
    assert config.ConfigManager().volume == 0
    path.write_text(json.dumps({"volume": 4}), encoding="utf-8")
    assert config.ConfigManager().volume == 1
    path.write_text("[]", encoding="utf-8")
    assert config.ConfigManager().language == "ru"


def test_malformed_highscore_entries_are_normalized(tmp_path, monkeypatch):
    path = tmp_path / "highscores.json"
    path.write_text(json.dumps({
        "0": {},
        "1": None,
        "2": {"best_wave": "bad", "best_kills": -5, "completed": "yes"},
    }), encoding="utf-8")
    monkeypatch.setattr(highscores, "HIGHSCORES_FILE", path)
    scores = highscores.HighscoreManager()
    empty = {"best_wave": 0, "best_kills": 0, "completed": False}
    assert scores.get_score(0) == empty
    assert scores.get_score(1) == empty
    assert scores.get_score(2) == empty
    assert scores.update_score(0, 3, 4)
    assert scores.get_score(0)["best_wave"] == 3
    assert scores.get_score(0)["best_kills"] == 4

    path.write_text("[]", encoding="utf-8")
    scores = highscores.HighscoreManager()
    assert scores.get_score(0) == empty
    assert scores.update_score(0, 1, 1)
