# Activity Monitor Examples

This directory contains example scripts demonstrating how to use the Activity Monitor library.

## Examples

### 1. Simple Monitor (`simple_monitor.py`)

Interactive menu-driven examples showcasing basic functionality:
- Keyboard & mouse monitoring
- Screenshot capture at intervals
- Exporting logs to JSON/CSV
- Using context managers
- Filtered/selective monitoring

**Run**:
```bash
cd ..
python examples/simple_monitor.py
```

**Features Demonstrated**:
- Callback-based event handling
- File logging and export
- Context manager pattern
- Event filtering options

### 2. Programmatic Usage (`programmatic_usage.py`)

Advanced examples showing how to use Activity Monitor as a library:

#### ActivityLogger
Custom logger that aggregates activities from multiple sources:
```python
logger = ActivityLogger("session_name")
logger.start()
# ... monitoring active ...
logger.stop()
report = logger.get_report()
```

#### ActivityAnalytics
Analyze captured activity data:
```python
analytics = ActivityAnalytics(file_manager)
kb_stats = analytics.get_keyboard_stats()
mouse_stats = analytics.get_mouse_stats()
print(analytics.get_summary_report())
```

#### TestActivityRecorder
Record user activity during testing:
```python
with TestActivityRecorder("test_name") as recorder:
    # ... test activity ...
    pass
```

#### MonitoringSession
Manage monitoring sessions with lifecycle hooks:
```python
session = MonitoringSession("session_id", callbacks={
    "on_start": lambda s: print(f"Starting {s.session_id}"),
    "on_stop": lambda s: print(f"Stopping {s.session_id}"),
})
session.start()
session.stop()
```

**Run**:
```bash
cd ..
python examples/programmatic_usage.py
```

## Quick Start

### Run the GUI Application
```bash
# From project root
python main.py
```

### Run Examples
```bash
cd examples
python simple_monitor.py
python programmatic_usage.py
```

## Common Patterns

### Pattern 1: Simple Monitoring
```python
from src.keyboard_monitor import KeyboardMonitor

events = []

def on_key(key, event_type):
    events.append((key, event_type))

monitor = KeyboardMonitor(on_key)
monitor.start()

# ... let it run ...

monitor.stop()
print(f"Captured {len(events)} events")
```

### Pattern 2: File Logging
```python
from src.file_manager import FileManager

fm = FileManager()

fm.save_keyboard_event("a", "pressed")
fm.save_mouse_event(100, 200, "left", "clicked")

logs = fm._read_logs("keyboard")
json_file = fm.export_to_json("keyboard")
```

### Pattern 3: Screenshot Intervals
```python
from src.screenshot_capturer import ScreenshotCapturer

def on_screenshot(path):
    print(f"Screenshot: {path}")

capturer = ScreenshotCapturer(on_screenshot)
capturer.start_interval_capture(30)  # Every 30 seconds

# ... capturing ...

capturer.stop_interval_capture()
```

### Pattern 4: Context Managers
```python
from src.keyboard_monitor import KeyboardMonitor

with KeyboardMonitor(callback) as monitor:
    monitor.start()
    # ... monitoring active ...
    # Automatic cleanup on exit
```

## Integration Examples

### Example: Web Activity Logger
```python
# Log all activity to a database
class DatabaseLogger:
    def __init__(self, db_connection):
        self.db = db_connection
        self.fm = FileManager()
        self.kb = KeyboardMonitor(self.on_key)
        self.mouse = MouseMonitor(self.on_mouse)
    
    def on_key(self, key, event_type):
        self.db.insert("keyboard_events", 
                      {"key": key, "event": event_type})
    
    def on_mouse(self, x, y, button, event_type):
        self.db.insert("mouse_events",
                      {"x": x, "y": y, "button": button, "event": event_type})
```

### Example: Statistics Collector
```python
class StatisticsCollector:
    def __init__(self):
        self.stats = {"keys_typed": 0, "clicks": 0}
        self.fm = FileManager()
    
    def collect(self):
        def on_key(key, event_type):
            if event_type == "pressed":
                self.stats["keys_typed"] += 1
        
        def on_mouse(x, y, button, event_type):
            if "pressed" in event_type:
                self.stats["clicks"] += 1
        
        kb = KeyboardMonitor(on_key)
        mouse = MouseMonitor(on_mouse)
        
        kb.start()
        mouse.start()
        return kb, mouse
    
    def report(self):
        return f"Typed {self.stats['keys_typed']} keys, "
               f"clicked {self.stats['clicks']} times"
```

## Platform-Specific Notes

### Linux
Requires input group membership:
```bash
sudo usermod -a -G input $USER
newgrp input
python examples/simple_monitor.py
```

### macOS
Grant accessibility permission:
1. Run the application once
2. System Settings → Privacy & Security → Accessibility
3. Add Python executable
4. Restart application

### Windows
Run as Administrator for comprehensive keyboard monitoring:
```cmd
# Right-click Command Prompt → Run as administrator
python examples\simple_monitor.py
```

## Troubleshooting

### "Module not found"
Make sure you're running from the project root:
```bash
cd /path/to/activity_monitor
python examples/simple_monitor.py
```

### "Permission denied"
Check file permissions and group membership:
```bash
# Linux: Check input group
groups $USER | grep input

# macOS: Check accessibility permission
sqlite3 ~/Library/Application\ Support/com.apple.sharedfilelist.plist \
  "SELECT ZAPP FROM ZNAMEDENTITIES WHERE ZSERVICE='kTCCServiceAccessibility';"
```

### "No events captured"
1. Ensure permissions are granted
2. Confirm you're interacting with the system (typing, clicking)
3. Check that monitoring is started (not just created)
4. Try running as administrator (Windows/Linux)

## API Reference

### KeyboardMonitor
```python
KeyboardMonitor(on_key_event: Callable[[str, str], None])
  .start() -> None
  .stop() -> None
  .is_running: bool
```

### MouseMonitor
```python
MouseMonitor(on_mouse_event: Callable[[int, int, str, str], None],
             track_movement: bool = True,
             track_clicks: bool = True,
             track_scroll: bool = True)
  .start() -> None
  .stop() -> None
  .is_running: bool
```

### ScreenshotCapturer
```python
ScreenshotCapturer(on_screenshot: Callable[[Path], None],
                   output_dir: Optional[Path] = None)
  .capture_now() -> Optional[Path]
  .start_interval_capture(interval_seconds: int) -> None
  .stop_interval_capture() -> None
  .set_interval(interval_seconds: int) -> None
```

### FileManager
```python
FileManager(base_path: Optional[str] = None)
  .save_keyboard_event(key: str, event_type: str) -> None
  .save_mouse_event(x: int, y: int, button: str, event_type: str) -> None
  .save_screenshot(image_data: bytes, label: str = "screenshot") -> Optional[Path]
  .export_to_json(log_type: str, days: int = 1) -> Optional[Path]
  .export_to_csv(log_type: str, days: int = 1) -> Optional[Path]
  .get_log_summary() -> Dict[str, Any]
  .cleanup_old_files(days: int = 30) -> None
```

## Contributing

If you create useful examples, consider sharing them!

1. Add example file to this directory
2. Include docstring and comments
3. Test on multiple platforms
4. Update this README
5. Submit pull request

---

**Last Updated**: 2026-01-15
