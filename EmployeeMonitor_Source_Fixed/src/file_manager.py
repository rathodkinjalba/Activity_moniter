"""
File management system for logs, screenshots, and exports.
Also saves all data to PostgreSQL via DBManager.
"""

import json
import csv
import os
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Any
import logging

from src.db_manager import DBManager

logger = logging.getLogger(__name__)


class FileManager:
    """Manages file operations for logs and screenshots."""

    def __init__(self, base_path: Optional[str] = None):
        """
        Initialize file manager.

        Args:
            base_path: Base directory for storing data. Defaults to user's documents folder.
        """
        if base_path is None:
            if os.name == 'nt':
                base_path = os.path.expanduser("~\\Documents\\ActivityMonitor")
            else:
                base_path = os.path.expanduser("~/ActivityMonitor")

        self.base_path = Path(base_path)
        self.logs_dir = self.base_path / "logs"
        self.screenshots_dir = self.base_path / "screenshots"
        self.exports_dir = self.base_path / "exports"
        self.reports_dir = self.base_path / "reports"

        self.session_start_time: Optional[datetime] = None

        self._ensure_directories()
        self.db = DBManager()

    def _ensure_directories(self) -> None:
        """Create necessary directories if they don't exist."""
        for directory in [self.base_path, self.logs_dir, self.screenshots_dir, self.exports_dir]:
            directory.mkdir(parents=True, exist_ok=True)
            logger.debug(f"Ensured directory exists: {directory}")

    def save_screenshot(self, image_data: bytes, label: str = "screenshot") -> Optional[Path]:
        """
        Save a screenshot to disk.

        Args:
            image_data: Raw image bytes
            label: Label for the screenshot

        Returns:
            Path to saved screenshot or None on failure
        """
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"{label}_{timestamp}.png"
            filepath = self.screenshots_dir / filename

            with open(filepath, 'wb') as f:
                f.write(image_data)

            logger.info(f"Screenshot saved: {filepath}")
            self.db.save_screenshot(datetime.now().isoformat(), str(filepath))
            return filepath
        except Exception as e:
            logger.error(f"Failed to save screenshot: {e}")
            return None

    def save_keyboard_event(self, key: str, event_type: str) -> None:
        """
        Save keyboard event to log file and PostgreSQL.
        """
        ts = datetime.now().isoformat()
        event = {
            "timestamp": ts,
            "type": "keyboard",
            "key": key,
            "event": event_type
        }
        self._append_to_log("keyboard", event)
        self.db.save_keyboard_event(ts, key, event_type)

    def save_mouse_event(self, x: int, y: int, button: str, event_type: str) -> None:
        """
        Save mouse event to log file and PostgreSQL.
        """
        ts = datetime.now().isoformat()
        event = {
            "timestamp": ts,
            "type": "mouse",
            "position": {"x": x, "y": y},
            "button": button,
            "event": event_type
        }
        self._append_to_log("mouse", event)
        self.db.save_mouse_event(ts, x, y, button, event_type)

    def _append_to_log(self, log_type: str, event: Dict[str, Any]) -> None:
        """
        Append event to JSON log file.

        Args:
            log_type: Type of log (keyboard, mouse, etc.)
            event: Event data to log
        """
        try:
            today = datetime.now().strftime("%Y%m%d")
            log_file = self.logs_dir / f"{log_type}_{today}.jsonl"

            with open(log_file, 'a') as f:
                f.write(json.dumps(event) + '\n')
        except Exception as e:
            logger.error(f"Failed to append to log: {e}")

    def export_to_json(self, log_type: str, days: int = 1) -> Optional[Path]:
        """
        Export logs to JSON format.

        Args:
            log_type: Type of logs to export (keyboard, mouse)
            days: Number of days to include

        Returns:
            Path to exported file or None on failure
        """
        try:
            events = self._read_logs(log_type, days)
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            export_file = self.exports_dir / f"{log_type}_export_{timestamp}.json"

            with open(export_file, 'w') as f:
                json.dump(events, f, indent=2)

            logger.info(f"Exported logs to JSON: {export_file}")
            return export_file
        except Exception as e:
            logger.error(f"Failed to export JSON: {e}")
            return None

    def export_to_csv(self, log_type: str, days: int = 1) -> Optional[Path]:
        """
        Export logs to CSV format.

        Args:
            log_type: Type of logs to export
            days: Number of days to include

        Returns:
            Path to exported file or None on failure
        """
        try:
            events = self._read_logs(log_type, days)

            if not events:
                logger.warning("No events to export")
                return None

            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            export_file = self.exports_dir / f"{log_type}_export_{timestamp}.csv"

            if not events:
                return None

            keys = set()
            for event in events:
                keys.update(event.keys())

            with open(export_file, 'w', newline='') as f:
                writer = csv.DictWriter(f, fieldnames=sorted(keys))
                writer.writeheader()
                writer.writerows(events)

            logger.info(f"Exported logs to CSV: {export_file}")
            return export_file
        except Exception as e:
            logger.error(f"Failed to export CSV: {e}")
            return None

    def _read_logs(self, log_type: str, days: int = 1) -> List[Dict[str, Any]]:
        """
        Read logs from JSONL files.

        Args:
            log_type: Type of logs to read
            days: Number of days to include

        Returns:
            List of event dictionaries
        """
        events = []
        try:
            log_files = sorted(self.logs_dir.glob(f"{log_type}_*.jsonl"))

            for log_file in log_files[-days:]:
                with open(log_file, 'r') as f:
                    for line in f:
                        try:
                            events.append(json.loads(line.strip()))
                        except json.JSONDecodeError:
                            continue
        except Exception as e:
            logger.error(f"Failed to read logs: {e}")

        return events

    def get_log_summary(self) -> Dict[str, Any]:
        """
        Get summary of logged data.

        Returns:
            Dictionary with log summary statistics
        """
        summary = {
            "keyboard_events": 0,
            "mouse_events": 0,
            "screenshots": len(list(self.screenshots_dir.glob("*.png"))),
            "logs_directory": str(self.logs_dir),
            "screenshots_directory": str(self.screenshots_dir)
        }

        keyboard_logs = self._read_logs("keyboard")
        mouse_logs = self._read_logs("mouse")

        summary["keyboard_events"] = len(keyboard_logs)
        summary["mouse_events"] = len(mouse_logs)

        return summary

    def cleanup_old_files(self, days: int = 30) -> None:
        """
        Remove files older than specified days.

        Args:
            days: Number of days to keep
        """
        cutoff_time = datetime.now().timestamp() - (days * 86400)

        for directory in [self.logs_dir, self.screenshots_dir]:
            try:
                for file in directory.glob("*"):
                    if file.stat().st_mtime < cutoff_time:
                        file.unlink()
                        logger.info(f"Deleted old file: {file}")
            except Exception as e:
                logger.error(f"Failed to cleanup old files: {e}")

    def export_session_report(self, session_start: datetime, session_end: datetime,
                             interval_minutes: int = 5, screenshot_path: str = "") -> Optional[Path]:
        """
        Export aggregated session report with time-based intervals.

        Args:
            session_start: Session start time
            session_end: Session end time
            interval_minutes: Interval in minutes (5, 10, etc.)
            screenshot_path: Path to screenshot file (optional)

        Returns:
            Path to exported report file
        """
        try:
            # Read ALL events from all days (not just today)
            keyboard_events = []
            mouse_events = []

            # Read all JSONL files in logs directory
            for log_file in sorted(self.logs_dir.glob("keyboard_*.jsonl")):
                with open(log_file, 'r') as f:
                    for line in f:
                        try:
                            keyboard_events.append(json.loads(line.strip()))
                        except json.JSONDecodeError:
                            continue

            for log_file in sorted(self.logs_dir.glob("mouse_*.jsonl")):
                with open(log_file, 'r') as f:
                    for line in f:
                        try:
                            mouse_events.append(json.loads(line.strip()))
                        except json.JSONDecodeError:
                            continue

            logger.debug(f"Total keyboard events found: {len(keyboard_events)}")
            logger.debug(f"Total mouse events found: {len(mouse_events)}")
            logger.debug(f"Session time: {session_start} to {session_end}")

            # Filter events within session time (with 1 second tolerance)
            session_start_ts = session_start.timestamp()
            session_end_ts = session_end.timestamp() + 1

            keyboard_filtered = []
            for e in keyboard_events:
                try:
                    ts = datetime.fromisoformat(e["timestamp"]).timestamp()
                    if session_start_ts <= ts <= session_end_ts:
                        keyboard_filtered.append(e)
                except Exception:
                    pass

            mouse_filtered = []
            for e in mouse_events:
                try:
                    ts = datetime.fromisoformat(e["timestamp"]).timestamp()
                    if session_start_ts <= ts <= session_end_ts:
                        mouse_filtered.append(e)
                except Exception:
                    pass

            logger.debug(f"Filtered keyboard events: {len(keyboard_filtered)}")
            logger.debug(f"Filtered mouse events: {len(mouse_filtered)}")

            # Total counts
            total_kb = self._count_keyboard_events(keyboard_filtered)
            total_mouse = self._count_mouse_events(mouse_filtered)

            # Create intervals (every minute breakdown)
            intervals = self._create_intervals(session_start, session_end, 1)  # 1 minute intervals
            interval_stats = []

            # Calculate stats for each minute interval
            for interval_start, interval_end in intervals:
                start_ts = interval_start.timestamp()
                end_ts = interval_end.timestamp() + 1

                kb_in_interval = []
                for e in keyboard_filtered:
                    try:
                        ts = datetime.fromisoformat(e["timestamp"]).timestamp()
                        if start_ts <= ts <= end_ts:
                            kb_in_interval.append(e)
                    except Exception:
                        pass

                mouse_in_interval = []
                for e in mouse_filtered:
                    try:
                        ts = datetime.fromisoformat(e["timestamp"]).timestamp()
                        if start_ts <= ts <= end_ts:
                            mouse_in_interval.append(e)
                    except Exception:
                        pass

                stats = {
                    "interval": f"{interval_start.strftime('%H:%M')} - {interval_end.strftime('%H:%M')}",
                    "keyboard": self._count_keyboard_events(kb_in_interval),
                    "mouse": self._count_mouse_events(mouse_in_interval)
                }
                interval_stats.append(stats)

            # Build report (matches user's requested format)
            report = {
                "data": {
                    "interval": f"{session_start.strftime('%H:%M')}-{session_end.strftime('%H:%M')}",
                    "total keyboard events": total_kb["total"],
                    "total mouse events": total_mouse["total"],
                    "intervals": interval_stats,
                    "screenshot": screenshot_path
                }
            }

            # Save report
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            report_file = self.exports_dir / f"session_report_{timestamp}.json"

            with open(report_file, 'w') as f:
                json.dump(report, f, indent=2)

            logger.info(f"Session report exported: {report_file}")
            logger.info(f"Report contains: {total_kb['total']} keyboard, {total_mouse['total']} mouse events")
            self.db.save_session_report(
                session_start=session_start,
                session_end=session_end,
                total_keyboard=total_kb["total"],
                total_mouse=total_mouse["total"],
                screenshot_path=screenshot_path,
                report_file=str(report_file),
                intervals_json=json.dumps(interval_stats),
            )
            return report_file

        except Exception as e:
            logger.error(f"Failed to export session report: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return None

    @staticmethod
    def _is_in_range(timestamp_str: str, start: datetime, end: datetime) -> bool:
        """Check if timestamp is within range."""
        try:
            ts = datetime.fromisoformat(timestamp_str)
            return start <= ts <= end
        except Exception:
            return False

    @staticmethod
    def _create_intervals(start: datetime, end: datetime,
                         minutes: int) -> List[tuple]:
        """Create time intervals."""
        intervals = []
        current = start
        while current < end:
            next_time = current + timedelta(minutes=minutes)
            intervals.append((current, min(next_time, end)))
            current = next_time
        return intervals

    @staticmethod
    def _count_keyboard_events(events: List[Dict]) -> Dict:
        """Count keyboard events."""
        presses = sum(1 for e in events if e.get("event") == "pressed")
        releases = sum(1 for e in events if e.get("event") == "released")
        return {
            "presses": presses,
            "releases": releases,
            "total": presses + releases
        }

    @staticmethod
    def _count_mouse_events(events: List[Dict]) -> Dict:
        """Count mouse events by type."""
        clicks = sum(1 for e in events if "pressed" in e.get("event", ""))
        left_clicks = sum(1 for e in events if e.get("button") == "left" and "pressed" in e.get("event", ""))
        right_clicks = sum(1 for e in events if e.get("button") == "right" and "pressed" in e.get("event", ""))
        middle_clicks = sum(1 for e in events if e.get("button") == "middle" and "pressed" in e.get("event", ""))
        movements = sum(1 for e in events if e.get("event") == "moved")
        scrolls = sum(1 for e in events if e.get("event") == "scrolled")

        return {
            "clicks": clicks,
            "left_clicks": left_clicks,
            "right_clicks": right_clicks,
            "middle_clicks": middle_clicks,
            "movements": movements,
            "scrolls": scrolls,
            "total": clicks + movements + scrolls
        }
