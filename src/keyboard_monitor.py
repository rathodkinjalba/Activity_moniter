"""
Keyboard event monitoring module.
Captures keyboard input with explicit consent.

On Linux/Wayland sessions, pynput's X11-XRecord backend cannot see real
global input (GNOME/Mutter blocks cross-client XRecord event delivery for
privacy reasons), even though it starts without error and can still see
synthetic same-process events. In that case we fall back to reading
/dev/input directly via evdev, which works at the kernel level and is
unaffected by the Wayland restriction. On X11, Windows and macOS, pynput
is used exactly as before - this path is untouched.
"""

import logging
import os
import select
import sys
import threading
from pathlib import Path
from typing import Callable, Optional
from pynput import keyboard
from threading import Thread, Event


logger = logging.getLogger(__name__)


def _is_wayland_linux() -> bool:
    return sys.platform.startswith("linux") and os.environ.get("XDG_SESSION_TYPE", "").lower() == "wayland"


class KeyboardMonitor:
    """Monitor keyboard events with user consent."""

    def __init__(self, on_key_event: Callable[[str, str], None]):
        """
        Initialize keyboard monitor.

        Args:
            on_key_event: Callback function (key: str, event_type: str) -> None
        """
        self.on_key_event = on_key_event
        self.listener: Optional[keyboard.Listener] = None
        self.is_running = False
        self.stop_event = Event()

        self._use_evdev = _is_wayland_linux()
        self._evdev_devices = []
        self._evdev_thread: Optional[Thread] = None

    def start(self) -> None:
        """Start monitoring keyboard events."""
        if self.is_running:
            logger.warning("Keyboard monitor already running")
            return

        if self._use_evdev:
            self._start_evdev()
        else:
            self._start_pynput()

    def _start_pynput(self) -> None:
        """Original pynput-based capture (X11, Windows, macOS). Unchanged."""
        try:
            self.stop_event.clear()
            self.is_running = True

            self.listener = keyboard.Listener(
                on_press=self._on_press,
                on_release=self._on_release
            )
            self.listener.start()
            self.listener.wait()
            logger.info("Keyboard monitor started (pynput)")
        except Exception as e:
            logger.error(f"Failed to start keyboard monitor: {e}")
            self.is_running = False

    def _start_evdev(self) -> None:
        """Wayland fallback: read raw key events from /dev/input."""
        try:
            from evdev import InputDevice, ecodes
        except ImportError:
            logger.warning("evdev not installed on Wayland session - keyboard capture disabled. "
                            "Run: pip install evdev")
            return

        devices = []
        for device_file in sorted(Path("/dev/input").glob("event*")):
            try:
                devices.append(InputDevice(str(device_file)))
            except (PermissionError, OSError):
                continue

        if not devices:
            logger.error("No readable /dev/input devices - check 'input' group membership")
            return

        self._evdev_devices = devices
        self.stop_event.clear()
        self.is_running = True

        self._evdev_thread = Thread(target=self._evdev_loop, daemon=True)
        self._evdev_thread.start()
        logger.info(f"Keyboard monitor started (evdev, {len(devices)} devices)")

    def _evdev_loop(self) -> None:
        from evdev import categorize, ecodes

        while not self.stop_event.is_set():
            try:
                readable, _, _ = select.select(self._evdev_devices, [], [], 0.5)
            except (OSError, ValueError):
                break

            for device in readable:
                if self.stop_event.is_set():
                    break
                try:
                    for event in device.read():
                        if self.stop_event.is_set():
                            break
                        if event.type != ecodes.EV_KEY:
                            continue

                        key_event = categorize(event)
                        keycode = key_event.keycode
                        keycode_str = keycode[0] if isinstance(keycode, (list, tuple)) else keycode

                        if "BTN" in keycode_str:
                            continue  # mouse button, not ours

                        if key_event.keystate == key_event.key_down:
                            self.on_key_event(self._format_evdev_key(keycode_str), "pressed")
                        elif key_event.keystate == key_event.key_up:
                            self.on_key_event(self._format_evdev_key(keycode_str), "released")
                        # keystate == key_hold (repeat) is intentionally ignored,
                        # to match pynput's press/release-only semantics.
                except (OSError, BlockingIOError):
                    continue
                except Exception as e:
                    logger.debug(f"evdev keyboard read error: {e}")

    @staticmethod
    def _format_evdev_key(keycode_str: str) -> str:
        """Make evdev's KEY_XXX names look like pynput's format where easy."""
        name = keycode_str.replace("KEY_", "")
        special = {
            "SPACE": "SPACE", "TAB": "TAB", "ENTER": "ENTER",
            "LEFTCTRL": "ctrl_l", "RIGHTCTRL": "ctrl_r",
            "LEFTSHIFT": "shift_l", "RIGHTSHIFT": "shift_r",
            "LEFTALT": "alt_l", "RIGHTALT": "alt_r",
            "BACKSPACE": "backspace", "ESC": "esc",
        }
        if name in special:
            return special[name]
        if len(name) == 1:
            return name.lower()
        return name.lower()

    def stop(self) -> None:
        """Stop monitoring keyboard events."""
        if not self.is_running:
            return

        try:
            self.stop_event.set()
            if self.listener:
                self.listener.stop()
            self.is_running = False
            logger.info("Keyboard monitor stopped")
        except Exception as e:
            logger.error(f"Failed to stop keyboard monitor: {e}")

    def _on_press(self, key: keyboard.Key) -> None:
        """Handle key press event."""
        try:
            if self.stop_event.is_set():
                return

            key_str = self._format_key(key)
            self.on_key_event(key_str, "pressed")
        except Exception as e:
            logger.error(f"Error in key press handler: {e}")

    def _on_release(self, key: keyboard.Key) -> None:
        """Handle key release event."""
        try:
            if self.stop_event.is_set():
                return

            key_str = self._format_key(key)
            self.on_key_event(key_str, "released")

            if key == keyboard.Key.esc:
                return False
        except Exception as e:
            logger.error(f"Error in key release handler: {e}")

    @staticmethod
    def _format_key(key: keyboard.Key) -> str:
        """Format key for logging."""
        try:
            if isinstance(key, keyboard.Key):
                return key.name
            elif isinstance(key, keyboard.KeyCode):
                char = key.char
                if char is None:
                    return f"VK_{key.vk}" if key.vk is not None else "UNKNOWN"
                elif char == ' ':
                    return "SPACE"
                elif char == '\t':
                    return "TAB"
                elif char == '\n':
                    return "ENTER"
                else:
                    return char
            else:
                return str(key)
        except Exception:
            return "UNKNOWN"

    def __enter__(self):
        """Context manager entry."""
        self.start()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.stop()
