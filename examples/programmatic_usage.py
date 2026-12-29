#!/usr/bin/env python3
"""
Programmatic Usage Examples

Demonstrates how to use Activity Monitor as a library in your own applications.
"""

import sys
import os
import json

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.keyboard_monitor import KeyboardMonitor
from src.mouse_monitor import MouseMonitor
from src.screenshot_capturer import ScreenshotCapturer
from src.file_manager import FileManager
from src.platform_detector import detect_platform, is_admin


# ============================================================================
# Example 1: Creating a Custom Activity Logger
# ============================================================================

class ActivityLogger:
    """Custom logger that aggregates activities from multiple sources."""

    def __init__(self, name: str = "session"):
        self.name = name
        self.file_manager = FileManager()
        self.activity_count = {
            "keyboard": 0,
            "mouse": 0,
            "screenshots": 0
        }

    def start(self):
        """Start monitoring all activities."""
        self.keyboard = KeyboardMonitor(self._on_keyboard)
        self.mouse = MouseMonitor(self._on_mouse)
        self.screenshots = ScreenshotCapturer(
            self._on_screenshot,
            self.file_manager.screenshots_dir
        )

        self.keyboard.start()
        self.mouse.start()
        self.screenshots.start_interval_capture(60)  # Every 60 seconds

    def stop(self):
        """Stop all monitoring."""
        self.keyboard.stop()
        self.mouse.stop()
        self.screenshots.stop_interval_capture()

    def _on_keyboard(self, key: str, event_type: str):
        self.activity_count["keyboard"] += 1
        self.file_manager.save_keyboard_event(key, event_type)

    def _on_mouse(self, x: int, y: int, button: str, event_type: str):
        self.activity_count["mouse"] += 1
        self.file_manager.save_mouse_event(x, y, button, event_type)

    def _on_screenshot(self, path):
        self.activity_count["screenshots"] += 1

    def get_report(self) -> dict:
        """Get activity report."""
        summary = self.file_manager.get_log_summary()
        summary.update(self.activity_count)
        return summary

    def export_all(self):
        """Export all logs."""
        return {
            "keyboard_json": self.file_manager.export_to_json("keyboard"),
            "keyboard_csv": self.file_manager.export_to_csv("keyboard"),
            "mouse_json": self.file_manager.export_to_json("mouse"),
            "mouse_csv": self.file_manager.export_to_csv("mouse"),
        }


# ============================================================================
# Example 2: Activity Analytics
# ============================================================================

class ActivityAnalytics:
    """Analyze captured activity data."""

    def __init__(self, file_manager: FileManager):
        self.file_manager = file_manager

    def get_keyboard_stats(self):
        """Analyze keyboard activity."""
        logs = self.file_manager._read_logs("keyboard")

        stats = {
            "total_events": len(logs),
            "unique_keys": set(),
            "press_count": 0,
            "release_count": 0,
        }

        for log in logs:
            stats["unique_keys"].add(log.get("key", "unknown"))
            if log.get("event") == "pressed":
                stats["press_count"] += 1
            elif log.get("event") == "released":
                stats["release_count"] += 1

        stats["unique_keys"] = len(stats["unique_keys"])
        return stats

    def get_mouse_stats(self):
        """Analyze mouse activity."""
        logs = self.file_manager._read_logs("mouse")

        stats = {
            "total_events": len(logs),
            "clicks": 0,
            "movements": 0,
            "scrolls": 0,
        }

        for log in logs:
            event = log.get("event", "")
            if "pressed" in event or "released" in event:
                stats["clicks"] += 1
            elif event == "moved":
                stats["movements"] += 1
            elif event == "scrolled":
                stats["scrolls"] += 1

        return stats

    def get_summary_report(self) -> str:
        """Generate summary report."""
        kb_stats = self.get_keyboard_stats()
        mouse_stats = self.get_mouse_stats()

        report = f"""
Activity Analysis Report
{'=' * 60}

Keyboard Activity:
  Total Events: {kb_stats['total_events']}
  Unique Keys: {kb_stats['unique_keys']}
  Presses: {kb_stats['press_count']}
  Releases: {kb_stats['release_count']}

Mouse Activity:
  Total Events: {mouse_stats['total_events']}
  Clicks: {mouse_stats['clicks']}
  Movements: {mouse_stats['movements']}
  Scrolls: {mouse_stats['scrolls']}

{'=' * 60}
        """.strip()

        return report


# ============================================================================
# Example 3: Automated Testing Helper
# ============================================================================

class TestActivityRecorder:
    """Record user activity during automated testing."""

    def __init__(self, test_name: str):
        self.test_name = test_name
        self.file_manager = FileManager()
        self.events = []
        self.start_time = None

    def __enter__(self):
        """Context manager entry."""
        import time
        self.start_time = time.time()

        self.keyboard = KeyboardMonitor(self._on_event)
        self.mouse = MouseMonitor(self._on_event_mouse)

        self.keyboard.start()
        self.mouse.start()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.keyboard.stop()
        self.mouse.stop()
        self._save_test_report(exc_type)

    def _on_event(self, key: str, event_type: str):
        self.events.append({
            "type": "keyboard",
            "key": key,
            "event": event_type,
        })

    def _on_event_mouse(self, x: int, y: int, button: str, event_type: str):
        self.events.append({
            "type": "mouse",
            "button": button,
            "position": {"x": x, "y": y},
            "event": event_type,
        })

    def _save_test_report(self, exception):
        """Save test activity report."""
        import time
        from pathlib import Path

        report = {
            "test_name": self.test_name,
            "duration": time.time() - self.start_time if self.start_time else 0,
            "passed": exception is None,
            "exception": str(exception) if exception else None,
            "events": self.events,
            "summary": {
                "keyboard_events": sum(1 for e in self.events if e["type"] == "keyboard"),
                "mouse_events": sum(1 for e in self.events if e["type"] == "mouse"),
            }
        }

        # Save report
        report_file = self.file_manager.exports_dir / f"test_{self.test_name}.json"
        with open(report_file, "w") as f:
            json.dump(report, f, indent=2)

        return report_file


# ============================================================================
# Example 4: Session-based Monitoring
# ============================================================================

class MonitoringSession:
    """Manage a monitoring session with lifecycle hooks."""

    def __init__(self, session_id: str, callbacks: dict = None):
        self.session_id = session_id
        self.file_manager = FileManager()
        self.is_active = False
        self.callbacks = callbacks or {}

    def start(self):
        """Start monitoring session."""
        platform_info = detect_platform()
        print(f"Starting monitoring session: {self.session_id}")
        print(f"Platform: {platform_info.system} {platform_info.release}")
        print(f"Admin: {is_admin()}")

        if "on_start" in self.callbacks:
            self.callbacks["on_start"](self)

        self.is_active = True
        return self

    def stop(self):
        """Stop monitoring session."""
        print(f"Stopping monitoring session: {self.session_id}")

        if "on_stop" in self.callbacks:
            self.callbacks["on_stop"](self)

        self.is_active = False

    def get_status(self) -> dict:
        """Get current session status."""
        return {
            "session_id": self.session_id,
            "is_active": self.is_active,
            "data_directory": str(self.file_manager.base_path),
            "platform": detect_platform().system,
        }


# ============================================================================
# Usage Examples
# ============================================================================

def demo_activity_logger():
    """Demo: ActivityLogger usage."""
    print("Demo: Custom Activity Logger")
    print("-" * 60)

    logger = ActivityLogger("demo_session")
    logger.start()

    print("Monitoring active... interact with your system (10 seconds)")
    import time
    time.sleep(10)

    logger.stop()

    report = logger.get_report()
    print(f"\nActivity Report:")
    print(f"  Keyboard events: {report['keyboard']}")
    print(f"  Mouse events: {report['mouse']}")
    print(f"  Screenshots: {report['screenshots']}")

    exports = logger.export_all()
    print(f"\nExports created:")
    for format_type, path in exports.items():
        if path:
            print(f"  {format_type}: {path}")


def demo_analytics():
    """Demo: ActivityAnalytics usage."""
    print("\nDemo: Activity Analytics")
    print("-" * 60)

    file_manager = FileManager()
    analytics = ActivityAnalytics(file_manager)

    # Simulate some activity
    for i in range(10):
        file_manager.save_keyboard_event(chr(ord('a') + i), "pressed")
        file_manager.save_mouse_event(100 + i * 10, 200, "left", "clicked")

    report = analytics.get_summary_report()
    print(report)


def demo_test_recorder():
    """Demo: TestActivityRecorder usage."""
    print("\nDemo: Test Activity Recorder")
    print("-" * 60)

    # Simulated test
    with TestActivityRecorder("example_test") as recorder:
        print("Recording test activity...")
        import time
        time.sleep(3)

    print("Test recording saved")


def demo_monitoring_session():
    """Demo: MonitoringSession usage."""
    print("\nDemo: Monitoring Session")
    print("-" * 60)

    def on_start(session):
        print(f"Custom start handler: {session.session_id}")

    def on_stop(session):
        print(f"Custom stop handler: {session.session_id}")

    session = MonitoringSession(
        "my_session",
        callbacks={"on_start": on_start, "on_stop": on_stop}
    )

    session.start()
    status = session.get_status()
    print(f"Status: {status}")
    session.stop()


if __name__ == "__main__":
    print("=" * 60)
    print("Activity Monitor - Programmatic Usage Examples")
    print("=" * 60)
    print()

    try:
        demo_activity_logger()
        demo_analytics()
        demo_test_recorder()
        demo_monitoring_session()

        print("\n" + "=" * 60)
        print("All examples completed!")
        print("=" * 60)

    except Exception as e:
        print(f"\nError: {e}")
        import traceback
        traceback.print_exc()
