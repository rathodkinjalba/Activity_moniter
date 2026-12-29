"""
Screenshot capture module with configurable intervals.
"""

import logging
import os
import re
import threading
import subprocess
import platform
import time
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

            system = platform.system()
            is_wayland = os.environ.get("XDG_SESSION_TYPE", "").lower() == "wayland"

            if system == "Linux" and is_wayland:
                # X11 tools (scrot/ImageGrab) only see a blank root window under
                # Wayland, so go straight to the portal-based capture.
                if self._capture_with_portal(filepath) and self._is_valid_screenshot(filepath):
                    logger.info(f"Screenshot captured (portal): {filepath}")
                    self.on_screenshot(filepath)
                    return filepath
                logger.warning(
                    "Screenshot capture failed or was blank on Wayland session "
                    "(portal may need one-time user approval, or switch to an "
                    "Xorg session for fully silent capture)"
                )
                filepath.unlink(missing_ok=True)
                return None

            if system == "Linux":
                # Try scrot first (most reliable on X11)
                if self._capture_with_scrot(filepath) and self._is_valid_screenshot(filepath):
                    logger.info(f"Screenshot captured (scrot): {filepath}")
                    self.on_screenshot(filepath)
                    return filepath
                filepath.unlink(missing_ok=True)

                # Fallback to ImageGrab
                if self._capture_with_imagegrab(filepath) and self._is_valid_screenshot(filepath):
                    logger.info(f"Screenshot captured (PIL): {filepath}")
                    self.on_screenshot(filepath)
                    return filepath
                filepath.unlink(missing_ok=True)

                # Last resort fallback to portal (covers mixed/unknown session types)
                if self._capture_with_portal(filepath) and self._is_valid_screenshot(filepath):
                    logger.info(f"Screenshot captured (portal): {filepath}")
                    self.on_screenshot(filepath)
                    return filepath
                filepath.unlink(missing_ok=True)
                logger.warning("All screenshot methods failed or produced a blank image")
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

    @staticmethod
    def _is_valid_screenshot(filepath: Path) -> bool:
        """Check the captured image actually has content (not a blank/black frame)."""
        try:
            from PIL import Image
            if not filepath.exists():
                return False
            with Image.open(filepath) as img:
                img = img.convert("RGB")
                colors = img.getcolors(maxcolors=2)
                # getcolors returns None if there are MORE than maxcolors distinct
                # colors, i.e. a real screenshot. A single-color result means a
                # blank/black (or solid) frame - almost certainly a failed capture.
                return colors is None or len(colors) > 1
        except Exception:
            return False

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

    def _capture_with_portal(self, filepath: Path) -> bool:
        """Capture using the xdg-desktop-portal Screenshot interface (Wayland-safe).

        Note: depending on the desktop's portal implementation, this may prompt
        the user for one-time approval. There is no code-level way to make a
        fully silent, unattended screenshot under Wayland - that restriction is
        enforced by the compositor for privacy/security reasons.
        """
        try:
            call = subprocess.run(
                [
                    "gdbus", "call", "--session",
                    "--dest", "org.freedesktop.portal.Desktop",
                    "--object-path", "/org/freedesktop/portal/desktop",
                    "--method", "org.freedesktop.portal.Screenshot.Screenshot",
                    "", "{}"
                ],
                capture_output=True, text=True, timeout=5
            )
            match = re.search(r"objectpath '([^']+)'", call.stdout)
            if call.returncode != 0 or not match:
                return False
            request_path = match.group(1)

            import select

            monitor = subprocess.Popen(
                ["gdbus", "monitor", "--session",
                 "--dest", "org.freedesktop.portal.Desktop"],
                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True
            )

            uri = None
            deadline = time.time() + 6
            try:
                while time.time() < deadline:
                    if self.stop_event.is_set():
                        break  # Stop Monitoring was clicked - abandon the wait
                    remaining = min(0.5, deadline - time.time())
                    ready, _, _ = select.select([monitor.stdout], [], [], remaining)
                    if not ready:
                        continue  # keep polling stop_event until deadline
                    line = monitor.stdout.readline()
                    if not line:
                        break
                    if request_path in line and "Response" in line:
                        uri_match = re.search(r"'uri': <'([^']+)'>", line)
                        if uri_match:
                            uri = uri_match.group(1)
                        break
            finally:
                monitor.terminate()
                try:
                    monitor.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    monitor.kill()

            if not uri:
                return False

            src_path = uri.replace("file://", "")
            if not Path(src_path).exists():
                return False

            import shutil
            shutil.copy(src_path, filepath)
            return filepath.exists()
        except Exception as e:
            logger.debug(f"Portal screenshot failed: {e}")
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
        """Stop capturing screenshots at intervals.

        Signals the background thread to stop and returns immediately -
        does NOT block/join, since this is routinely called from the GUI's
        main thread and a capture may be mid-flight (e.g. waiting on the
        Wayland screenshot portal). The capture thread is a daemon thread,
        so it will wind down on its own in the background.
        """
        if not self.is_running:
            return

        self.stop_event.set()
        self.is_running = False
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
