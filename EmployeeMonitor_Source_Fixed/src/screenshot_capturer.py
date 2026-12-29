"""
Screenshot capture module with configurable intervals.
"""

import logging
import threading
import subprocess
import platform
from datetime import datetime
from pathlib import Path
from typing import Callable, Optional

logger = logging.getLogger(__name__)


class ScreenshotCapturer:
    """Handle screenshot capture with intervals and manual triggers."""

    def __init__(
        self,
        on_screenshot: Callable[[Path], None],
        output_dir: Optional[Path] = None
    ):
        """
        Initialize screenshot capturer.

        Args:
            on_screenshot: Callback function when screenshot is taken
            output_dir: Directory to save screenshots
        """
        self.on_screenshot = on_screenshot
        self.output_dir = output_dir or Path.home() / "ActivityMonitor" / "screenshots"
        self.output_dir.mkdir(parents=True, exist_ok=True)

        self.is_running = False
        self.interval = 30
        self.thread: Optional[threading.Thread] = None
        self.stop_event = threading.Event()

    def capture_now(self) -> Optional[Path]:
        """
        Capture a screenshot immediately.

        Returns:
            Path to saved screenshot or None on failure
        """
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:-3]
            filename = f"screenshot_{timestamp}.png"
            filepath = self.output_dir / filename

            # Try multiple methods based on platform
            system = platform.system()

            if system == "Linux":
                # Try scrot first (most reliable on Linux)
                if self._capture_with_scrot(filepath):
                    logger.info(f"Screenshot captured (scrot): {filepath}")
                    self.on_screenshot(filepath)
                    return filepath
                # Fallback to ImageGrab
                elif self._capture_with_imagegrab(filepath):
                    logger.info(f"Screenshot captured (PIL): {filepath}")
                    self.on_screenshot(filepath)
                    return filepath
            else:
                # Windows/macOS: use PIL
                if self._capture_with_imagegrab(filepath):
                    logger.info(f"Screenshot captured: {filepath}")
                    self.on_screenshot(filepath)
                    return filepath

            return None
        except Exception as e:
            logger.debug(f"Screenshot capture failed: {e}")
            return None

    def _capture_with_imagegrab(self, filepath: Path) -> bool:
        """Capture using PIL ImageGrab."""
        try:
            from PIL import ImageGrab
            screenshot = ImageGrab.grab()
            screenshot.save(filepath, "PNG")
            return True
        except Exception:
            return False

    def _capture_with_scrot(self, filepath: Path) -> bool:
        """Capture using scrot command-line tool."""
        try:
            result = subprocess.run(
                ["scrot", str(filepath)],
                capture_output=True,
                timeout=5
            )
            return result.returncode == 0 and filepath.exists()
        except Exception:
            return False

    def start_interval_capture(self, interval_seconds: int = 30) -> None:
        """
        Start capturing screenshots at regular intervals.

        Args:
            interval_seconds: Interval between screenshots in seconds
        """
        if self.is_running:
            logger.warning("Interval capture already running")
            return

        self.interval = interval_seconds
        self.stop_event.clear()
        self.is_running = True

        self.thread = threading.Thread(target=self._capture_loop, daemon=True)
        self.thread.start()
        logger.info(f"Started interval capture every {interval_seconds} seconds")

    def stop_interval_capture(self) -> None:
        """Stop capturing screenshots at intervals."""
        if not self.is_running:
            return

        self.stop_event.set()
        self.is_running = False

        if self.thread:
            self.thread.join(timeout=5)
        logger.info("Stopped interval capture")

    def _capture_loop(self) -> None:
        """Main loop for interval-based capture."""
        while not self.stop_event.is_set():
            try:
                self.capture_now()
                self.stop_event.wait(self.interval)
            except Exception:
                # Silently skip errors
                self.stop_event.wait(1)

    def set_interval(self, interval_seconds: int) -> None:
        """
        Update capture interval.

        Args:
            interval_seconds: New interval in seconds
        """
        self.interval = max(1, interval_seconds)
        logger.info(f"Screenshot interval updated to {self.interval} seconds")

    def __enter__(self):
        """Context manager entry."""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.stop_interval_capture()
