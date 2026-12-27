# main.py — Главный файл игры botyaraTD с мультиязычностью и сохранением настроек

import os
import sys

# Self-test должен работать и на машине без дисплея/звукового устройства.
if "--self-test" in sys.argv:
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame
import math
import random
import ctypes

from settings import (
    CELL_SIZE, DIFFICULTY_MODIFIERS, FPS, GAME_HEIGHT, GAME_WIDTH, HIDE_KEY, MAX_WAVES,
    PAUSE_KEY, SPEED_FAST, SPEED_NORMAL, START_GOLD, START_LIVES, TITLE, TOWER_COLORS,
    TOWER_STATS, WINDOW_HEIGHT, WINDOW_WIDTH,
)
from map_data import get_path, get_map, is_buildable, get_level_info
from tower import Tower
from enemy import Enemy
from wave import get_wave
from effects import EffectsManager
from ui import (Sidebar, MainMenu, SettingsMenu, PauseMenu, GameOverScreen, LevelSelectMenu, InWorldTowerMenu)
from sound import sound_manager
from highscores import highscore_manager
from config import config_manager, t


class Game:
    """Основной класс игры"""
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        pygame.display.set_caption(TITLE)
        self.clock = pygame.time.Clock()
        self.running = True

        # Состояния: menu, level_select, settings, playing, paused, game_over
        self.state = "menu"
        self.hidden = False

        # Выбранный уровень (индекс в LEVEL_DATA)
        self.current_level = 0

        # UI Экранные компоненты
        self.main_menu = MainMenu()
        self.level_select_menu = LevelSelectMenu()
        self.settings_menu = SettingsMenu()
        self.pause_menu = PauseMenu()
        self.game_over_screen = GameOverScreen()
        self.sidebar = Sidebar()
        self.in_world_menu = InWorldTowerMenu()

        # Игровые объекты
        self.reset_game()

        # Окно управления (только для Windows)
        self.hwnd = None
        if sys.platform == "win32":
            try:
                self.hwnd = pygame.display.get_wm_info().get("window")
            except Exception:
                pass

    def reset_game(self):
        """Сброс состояния игры под выбранный уровень"""
        self.path = get_path(self.current_level)
        self.game_map = get_map(self.current_level)
        self.level_info = get_level_info(self.current_level)

        self.towers = []
        self.enemies = []
        self.projectiles = []
        self.effects = EffectsManager()

        self.gold = START_GOLD
        self.lives = START_LIVES
        self.wave_num = 0
        self.wave_active = False
        self.wave_queue = []
        self.spawn_timer = 0
        self.game_speed = SPEED_NORMAL
        self._tick_accumulator_ms = 0.0
        self.kills = 0
        self.game_won = False

        # Перезарядка способностей
        self.cd_airstrike = 0
        self.max_cd_airstrike = 45_000  # мс игрового времени
        self.cd_freeze = 0
        self.max_cd_freeze = 30_000
        self.cd_gold = 0
        self.max_cd_gold = 40_000

        self.selected_tower_type = None
        self.selected_placed_tower = None
        self.hover_cell = None

        self.sidebar.selected_tower_type = None
        self.sidebar.selected_placed_tower = None

        self.map_surface = None
        self._render_map_surface()

    def _render_map_surface(self):
        """Пре-рендер фона карты текущего уровня"""
        self.map_surface = pygame.Surface((GAME_WIDTH, GAME_HEIGHT))
        bg_col = self.level_info["bg_color"]
        bg_alt = self.level_info["bg_alt"]
        path_col = self.level_info["path_color"]
        border_col = self.level_info["border_color"]

        self.map_surface.fill(bg_col)
        game_map = self.game_map

        for row in range(len(game_map)):
            for col in range(len(game_map[0])):
                x = col * CELL_SIZE
                y = row * CELL_SIZE
                cell = game_map[row][col]

                if cell == 0:
                    color = bg_col if (row + col) % 2 == 0 else bg_alt
                    pygame.draw.rect(self.map_surface, color, (x, y, CELL_SIZE, CELL_SIZE))

                    rng = random.Random(row * 100 + col + self.current_level * 50)
                    for _ in range(2):
                        gx = x + rng.randint(5, CELL_SIZE - 5)
                        gy = y + rng.randint(5, CELL_SIZE - 5)
                        gl = rng.randint(2, 5)
                        gc = self.level_info.get("detail_color", bg_alt)
                        pygame.draw.line(self.map_surface, gc, (gx, gy), (gx + rng.randint(-2, 2), gy - gl), 1)

                elif cell in (1, 2, 3):
                    pygame.draw.rect(self.map_surface, path_col, (x, y, CELL_SIZE, CELL_SIZE))

                    rng = random.Random(row * 100 + col + 999)
                    for _ in range(4):
                        sx = x + rng.randint(2, CELL_SIZE - 3)
                        sy = y + rng.randint(2, CELL_SIZE - 3)
                        sc = (
                            path_col[0] + rng.randint(-15, 15),
                            path_col[1] + rng.randint(-15, 15),
                            path_col[2] + rng.randint(-15, 15),
                        )
                        sc = tuple(max(0, min(255, c)) for c in sc)
                        pygame.draw.circle(self.map_surface, sc, (sx, sy), rng.randint(1, 2))

                    if row > 0 and game_map[row - 1][col] == 0:
                        pygame.draw.line(self.map_surface, border_col, (x, y), (x + CELL_SIZE, y), 2)
                    if row < len(game_map) - 1 and game_map[row + 1][col] == 0:
                        pygame.draw.line(self.map_surface, border_col, (x, y + CELL_SIZE - 1),
                                         (x + CELL_SIZE, y + CELL_SIZE - 1), 2)
                    if col > 0 and game_map[row][col - 1] == 0:
                        pygame.draw.line(self.map_surface, border_col, (x, y), (x, y + CELL_SIZE), 2)
                    if col < len(game_map[0]) - 1 and game_map[row][col + 1] == 0:
                        pygame.draw.line(self.map_surface, border_col, (x + CELL_SIZE - 1, y),
                                         (x + CELL_SIZE - 1, y + CELL_SIZE), 2)

        if len(self.path) > 1:
            sx, sy = self.path[0]
            pygame.draw.polygon(self.map_surface, (50, 200, 80), [
                (sx - 5, sy - 8), (sx + 8, sy), (sx - 5, sy + 8)
            ])

            ex, ey = self.path[-1]
            pygame.draw.rect(self.map_surface, (200, 50, 50),
                             (ex - 12, ey - 12, 24, 24), border_radius=4)
            pygame.draw.rect(self.map_surface, (255, 80, 80),
                             (ex - 8, ey - 8, 16, 16), border_radius=3)
            pygame.draw.line(self.map_surface, (255, 200, 200), (ex - 5, ey - 5), (ex + 5, ey + 5), 2)
            pygame.draw.line(self.map_surface, (255, 200, 200), (ex + 5, ey - 5), (ex - 5, ey + 5), 2)

        for i in range(0, len(self.path) - 1, 4):
            ax, ay = self.path[i]
            bx, by = self.path[min(i + 1, len(self.path) - 1)]
            angle = math.atan2(by - ay, bx - ax)
            arrow_len = 6
            tip_x = ax + math.cos(angle) * arrow_len
            tip_y = ay + math.sin(angle) * arrow_len
            left_x = ax + math.cos(angle + 2.5) * (arrow_len - 1)
            left_y = ay + math.sin(angle + 2.5) * (arrow_len - 1)
            right_x = ax + math.cos(angle - 2.5) * (arrow_len - 1)
            right_y = ay + math.sin(angle - 2.5) * (arrow_len - 1)
            pygame.draw.polygon(self.map_surface, (160, 130, 90), [
                (int(tip_x), int(tip_y)),
                (int(left_x), int(left_y)),
                (int(right_x), int(right_y)),
            ])

        for col in range(GAME_WIDTH // CELL_SIZE + 1):
            x = col * CELL_SIZE
            pygame.draw.line(self.map_surface, (0, 0, 0, 20), (x, 0), (x, GAME_HEIGHT), 1)
        for row in range(GAME_HEIGHT // CELL_SIZE + 1):
            y = row * CELL_SIZE
            pygame.draw.line(self.map_surface, (0, 0, 0, 20), (0, y), (GAME_WIDTH, y), 1)

    def hide_window(self):
        """Скрыть/показать окно по горячей клавише"""
        if sys.platform == "win32":
            if self.hwnd is None:
                return
            try:
                SW_HIDE = 0
                SW_SHOW = 5
                if not self.hidden:
                    ctypes.windll.user32.ShowWindow(self.hwnd, SW_HIDE)
                    self.hidden = True
                    if self.state == "playing":
                        self.state = "paused"
                else:
                    ctypes.windll.user32.ShowWindow(self.hwnd, SW_SHOW)
                    ctypes.windll.user32.SetForegroundWindow(self.hwnd)
                    self.hidden = False
            except Exception:
                pass
        else:
            try:
                pygame.display.iconify()
                if self.state == "playing":
                    self.state = "paused"
            except Exception:
                pass

    def select_tower_type(self, tower_type):
        """Выбор башни в панели: повторный выбор снимает его.

        Звук выбора — собственный звук башни (как её выстрел), а не общий клик.
        """
        if self.selected_tower_type == tower_type:
            self.selected_tower_type = None
        else:
            self.selected_tower_type = tower_type
            sound_manager.play(tower_type)
        self.selected_placed_tower = None
        self.sidebar.selected_tower_type = self.selected_tower_type
        self.sidebar.selected_placed_tower = None

    def start_wave(self):
        if self.wave_active or self.wave_num >= MAX_WAVES:
            return

        self.wave_num += 1
        self.wave_queue = get_wave(self.wave_num)
        self.wave_active = True
        self.spawn_timer = 0
        sound_manager.play("wave_start")

        modifiers = DIFFICULTY_MODIFIERS[config_manager.difficulty]
        if self.wave_queue:
            original_queue = self.wave_queue
            count = max(3, int(len(original_queue) * modifiers["enemy_count"]))
            self.wave_queue = [original_queue[i % len(original_queue)] for i in range(count)]

    def spawn_enemy(self, enemy_type):
        modifiers = DIFFICULTY_MODIFIERS[config_manager.difficulty]
        wave = int(self.wave_num * modifiers["wave_scale"])
        enemy = Enemy(enemy_type, self.path, wave)
        enemy.hp *= modifiers["hp"]
        enemy.max_hp *= modifiers["hp"]
        enemy.reward = int(enemy.reward * modifiers["reward"])
        self.enemies.append(enemy)
        if enemy_type in ("boss", "mega_boss"):
            sound_manager.play("boss")

    def trigger_ability(self, ability_name):
        # Не даём тратить способности или получать бесплатное золото между волнами.
        if self.state != "playing" or not self.wave_active:
            return

        if ability_name == "airstrike":
            if self.cd_airstrike <= 0 and self.gold >= 100:
                self.gold -= 100
                self.cd_airstrike = self.max_cd_airstrike
                sound_manager.play("airstrike")
                self.effects.add_shake(12.0)
                for pt in self.path[::4]:
                    self.effects.add_airstrike_explosion(pt[0], pt[1])
                for enemy in self.enemies:
                    if enemy.alive:
                        enemy.take_damage(350)
                self.effects.add_floating_text(GAME_WIDTH//2, 100, t("airstrike_used"), (255, 100, 50), 34, 80, icon="airstrike")
            else:
                sound_manager.play("error")

        elif ability_name == "freeze":
            if self.cd_freeze <= 0 and self.gold >= 50:
                self.gold -= 50
                self.cd_freeze = self.max_cd_freeze
                sound_manager.play("freeze")
                for enemy in self.enemies:
                    if enemy.alive:
                        enemy.apply_slow(0.85, 5 * FPS)
                        self.effects.add_freeze_effect(enemy.x, enemy.y)
                self.effects.add_floating_text(GAME_WIDTH//2, 100, t("freeze_used"), (100, 200, 255), 34, 80, icon="freeze")
            else:
                sound_manager.play("error")

        elif ability_name == "gold":
            if self.cd_gold <= 0:
                self.cd_gold = self.max_cd_gold
                self.gold += 150
                sound_manager.play("upgrade")
                self.effects.add_gold_text(GAME_WIDTH//2, 100, 150)
                self.effects.add_floating_text(GAME_WIDTH//2, 130, t("gold_used"), (255, 215, 0), 34, 80, icon="gold")
            else:
                sound_manager.play("error")

    def place_tower(self, col, row, tower_type):
        cost = TOWER_STATS[tower_type]["levels"][0]["cost"]
        if self.gold < cost:
            sound_manager.play("error")
            return False
        if not is_buildable(col, row, self.current_level):
            sound_manager.play("error")
            return False

        for placed_tower in self.towers:
            if placed_tower.col == col and placed_tower.row == row:
                sound_manager.play("error")
                return False

        tower = Tower(col, row, tower_type)
        self.towers.append(tower)
        self.gold -= cost
        sound_manager.play("place")

        self.selected_placed_tower = tower
        self.sidebar.selected_placed_tower = tower
        self.selected_tower_type = None
        self.sidebar.selected_tower_type = None

        px = col * CELL_SIZE + CELL_SIZE // 2
        py = row * CELL_SIZE + CELL_SIZE // 2
        self.effects.add_explosion(px, py, TOWER_COLORS[tower_type], count=10, speed=2, size=3, lifetime=20)
        return True

    def sell_tower(self, tower):
        sell_price = tower.get_sell_price()
        self.gold += sell_price
        sound_manager.play("sell")

        px, py = tower.x, tower.y
        self.effects.add_gold_text(px, py - 20, sell_price)
        self.effects.add_explosion(px, py, (200, 200, 100), count=8, speed=2, size=3, lifetime=20)

        self.towers.remove(tower)
        self.selected_placed_tower = None
        self.sidebar.selected_placed_tower = None

    def upgrade_tower(self, tower):
        cost = tower.get_upgrade_cost()
        if cost is None or self.gold < cost:
            sound_manager.play("error")
            return False

        self.gold -= cost
        tower.upgrade()

        self.effects.add_explosion(tower.x, tower.y, TOWER_COLORS[tower.tower_type],
                                   count=15, speed=3, size=4, lifetime=25)
        self.effects.add_floating_text(tower.x, tower.y - 25, t("tower_upgraded"), (255, 255, 100), 24, 50)
        return True

    def update_game(self, dt_ms):
        """Реальное время кадра -> игровое время; физика идёт фиксированными шагами."""
        if self.state != "playing":
            return
        elapsed_ms = dt_ms * self.game_speed
        if self.wave_active:
            self.cd_airstrike = max(0, self.cd_airstrike - elapsed_ms)
            self.cd_freeze = max(0, self.cd_freeze - elapsed_ms)
            self.cd_gold = max(0, self.cd_gold - elapsed_ms)

        self._tick_accumulator_ms += elapsed_ms
        tick_ms = 1000 / FPS
        while self._tick_accumulator_ms + 1e-9 >= tick_ms:
            self._tick_accumulator_ms = max(0, self._tick_accumulator_ms - tick_ms)
            self._game_tick()
            if self.state != "playing":
                self._tick_accumulator_ms = 0.0
                break

    def _game_tick(self):
        if self.state != "playing":
            return

        if self.wave_active and self.wave_queue:
            self.spawn_timer -= 1
            if self.spawn_timer <= 0:
                enemy_type, delay = self.wave_queue.pop(0)
                self.spawn_enemy(enemy_type)
                self.spawn_timer = delay

        if self.wave_active and not self.wave_queue and not self.enemies:
            self.wave_active = False
            wave_bonus = 15 + self.wave_num * 3
            modifiers = DIFFICULTY_MODIFIERS[config_manager.difficulty]
            wave_bonus = int(wave_bonus * modifiers["wave_bonus"])
            self.gold += wave_bonus
            sound_manager.play("wave_cleared")
            self.effects.add_floating_text(
                GAME_WIDTH // 2, GAME_HEIGHT // 2 - 40,
                t("wave_cleared").format(wave=self.wave_num, bonus=wave_bonus),
                (255, 215, 0), 30, 90
            )

            highscore_manager.update_score(self.current_level, self.wave_num, self.kills, False)

            if self.wave_num >= MAX_WAVES:
                self.game_won = True
                self.state = "game_over"
                sound_manager.play("victory")
                highscore_manager.update_score(self.current_level, self.wave_num, self.kills, True)

        # Победа или поражение завершают этот тик: башни и снаряды не должны
        # продолжать бой после показа итогового экрана.
        if self.state != "playing":
            return

        new_enemies = []
        for enemy in self.enemies:
            enemy.update(self.enemies)

            if not enemy.alive:
                if enemy.reached_end:
                    self.lives -= 1
                    sound_manager.play("hurt")
                    self.effects.add_shake(4.0)
                    self.effects.add_floating_text(
                        enemy.x, enemy.y, t("life_lost"), (255, 50, 50), 26, 60
                    )
                    if self.lives <= 0:
                        self.lives = 0
                        self.state = "game_over"
                        sound_manager.play("defeat")
                        highscore_manager.update_score(self.current_level, self.wave_num, self.kills, False)
                        return
                else:
                    self.gold += enemy.reward
                    self.kills += 1
                    # Мелочь — монетка, крупных — взрыв (иначе два звука на каждое убийство).
                    if enemy.enemy_type in ("tank", "boss", "mega_boss"):
                        sound_manager.play("death")
                    else:
                        sound_manager.play("gold")
                    self.effects.add_gold_text(enemy.x, enemy.y - 15, enemy.reward)
                    self.effects.add_death_explosion(enemy.x, enemy.y, enemy.color)

                    if enemy.can_split and not enemy.has_split:
                        split_enemies = enemy.get_split_enemies()
                        new_enemies.extend(split_enemies)
                        sound_manager.play("split")

        self.enemies = [e for e in self.enemies if e.alive]
        self.enemies.extend(new_enemies)

        for tower in self.towers:
            tower.update(self.enemies, self.projectiles, self.effects)

        for proj in self.projectiles:
            proj.update()

            if not proj.alive and proj.did_hit and proj.target:
                self.effects.add_hit_effect(proj.target.x, proj.target.y, proj.color)
                sound_manager.play("hit")

                if proj.splash_radius > 0:
                    sound_manager.play("explosion")
                    self.effects.add_splash_ring(
                        proj.target.x, proj.target.y, proj.splash_radius, proj.color
                    )
                    for enemy in self.enemies:
                        if enemy is proj.target or not enemy.alive:
                            continue
                        dist = math.hypot(enemy.x - proj.target.x, enemy.y - proj.target.y)
                        if dist <= proj.splash_radius:
                            splash_damage = proj.damage * (1 - dist / proj.splash_radius) * 0.6
                            enemy.take_damage(splash_damage)
                            if proj.slow_amount > 0:
                                enemy.apply_slow(proj.slow_amount, proj.slow_duration)
                            if proj.dot_damage > 0:
                                enemy.apply_poison(proj.dot_damage, proj.dot_duration)

        self.projectiles = [p for p in self.projectiles if p.alive]
        self.effects.update()

    def get_cell_at_mouse(self, mouse_pos):
        mx, my = mouse_pos
        if mx >= GAME_WIDTH:
            return None
        col = mx // CELL_SIZE
        row = my // CELL_SIZE
        if 0 <= col < GAME_WIDTH // CELL_SIZE and 0 <= row < GAME_HEIGHT // CELL_SIZE:
            return col, row
        return None

    def get_tower_at_cell(self, col, row):
        for tower in self.towers:
            if tower.col == col and tower.row == row:
                return tower
        return None

    def handle_game_click(self, mouse_pos, button):
        mx, my = mouse_pos

        if self.selected_placed_tower and button == 1:
            action = self.in_world_menu.check_click(mouse_pos, self.selected_placed_tower, self.gold)
            if action == "upgrade":
                self.upgrade_tower(self.selected_placed_tower)
                return
            elif action == "sell":
                self.sell_tower(self.selected_placed_tower)
                return

        if mx >= GAME_WIDTH:
            if button == 3:
                self.selected_tower_type = None
                self.selected_placed_tower = None
                self.sidebar.selected_tower_type = None
                self.sidebar.selected_placed_tower = None
            if button != 1:
                return

            for btn in self.sidebar.tower_buttons:
                if btn.rect.collidepoint(mouse_pos) and btn.affordable:
                    self.select_tower_type(btn.tower_type)
                    return

            if self.sidebar.ability_airstrike.rect.collidepoint(mouse_pos):
                self.trigger_ability("airstrike")
                return
            if self.sidebar.ability_freeze.rect.collidepoint(mouse_pos):
                self.trigger_ability("freeze")
                return
            if self.sidebar.ability_gold.rect.collidepoint(mouse_pos):
                self.trigger_ability("gold")
                return

            if self.sidebar.start_wave_btn.is_clicked(mouse_pos, True):
                self.start_wave()
                return

            if self.sidebar.speed_btn.is_clicked(mouse_pos, True):
                if self.game_speed == SPEED_NORMAL:
                    self.game_speed = SPEED_FAST
                else:
                    self.game_speed = SPEED_NORMAL
                return

            if (self.sidebar.sell_btn.is_clicked(mouse_pos, True)
                    and self.selected_placed_tower):
                self.sell_tower(self.selected_placed_tower)
                return

            if (self.sidebar.upgrade_btn.is_clicked(mouse_pos, True)
                    and self.selected_placed_tower):
                self.upgrade_tower(self.selected_placed_tower)
                return
            return

        cell = self.get_cell_at_mouse(mouse_pos)
        if cell is None:
            return

        col, row = cell

        if button == 1:
            if self.selected_tower_type:
                if self.place_tower(col, row, self.selected_tower_type):
                    pass
                else:
                    tower = self.get_tower_at_cell(col, row)
                    if tower:
                        self.selected_placed_tower = tower
                        self.selected_tower_type = None
                        self.sidebar.selected_tower_type = None
                        self.sidebar.selected_placed_tower = tower
            else:
                tower = self.get_tower_at_cell(col, row)
                if tower:
                    self.selected_placed_tower = tower
                    self.sidebar.selected_placed_tower = tower
                else:
                    self.selected_placed_tower = None
                    self.sidebar.selected_placed_tower = None

        elif button == 3:
            self.selected_tower_type = None
            self.selected_placed_tower = None
            self.sidebar.selected_tower_type = None
            self.sidebar.selected_placed_tower = None

    def draw_game(self):
        shake_x, shake_y = self.effects.get_shake_offset()
        game_surf = pygame.Surface((GAME_WIDTH, GAME_HEIGHT))

        game_surf.blit(self.map_surface, (0, 0))

        if self.hover_cell and self.selected_tower_type:
            col, row = self.hover_cell
            hx = col * CELL_SIZE
            hy = row * CELL_SIZE
            buildable = is_buildable(col, row, self.current_level) and self.get_tower_at_cell(col, row) is None
            affordable = self.gold >= TOWER_STATS[self.selected_tower_type]["levels"][0]["cost"]

            if buildable and affordable:
                tower_range = TOWER_STATS[self.selected_tower_type]["levels"][0]["range"]
                center_x = hx + CELL_SIZE // 2
                center_y = hy + CELL_SIZE // 2
                range_surf = pygame.Surface((tower_range * 2 + 4, tower_range * 2 + 4), pygame.SRCALPHA)
                pygame.draw.circle(range_surf, (255, 255, 255, 20),
                                 (tower_range + 2, tower_range + 2), tower_range)
                pygame.draw.circle(range_surf, (255, 255, 255, 40),
                                 (tower_range + 2, tower_range + 2), tower_range, 1)
                game_surf.blit(range_surf, (center_x - tower_range - 2, center_y - tower_range - 2))

                preview_color = TOWER_COLORS[self.selected_tower_type]
                s = pygame.Surface((CELL_SIZE, CELL_SIZE), pygame.SRCALPHA)
                pygame.draw.rect(s, (*preview_color, 120), (3, 3, CELL_SIZE - 6, CELL_SIZE - 6), border_radius=5)
                pygame.draw.rect(s, (*preview_color, 200), (3, 3, CELL_SIZE - 6, CELL_SIZE - 6), 2, border_radius=5)
                game_surf.blit(s, (hx, hy))
            else:
                s = pygame.Surface((CELL_SIZE, CELL_SIZE), pygame.SRCALPHA)
                pygame.draw.rect(s, (255, 50, 50, 80), (0, 0, CELL_SIZE, CELL_SIZE))
                pygame.draw.rect(s, (255, 50, 50, 150), (0, 0, CELL_SIZE, CELL_SIZE), 2)
                game_surf.blit(s, (hx, hy))

        for tower in self.towers:
            is_selected = tower is self.selected_placed_tower
            is_hovered = False
            if self.hover_cell and not self.selected_tower_type:
                if tower.col == self.hover_cell[0] and tower.row == self.hover_cell[1]:
                    is_hovered = True
            tower.draw(game_surf, selected=is_selected, hover=is_hovered)

        for enemy in self.enemies:
            enemy.draw(game_surf)

        for proj in self.projectiles:
            proj.draw(game_surf)

        self.effects.draw(game_surf)

        if self.selected_placed_tower:
            self.in_world_menu.draw(game_surf, self.selected_placed_tower, self.gold)

        self.screen.blit(game_surf, (shake_x, shake_y))

        cooldowns = {
            "airstrike": self.cd_airstrike / self.max_cd_airstrike,
            "freeze": self.cd_freeze / self.max_cd_freeze,
            "gold": self.cd_gold / self.max_cd_gold,
        }

        self.sidebar.draw(self.screen, self.gold, self.lives, self.wave_num,
                          self.wave_active, self.selected_placed_tower, self.game_speed, cooldowns)

    def run(self):
        try:
            while self.running:
                dt_ms = self.clock.tick(FPS)
                mouse_pos = pygame.mouse.get_pos()
                mouse_click = False
                mouse_button = 0

                for event in pygame.event.get():
                    if event.type == pygame.QUIT:
                        self.running = False

                    elif event.type == pygame.KEYDOWN:
                        if event.key == HIDE_KEY:
                            self.hide_window()
                            continue

                        if self.state == "menu":
                            pass

                        elif self.state == "level_select":
                            if event.key in (pygame.K_LEFT, pygame.K_a):
                                self.level_select_menu.prev_level()
                            elif event.key in (pygame.K_RIGHT, pygame.K_d):
                                self.level_select_menu.next_level()
                            elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                                if highscore_manager.is_level_unlocked(self.level_select_menu.selected_level):
                                    self.current_level = self.level_select_menu.selected_level
                                    self.reset_game()
                                    self.state = "playing"
                            elif event.key == pygame.K_ESCAPE:
                                self.state = "menu"

                        elif self.state == "settings":
                            if event.key == pygame.K_ESCAPE:
                                self.state = "menu"

                        elif self.state == "playing":
                            if event.key == PAUSE_KEY:
                                self.state = "paused"

                            if event.key == pygame.K_q:
                                self.trigger_ability("airstrike")
                            elif event.key == pygame.K_w:
                                self.trigger_ability("freeze")
                            elif event.key == pygame.K_e:
                                self.trigger_ability("gold")

                            tower_types = list(TOWER_STATS.keys())
                            for i in range(8):
                                if event.key == pygame.K_1 + i and i < len(tower_types):
                                    self.select_tower_type(tower_types[i])

                            if event.key == pygame.K_SPACE:
                                if not self.wave_active:
                                    self.start_wave()

                        elif self.state == "paused":
                            if event.key == PAUSE_KEY:
                                self.state = "playing"

                    elif event.type == pygame.MOUSEBUTTONDOWN:
                        mouse_click = True
                        mouse_button = event.button

                if self.state == "menu":
                    self.main_menu.update(mouse_pos)
                    if mouse_click and mouse_button == 1:
                        if self.main_menu.play_btn.is_clicked(mouse_pos, True):
                            self.state = "level_select"
                        elif self.main_menu.settings_btn.is_clicked(mouse_pos, True):
                            self.state = "settings"
                        elif self.main_menu.quit_btn.is_clicked(mouse_pos, True):
                            self.running = False

                elif self.state == "level_select":
                    self.level_select_menu.update(mouse_pos)
                    if mouse_click and mouse_button == 1:
                        if self.level_select_menu.left_btn.is_clicked(mouse_pos, True):
                            self.level_select_menu.prev_level()
                        elif self.level_select_menu.right_btn.is_clicked(mouse_pos, True):
                            self.level_select_menu.next_level()
                        elif self.level_select_menu.play_btn.is_clicked(mouse_pos, True):
                            if highscore_manager.is_level_unlocked(self.level_select_menu.selected_level):
                                self.current_level = self.level_select_menu.selected_level
                                self.reset_game()
                                self.state = "playing"
                        elif self.level_select_menu.back_btn.is_clicked(mouse_pos, True):
                            self.state = "menu"

                elif self.state == "settings":
                    self.settings_menu.update(mouse_pos)
                    if mouse_click and mouse_button == 1:
                        if self.settings_menu.lang_btn.is_clicked(mouse_pos, True):
                            self.settings_menu.toggle_language()
                        elif self.settings_menu.vol_btn.is_clicked(mouse_pos, True):
                            self.settings_menu.toggle_volume()
                        elif self.settings_menu.diff_btn.is_clicked(mouse_pos, True):
                            self.settings_menu.toggle_difficulty()
                        elif self.settings_menu.shake_btn.is_clicked(mouse_pos, True):
                            self.settings_menu.toggle_screen_shake()
                        elif self.settings_menu.back_btn.is_clicked(mouse_pos, True):
                            self.state = "menu"

                elif self.state == "playing":
                    self.hover_cell = self.get_cell_at_mouse(mouse_pos)
                    self.sidebar.update(mouse_pos, self.gold)
                    if self.selected_placed_tower:
                        self.in_world_menu.update(mouse_pos, self.selected_placed_tower)

                    if mouse_click:
                        self.handle_game_click(mouse_pos, mouse_button)

                    self.update_game(dt_ms)

                elif self.state == "paused":
                    self.pause_menu.update(mouse_pos)
                    if mouse_click and mouse_button == 1:
                        if self.pause_menu.resume_btn.is_clicked(mouse_pos, True):
                            self.state = "playing"
                        elif self.pause_menu.menu_btn.is_clicked(mouse_pos, True):
                            self.state = "menu"

                elif self.state == "game_over":
                    self.game_over_screen.update(mouse_pos)
                    if mouse_click and mouse_button == 1:
                        if self.game_over_screen.menu_btn.is_clicked(mouse_pos, True):
                            self.state = "menu"

                if self.state == "menu":
                    self.main_menu.draw(self.screen)

                elif self.state == "level_select":
                    self.level_select_menu.draw(self.screen)

                elif self.state == "settings":
                    self.settings_menu.draw(self.screen)

                elif self.state == "playing":
                    self.draw_game()

                elif self.state == "paused":
                    self.draw_game()
                    self.pause_menu.draw(self.screen)

                elif self.state == "game_over":
                    self.draw_game()
                    self.game_over_screen.draw(self.screen, self.game_won, self.wave_num, self.kills)

                sound_manager.update()
                pygame.display.flip()

        except KeyboardInterrupt:
            pass  # Ctrl+C — тихий выход без трейсбека
        pygame.quit()
        sys.exit()


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        # Exercise the packaged resources and audio without requiring a real display.
        from fonts import get_font
        from paths import RESOURCE_DIR
        from sound import KENNEY_DIGITAL_DIR, KENNEY_IMPACT_DIR
        pygame.init()
        get_font(20).render("Test Привет 😀", True, (255, 255, 255))
        assert (RESOURCE_DIR / "sounds" / "license.txt").is_file()
        assert (KENNEY_DIGITAL_DIR / "laser1.ogg").is_file()
        assert (KENNEY_IMPACT_DIR / "impactGeneric_light_000.ogg").is_file()
        assert sound_manager.sounds.get("laser") is not None
        assert sound_manager.sounds.get("explosion") is not None
        pygame.quit()
        print("Self-test passed")
    else:
        try:
            game = Game()
            game.run()
        except KeyboardInterrupt:
            pass  # Ctrl+C — тихий выход без трейсбека
            pygame.quit()
