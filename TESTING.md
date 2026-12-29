# Testing Guide

Comprehensive testing procedures for the System Activity Monitor application.

## Table of Contents

1. [Quick Start Test](#quick-start-test)
2. [Unit Testing](#unit-testing)
3. [Integration Testing](#integration-testing)
4. [GUI Testing](#gui-testing)
5. [Platform-Specific Testing](#platform-specific-testing)
6. [Performance Testing](#performance-testing)
7. [Security Testing](#security-testing)

## Quick Start Test

Verify basic functionality in 5 minutes:

### Setup
```bash
# Activate environment
source venv/bin/activate      # Linux/macOS
venv\Scripts\activate         # Windows

# Run application
python3 main.py               # Linux/macOS
python main.py                # Windows
```

### Test Steps

1. **Keyboard Monitoring**
   - Check "Capture Keyboard"
   - Click "▶ Start Monitoring"
   - Type: `Hello World 123!`
   - Verify 3+ events appear in "Keyboard Events" tab
   - Each character should show press and release
   - Expected: ~26 events (13 key pairs)

2. **Mouse Monitoring**
   - Check "Capture Mouse"
   - Click "▶ Start Monitoring"
   - Move mouse around the window
   - Click the window
   - Verify events appear in "Mouse Events" tab
   - Expected: Movement events, then click event

3. **Screenshot Capture**
   - Uncheck other options
   - Check "Capture Screenshots"
   - Set interval to 2 seconds
   - Click "▶ Start Monitoring"
   - Wait 5 seconds
   - Click "📁 Open Data Folder"
   - Verify 2+ PNG files in `screenshots/` folder
   - Expected: 2-3 screenshot files

4. **Export Logs**
   - Click "⏹ Stop Monitoring"
   - Click "💾 Export Logs"
   - Verify JSON and CSV files created
   - Expected: 4 files (keyboard.json, keyboard.csv, mouse.json, mouse.csv)

**Result**: ✅ Pass if all 4 steps complete successfully

## Unit Testing

Test individual modules independently.

### Test Module: platform_detector.py

```python
# test_platform_detector.py
from src.platform_detector import detect_platform, is_admin, Platform

def test_detect_platform():
    info = detect_platform()
    assert info.platform in [Platform.WINDOWS, Platform.LINUX, Platform.MACOS]
    assert info.system in ["Windows", "Linux", "Darwin"]
    print(f"✓ Platform detected: {info.system}")

def test_is_admin():
    admin = is_admin()
    assert isinstance(admin, bool)
    print(f"✓ Admin check: {admin}")

if __name__ == "__main__":
    test_detect_platform()
    test_is_admin()
    print("\n✅ All platform_detector tests passed")
```

Run:
```bash
python test_platform_detector.py
```

### Test Module: file_manager.py

```python
# test_file_manager.py
import json
import tempfile
from pathlib import Path
from src.file_manager import FileManager

def test_file_manager():
    with tempfile.TemporaryDirectory() as tmpdir:
        fm = FileManager(tmpdir)
        
        # Test keyboard logging
        fm.save_keyboard_event("a", "pressed")
        fm.save_keyboard_event("a", "released")
        
        # Test mouse logging
        fm.save_mouse_event(100, 200, "left", "clicked")
        
        # Test log reading
        kb_logs = fm._read_logs("keyboard")
        assert len(kb_logs) == 2, f"Expected 2 keyboard logs, got {len(kb_logs)}"
        
        mouse_logs = fm._read_logs("mouse")
        assert len(mouse_logs) == 1, f"Expected 1 mouse log, got {len(mouse_logs)}"
        
        # Test export to JSON
        json_file = fm.export_to_json("keyboard")
        assert json_file.exists(), "JSON export failed"
        
        with open(json_file) as f:
            data = json.load(f)
            assert len(data) == 2, f"Expected 2 events in JSON, got {len(data)}"
        
        # Test export to CSV
        csv_file = fm.export_to_csv("mouse")
        assert csv_file.exists(), "CSV export failed"
        
        # Test summary
        summary = fm.get_log_summary()
        assert summary["keyboard_events"] == 2
        assert summary["mouse_events"] == 1
        
        print("✓ All file operations successful")

if __name__ == "__main__":
    test_file_manager()
    print("\n✅ All file_manager tests passed")
```

Run:
```bash
python test_file_manager.py
```

### Test Module: keyboard_monitor.py

```python
# test_keyboard_monitor.py
import time
from src.keyboard_monitor import KeyboardMonitor

def test_keyboard_monitor():
    events = []
    
    def callback(key, event_type):
        events.append((key, event_type))
    
    monitor = KeyboardMonitor(callback)
    
    # Start monitoring
    monitor.start()
    assert monitor.is_running, "Monitor failed to start"
    print("✓ Keyboard monitor started")
    
    # Simulate keypress (manual test required)
    print("⚠️ Please press a key within 5 seconds...")
    time.sleep(5)
    
    # Stop monitoring
    monitor.stop()
    assert not monitor.is_running, "Monitor failed to stop"
    print("✓ Keyboard monitor stopped")
    
    if events:
        print(f"✓ Captured {len(events)} keyboard events")
        for key, event_type in events[:3]:
            print(f"  - {key}: {event_type}")
    else:
        print("⚠️ No keyboard events captured (may need permissions)")

if __name__ == "__main__":
    test_keyboard_monitor()
    print("\n✅ Keyboard monitor test completed")
```

Run:
```bash
python test_keyboard_monitor.py
```

### Test Module: screenshot_capturer.py

```python
# test_screenshot_capturer.py
import tempfile
from pathlib import Path
from src.screenshot_capturer import ScreenshotCapturer

def test_screenshot_capturer():
    with tempfile.TemporaryDirectory() as tmpdir:
        captured_files = []
        
        def callback(filepath):
            captured_files.append(filepath)
        
        capturer = ScreenshotCapturer(callback, Path(tmpdir))
        
        # Test immediate capture
        result = capturer.capture_now()
        assert result is not None, "Screenshot capture failed"
        assert result.exists(), "Screenshot file not created"
        print(f"✓ Screenshot captured: {result.name}")
        
        # Test interval capture
        capturer.start_interval_capture(1)  # 1 second interval
        time.sleep(3)
        capturer.stop_interval_capture()
        
        files = list(Path(tmpdir).glob("*.png"))
        assert len(files) >= 3, f"Expected 3+ screenshots, got {len(files)}"
        print(f"✓ Interval capture: {len(files)} screenshots in 3 seconds")

if __name__ == "__main__":
    test_screenshot_capturer()
    print("\n✅ Screenshot capturer test passed")
```

Run:
```bash
python test_screenshot_capturer.py
```

## Integration Testing

Test multiple modules working together.

### Full Monitoring Session

```python
# test_integration.py
import time
import tempfile
from pathlib import Path
from src.keyboard_monitor import KeyboardMonitor
from src.mouse_monitor import MouseMonitor
from src.screenshot_capturer import ScreenshotCapturer
from src.file_manager import FileManager

def test_full_monitoring():
    with tempfile.TemporaryDirectory() as tmpdir:
        # Initialize all components
        file_manager = FileManager(tmpdir)
        
        kb_monitor = KeyboardMonitor(
            lambda k, e: file_manager.save_keyboard_event(k, e)
        )
        mouse_monitor = MouseMonitor(
            lambda x, y, b, e: file_manager.save_mouse_event(x, y, b, e)
        )
        ss_capturer = ScreenshotCapturer(
            lambda p: None,
            Path(tmpdir) / "screenshots"
        )
        
        # Start all monitors
        kb_monitor.start()
        mouse_monitor.start()
        ss_capturer.start_interval_capture(2)
        
        print("✓ All monitors started")
        
        # Wait and let manual interaction happen
        print("⚠️ Manual interaction period: press keys, move mouse, click (10 sec)")
        time.sleep(10)
        
        # Stop all monitors
        kb_monitor.stop()
        mouse_monitor.stop()
        ss_capturer.stop_interval_capture()
        
        print("✓ All monitors stopped")
        
        # Verify data was collected
        summary = file_manager.get_log_summary()
        print(f"\nData Collected:")
        print(f"  Keyboard events: {summary['keyboard_events']}")
        print(f"  Mouse events: {summary['mouse_events']}")
        print(f"  Screenshots: {summary['screenshots']}")
        
        assert summary['keyboard_events'] > 0 or summary['mouse_events'] > 0
        assert summary['screenshots'] >= 4
        
        # Test exports
        kb_json = file_manager.export_to_json("keyboard")
        mouse_csv = file_manager.export_to_csv("mouse")
        
        assert kb_json.exists()
        assert mouse_csv.exists()
        print(f"\n✓ Exports created successfully")

if __name__ == "__main__":
    test_full_monitoring()
    print("\n✅ Integration test passed")
```

## GUI Testing

Manual GUI testing procedures.

### Test Checklist

- [ ] **Startup**
  - [ ] Window opens without errors
  - [ ] Title bar shows "System Activity Monitor"
  - [ ] Platform name displays correctly
  - [ ] All buttons are enabled except "Stop Monitoring"

- [ ] **Keyboard Monitoring**
  - [ ] Checkbox can be toggled
  - [ ] After start: 5+ events when typing "test"
  - [ ] Events show correct key names
  - [ ] Shows both pressed and released events

- [ ] **Mouse Monitoring**
  - [ ] Checkbox can be toggled
  - [ ] After start: Movement events appear while moving
  - [ ] Click event appears on button click
  - [ ] Scroll events appear on scroll

- [ ] **Screenshot Capture**
  - [ ] Interval spinbox works (1-300)
  - [ ] Manual capture button takes screenshot immediately
  - [ ] Interval capture takes screenshots at set interval
  - [ ] Screenshot files are valid PNG

- [ ] **Control Flow**
  - [ ] Can't change settings during monitoring
  - [ ] Start button disabled during monitoring
  - [ ] Stop button enabled during monitoring
  - [ ] Stop button disabled when not monitoring

- [ ] **Tab Display**
  - [ ] "Keyboard Events" shows keyboard events
  - [ ] "Mouse Events" shows mouse events
  - [ ] "System Information" shows platform info
  - [ ] Tabs scroll when content overflows

- [ ] **Export**
  - [ ] Export button opens dialog
  - [ ] Creates JSON and CSV files
  - [ ] Files contain correct data
  - [ ] File dialog closes after export

- [ ] **Data Folder**
  - [ ] "Open Data Folder" button opens explorer/finder
  - [ ] Correct folder path shown
  - [ ] Logs, screenshots, and exports visible

- [ ] **Close**
  - [ ] "X" button closes application
  - [ ] Prompt if monitoring is active
  - [ ] All cleanup occurs (monitors stop)

### Visual Testing

Compare against [Design Mockup](docs/GUI_MOCKUP.md):

- [ ] Layout matches mockup
- [ ] Colors are consistent
- [ ] Fonts are readable
- [ ] Buttons are appropriately sized
- [ ] No overlapping elements

## Platform-Specific Testing

### Windows Testing

```batch
@echo off
REM Test on Windows 10/11
REM 1. Standard user mode
python main.py

REM 2. Administrator mode
REM Right-click Command Prompt -> Run as administrator
python main.py

REM 3. Test keyboard monitoring with Ctrl+C
REM 4. Test system key combinations (Windows+E, Alt+Tab)

REM 5. Test file access
dir "%USERPROFILE%\Documents\ActivityMonitor"
```

Specific tests:
- [ ] Runs in standard user mode
- [ ] Runs with admin privileges
- [ ] System shortcuts partially captured
- [ ] Files accessible via Explorer
- [ ] Long file paths supported

### Linux Testing

```bash
#!/bin/bash
# Test on Ubuntu, Debian, Fedora

# Test 1: Without input group
python3 main.py
# Expected: Keyboard may not work, mouse/screenshots should work

# Test 2: With input group
groups $USER | grep input
# If not present:
sudo usermod -a -G input $USER
newgrp input

python3 main.py
# Expected: Full functionality

# Test 3: X11 vs Wayland
echo $XDG_SESSION_TYPE
# If wayland, test with XWayland

# Test 4: File permissions
ls -la ~/ActivityMonitor/
chmod 755 ~/ActivityMonitor
```

Specific tests:
- [ ] Works with and without input group
- [ ] Works on X11
- [ ] Partial support on Wayland
- [ ] File permissions correct
- [ ] Long file paths supported (255+ chars)

### macOS Testing

```bash
#!/bin/bash
# Test on macOS Catalina, Big Sur, Monterey

# Test 1: First run (permissions prompt)
python3 main.py
# Expected: Accessibility permission prompt

# Test 2: Grant permission
# System Settings > Privacy & Security > Accessibility
# Select Python and enable

# Test 3: Restart app
python3 main.py
# Expected: Full functionality

# Test 4: M1/M2 Silicon
arch
python3 -c "import platform; print(platform.processor())"

# Test 5: File access
ls -la ~/ActivityMonitor/
```

Specific tests:
- [ ] Permission prompt appears on first run
- [ ] After permission grant, monitoring works
- [ ] Works on Intel Macs
- [ ] Works on Apple Silicon (M1/M2)
- [ ] File permissions correct
- [ ] Terminal app permission sufficient

## Performance Testing

### CPU Usage

Monitor CPU during different operations:

```bash
# Terminal 1: Run application
python3 main.py

# Terminal 2: Monitor processes
top -p $(pgrep -f "python.*main.py")
# Windows: Task Manager > App tab
# macOS: Activity Monitor
```

Baseline expectations:
- **At rest**: <1% CPU
- **Keyboard monitoring**: <2% CPU
- **Mouse movement**: 2-5% CPU (high event volume)
- **Screenshot every 30s**: <1% CPU (periodic spike during capture)

### Memory Usage

```bash
# Monitor memory over time
# Linux
ps aux | grep main.py
# Check RSS column

# macOS
ps -o rss= -p $(pgrep -f "python.*main.py")

# Windows
# Task Manager > Details > Memory column
```

Expected memory:
- **Startup**: ~100-150 MB
- **Idle monitoring**: ~120-180 MB
- **After 1 hour**: <300 MB

### Disk Usage

```bash
# Check log file growth
du -sh ~/ActivityMonitor/logs

# Check screenshot folder
du -sh ~/ActivityMonitor/screenshots

# Typical rates
# Logs: ~100 KB per day (keyboard + mouse)
# Screenshots: ~500 KB per screenshot at default resolution
```

## Security Testing

### Logging Sensitive Input

**Test**: Keyboard monitor does NOT capture passwords

Manual test:
1. Enable keyboard monitoring
2. Click in a password field (browser or application)
3. Type a password (fake/test): `TestPassword123!`
4. Check keyboard logs

Verification:
- [ ] Keys are logged (expected)
- [ ] No special redaction occurs
- [ ] User responsible for securing logs
- [ ] README advises clearing logs

### File Permissions

Verify file security:

```bash
# Linux/macOS
ls -la ~/ActivityMonitor/logs/

# Should show:
# drwx------ (700) for directories
# -rw------- (600) for files
# Owner: current user

# If permissions are wrong:
chmod 700 ~/ActivityMonitor
chmod 700 ~/ActivityMonitor/logs
chmod 700 ~/ActivityMonitor/screenshots
chmod 700 ~/ActivityMonitor/exports
chmod 600 ~/ActivityMonitor/logs/*
chmod 600 ~/ActivityMonitor/screenshots/*
```

Expected:
- [ ] Only current user can read logs
- [ ] No world-readable permissions
- [ ] Secure by default

### No Hidden Network Activity

Verify no data leaves the system:

```bash
# Monitor network traffic
sudo tcpdump -i any -w activity_monitor.pcap &
python3 main.py
# ... run for 1 minute ...
# Stop tcpdump with Ctrl+C

# Analyze with Wireshark
# Expected: No outbound connections
```

Verification:
- [ ] No DNS queries to unknown domains
- [ ] No HTTP/HTTPS requests
- [ ] No server connections
- [ ] All data local

## Automated Test Suite

Create `tests/run_all_tests.py`:

```python
#!/usr/bin/env python3
"""Run all tests"""
import subprocess
import sys

tests = [
    "tests/test_platform_detector.py",
    "tests/test_file_manager.py",
    "tests/test_screenshot_capturer.py",
]

failed = []
for test in tests:
    print(f"\n{'='*60}")
    print(f"Running: {test}")
    print(f"{'='*60}")
    result = subprocess.run([sys.executable, test])
    if result.returncode != 0:
        failed.append(test)

print(f"\n{'='*60}")
print("SUMMARY")
print(f"{'='*60}")
if failed:
    print(f"❌ {len(failed)} tests failed:")
    for test in failed:
        print(f"  - {test}")
    sys.exit(1)
else:
    print("✅ All tests passed!")
    sys.exit(0)
```

Run:
```bash
python tests/run_all_tests.py
```

## Test Results Template

Document test results:

```markdown
# Test Results - [Date]

## Platform
- OS: [Windows 11 / Ubuntu 22.04 / macOS 13]
- Python: [3.10.5]
- Architecture: [x86_64 / arm64]

## Quick Start Test
- [ ] Keyboard monitoring: PASS / FAIL
- [ ] Mouse monitoring: PASS / FAIL
- [ ] Screenshot capture: PASS / FAIL
- [ ] Export logs: PASS / FAIL

## Unit Tests
- [ ] platform_detector: PASS / FAIL
- [ ] file_manager: PASS / FAIL
- [ ] keyboard_monitor: PASS / FAIL
- [ ] screenshot_capturer: PASS / FAIL

## GUI Tests
- [ ] Startup: PASS / FAIL
- [ ] Controls: PASS / FAIL
- [ ] Display: PASS / FAIL
- [ ] Export: PASS / FAIL

## Performance
- CPU (idle): [X]%
- CPU (monitoring): [X]%
- Memory: [X] MB
- Disk (per day): [X] MB

## Notes
[Any issues, observations, or recommendations]
```

---

**Last Updated**: 2026-01-15
**Test Coverage**: Basic, Integration, GUI, Platform-specific
