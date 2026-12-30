"""
Screenshot capture module with configurable intervals.
"""

import logging
import os
import threading
import subprocess
import platform
import time
import uuid
from datetime import datetime
from pathlib import Path
from typing import Callable, Optional

logger = logging.getLogger(__name__)

PORTAL_PATH = "/org/freedesktop/portal/desktop"
PORTAL_BUS = "org.freedesktop.portal.Desktop"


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

        # Persistent Wayland ScreenCast session (ask once, reuse for every
        # interval until Stop Monitoring is clicked - and reused across app
        # restarts too, via the saved restore_token).
        self._screencast_session_handle: Optional[str] = None
        self._screencast_node_id: Optional[str] = None
        self._screencast_lock = threading.Lock()
        self._restore_token_path = Path.home() / ".config" / "activity_monitor" / "screencast_token"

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
                # The one-shot Screenshot portal, called over a correctly
                # kept-alive D-Bus connection, reliably works without any
                # repeat prompting on this desktop - try it first since it's
                # fast (well under 1s) and avoids the slower ScreenCast setup.
                if self._capture_with_portal(filepath) and self._is_valid_screenshot(filepath):
                    logger.info(f"Screenshot captured (portal): {filepath}")
                    self.on_screenshot(filepath)
                    return filepath
                filepath.unlink(missing_ok=True)

                # Fallback: persistent ScreenCast session (asks once via a
                # one-time popup, then reused for every later interval).
                if self._capture_with_screencast(filepath) and self._is_valid_screenshot(filepath):
                    logger.info(f"Screenshot captured (screencast): {filepath}")
                    self.on_screenshot(filepath)
                    return filepath
                filepath.unlink(missing_ok=True)

                logger.warning(
                    "Screenshot capture failed or was blank on Wayland session "
                    "(permission popup may need to be approved, or switch to an "
                    "Xorg session for fully silent capture)"
                )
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

    # -- Portal/ScreenCast helpers -------------------------------------------
    #
    # IMPORTANT: all D-Bus calls to the portal MUST be made over the SAME,
    # kept-alive connection that then waits for the Request.Response signal.
    # A one-shot CLI call (e.g. `gdbus call ...`) disconnects from the bus the
    # instant it gets its synchronous reply (just the request object path) -
    # xdg-desktop-portal notices the caller vanished and immediately cancels
    # the request, so the async Response signal never gets sent to anyone,
    # even a separate `gdbus monitor` process. That was the real root cause
    # of every earlier "no response"/timeout seen here - not a race condition
    # in signal subscription timing.

    def _open_portal_connection(self):
        try:
            from jeepney.io.blocking import open_dbus_connection
            return open_dbus_connection(bus="SESSION")
        except Exception as e:
            logger.debug(f"Could not open D-Bus session connection: {e}")
            return None

    def _portal_request(self, conn, interface: str, method: str,
                         signature: str, body: tuple, response_timeout: float) -> Optional[dict]:
        """Call a portal method that returns a request handle, then wait (on
        the SAME connection) for its Request.Response signal. Returns the
        results dict on success (response_code == 0), or None on
        failure/denial/timeout/Stop-Monitoring."""
        from jeepney import DBusAddress, new_method_call, MatchRule

        addr = DBusAddress(PORTAL_PATH, bus_name=PORTAL_BUS, interface=interface)
        msg = new_method_call(addr, method, signature, body)

        try:
            reply = conn.send_and_get_reply(msg, timeout=5)
        except Exception as e:
            logger.debug(f"{method} call failed: {e}")
            return None

        request_path = reply.body[0]
        rule = MatchRule(type="signal", interface="org.freedesktop.portal.Request",
                          member="Response", path=request_path)

        with conn.filter(rule) as queue:
            deadline = time.time() + response_timeout
            while time.time() < deadline:
                if self.stop_event.is_set():
                    return None
                remaining = max(0.1, min(1.0, deadline - time.time()))
                try:
                    resp = conn.recv_until_filtered(queue, timeout=remaining)
                except TimeoutError:
                    continue
                code, results = resp.body
                if code != 0:
                    logger.warning(f"{method}: permission denied or cancelled")
                    return None
                return results
        return None  # timed out - most likely nobody answered the prompt yet

    def _capture_with_portal(self, filepath: Path) -> bool:
        """One-shot capture via org.freedesktop.portal.Screenshot (Wayland-safe).

        Prompts the user for approval every time it's called. There is no
        code-level way to make this fully silent and unattended under
        Wayland - that restriction is enforced by the compositor itself for
        privacy/security reasons.
        """
        conn = self._open_portal_connection()
        if conn is None:
            return False
        try:
            results = self._portal_request(
                conn, "org.freedesktop.portal.Screenshot", "Screenshot",
                "sa{sv}", ("", {}), response_timeout=10
            )
            if not results or "uri" not in results:
                return False

            uri = results["uri"][1]
            src_path = uri.replace("file://", "")
            if not Path(src_path).exists():
                return False

            import shutil
            shutil.copy(src_path, filepath)
            return filepath.exists()
        except Exception as e:
            logger.debug(f"Portal screenshot failed: {e}")
            return False
        finally:
            conn.close()

    def _ensure_screencast_session(self) -> bool:
        """Create (or reuse) a persistent ScreenCast session.

        The permission dialog is shown AT MOST once per restore_token - once
        approved, the token is cached to disk and reused on every future
        SelectSources call (even across app restarts), so the user is never
        asked again unless they revoke it from system Settings.
        """
        with self._screencast_lock:
            if self._screencast_node_id:
                return True  # already have a live, authorized stream

            conn = self._open_portal_connection()
            if conn is None:
                return False

            try:
                # 1. CreateSession - a session_handle_token is required by
                # this portal's D-Bus signature, an empty options dict errors.
                handle_token = f"am_{uuid.uuid4().hex[:12]}"
                results = self._portal_request(
                    conn, "org.freedesktop.portal.ScreenCast", "CreateSession",
                    "a{sv}", ({"session_handle_token": ("s", handle_token)},),
                    response_timeout=5
                )
                if not results or "session_handle" not in results:
                    return False
                session_handle = results["session_handle"][1]

                # 2. SelectSources - persist_mode=2 means "persist until revoked".
                # This is the step that shows the one-time permission dialog -
                # give it much longer since a human needs to click Allow/Share.
                select_options = {
                    "types": ("u", 1),           # 1 = MONITOR
                    "multiple": ("b", False),
                    "cursor_mode": ("u", 2),      # 2 = embedded cursor
                    "persist_mode": ("u", 2),     # 2 = persist until revoked
                }
                if self._restore_token_path.exists():
                    select_options["restore_token"] = ("s", self._restore_token_path.read_text().strip())

                results = self._portal_request(
                    conn, "org.freedesktop.portal.ScreenCast", "SelectSources",
                    "oa{sv}", (session_handle, select_options),
                    response_timeout=60
                )
                if results is None:
                    logger.warning(
                        "ScreenCast permission dialog was not approved within 60s "
                        "(or never appeared) - the first screenshot of a monitoring "
                        "session needs the user to approve a one-time screen-share popup"
                    )
                    return False

                if "restore_token" in results:
                    self._restore_token_path.parent.mkdir(parents=True, exist_ok=True)
                    self._restore_token_path.write_text(results["restore_token"][1])

                # 3. Start
                results = self._portal_request(
                    conn, "org.freedesktop.portal.ScreenCast", "Start",
                    "os", (session_handle, ""), response_timeout=10
                )
                if not results or "streams" not in results:
                    return False

                # streams is an array of (uint32 node_id, a{sv} stream_props)
                node_id = results["streams"][1][0][0]

                self._screencast_session_handle = session_handle
                self._screencast_node_id = str(node_id)
                logger.info("ScreenCast session authorized - will be reused for every interval")
                return True
            except Exception as e:
                logger.debug(f"ScreenCast session setup failed: {e}")
                return False
            finally:
                conn.close()

    def _capture_with_screencast(self, filepath: Path) -> bool:
        """Grab a single frame from the already-authorized ScreenCast stream."""
        if not self._ensure_screencast_session():
            return False
        try:
            result = subprocess.run(
                [
                    "gst-launch-1.0", "-q",
                    "pipewiresrc", f"path={self._screencast_node_id}", "num-buffers=1",
                    "!", "videoconvert", "!", "pngenc", "!",
                    "filesink", f"location={filepath}"
                ],
                capture_output=True, timeout=8
            )
            return result.returncode == 0 and filepath.exists()
        except Exception as e:
            logger.debug(f"ScreenCast frame grab failed: {e}")
            return False

    def _close_screencast_session(self) -> None:
        """Best-effort, non-blocking release of the live ScreenCast session
        (does NOT delete the cached restore_token - that stays so the next
        monitoring session doesn't need to re-prompt)."""
        handle = self._screencast_session_handle
        self._screencast_session_handle = None
        self._screencast_node_id = None
        if not handle:
            return
        try:
            from jeepney import DBusAddress, new_method_call
            from jeepney.io.blocking import open_dbus_connection

            conn = open_dbus_connection(bus="SESSION")
            try:
                addr = DBusAddress(handle, bus_name=PORTAL_BUS,
                                    interface="org.freedesktop.portal.Session")
                conn.send_and_get_reply(new_method_call(addr, "Close"), timeout=2)
            finally:
                conn.close()
        except Exception:
            pass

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
        self._close_screencast_session()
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
