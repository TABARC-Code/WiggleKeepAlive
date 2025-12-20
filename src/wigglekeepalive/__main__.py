"""
WiggleKeepAlive (Windows tray app)
Author: TABARC-Code
Plugin URI: https://github.com/TABARC-Code/

This is a tray app that keeps Windows awake. Use responsibly. Developed during a moment where they started monitoring pc activity. Some mamagers are dicks...

It does two tiny nudges:
- Mouse wiggle: +1px and back, so you don’t slowly mirsate to the edge of the screen.
- NumLock tap: press NumLock, then restore it to its prior state, so you don’t end up typing passwords like a panicked raccoon.

It also does the boring operational bits people pretend they’ll do “later”:
- Config persistence in %APPDATA%\WiggleKeepAlive\config.json
- Auto-start on login using Task Scheduler (no registry hacks)
- Global pause hotkey (Ctrl+Alt+P by default)
- Only-when-idle mode using GetLastInputInfo

Dependency bootstrap:
If pystray/pillow/keyboard aren’t installed, it will run pip and install them.
Yes, that modifies the environment. That’s the point.
If you want a clean system, pre-install requirements and disable the bootstrap.

Hotkey reality:
The `keyboard` module may require running as Administrator on some Windows setups.
If the hotkey doesn’t work, the tray menu still works, because I refuse to let a hotkey hook be the single point of failure.

"""

from __future__ import annotations

import ctypes
import json
import os
import subprocess
import sys
import threading
import time
from dataclasses import dataclass
from pathlib import Path


def ensure_dependencies() -> None:
    required = ["pystray", "pillow", "keyboard"]

    missing: list[str] = []
    for pkg in required:
        try:
            __import__(pkg)
        except Exception:
            missing.append(pkg)

    if not missing:
        return

    cmd = [sys.executable, "-m", "pip", "install", *missing]

    try:
        subprocess.check_call(cmd)
    except Exception as e:
        raise RuntimeError(
            "Dependency install failed.\n"
            f"Missing: {missing}\n"
            f"Command: {' '.join(cmd)}\n"
            f"Error: {e}\n"
            "Fix: run manually:\n"
            "  python -m pip install pystray pillow keyboard\n"
        )

    for pkg in missing:
        __import__(pkg)


ensure_dependencies()

import pystray
from PIL import Image, ImageDraw
import keyboard


def config_path() -> Path:
    base = Path(os.environ.get("APPDATA", str(Path.home())))
    return base / "WiggleKeepAlive" / "config.json"


def load_config(defaults: dict) -> dict:
    p = config_path()
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            merged = defaults.copy()
            merged.update(data)
            return merged
    except Exception:
        pass
    return defaults.copy()


def save_config(data: dict) -> None:
    p = config_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data, indent=2, sort_keys=True), encoding="utf-8")


TASK_NAME = "WiggleKeepAlive"


def is_startup_enabled() -> bool:
    try:
        subprocess.check_output(["schtasks", "/Query", "/TN", TASK_NAME], stderr=subprocess.STDOUT, text=True)
        return True
    except Exception:
        return False


def enable_startup() -> None:
    if not getattr(sys, "frozen", False):
        raise RuntimeError(
            "Startup toggle requires the built EXE.\n"
            "Build with PyInstaller --onefile, run the EXE, then toggle startup from the tray.\n"
        )

    exe = sys.executable

    cmd = [
        "schtasks", "/Create",
        "/TN", TASK_NAME,
        "/TR", f'"{exe}"',
        "/SC", "ONLOGON",
        "/RL", "LIMITED",
        "/F",
    ]

    subprocess.check_call(" ".join(cmd), shell=True)


def disable_startup() -> None:
    subprocess.check_call(["schtasks", "/Delete", "/TN", TASK_NAME, "/F"])


class LASTINPUTINFO(ctypes.Structure):
    _fields_ = [("cbSize", ctypes.c_uint), ("dwTime", ctypes.c_uint)]


def get_idle_seconds() -> float:
    lii = LASTINPUTINFO()
    lii.cbSize = ctypes.sizeof(LASTINPUTINFO)

    ok = ctypes.windll.user32.GetLastInputInfo(ctypes.byref(lii))
    if not ok:
        return 0.0

    tick_count = ctypes.windll.kernel32.GetTickCount()
    elapsed_ms = tick_count - lii.dwTime
    return max(0.0, elapsed_ms / 1000.0)


user32 = ctypes.windll.user32

VK_NUMLOCK = 0x90
KEYEVENTF_EXTENDEDKEY = 0x0001
KEYEVENTF_KEYUP = 0x0002


def _keybd_press(vk: int) -> None:
    user32.keybd_event(vk, 0x45, KEYEVENTF_EXTENDEDKEY, 0)
    user32.keybd_event(vk, 0x45, KEYEVENTF_EXTENDEDKEY | KEYEVENTF_KEYUP, 0)


def _get_numlock_state() -> bool:
    return bool(user32.GetKeyState(VK_NUMLOCK) & 1)


def nudge_numlock_without_changing_state() -> None:
    before = _get_numlock_state()
    _keybd_press(VK_NUMLOCK)
    time.sleep(0.05)
    after = _get_numlock_state()

    if after != before:
        _keybd_press(VK_NUMLOCK)


def wiggle_mouse() -> None:
    pt = ctypes.wintypes.POINT()
    user32.GetCursorPos(ctypes.byref(pt))
    user32.SetCursorPos(pt.x + 1, pt.y)
    time.sleep(0.02)
    user32.SetCursorPos(pt.x, pt.y)


@dataclass
class Settings:
    interval_seconds: int = 30
    idle_only: bool = False
    idle_threshold_seconds: int = 60
    hotkey: str = "ctrl+alt+p"


class WiggleKeepAlive:
    def __init__(self) -> None:
        defaults = {
            "interval_seconds": 30,
            "idle_only": False,
            "idle_threshold_seconds": 60,
            "hotkey": "ctrl+alt+p",
        }

        cfg = load_config(defaults)

        self.settings = Settings(
            interval_seconds=int(cfg.get("interval_seconds", defaults["interval_seconds"])),
            idle_only=bool(cfg.get("idle_only", defaults["idle_only"])),
            idle_threshold_seconds=int(cfg.get("idle_threshold_seconds", defaults["idle_threshold_seconds"])),
            hotkey=str(cfg.get("hotkey", defaults["hotkey"])),
        )

        self._paused = False
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._loop, daemon=True)

        self.icon = pystray.Icon(
            "WiggleKeepAlive",
            icon=self._make_icon(paused=self._paused),
            title="WiggleKeepAlive",
            menu=pystray.Menu(
                pystray.MenuItem(self._menu_label_pause, self.toggle_pause, default=True),
                pystray.MenuItem("Run now", self.run_now),
                pystray.Menu.SEPARATOR,
                pystray.MenuItem(lambda _: f"Only when idle: {'ON' if self.settings.idle_only else 'OFF'}", self.toggle_idle_only),
                pystray.MenuItem(lambda _: f"Idle threshold: {self.settings.idle_threshold_seconds}s", self.cycle_idle_threshold),
                pystray.MenuItem(lambda _: f"Interval: {self.settings.interval_seconds}s", self.cycle_interval),
                pystray.Menu.SEPARATOR,
                pystray.MenuItem(lambda _: f"Run on startup: {'ON' if is_startup_enabled() else 'OFF'}", self.toggle_startup),
                pystray.Menu.SEPARATOR,
                pystray.MenuItem("Exit", self.exit_app),
            ),
        )

    def persist_settings(self) -> None:
        save_config(
            {
                "interval_seconds": self.settings.interval_seconds,
                "idle_only": self.settings.idle_only,
                "idle_threshold_seconds": self.settings.idle_threshold_seconds,
                "hotkey": self.settings.hotkey,
            }
        )

    def _make_icon(self, paused: bool) -> Image.Image:
        img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)

        d.ellipse((6, 6, 58, 58), fill=(30, 30, 30, 255), outline=(220, 220, 220, 255), width=2)

        if paused:
            d.rounded_rectangle((22, 20, 28, 46), radius=2, fill=(220, 220, 220, 255))
            d.rounded_rectangle((36, 20, 42, 46), radius=2, fill=(220, 220, 220, 255))
        else:
            d.polygon(
                [(28, 18), (40, 18), (34, 34), (44, 34), (26, 50), (32, 34), (22, 34)],
                fill=(220, 220, 220, 255),
            )

        return img

    def _menu_label_pause(self, _) -> str:
        return "Resume" if self._paused else "Pause"

    def _refresh_icon(self) -> None:
        self.icon.icon = self._make_icon(paused=self._paused)
        self.icon.title = f"WiggleKeepAlive ({'Paused' if self._paused else 'Running'})"
        self.icon.update_menu()

    def start(self) -> None:
        self._thread.start()

        try:
            keyboard.add_hotkey(self.settings.hotkey, self.toggle_pause)
        except Exception:
            pass

        self.icon.run()

    def _loop(self) -> None:
        while not self._stop.is_set():
            if not self._paused:
                if self.settings.idle_only:
                    if get_idle_seconds() >= self.settings.idle_threshold_seconds:
                        self._do_activity()
                else:
                    self._do_activity()

            chunks = 10
            for _ in range(chunks):
                if self._stop.is_set():
                    break
                time.sleep(self.settings.interval_seconds / chunks)

    def _do_activity(self) -> None:
        try:
            wiggle_mouse()
        except Exception:
            pass

        try:
            nudge_numlock_without_changing_state()
        except Exception:
            pass

    def toggle_pause(self, *_):
        self._paused = not self._paused
        self._refresh_icon()

    def run_now(self, *_):
        self._do_activity()

    def toggle_idle_only(self, *_):
        self.settings.idle_only = not self.settings.idle_only
        self.persist_settings()
        self._refresh_icon()

    def cycle_idle_threshold(self, *_):
        steps = [30, 60, 120, 300]
        cur = self.settings.idle_threshold_seconds
        self.settings.idle_threshold_seconds = steps[(steps.index(cur) + 1) % len(steps)] if cur in steps else 60
        self.persist_settings()
        self._refresh_icon()

    def cycle_interval(self, *_):
        steps = [15, 30, 60, 120]
        cur = self.settings.interval_seconds
        self.settings.interval_seconds = steps[(steps.index(cur) + 1) % len(steps)] if cur in steps else 30
        self.persist_settings()
        self._refresh_icon()

    def toggle_startup(self, *_):
        try:
            if is_startup_enabled():
                disable_startup()
            else:
                enable_startup()
        except Exception:
            pass

        self._refresh_icon()

    def exit_app(self, *_):
        self._stop.set()
        try:
            keyboard.clear_all_hotkeys()
        except Exception:
            pass
        self.icon.stop()


def main() -> None:
    WiggleKeepAlive().start()


if __name__ == "__main__":
    main()
