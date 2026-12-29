"""
Mouse event monitoring module.
Captures mouse clicks, movement, and scrolling.

On Linux/Wayland sessions, pynput's X11-XRecord backend cannot see real
global input (GNOME/Mutter blocks cross-client XRecord event delivery for
privacy reasons). In that case we fall back to reading /dev/input directly
via evdev. On X11, Windows and macOS, pynput is used exactly as before -
that path is untouched.
"""

import logging
import os
import select
import sys
from pathlib import Path
from typing import Callable, Optional
from pynput import mouse
from threading import Event, Thread


logger = logging.getLogger(__name__)


def _is_wayland_linux() -> bool:
    return sys.platform.startswith("linux") and os.environ.get("XDG_SESSION_TYPE", "").lower() == "wayland"


class MouseMonitor:
    """Monitor mouse events."""

    def __init__(
        self,
        on_mouse_event: Callable[[int, int, str, str], None],
        track_movement: bool = True,
        track_clicks: bool = True,
        track_scroll: bool = True
    ):
        """
        Initialize mouse monitor.

        Args:
            on_mouse_event: Callback function (x, y, button, event_type)
            track_movement: Whether to track mouse movement
            track_clicks: Whether to track mouse clicks
            track_scroll: Whether to track mouse scrolling
        """
        self.on_mouse_event = on_mouse_event
        self.track_movement = track_movement
        self.track_clicks = track_clicks
        self.track_scroll = track_scroll
        self.listener: Optional[mouse.Listener] = None
        self.is_running = False
        self.stop_event = Event()

        self._use_evdev = _is_wayland_linux()
        self._evdev_devices = []
        self._evdev_thread: Optional[Thread] = None
        self._pos_x = 0
        self._pos_y = 0

    def start(self) -> None:
        """Start monitoring mouse events."""
        if self.is_running:
            logger.warning("Mouse monitor already running")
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

            self.listener = mouse.Listener(
                on_move=self._on_move if self.track_movement else None,
                on_click=self._on_click if self.track_clicks else None,
                on_scroll=self._on_scroll if self.track_scroll else None
            )
            self.listener.start()
            self.listener.wait()
            logger.info("Mouse monitor started (pynput)")
        except Exception as e:
            logger.error(f"Failed to start mouse monitor: {e}")
            self.is_running = False

    def _start_evdev(self) -> None:
        """Wayland fallback: read raw mouse events from /dev/input."""
        try:
            from evdev import InputDevice, ecodes
        except ImportError:
            logger.warning("evdev not installed on Wayland session - mouse capture disabled. "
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
        logger.info(f"Mouse monitor started (evdev, {len(devices)} devices)")

    def _evdev_loop(self) -> None:
        from evdev import categorize, ecodes

        BUTTON_NAMES = {
            "BTN_LEFT": "left", "BTN_MOUSE": "left",
            "BTN_RIGHT": "right", "BTN_MIDDLE": "middle",
        }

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

                        if event.type == ecodes.EV_REL and event.code in (ecodes.REL_WHEEL, ecodes.REL_HWHEEL):
                            if not self.track_scroll:
                                continue
                            direction = "up" if event.value > 0 else "down"
                            self.on_mouse_event(self._pos_x, self._pos_y, f"scroll_{direction}", "scrolled")

                        elif event.type == ecodes.EV_REL and self.track_movement:
                            if event.code == ecodes.REL_X:
                                self._pos_x += event.value
                            elif event.code == ecodes.REL_Y:
                                self._pos_y += event.value
                            else:
                                continue
                            self.on_mouse_event(self._pos_x, self._pos_y, "none", "moved")

                        elif event.type == ecodes.EV_KEY:
                            key_event = categorize(event)
                            keycode = key_event.keycode
                            keycode_str = keycode[0] if isinstance(keycode, (list, tuple)) else keycode

                            if "BTN" not in keycode_str or not self.track_clicks:
                                continue

                            button_name = BUTTON_NAMES.get(keycode_str, keycode_str.replace("BTN_", "").lower())
                            if key_event.keystate == key_event.key_down:
                                self.on_mouse_event(self._pos_x, self._pos_y, button_name, "pressed")
                            elif key_event.keystate == key_event.key_up:
                                self.on_mouse_event(self._pos_x, self._pos_y, button_name, "released")
                except (OSError, BlockingIOError):
                    continue
                except Exception as e:
                    logger.debug(f"evdev mouse read error: {e}")

    def stop(self) -> None:
        """Stop monitoring mouse events."""
        if not self.is_running:
            return

        try:
            self.stop_event.set()
            if self.listener:
                self.listener.stop()
            self.is_running = False
            logger.info("Mouse monitor stopped")
        except Exception as e:
            logger.error(f"Failed to stop mouse monitor: {e}")

    def _on_move(self, x: int, y: int) -> None:
        """Handle mouse movement."""
        try:
            if self.stop_event.is_set():
                return

            self.on_mouse_event(x, y, "none", "moved")
        except Exception as e:
            logger.error(f"Error in move handler: {e}")

    def _on_click(self, x: int, y: int, button: mouse.Button, pressed: bool) -> None:
        """Handle mouse click."""
        try:
            if self.stop_event.is_set():
                return

            button_name = button.name
            event_type = "pressed" if pressed else "released"
            self.on_mouse_event(x, y, button_name, event_type)
        except Exception as e:
            logger.error(f"Error in click handler: {e}")

    def _on_scroll(self, x: int, y: int, dx: int, dy: int) -> None:
        """Handle mouse scroll."""
        try:
            if self.stop_event.is_set():
                return

            direction = "up" if dy > 0 else "down" if dy < 0 else "left" if dx > 0 else "right"
            button = f"scroll_{direction}"
            self.on_mouse_event(x, y, button, "scrolled")
        except Exception as e:
            logger.error(f"Error in scroll handler: {e}")

    def __enter__(self):
        """Context manager entry."""
        self.start()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.stop()
