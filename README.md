# 🏰 botyaraTD

> **A juicy, feature-packed Tower Defense built with Pygame.** 8 levels, 8 tower types, 10 enemy types, super abilities, and enough particles to make your GPU sweat.

A complete tower defense game with a campaign, upgradeable towers, super abilities, progressive waves, and a slick UI — all in pure Pygame, no external engine.

---

## ✨ Features

### 🎯 Campaign — 8 Unique Levels
Each level has its own hand-crafted map, palette, and atmosphere:

| # | Level | Difficulty | Vibe |
|---|-------|-----------|------|
| 1 | 🌿 Green Meadow | Easy | Cozy valley — perfect for learning |
| 2 | 🏜️ Sand Canyon | Normal | Spiral desert paths, long walks |
| 3 | ❄️ Ice Peak | Hard | Frozen pass, freeze towers shine |
| 4 | 🌃 Neon City | Expert | Cyberpunk grid, fast attackers |
| 5 | 🌋 Volcano of Death | Apocalypse | Lava citadel, boss rushes |
| 6 | Misty Marsh | Hard | Wide marsh loops and islands for crossfire |
| 7 | Crystal Maze | Expert | A spiral leading to a central base |
| 8 | Orbital Port | Apocalypse | Long vertical docks and narrow turns |

Levels unlock progressively — complete one to unlock the next. Beat all 8 to win the campaign. Existing five-level saves keep their progress;
completing Volcano of Death unlocks Misty Marsh.

### 🗼 8 Tower Types × 3 Upgrade Levels
Every tower has three tiers, and each tier changes its **damage, fire rate, range, and special effects**:

- 🔫 **Machine Gun** — fast, cheap, reliable
- 🎯 **Sniper** — long range, massive single-target damage
- ❄️ **Freeze** — slows enemies in a radius
- 💣 **Cannon** — splash damage AOE
- 🔴 **Laser** — continuous beam, melts single targets
- ☠️ **Poison** — damage-over-time, stacks
- ⚡ **Tesla** — chain lightning, hits up to 5 enemies
- 🚀 **Missile** — homing projectiles with splash

Towers **recoil** when firing, have unique vector graphics, and show level stars.

### 💥 Super Abilities
Three cooldown-based abilities with bright vector icons:

| Key | Ability | Cost | Cooldown | Effect |
|-----|---------|------|----------|--------|
| `Q` | 💣 Airstrike | 100g | 45s | Massive damage along the whole path + screen shake |
| `W` | ❄️ Cryo Freeze | 50g | 30s | Slows all enemies on screen for 5 seconds |
| `E` | 💰 Gold Rush | free | 40s | +150 gold instantly |

Cooldowns are measured in **game-time seconds** and advance only during an active
wave. Abilities cannot be used between waves or while paused. At ×3 speed,
45 game-time seconds take 15 real seconds. Pause freezes the simulation, including
poison and cooldowns. Simulation steps are independent of rendering frame time.

### 👾 10 Enemy Types
Each with unique behavior:

- 🟢 **Soldier** — basic grunt
- 🟡 **Runner** — fast, fragile
- 🔴 **Tank** — high HP, slow
- 💗 **Medic** — heals nearby enemies
- 🔵 **Shieldbearer** — has a regenerating shield
- 🟠 **Swarm** — tiny, spawns in huge groups
- 👻 **Ghost** — periodically becomes invisible, dodges attacks
- 🟠 **Splitter** — splits into smaller swarm units on death
- 🟣 **Boss** — massive HP, huge reward
- 🔴 **Mega Boss** — the final nightmare

### 🌊 25 Waves with Progressive Difficulty
Hand-tuned wave compositions — from a gentle tutorial opener to a final wave with 40+ enemies including two Mega Bosses. Mini-bosses appear at waves 5, 10, 15, 20, and 25.

### 🎮 5 Difficulty Levels
Chosen in settings:
- **Easy** — more gold, fewer enemies
- **Normal** — balanced
- **Hard** — less gold, stronger enemies
- **Expert** — larger waves, tougher enemies, lower income
- **Apocalypse** — double-size waves and the strongest enemies, minimal income

All five presets live in `DIFFICULTY_MODIFIERS` in `settings.py`:

| Preset | Wave size | Wave scaling | Enemy HP | Kill reward | Wave bonus |
|--------|-----------|--------------|----------|-------------|------------|
| Easy | ×0.75 | ×1.0 | ×0.8 | ×1.3 | ×1.5 |
| Normal | ×1.0 | ×1.0 | ×1.0 | ×1.0 | ×1.0 |
| Hard | ×1.25 | ×1.3 | ×1.2 | ×0.8 | ×0.7 |
| Expert | ×1.5 | ×1.5 | ×1.5 | ×0.7 | ×0.6 |
| Apocalypse | ×2.0 | ×1.8 | ×2.0 | ×0.6 | ×0.5 |

Wave scaling multiplies the wave number before the existing HP growth formula;
the enemy HP multiplier is applied afterward. Counts and gold rewards round down
(waves contain at least three enemies). Easy/Normal/Hard keep their previous balance.

### 🎨 Juicy Visual Effects
All in `effects.py`, easy to tweak:

- 💥 **Particle explosions** on enemy death (color-matched to enemy)
- 🌊 **Shockwave rings** for AOE damage
- 💬 **Floating damage numbers** and gold popups
- ⚡ **Lightning bolts** for Tesla tower (procedurally jittered)
- 🔫 **Laser beams** with glow
- 📳 **Screen shake** for explosions, airstrikes, and enemy leaks — can be disabled
  in Settings (saved between launches); particles and explosions stay visible.
- ✨ **Pulsing UI elements**, tower recoil, muzzle flashes

### 🔊 Hybrid Sound System
- **Bundled Kenney packs** (`assets/sounds/`): Digital Audio (61 of 62 files)
  and Impact Sounds (110 of 130 files — footsteps for carpet/concrete/grass/snow
  are unused, since TD has no walking). Every tower and event plays a random
  variant from its pool, so shots don't sound identical. Selecting a tower in
  the sidebar (click or keys 1–8) plays that tower's own sound, and upgrading
  always uses one of `powerUp4–9`
- **Procedurally synthesized** fallback for the gold pickup (Kenney has no coin
  sound, and `powerUp` files are too long for frequent kills) and as a safety
  net if the bundled assets are missing
- **External audio support** — drop `.wav` / `.mp3` / `.ogg` files into the user configuration `sounds/` folder (or the bundled `sounds/` folder) with names like `sniper.wav`, `explosion.mp3`, `victory.ogg` and they'll override the bundled pool for that key
- Mixer runs at **44100 Hz stereo** (Kenney's native format): at 22050 Hz SDL
  fails to decode 26 stereo Impact files (`get_length() == 0`, silent)
- **Volume is measured, not guessed**: Kenney peaks average ~0.89–0.90 (near
  full scale), so each file's peak is measured at load and attenuated to a
  `TARGET_PEAK` of 0.6 (no boosting of quiet files). At the default 50% master
  volume a single explosion peaks at ~0.30, a machine-gun shot at ~0.17; even
  at 100% the peak never exceeds 0.6. Frequent sounds (machine gun, hit, laser)
  are additionally quieter via per-key gains
- Volume control in settings (0–100% in 25% steps), restored at startup and applied
  once to both generated and external effects
- Up to twelve concurrent effects, with automatic attenuation: active channels
  share the master-volume budget rather than all playing at full volume
- Repeated effects are rate-limited in **real milliseconds**, not simulation
  ticks (machine gun: 60 ms; gold: 100 ms; laser: 400 ms — its files are ~1 s
  long). At ×3 this prevents rapid-fire sound
  pileups; excess sounds are skipped without interrupting already playing ones.
- Missing or unreadable sounds are listed in one startup warning; the
  game stays playable with those effects silent.

### 🌍 Bilingual (RU / EN)
RU/EN interface translations, switchable in settings and saved to `config.json`,
including wave-clear, upgrade, life-loss, and ability popups. Ability labels and
popups use vector icons instead of `[BOMB]` / `[ICE]` / `[GOLD]` prefixes.

Noto Sans and monochrome Noto Emoji are bundled in `assets/fonts/`, with licenses
and source links. Cyrillic and the game's emoji render offline on all platforms;
no system-font installation is required. Emoji use the surrounding text color.

### 💾 Persistent Progress
- `config.json` — language, volume, difficulty, screen-shake toggle
- `highscores.json` — best wave, best kills, completion status per level
- Level unlocking tied to completion

### 🖥️ Extra Conveniences
- 🏆 **Star ratings** per level (1–3 stars based on progress)
- 🎬 **Animated main menu** with drifting particles
- 🔒 **Lock screen** for unplayed levels
- 🎥 **In-world tower menu** — click any placed tower to upgrade or sell
- ⏩ **Game speed toggle** (×1 / ×3)
- ⌨️ **Full keyboard support** — 1-8 for towers, Q/W/E abilities, ESC pause;
  Ctrl+C quits cleanly from a terminal with no traceback
- 🪟 **F9 hides window** (Windows via `ctypes`, Linux via `pygame.iconify`)
- 🖱️ **Right-click to deselect** towers

---

## 🚀 Quick Start

```bash
# 1. Clone
git clone https://github.com/dimasbotyara/botyaraTD.git
cd botyaraTD

# 2. (Optional) Virtual environment
python -m venv .venv
source .venv/bin/activate    # Linux/macOS
# .venv\Scripts\activate     # Windows

# 3. Install dependencies
pip install -r requirements.txt

# 4. Run
python main.py
```

Or use the launch scripts — `run.sh` (Linux/macOS), `run.bat` (Windows CMD), or `run.ps1` (PowerShell).

**Requires:** Python 3.9+ and `pygame >= 2.1`.

---

## 🎮 Controls

| Input | Action |
|-------|--------|
| **Click** on map | Place tower / select tower |
| **Right-click** | Deselect tower |
| **`1`–`8`** | Select tower type |
| **`Q` / `W` / `E`** | Trigger abilities (airstrike / freeze / gold) |
| **`Space`** | Start next wave |
| **`ESC`** | Pause / back |
| **`F9`** | Hide / show window |
| **Click placed tower** | Open upgrade / sell menu |
| **Sidebar buttons** | Everything above, plus speed toggle |

---

## 📁 Project Structure

```
botyaraTD/
├── main.py              # 🎯 Game class, main loop, state machine
├── settings.py          # Constants, tower/enemy stats, colors, balance
├── map_data.py          # 8 hand-crafted levels, path auto-generation
├── tower.py             # Tower classes, targeting, shooting, recoil
├── enemy.py             # Enemy classes, status effects, special behaviors
├── projectile.py        # Bullets, missiles, sniper shots, splash logic
├── wave.py              # Wave compositions (25 waves, hand-tuned)
├── effects.py           # Particles, shockwaves, beams, screen shake
├── ui.py                # All menus, sidebar, level select, in-world menus
├── fonts.py             # Cached text fonts with emoji fallback
├── assets/fonts/        # Offline Noto fonts, licenses, and source links
├── assets/sounds/       # Bundled Kenney Digital Audio + Impact Sounds (CC0)
├── tests/               # Headless regression tests
├── icons.py             # Vector icons (bomb, ice, gold, trophy, lock, star)
├── sound.py             # Kenney pools + procedural fallback + external sounds
├── config.py            # Settings persistence (RU/EN translations)
├── highscores.py        # Progress & record persistence
├── run.sh / .bat / .ps1 # Convenience launch scripts
├── sounds/              # Drop your own .wav/.mp3/.ogg here
└── requirements.txt
```

---

## 🔧 Customization

Everything balance-related lives in **`settings.py`**:

```python
START_GOLD = 250          # Starting money
START_LIVES = 25          # Starting HP
MAX_WAVES = 25            # Waves per game
SELL_RATIO = 0.6          # Refund percentage

TOWER_STATS = { ... }     # Damage, range, cost, special effects per level
ENEMY_STATS = { ... }     # HP, speed, reward, special traits
DIFFICULTY_MODIFIERS = { ... }  # All five difficulty presets
```

Wave compositions live in **`wave.py`** — edit `get_wave(n)` to change any wave.

Levels live in **`map_data.py`** — edit the `grid` arrays or add a new `LEVEL_DATA` entry.

Custom sounds: drop a file named after the tower/event into the user configuration `sounds/` folder. Files there take precedence over the bundled Kenney pool for that key. No code changes needed. See `sounds/license.txt` and the `License.txt` files in `assets/sounds/` for licensing of bundled assets.

---

## 🧪 Checks

```bash
pip install -r requirements-dev.txt
python -m pytest -q
python -m pyflakes *.py tests
```

Tests use SDL's dummy video/audio drivers, so no display or speakers are needed.
They cover all five difficulties, frame-time-independent updates, poison at ×1
and ×3, cooldown gating, RU/EN popups, vector icons, offline fonts, and sound
warnings, persisted screen-shake settings, sound limiting, new-map path validity,
and campaign-save compatibility. Tests do not write player settings or progress
outside temporary test directories.

---

## 🛠️ Tech Stack

- 🐍 **Python 3.9+**
- 🎮 **Pygame** — rendering, input, sound
- 📦 **array** — procedural audio buffer generation
- 🔢 **Pure Python** — no numpy, no external game engine

---

## 📜 License

MIT — see [LICENSE](LICENSE) for details.

---

## 👤 Author

**dimasbotyara** — [@dimasbotyara](https://github.com/dimasbotyara)

Made with 🔥 and too many `pygame.draw.circle` calls.

---

<div align="center">

**If you had fun, drop a ⭐**

</div>

## User data and releases

Settings and progress are stored in `botyaraTD/config.json` and
`botyaraTD/highscores.json` under `%APPDATA%` on Windows,
`~/Library/Application Support` on macOS, or `$XDG_CONFIG_HOME` (default
`~/.config`) on Linux. On first use, existing files next to the source or
executable are copied to this directory if the destination does not exist;
the originals are left untouched. If old saves were created from another
working directory, copy them manually to the configuration directory.
Optional user sounds go in its `sounds` subdirectory. Most effects are
procedurally generated or optional; no external audio files are required.

The tag workflow runs tests and builds standalone archives for Windows, Linux and
macOS. After merging, create and push a version tag such as `v1.0.0` on the
desired commit; GitHub Actions publishes a release only after all builds and
packaged smoke tests succeed. Every push to a pull request runs the same build
matrix (without publishing) so breakage shows up before release.

| Archive | Platform | How to run |
|---------|----------|------------|
| `botyaraTD-windows.zip` | Windows 10/11, x64 | Extract and run `botyaraTD\botyaraTD.exe` |
| `botyaraTD-linux.zip` | Linux, x64 | Extract and run `botyaraTD/botyaraTD` |
| `botyaraTD-macos-x64.zip` | macOS, Intel and Apple Silicon | Extract and open `botyaraTD.app` |

Windows and Linux archives contain the bundled fonts, licenses and sounds
directory; run the executable inside the extracted folder and keep the entire
folder together. The macOS archive ships a `.app` bundle that is self-contained:
drag it to `/Applications` if you like. It is built for Intel (`x86_64`) and runs
on Apple Silicon through Rosetta 2, so Macs without it will offer to install
Rosetta on first launch. The bundle is signed ad-hoc (not notarized), so the
first launch needs **right-click → Open** (or *System Settings → Privacy &
Security → Open Anyway*) instead of a double-click; after that macOS remembers
the choice. The tag version is written into the bundle's `Info.plist` as
`CFBundleShortVersionString`.

Notes on the macOS CI job: `macos-15-intel` is GitHub's last hosted x86_64 macOS
runner image (announced to be available until August 2027), so that matrix entry
needs revisiting around then. Python dependencies for development and release
builds are in `requirements-dev.txt` and `requirements-build.txt` respectively.
