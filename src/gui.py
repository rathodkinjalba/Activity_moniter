"""
GUI application for the system activity monitor.
Built with PyQt6 for cross-platform compatibility.
Uses pynput for real keyboard/mouse event capture.
"""

import sys
import logging
import threading
import time
from pathlib import Path
from datetime import datetime
from typing import Optional

from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QVBoxLayout, QHBoxLayout, QWidget,
    QPushButton, QLabel, QSpinBox, QCheckBox, QTabWidget, QTextEdit,
    QScrollArea, QFrame, QGroupBox, QFileDialog, QMessageBox
)
from PyQt6.QtCore import Qt, QTimer, pyqtSignal, QObject
from PyQt6.QtGui import QIcon, QPixmap, QFont, QColor

from datetime import datetime
from src.keyboard_monitor import KeyboardMonitor
from src.mouse_monitor import MouseMonitor
from src.screenshot_capturer import ScreenshotCapturer
from src.file_manager import FileManager
from src.platform_detector import detect_platform, get_platform_name

logger = logging.getLogger(__name__)


class SignalEmitter(QObject):
    """Qt signal emitter for thread-safe GUI updates."""
    keyboard_signal = pyqtSignal(str, str)
    mouse_signal = pyqtSignal(int, int, str, str)
    screenshot_signal = pyqtSignal(str)
    status_signal = pyqtSignal(str)
    update_signal = pyqtSignal()


class ActivityMonitorGUI(QMainWindow):
    """Main GUI window for the activity monitor."""

    def __init__(self):
        """Initialize the GUI."""
        super().__init__()
        self.setWindowTitle("System Activity Monitor")
        self.setGeometry(100, 100, 1000, 700)

        # Logging must be configured before FileManager/DBManager are created,
        # otherwise their init-time logs (e.g. DB connect success/failure) are
        # silently dropped because no handlers exist yet.
        self._setup_logging()

        self.platform_info = detect_platform()
        self.file_manager = FileManager()
        self.signal_emitter = SignalEmitter()

        self.keyboard_monitor: Optional[KeyboardMonitor] = None
        self.mouse_monitor: Optional[MouseMonitor] = None
        self.screenshot_capturer: Optional[ScreenshotCapturer] = None

        self.is_monitoring = False
        self.keyboard_count = 0
        self.mouse_count = 0
        self.screenshot_count = 0
        self.session_start_time: Optional[datetime] = None
        self.last_screenshot_path: Optional[str] = None

        self._setup_monitoring()
        self._create_gui()
        self._connect_signals()

    @staticmethod
    def _setup_logging() -> None:
        """Configure logging. Must run before any component (FileManager,
        DBManager, monitors) is constructed so their startup log lines are
        actually captured."""
        import os
        if os.name == 'nt':
            logs_dir = Path(os.path.expanduser("~\\Documents\\ActivityMonitor\\logs"))
        else:
            logs_dir = Path(os.path.expanduser("~/ActivityMonitor/logs"))
        logs_dir.mkdir(parents=True, exist_ok=True)

        log_format = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        logging.basicConfig(
            level=logging.INFO,
            format=log_format,
            handlers=[
                logging.FileHandler(logs_dir / "monitor.log"),
                logging.StreamHandler()
            ]
        )

    def _setup_monitoring(self) -> None:
        """Initialize monitoring modules."""
        # Create monitors with proper callbacks
        self.keyboard_monitor = KeyboardMonitor(self._on_keyboard_event)
        self.mouse_monitor = MouseMonitor(self._on_mouse_event)
        self.screenshot_capturer = ScreenshotCapturer(
            self._on_screenshot,
            self.file_manager.screenshots_dir
        )
        logger.info("Monitoring modules initialized with callbacks")

    def _create_gui(self) -> None:
        """Create the GUI layout."""
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        main_layout = QVBoxLayout()

        main_layout.addWidget(self._create_status_section())
        main_layout.addWidget(self._create_controls_section())
        main_layout.addWidget(self._create_tabs_section())
        main_layout.addWidget(self._create_buttons_section())

        central_widget.setLayout(main_layout)
        self.setStyleSheet(self._get_stylesheet())

    def _create_status_section(self) -> QWidget:
        """Create status display section."""
        group = QGroupBox("Monitoring Status")
        layout = QVBoxLayout()

        self.status_label = QLabel("● Ready to start monitoring")
        self.status_label.setFont(QFont("Arial", 10, QFont.Weight.Bold))
        self.platform_label = QLabel(f"Platform: {get_platform_name()}")

        self.info_label = QLabel(
            f"Keyboard: 0 | Mouse: 0 | Screenshots: 0"
        )
        self.info_label.setFont(QFont("Arial", 10))

        layout.addWidget(self.status_label)
        layout.addWidget(self.platform_label)
        layout.addWidget(self.info_label)
        group.setLayout(layout)

        return group

    def _create_controls_section(self) -> QWidget:
        """Create monitoring controls section."""
        group = QGroupBox("Monitoring Settings")
        layout = QVBoxLayout()

        # Auto-capture info
        auto_capture_label = QLabel("🔴 Auto-Capture Enabled: Keyboard | Mouse | Screenshots")
        auto_capture_label.setFont(QFont("Arial", 10, QFont.Weight.Bold))
        layout.addWidget(auto_capture_label)

        # Screenshot interval
        screenshot_layout = QHBoxLayout()
        screenshot_layout.addWidget(QLabel("📸 Screenshot Interval (sec):"))

        self.interval_spinbox = QSpinBox()
        self.interval_spinbox.setMinimum(1)
        self.interval_spinbox.setMaximum(300)
        self.interval_spinbox.setValue(30)

        screenshot_layout.addWidget(self.interval_spinbox)
        screenshot_layout.addStretch()

        # JSON report generation interval (Minutes only)
        json_layout = QHBoxLayout()
        json_layout.addWidget(QLabel("📊 Auto JSON Every (Minutes):"))

        self.json_duration_spinbox = QSpinBox()
        self.json_duration_spinbox.setMinimum(1)
        self.json_duration_spinbox.setMaximum(60)
        self.json_duration_spinbox.setValue(1)

        json_layout.addWidget(self.json_duration_spinbox)
        json_layout.addWidget(QLabel("min"))
        json_layout.addStretch()

        layout.addLayout(screenshot_layout)
        layout.addLayout(json_layout)
        group.setLayout(layout)

        return group

    def _create_tabs_section(self) -> QWidget:
        """Create tabbed display section."""
        self.tabs = QTabWidget()

        self.keyboard_tab = QTextEdit()
        self.keyboard_tab.setReadOnly(True)
        self.keyboard_tab.setMaximumHeight(200)
        self.tabs.addTab(self.keyboard_tab, "Keyboard Events")

        self.mouse_tab = QTextEdit()
        self.mouse_tab.setReadOnly(True)
        self.mouse_tab.setMaximumHeight(200)
        self.tabs.addTab(self.mouse_tab, "Mouse Events")

        self.info_tab = QTextEdit()
        self.info_tab.setReadOnly(True)
        self.info_tab.setMaximumHeight(200)
        self.tabs.addTab(self.info_tab, "System Information")

        self._update_info_tab()

        return self.tabs

    def _update_info_tab(self) -> None:
        """Update system information tab."""
        info_text = f"""
System Information:
{'=' * 40}
OS: {get_platform_name()}
Architecture: {self.platform_info.machine}

Data Locations:
{'=' * 40}
Logs: {self.file_manager.logs_dir}
Screenshots: {self.file_manager.screenshots_dir}
Exports: {self.file_manager.exports_dir}

Application Info:
{'=' * 40}
Status: {'Monitoring' if self.is_monitoring else 'Stopped'}
Session Start: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
        """
        self.info_tab.setText(info_text)

    def _create_buttons_section(self) -> QWidget:
        """Create control buttons section."""
        layout = QHBoxLayout()

        self.start_btn = QPushButton("▶ Start Monitoring")
        self.start_btn.clicked.connect(self._start_monitoring)
        self.start_btn.setMinimumHeight(40)

        self.stop_btn = QPushButton("⏹ Stop Monitoring")
        self.stop_btn.clicked.connect(self._stop_monitoring)
        self.stop_btn.setMinimumHeight(40)
        self.stop_btn.setEnabled(False)

        self.export_btn = QPushButton("💾 Export Logs")
        self.export_btn.clicked.connect(self._export_logs)
        self.export_btn.setMinimumHeight(40)

        self.report_btn = QPushButton("📊 Session Report")
        self.report_btn.clicked.connect(self._export_session_report)
        self.report_btn.setMinimumHeight(40)

        self.open_folder_btn = QPushButton("📁 Open Data Folder")
        self.open_folder_btn.clicked.connect(self._open_data_folder)
        self.open_folder_btn.setMinimumHeight(40)

        layout.addWidget(self.start_btn)
        layout.addWidget(self.stop_btn)
        layout.addWidget(self.export_btn)
        layout.addWidget(self.report_btn)
        layout.addWidget(self.open_folder_btn)

        widget = QWidget()
        widget.setLayout(layout)
        return widget

    def _connect_signals(self) -> None:
        """Connect signals to slots."""
        self.signal_emitter.keyboard_signal.connect(self._on_keyboard_gui)
        self.signal_emitter.mouse_signal.connect(self._on_mouse_gui)
        self.signal_emitter.screenshot_signal.connect(self._on_screenshot_gui)
        self.signal_emitter.status_signal.connect(self._on_status_update)
        self.signal_emitter.update_signal.connect(self._update_info_label)

    def _start_monitoring(self) -> None:
        """Start monitoring with real keyboard/mouse capture (pynput) and auto JSON cycles."""
        try:
            self.session_start_time = datetime.now()
            self.keyboard_count = 0
            self.mouse_count = 0
            self.screenshot_count = 0

            # Get JSON generation interval (in minutes, convert to seconds)
            json_duration_minutes = self.json_duration_spinbox.value()
            self.json_interval_seconds = json_duration_minutes * 60

            # Always enable all three captures - real events only
            if self.keyboard_monitor:
                self.keyboard_monitor.start()

            if self.mouse_monitor:
                self.mouse_monitor.start()

            if self.screenshot_capturer:
                interval = self.interval_spinbox.value()
                self.screenshot_capturer.start_interval_capture(interval)

            self.is_monitoring = True
            self.start_btn.setEnabled(False)
            self.stop_btn.setEnabled(True)
            self.interval_spinbox.setEnabled(False)
            self.json_duration_spinbox.setEnabled(False)

            self.signal_emitter.status_signal.emit(
                f"● Monitoring active (Auto JSON every {json_duration_minutes} min)"
            )
            logger.info(f"Monitoring started with real event capture - JSON every {json_duration_minutes} min")

            # Background thread that only handles periodic JSON generation + counter reset
            json_cycle_thread = threading.Thread(target=self._auto_json_cycle, daemon=True)
            json_cycle_thread.start()

        except Exception as e:
            logger.error(f"Failed to start monitoring: {e}")
            QMessageBox.critical(self, "Error", f"Failed to start monitoring: {e}")

    def _auto_json_cycle(self) -> None:
        """Auto-generate JSON report every N minutes and reset counters, without touching event capture."""
        cycle_count = 0
        while self.is_monitoring:
            cycle_start = self.session_start_time
            cycle_start_time = time.time()

            while self.is_monitoring and (time.time() - cycle_start_time) < self.json_interval_seconds:
                time.sleep(1)

            if not self.is_monitoring:
                break

            cycle_count += 1
            cycle_end = datetime.now()
            report_file = self.file_manager.export_session_report(
                session_start=cycle_start,
                session_end=cycle_end,
                interval_minutes=1,
                screenshot_path=str(self.last_screenshot_path) if self.last_screenshot_path else ""
            )

            if report_file:
                logger.info(f"Auto-generated JSON (Cycle {cycle_count}): {report_file}")
                self.signal_emitter.status_signal.emit(
                    f"● JSON generated (Cycle {cycle_count}) - Continuing monitoring..."
                )

            # Reset counters for next cycle (event capture keeps running uninterrupted)
            self.keyboard_count = 0
            self.mouse_count = 0
            self.session_start_time = datetime.now()
            self.signal_emitter.update_signal.emit()

    def _stop_monitoring(self) -> None:
        """Stop all monitoring and auto-generate session report."""
        try:
            if self.keyboard_monitor:
                self.keyboard_monitor.stop()

            if self.mouse_monitor:
                self.mouse_monitor.stop()

            if self.screenshot_capturer:
                self.screenshot_capturer.stop_interval_capture()

            self.is_monitoring = False
            self.start_btn.setEnabled(True)
            self.stop_btn.setEnabled(False)
            self.interval_spinbox.setEnabled(True)
            self.json_duration_spinbox.setEnabled(True)

            self.signal_emitter.status_signal.emit("● Monitoring stopped")
            logger.info("Monitoring stopped")

            # Auto-generate session report
            if self.session_start_time:
                session_end = datetime.now()
                interval_minutes = self.interval_spinbox.value() // 60 if self.interval_spinbox.value() >= 60 else 5

                report_file = self.file_manager.export_session_report(
                    session_start=self.session_start_time,
                    session_end=session_end,
                    interval_minutes=interval_minutes,
                    screenshot_path=str(self.last_screenshot_path) if self.last_screenshot_path else ""
                )

                if report_file:
                    logger.info(f"Auto-generated session report: {report_file}")

        except Exception as e:
            logger.error(f"Failed to stop monitoring: {e}")
            QMessageBox.critical(self, "Error", f"Failed to stop monitoring: {e}")

    def _export_logs(self) -> None:
        """Export logs to file."""
        try:
            export_dir = QFileDialog.getExistingDirectory(
                self,
                "Select export directory",
                str(self.file_manager.exports_dir)
            )

            if export_dir:
                self.file_manager.export_to_json("keyboard")
                self.file_manager.export_to_json("mouse")
                self.file_manager.export_to_csv("keyboard")
                self.file_manager.export_to_csv("mouse")

                QMessageBox.information(
                    self,
                    "Export Complete",
                    f"Logs exported to:\n{export_dir}"
                )
        except Exception as e:
            logger.error(f"Export failed: {e}")
            QMessageBox.critical(self, "Error", f"Export failed: {e}")

    def _export_session_report(self) -> None:
        """Export session report with time-based intervals."""
        try:
            if not self.session_start_time:
                QMessageBox.warning(
                    self,
                    "No Session",
                    "Please start monitoring first to generate a session report."
                )
                return

            session_end = datetime.now()
            interval_minutes = self.interval_spinbox.value() // 60 if self.interval_spinbox.value() >= 60 else 5

            report_file = self.file_manager.export_session_report(
                session_start=self.session_start_time,
                session_end=session_end,
                interval_minutes=interval_minutes,
                screenshot_path=str(self.last_screenshot_path) if self.last_screenshot_path else ""
            )

            if report_file:
                QMessageBox.information(
                    self,
                    "Report Generated",
                    f"Session report saved to:\n{report_file}"
                )
                logger.info(f"Session report exported: {report_file}")
            else:
                QMessageBox.warning(self, "Error", "Failed to generate report")

        except Exception as e:
            logger.error(f"Session report failed: {e}")
            QMessageBox.critical(self, "Error", f"Session report failed: {e}")

    def _open_data_folder(self) -> None:
        """Open the data folder in file explorer."""
        import subprocess
        import platform

        try:
            path = str(self.file_manager.base_path)
            if platform.system() == "Windows":
                subprocess.Popen(f'explorer "{path}"')
            elif platform.system() == "Darwin":
                subprocess.Popen(["open", path])
            else:
                subprocess.Popen(["xdg-open", path])
        except Exception as e:
            logger.error(f"Failed to open folder: {e}")
            QMessageBox.critical(self, "Error", f"Failed to open folder: {e}")

    def _on_keyboard_event(self, key: str, event_type: str) -> None:
        """Keyboard event callback."""
        try:
            self.file_manager.save_keyboard_event(key, event_type)
            self.signal_emitter.keyboard_signal.emit(key, event_type)
            logger.debug(f"Keyboard event saved: {key} ({event_type})")
        except Exception as e:
            logger.error(f"Error saving keyboard event: {e}")

    def _on_mouse_event(self, x: int, y: int, button: str, event_type: str) -> None:
        """Mouse event callback."""
        try:
            self.file_manager.save_mouse_event(x, y, button, event_type)
            self.signal_emitter.mouse_signal.emit(x, y, button, event_type)
            logger.debug(f"Mouse event saved: {button} at ({x}, {y}) ({event_type})")
        except Exception as e:
            logger.error(f"Error saving mouse event: {e}")

    def _on_screenshot(self, path: Path) -> None:
        """Screenshot callback."""
        self.last_screenshot_path = str(path)
        self.signal_emitter.screenshot_signal.emit(str(path))

    def _on_keyboard_gui(self, key: str, event_type: str) -> None:
        """Update GUI with keyboard event."""
        self.keyboard_count += 1
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.keyboard_tab.append(f"[{timestamp}] {key} ({event_type})")
        self._update_info_label()

    def _on_mouse_gui(self, x: int, y: int, button: str, event_type: str) -> None:
        """Update GUI with mouse event."""
        self.mouse_count += 1
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.mouse_tab.append(f"[{timestamp}] {button} at ({x}, {y}) - {event_type}")
        self._update_info_label()

    def _on_screenshot_gui(self, path: str) -> None:
        """Update GUI with screenshot."""
        self.screenshot_count += 1
        self._update_info_label()

    def _on_status_update(self, status: str) -> None:
        """Update status label."""
        self.status_label.setText(status)

    def _update_info_label(self) -> None:
        """Update the info label with current counts."""
        self.info_label.setText(
            f"Keyboard: {self.keyboard_count} | "
            f"Mouse: {self.mouse_count} | "
            f"Screenshots: {self.screenshot_count}"
        )

    @staticmethod
    def _get_stylesheet() -> str:
        """Get application stylesheet."""
        return """
        QMainWindow {
            background-color: #f0f0f0;
        }
        QGroupBox {
            font-weight: bold;
            border: 2px solid #cccccc;
            border-radius: 5px;
            margin-top: 10px;
            padding-top: 10px;
        }
        QGroupBox::title {
            subcontrol-origin: margin;
            left: 10px;
            padding: 0 3px 0 3px;
        }
        QPushButton {
            background-color: #4CAF50;
            color: white;
            border: none;
            border-radius: 5px;
            padding: 10px;
            font-weight: bold;
        }
        QPushButton:hover {
            background-color: #45a049;
        }
        QPushButton:pressed {
            background-color: #3d8b40;
        }
        QPushButton:disabled {
            background-color: #cccccc;
            color: #666666;
        }
        QTextEdit {
            border: 1px solid #cccccc;
            border-radius: 3px;
            padding: 5px;
            background-color: white;
        }
        QLabel {
            color: #333333;
        }
        """

    def closeEvent(self, event):
        """Handle window close."""
        if self.is_monitoring:
            reply = QMessageBox.question(
                self,
                "Confirm Exit",
                "Monitoring is active. Are you sure you want to exit?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            if reply == QMessageBox.StandardButton.No:
                event.ignore()
                return

        self._stop_monitoring()
        event.accept()


def main():
    """Main entry point for the GUI application."""
    app = QApplication(sys.argv)
    window = ActivityMonitorGUI()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
