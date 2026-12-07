"""Locations for bundled resources and per-user writable files."""
import os
from pathlib import Path
import shutil
import sys

RESOURCE_DIR = Path(__file__).resolve().parent
# Frozen resources live in PyInstaller's bundle, but old saves were next to the executable.
LEGACY_DIR = Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else RESOURCE_DIR


def config_dir():
    if sys.platform == "win32":
        base = Path(os.environ.get("APPDATA") or Path.home() / "AppData" / "Roaming")
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support"
    else:
        xdg = os.environ.get("XDG_CONFIG_HOME", "")
        base = Path(xdg) if xdg and Path(xdg).is_absolute() else Path.home() / ".config"
    return base / "botyaraTD"


def migrate_legacy_file(destination):
    """Copy an old installation's save once, without deleting or overwriting it."""
    destination = Path(destination)
    legacy = LEGACY_DIR / destination.name
    if destination.exists() or not legacy.is_file() or legacy == destination:
        return
    try:
        destination.parent.mkdir(parents=True, exist_ok=True)
        # Exclusive creation avoids overwriting another process's newer save.
        with legacy.open("rb") as src, destination.open("xb") as dst:
            shutil.copyfileobj(src, dst)
    except FileExistsError:
        pass
    except OSError as exc:
        print(f"Could not migrate {legacy}: {exc}")
