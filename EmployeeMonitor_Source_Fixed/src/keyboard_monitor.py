"""
Keyboard event monitoring module.
Captures keyboard input with explicit consent.
"""

import logging
from typing import Callable, Optional
from pynput import keyboard
from threading import Thread, Event


logger = logging.getLogger(__name__)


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

    def start(self) -> None:
        """Start monitoring keyboard events."""
        if self.is_running:
            logger.warning("Keyboard monitor already running")
            return

        try:
            self.stop_event.clear()
            self.is_running = True

            self.listener = keyboard.Listener(
                on_press=self._on_press,
                on_release=self._on_release
            )
            self.listener.start()
            logger.info("Keyboard monitor started")
        except Exception as e:
            logger.error(f"Failed to start keyboard monitor: {e}")
            self.is_running = False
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
