"""
Mouse event monitoring module.
Captures mouse clicks, movement, and scrolling.
"""

import logging
from typing import Callable, Optional
from pynput import mouse
from threading import Event


logger = logging.getLogger(__name__)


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

    def start(self) -> None:
        """Start monitoring mouse events."""
        if self.is_running:
            logger.warning("Mouse monitor already running")
            return

        try:
            self.stop_event.clear()
            self.is_running = True

            self.listener = mouse.Listener(
                on_move=self._on_move if self.track_movement else None,
                on_click=self._on_click if self.track_clicks else None,
                on_scroll=self._on_scroll if self.track_scroll else None
            )
            self.listener.start()
            logger.info("Mouse monitor started")
        except Exception as e:
            logger.error(f"Failed to start mouse monitor: {e}")
            self.is_running = False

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
