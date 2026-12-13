# sound.py — Звуковой менеджер: bundled Kenney-пулы + синтез-фолбэк + внешние файлы

import pygame
import math
import os
import array
import logging
import random
import struct
from pathlib import Path

from config import config_manager
from paths import config_dir

SOUNDS_DIR = Path(__file__).resolve().parent / "sounds"
ASSETS_SOUNDS_DIR = Path(__file__).resolve().parent / "assets" / "sounds"
KENNEY_DIGITAL_DIR = ASSETS_SOUNDS_DIR / "kenney_digital-audio" / "Audio"
KENNEY_IMPACT_DIR = ASSETS_SOUNDS_DIR / "kenney_impact-sounds" / "Audio"
logger = logging.getLogger(__name__)

# Миксер: 44100 Гц стерео — нативный формат Kenney-ассетов.
# На 22050 Гц SDL не декодирует 26 стерео-файлов Impact Sounds (get_length() == 0).
MIXER_FREQUENCY = 44100
MIXER_CHANNELS = 2

# Контроль громкости (замерено на Kenney-ассетах, см. README):
#   Digital: peak avg 0.90, RMS avg 0.18 (max RMS 0.35 — zapThreeToneDown)
#   Impact:  peak avg 0.89, RMS avg 0.09 (max RMS 0.20 — impactSoft_medium)
#   Синтез:  peak 0.94–0.99, RMS 0.23–0.36 (gold — самый громкий)
# Пик каждого файла измеряется при загрузке, и при проигрывании на канал
# ставится gain = min(1, TARGET_PEAK * key_gain / peak) — только приглушение,
# без буста тихих файлов. При master volume 0.5 одиночный взрыв даёт пик
# ~0.27, пулемёт ~0.17; даже при master 1.0 пик не превышает 0.6.
TARGET_PEAK = 0.6

# Относительная громкость по ключам: частые звуки тише, редкие — чуть громче.
KEY_GAINS = {
    "machinegun": 0.55, "hit": 0.55, "laser": 0.45, "poison": 0.55,
    "click": 0.6, "error": 0.6, "freeze": 0.65, "tesla": 0.65,
    "place": 0.7, "sell": 0.7, "wave_start": 0.7, "split": 0.7,
    "shield_break": 0.7, "missile": 0.7, "gold": 0.7, "sniper": 0.75,
    "death": 0.8, "upgrade": 0.85, "wave_cleared": 0.85, "cannon": 0.85,
    "explosion": 0.9, "boss": 0.9, "hurt": 0.95, "victory": 0.95,
    "defeat": 0.95, "airstrike": 1.0,
}

# Пулы вариантов Kenney: каждый ключ — список файлов (pack, имя).
# Digital используется полностью (62/62), Impact — 110/130: шаги
# carpet/concrete/grass/snow не подходят (в TD нет ходьбы).
def _digital(*names):
    return [("digital", n) for n in names]

def _impact(*names):
    return [("impact", n) for n in names]

def _impact_range(prefix, count=5):
    return [("impact", f"{prefix}_{i:03d}.ogg") for i in range(count)]

def _digital_range(prefix, count):
    return [("digital", f"{prefix}{i}.ogg") for i in range(1, count + 1)]

SOUND_POOLS = {
    # Башни (8)
    "machinegun": _impact_range("impactGeneric_light") + _impact_range("impactSoft_medium"),
    "sniper": _digital("phaserDown1.ogg", "phaserDown2.ogg", "phaserDown3.ogg")
              + _impact_range("impactMetal_medium"),
    "freeze": _impact_range("impactGlass_light") + _impact_range("impactGlass_medium"),
    "cannon": _impact_range("impactWood_heavy") + _impact_range("impactPlate_heavy"),
    "laser": _digital_range("laser", 9),
    "poison": _impact_range("impactSoft_heavy") + _impact_range("impactTin_medium"),
    "tesla": _digital("zap1.ogg", "zap2.ogg", "zapTwoTone.ogg", "zapTwoTone2.ogg",
                      "zapThreeToneUp.ogg", "zapThreeToneDown.ogg"),
    "missile": _digital_range("phaserUp", 7) + _digital_range("phaseJump", 5),
    # События боя
    "explosion": _impact_range("impactPlate_heavy") + _impact_range("impactMetal_heavy")
                 + _digital_range("spaceTrash", 5),
    "hit": _impact_range("impactGeneric_light") + _impact_range("impactSoft_medium")
           + _impact_range("impactMetal_light") + _impact_range("impactPlate_light"),
    "hurt": _impact_range("impactPunch_heavy") + _impact_range("impactPunch_medium")
            + _digital("lowDown.ogg"),
    "death": _impact_range("impactSoft_heavy") + _impact_range("impactWood_heavy")
             + _impact_range("impactPlate_medium") + _digital_range("spaceTrash", 5),
    "shield_break": _impact_range("impactGlass_medium") + _impact_range("impactGlass_heavy"),
    "split": _digital_range("phaseJump", 5),
    # Способности
    "airstrike": _digital_range("spaceTrash", 5) + _impact_range("impactPlate_heavy"),
    # gold (монета за убийство) остаётся синтезом: у Kenney нет монеты,
    # а powerUp-файлы (0.4–1.2 с) слишком длинные для частых убийств.
    # UI и прогресс
    "click": _digital_range("pepSound", 5) + _impact_range("impactGeneric_light"),
    "place": _impact_range("impactWood_medium") + _impact_range("impactPlank_medium")
             + _impact_range("footstep_wood"),
    "sell": _impact_range("impactMining") + _impact_range("impactTin_medium"),
    "upgrade": _digital("powerUp4.ogg", "powerUp5.ogg", "powerUp6.ogg",
                        "powerUp7.ogg", "powerUp8.ogg", "powerUp9.ogg"),
    "wave_start": _digital("highUp.ogg") + _digital_range("pepSound", 5)
                  + _digital_range("phaseJump", 5),
    "wave_cleared": _digital("powerUp2.ogg", "powerUp4.ogg", "powerUp6.ogg",
                             "powerUp8.ogg", "powerUp10.ogg", "threeTone1.ogg",
                             "threeTone2.ogg") + _impact_range("impactBell_heavy"),
    "victory": _digital("powerUp1.ogg", "powerUp3.ogg", "powerUp7.ogg", "powerUp12.ogg",
                        "threeTone1.ogg", "threeTone2.ogg") + _impact_range("impactBell_heavy"),
    "defeat": _digital("lowDown.ogg", "lowThreeTone.ogg", "zapThreeToneDown.ogg")
              + _digital_range("spaceTrash", 5),
    "error": _digital("lowRandom.ogg", "twoTone1.ogg", "twoTone2.ogg", "highDown.ogg"),
    "boss": _digital("lowThreeTone.ogg", "lowDown.ogg") + _impact_range("impactBell_heavy"),
}

# Все ключи, которые можно переопределить файлом в папке sounds/.
ALL_SOUND_KEYS = list(SOUND_POOLS) + ["gold"]


class SoundManager:
    """Менеджер звуковых эффектов: Kenney-пулы + синтез-фолбэк + внешние wav/mp3/ogg"""

    MAX_CHANNELS = 12
    # Интервалы в реальных мс: скорость симуляции не увеличивает частоту звука.
    # Лазер стреляет каждый кадр, а его файлы ~1 с — троттлим сильнее,
    # иначе каналы забьются гулом.
    REPEAT_INTERVAL_MS = {
        "machinegun": 60, "gold": 100, "laser": 400, "hit": 60,
        "explosion": 120, "airstrike": 250, "tesla": 150, "sniper": 120,
        "cannon": 150, "missile": 200, "freeze": 150, "poison": 150,
        "death": 80, "place": 80, "sell": 80, "upgrade": 150,
        "wave_start": 200, "wave_cleared": 300, "victory": 500,
        "defeat": 500, "error": 150, "boss": 500, "shield_break": 100,
        "split": 150, "hurt": 200,
    }

    def __init__(self):
        self.enabled = False
        self.volume = max(0.0, min(1.0, config_manager.volume))
        self.sounds = {}
        self._pools = {}
        self._last_variant = {}
        self._channel_gains = {}
        self.channels = []
        self._last_played = {}
        self._audio_ready = False

        try:
            pygame.mixer.init(frequency=MIXER_FREQUENCY, size=-16,
                              channels=MIXER_CHANNELS, buffer=512)
            pygame.mixer.set_num_channels(self.MAX_CHANNELS)
            self.channels = [pygame.mixer.Channel(i) for i in range(self.MAX_CHANNELS)]
            self._load_all_sounds()
            self._audio_ready = True
            self.enabled = self.volume > 0
        except Exception as e:
            print(f"Предупреждение: Не удалось инициализировать аудио: {e}")
            self.enabled = False

    def _make_sound(self, duration, waveform_fn):
        """Генерация синтезированного звука (стерео, частота микшера)."""
        sample_rate = MIXER_FREQUENCY
        n_samples = int(sample_rate * duration)
        buf = array.array('h')

        for i in range(n_samples):
            t = i / sample_rate
            val = waveform_fn(t, duration)
            val_int = int(max(-32768, min(32767, val * 32767)))
            buf.append(val_int)
            buf.append(val_int)  # Дублируем в L и R для стерео-микшера.

        return pygame.mixer.Sound(buffer=buf)

    def _measure_peak(self, sound):
        """Пик файла (0..1) или None, если измерить не удалось (моки в тестах)."""
        try:
            raw = sound.get_raw()
            if not isinstance(raw, (bytes, bytearray)) or len(raw) < 2:
                return None
            n = len(raw) // 2
            samples = struct.unpack(f"<{n}h", bytes(raw[: n * 2]))
            return max(abs(v) for v in samples) / 32767 if samples else None
        except Exception:
            return None

    def _gain_for_peak(self, peak, key):
        """Gain приглушения по пику файла (без буста тихих)."""
        key_gain = KEY_GAINS.get(key, 0.75)
        if not peak or peak <= 0:
            return key_gain
        return min(1.0, (TARGET_PEAK * key_gain) / peak)

    def _measure_gain(self, sound, key):
        """Gain приглушения по измеренному пику файла (без буста тихих)."""
        return self._gain_for_peak(self._measure_peak(sound), key)

    def _load_kenney_pool(self, key, entries, cache):
        """Загрузить пул Kenney-файлов для ключа; вернуть список (Sound, gain).

        cache: path -> (Sound, peak) — один файл декодируется один раз,
        даже если входит в несколько пулов (267 записей / 166 уникальных).
        """
        pool = []
        for pack, name in entries:
            base = KENNEY_DIGITAL_DIR if pack == "digital" else KENNEY_IMPACT_DIR
            path = base / name
            if not path.is_file():
                continue  # Пустой пул попадёт в итоговое предупреждение.
            try:
                if path not in cache:
                    sound = pygame.mixer.Sound(str(path))
                    try:
                        if sound.get_length() == 0:
                            cache[path] = None
                            continue
                    except Exception:
                        pass  # Моки в тестах: get_length может вернуть Mock.
                    cache[path] = (sound, self._measure_peak(sound))
                cached = cache[path]
                if cached is None:
                    continue
                sound, peak = cached
                pool.append((sound, self._gain_for_peak(peak, key)))
            except Exception as e:
                print(f"Не удалось загрузить {path}: {e}")
        return pool

    def _load_external_override(self, key):
        """Пользовательский файл из папки sounds/ (имеет приоритет над Kenney)."""
        for ext in [".wav", ".mp3", ".ogg"]:
            file_path = next((str(directory / f"{key}{ext}") for directory in
                              (config_dir() / "sounds", SOUNDS_DIR)
                              if (directory / f"{key}{ext}").is_file()), "")
            if os.path.exists(file_path):
                try:
                    sound = pygame.mixer.Sound(file_path)
                    return (sound, self._measure_gain(sound, key))
                except Exception as e:
                    print(f"Не удалось загрузить {file_path}: {e}")
                    return None
        return None

    def _load_all_sounds(self):
        """Инициализация Kenney-пулов, синтез-фолбэка и внешних файлов."""

        # 1. Синтез (фолбэк, если Kenney-ассеты недоступны; gold — всегда синтез).
        def synth_mg(t, d):
            freq = 600 - t * 3000
            env = (1 - t/d)
            noise = (math.sin(t * 12345.678) * 0.4)
            return (math.sin(2 * math.pi * freq * t) * 0.6 + noise) * env

        def synth_gold(t, d):
            freq = 800 if t < d*0.5 else 1200
            env = math.exp(-(t % (d*0.5)) * 25)
            return math.sin(2 * math.pi * freq * t) * env

        def synth_airstrike(t, d):
            freq = 100 + math.sin(t * 40) * 80
            env = math.exp(-t * 4)
            noise = math.sin(t * 33333.3) * 0.6
            return (math.sin(2 * math.pi * freq * t) * 0.4 + noise) * env

        synth_fallback = {}
        try:
            for key, duration, fn in (("machinegun", 0.06, synth_mg),
                                      ("gold", 0.15, synth_gold),
                                      ("airstrike", 0.60, synth_airstrike)):
                sound = self._make_sound(duration, fn)
                synth_fallback[key] = (sound, self._measure_gain(sound, key))
        except Exception as e:
            print(f"Ошибка при синтезе базовых звуков: {e}")

        # 2. Kenney-пулы + внешние переопределения.
        missing = []
        file_cache = {}
        for key in ALL_SOUND_KEYS:
            external = self._load_external_override(key)
            if external is not None:
                self._pools[key] = [external]
                self.sounds[key] = external[0]
                continue
            if key in SOUND_POOLS:
                pool = self._load_kenney_pool(key, SOUND_POOLS[key], file_cache)
                if pool:
                    self._pools[key] = pool
                    self.sounds[key] = pool[0][0]
                    continue
            if key in synth_fallback:
                self._pools[key] = [synth_fallback[key]]
                self.sounds[key] = synth_fallback[key][0]
                continue
            self._pools[key] = []
            self.sounds[key] = None
            missing.append(key)

        if missing:
            logger.warning("Отсутствуют или не загрузились звуки в %s: %s",
                           ASSETS_SOUNDS_DIR, ", ".join(missing))

    def _pick_variant(self, sound_name):
        """Случайный вариант из пула без мгновенного повтора: (Sound, gain)."""
        pool = self._pools.get(sound_name) or []
        if not pool:
            primary = self.sounds.get(sound_name)
            return (primary, KEY_GAINS.get(sound_name, 0.75)) if primary else (None, 1.0)
        if len(pool) == 1:
            return pool[0]
        idx = random.randrange(len(pool))
        if idx == self._last_variant.get(sound_name):
            idx = (idx + 1) % len(pool)
        self._last_variant[sound_name] = idx
        return pool[idx]

    def _set_channel_gains(self, active):
        # Суммарный gain не превышает master volume даже при совпадении пиков.
        # Каждый канал дополнительно приглушён под свой звук (см. _measure_gain).
        count = max(1, len(active))
        for channel in active:
            channel.set_volume(self.volume * self._channel_gains.get(channel, 1.0) / count)

    def update(self):
        """Пересчитать уровень после завершения коротких эффектов (раз в кадр)."""
        if not self._audio_ready:
            return
        busy = [channel for channel in self.channels if channel.get_busy()]
        for channel in list(self._channel_gains):
            if channel not in busy:
                del self._channel_gains[channel]
        self._set_channel_gains(busy)

    def play(self, sound_name):
        """Ограничить повторы и тихо смешать одновременно звучащие эффекты."""
        snd, snd_gain = self._pick_variant(sound_name)
        if not self.enabled or snd is None:
            return
        now = pygame.time.get_ticks()
        interval = self.REPEAT_INTERVAL_MS.get(sound_name, 40)
        last = self._last_played.get(sound_name)
        if last is not None and now - last < interval:
            return
        active = [channel for channel in self.channels if channel.get_busy()]
        free = next((channel for channel in self.channels if channel not in active), None)
        if free is None:
            return  # Не обрываем существующие звуки и не создаём неограниченный хор.
        try:
            # Приглушаем все каналы ДО старта нового, чтобы не было громкого пика.
            self._channel_gains[free] = snd_gain
            self._set_channel_gains(active + [free])
            free.play(snd)
            self._last_played[sound_name] = now
        except pygame.error:
            self.update()

    def set_volume(self, volume):
        """Master volume применяется один раз, одинаково к синтезу и файлам."""
        self.volume = max(0.0, min(1.0, volume))
        self.enabled = self._audio_ready and self.volume > 0
        self.update()


# Глобальный экземпляр
sound_manager = SoundManager()
