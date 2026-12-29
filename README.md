# System Activity Monitor

A professional, cross-platform desktop application for monitoring system activity with explicit user consent. Captures keyboard events, mouse activity, and screenshots with a modern GUI interface.

## Features

### Core Functionality
- **Keyboard Monitoring**: Capture key press and release events with timestamps
- **Mouse Monitoring**: Track mouse movement, clicks, and scrolling
- **Screenshot Capture**: Manual or interval-based automatic screenshots
- **Data Export**: Export logs in JSON and CSV formats
- **Real-time Monitoring**: Live event display in the GUI

### Cross-Platform Support
- Windows 10/11
- Linux (Ubuntu, Debian, Fedora, etc.)
- macOS 10.15+

### Security & Privacy
- **Explicit Consent**: Application requires user interaction to start monitoring
- **Local Storage**: All data saved locally on user's machine
- **No Hidden Monitoring**: Transparent status display
- **Configurable Capture**: Users control what gets monitored
- **Clear Recording Indicator**: Status label shows "Monitoring active"

## Project Structure

```
activity_monitor/
├── src/
│   ├── __init__.py                 # Package initialization
│   ├── platform_detector.py        # OS detection and admin checks
│   ├── file_manager.py             # Log/screenshot management
│   ├── keyboard_monitor.py         # Keyboard event capture
│   ├── mouse_monitor.py            # Mouse event capture
│   ├── screenshot_capturer.py      # Screenshot functionality
│   └── gui.py                      # PyQt6 GUI application
├── main.py                         # Application entry point
├── requirements.txt                # Python dependencies
├── README.md                       # This file
├── INSTALL.md                      # Installation instructions
├── PERMISSIONS.md                  # Platform-specific permissions
├── TESTING.md                      # Testing guide
└── BUILD.md                        # Executable packaging

```

## Installation

### Prerequisites
- Python 3.8 or higher
- pip (Python package manager)

### Quick Start

#### Windows
```bash
# Clone or download the project
cd activity_monitor

# Create virtual environment
python -m venv venv
venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Run the application
python main.py
```

#### Linux
```bash
cd activity_monitor

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Run the application
python3 main.py
```

#### macOS
```bash
cd activity_monitor

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Run the application
python3 main.py
```

## Platform-Specific Requirements

### Windows
- No special permissions needed for basic functionality
- Admin privileges recommended for comprehensive keyboard monitoring
- Run as Administrator: Right-click → "Run as administrator"

### Linux
- Keyboard monitoring may require `sudo` on some distributions
- Or add your user to the `input` group:
  ```bash
  sudo usermod -a -G input $USER
  # Log out and back in for group changes to take effect
  ```

### macOS
- **Important**: macOS requires explicit accessibility permissions
- First run will prompt you to grant permissions
- Manual grant: System Settings → Privacy & Security → Accessibility
- Select Activity Monitor and enable it

## Usage Guide

### Starting the Application
```bash
python main.py
```

### Basic Workflow

1. **Configure Monitoring**
   - Check boxes for: Keyboard, Mouse, Screenshots
   - Set screenshot interval (1-300 seconds)

2. **Start Monitoring**
   - Click "▶ Start Monitoring"
   - Status shows "● Monitoring active"
   - All checkboxes are disabled during monitoring

3. **View Events**
   - Keyboard Events tab: Shows key presses/releases with timestamps
   - Mouse Events tab: Shows clicks, movement, scrolling
   - System Information tab: Shows platform and data location

4. **Capture Screenshots**
   - Automatic: Enable "Capture Screenshots" with desired interval
   - Manual: Click "📷 Capture Now" anytime

5. **Export Data**
   - Click "💾 Export Logs" to save all logs as JSON and CSV
   - Both keyboard and mouse events are exported

6. **Stop Monitoring**
   - Click "⏹ Stop Monitoring"
   - Status shows "● Monitoring stopped"
   - All controls re-enabled

### Data Storage

Default storage locations:
- **Windows**: `C:\Users\YourName\Documents\ActivityMonitor\`
- **Linux**: `~/ActivityMonitor/`
- **macOS**: `~/ActivityMonitor/`

Subdirectories:
- `logs/`: JSONL log files (one per day, per type)
- `screenshots/`: PNG screenshot files
- `exports/`: JSON and CSV exports

### Log File Format

#### Keyboard Events (keyboard_YYYYMMDD.jsonl)
```json
{"timestamp": "2026-01-15T14:30:45.123", "type": "keyboard", "key": "a", "event": "pressed"}
{"timestamp": "2026-01-15T14:30:45.234", "type": "keyboard", "key": "a", "event": "released"}
```

#### Mouse Events (mouse_YYYYMMDD.jsonl)
```json
{"timestamp": "2026-01-15T14:30:50.456", "type": "mouse", "position": {"x": 1024, "y": 768}, "button": "left", "event": "pressed"}
{"timestamp": "2026-01-15T14:30:52.789", "type": "mouse", "position": {"x": 1050, "y": 760}, "button": "none", "event": "moved"}
```

## Configuration

### Environment Variables

Create a `.env` file in the project root (optional):
```bash
MONITOR_BASE_PATH=/custom/path          # Custom data storage location
LOG_LEVEL=INFO                          # Logging level (DEBUG, INFO, WARNING, ERROR)
```

### Keyboard Monitoring

Supported key formats in logs:
- Regular keys: `a`, `b`, `0`, `1`
- Special keys: `shift`, `ctrl`, `alt`, `cmd`
- Function keys: `f1`, `f2`, `f12`
- Navigation: `up`, `down`, `left`, `right`, `home`, `end`
- Control: `enter`, `tab`, `backspace`, `delete`, `esc`

### Mouse Monitoring

Mouse event types:
- `clicked`: Button press/release
- `moved`: Mouse position change
- `scrolled`: Scroll wheel activity

Buttons: `left`, `right`, `middle`

## API Reference

### KeyboardMonitor
```python
from src.keyboard_monitor import KeyboardMonitor

def on_key_event(key: str, event_type: str):
    print(f"{key} {event_type}")

monitor = KeyboardMonitor(on_key_event)
monitor.start()
# ... monitoring active ...
monitor.stop()
```

### MouseMonitor
```python
from src.mouse_monitor import MouseMonitor

def on_mouse_event(x: int, y: int, button: str, event_type: str):
    print(f"Mouse at {x},{y}: {button} {event_type}")

monitor = MouseMonitor(on_mouse_event)
monitor.start()
# ... monitoring active ...
monitor.stop()
```

### ScreenshotCapturer
```python
from src.screenshot_capturer import ScreenshotCapturer

def on_screenshot(path):
    print(f"Screenshot saved: {path}")

capturer = ScreenshotCapturer(on_screenshot)
capturer.capture_now()

# Or interval-based
capturer.start_interval_capture(interval_seconds=30)
# ... capturing every 30 seconds ...
capturer.stop_interval_capture()
```

### FileManager
```python
from src.file_manager import FileManager

fm = FileManager()

# Save event
fm.save_keyboard_event("a", "pressed")
fm.save_mouse_event(100, 200, "left", "clicked")

# Export
json_path = fm.export_to_json("keyboard", days=7)
csv_path = fm.export_to_csv("mouse", days=7)

# Get summary
summary = fm.get_log_summary()
print(summary)

# Cleanup
fm.cleanup_old_files(days=30)
```

## Troubleshooting

### "Permission Denied" on Linux
**Solution**: Add your user to the input group
```bash
sudo usermod -a -G input $USER
# Log out and back in
```

### macOS Accessibility Permission
**Issue**: Keyboard/mouse monitoring not working
**Solution**: 
1. System Settings → Privacy & Security → Accessibility
2. Click the "+" button
3. Navigate to the application and select it
4. Restart the application

### No Screenshots Being Captured
**Check**:
1. "Capture Screenshots" checkbox is enabled
2. Screenshot interval is set (minimum 1 second)
3. User has write permissions to the data directory

### High CPU Usage
**Solutions**:
1. Increase screenshot interval (or disable)
2. Disable mouse movement tracking in code if not needed
3. Check system resources with Activity Monitor/Task Manager

### Cannot Find Logs
**Check**: 
1. Click "📁 Open Data Folder" in the GUI
2. Or manually navigate to:
   - Windows: `C:\Users\YourName\Documents\ActivityMonitor`
   - Linux/macOS: `~/ActivityMonitor`

## Security Considerations

### Design Principles
- **Transparency**: Status always shows monitoring state
- **Consent-based**: User must actively enable monitoring
- **Local Storage**: No data sent to servers
- **User Control**: Easy stop/start, clear configuration options

### Best Practices
- Only run when authorized for authorized testing
- Obtain explicit written consent for authorized testing scenarios
- Do not use on shared computers without all users' consent
- Regularly review and delete logs as needed
- Use strong file system permissions on data directory

### Data Sensitivity
- Logs may contain sensitive information
- Do not share log files unnecessarily
- Clear logs after authorized testing is complete
- Consider file encryption for sensitive data directories

## Limitations & Honest Limitations

### Platform-Specific Notes

**Windows**:
- Keyboard monitoring works with and without admin privileges
- Some system-level keys may not be captured (Windows key combinations)

**Linux**:
- May need special permissions (input group) for keyboard monitoring
- Display server type (X11/Wayland) may affect functionality
- Some desktop environments may have privacy settings

**macOS**:
- Requires explicit Accessibility permission grant
- Some system shortcuts may not be capturable
- Not supported on M1 Macs without Rosetta 2

### General Limitations
- Keyboard buffer overflow may cause missed events under extreme load
- Mouse movement tracking generates high event volume
- Screenshots are CPU-intensive; use cautiously
- Application must remain focused for keyboard capture on some systems

## Testing

See [TESTING.md](TESTING.md) for comprehensive testing guide.

Quick test:
```bash
python main.py
```

1. Enable Keyboard monitoring
2. Click "Start Monitoring"
3. Type some characters
4. Check "Keyboard Events" tab
5. Click "Stop Monitoring"

## Building Executables

See [BUILD.md](BUILD.md) for instructions on creating standalone executables using PyInstaller.

## Contributing

Guidelines for contributing:
1. Follow PEP 8 style guide
2. Add tests for new features
3. Update documentation
4. Test on all platforms (Windows, Linux, macOS)

## License

This project is provided as-is for authorized security testing, educational purposes, and legitimate monitoring applications. Users are responsible for ensuring compliance with all applicable laws and obtaining necessary consent.

## Disclaimer

This application is designed for authorized use only. The authors are not responsible for misuse of this application. Users must:
- Obtain explicit consent before monitoring any system or user
- Comply with all applicable laws and regulations
- Use this application only for legitimate purposes
- Not use for unauthorized surveillance or monitoring

## Technical Stack

- **Python**: 3.8+
- **PyQt6**: Cross-platform GUI framework
- **pynput**: Low-level input/output control
- **Pillow**: Image processing for screenshots
- **psutil**: System utilities

## Support

For issues or questions:
1. Check [TROUBLESHOOTING.md](README.md#troubleshooting)
2. Review [TESTING.md](TESTING.md)
3. Check platform-specific instructions in [PERMISSIONS.md](PERMISSIONS.md)

## Version History

**v1.0.0** (2026-01-15)
- Initial release
- Cross-platform support (Windows, Linux, macOS)
- Keyboard, mouse, and screenshot monitoring
- JSON/CSV export functionality
- Modern PyQt6 GUI

---

**Last Updated**: 2026-01-15
**Maintained By**: Development Team
