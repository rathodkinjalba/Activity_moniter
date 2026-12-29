# Installation Guide

Comprehensive installation instructions for Windows, Linux, and macOS.

## Table of Contents

1. [System Requirements](#system-requirements)
2. [Windows Installation](#windows-installation)
3. [Linux Installation](#linux-installation)
4. [macOS Installation](#macos-installation)
5. [Troubleshooting](#troubleshooting)

## System Requirements

### Minimum Requirements
- **Python**: 3.8 or higher
- **RAM**: 512 MB
- **Disk Space**: 500 MB (including dependencies)
- **Internet Connection**: Required for initial pip installation

### Supported Operating Systems
- Windows 10/11 (64-bit or 32-bit)
- Linux: Ubuntu 18.04+, Debian 10+, Fedora 30+, CentOS 7+
- macOS: 10.15 (Catalina) or higher

## Windows Installation

### Step 1: Install Python

1. Download Python 3.10+ from https://www.python.org/downloads/
2. Run the installer
3. **Important**: Check "Add Python to PATH" during installation
4. Verify installation:
   ```cmd
   python --version
   ```

### Step 2: Download/Clone the Project

Option A - Download ZIP:
```cmd
# Download from GitHub and extract to a folder
cd C:\Users\YourName\Downloads\activity_monitor
```

Option B - Clone with Git:
```cmd
git clone https://github.com/yourusername/activity_monitor.git
cd activity_monitor
```

### Step 3: Create Virtual Environment

```cmd
python -m venv venv
venv\Scripts\activate
```

Expected output:
```
(venv) C:\...\activity_monitor>
```

### Step 4: Install Dependencies

```cmd
pip install -r requirements.txt
```

This installs:
- PyQt6 (GUI framework)
- pynput (Input monitoring)
- Pillow (Screenshot capability)
- psutil (System utilities)

### Step 5: Run the Application

```cmd
python main.py
```

The GUI window should open immediately.

### (Optional) Run as Administrator

For comprehensive keyboard monitoring, run as admin:

1. Create a shortcut to `main.py`
2. Right-click the shortcut → Properties
3. Advanced → Check "Run as administrator"
4. Click OK

Or run from Command Prompt as Admin:
```cmd
# Right-click Command Prompt → Run as administrator
cd C:\...\activity_monitor
venv\Scripts\activate
python main.py
```

## Linux Installation

### Step 1: Install Python

#### Ubuntu/Debian:
```bash
sudo apt-get update
sudo apt-get install python3 python3-pip python3-venv
```

#### Fedora/RHEL:
```bash
sudo dnf install python3 python3-pip
```

#### Arch:
```bash
sudo pacman -S python python-pip
```

Verify installation:
```bash
python3 --version
pip3 --version
```

### Step 2: Install X11 Development Headers

Required for keyboard/mouse monitoring on X11-based systems.

#### Ubuntu/Debian:
```bash
sudo apt-get install libx11-dev
```

#### Fedora/RHEL:
```bash
sudo dnf install libX11-devel
```

#### Arch:
```bash
sudo pacman -S libx11
```

### Step 3: Download/Clone the Project

```bash
cd ~/Downloads
git clone https://github.com/yourusername/activity_monitor.git
cd activity_monitor
```

Or download and extract ZIP:
```bash
cd ~/Downloads
# Extract activity_monitor-main.zip
cd activity_monitor
```

### Step 4: Create Virtual Environment

```bash
python3 -m venv venv
source venv/bin/activate
```

Expected output:
```
(venv) user@computer:~/activity_monitor$
```

### Step 5: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 6: Configure Permissions

For keyboard monitoring without sudo, add your user to the `input` group:

```bash
sudo usermod -a -G input $USER
```

Log out and back in for changes to take effect:
```bash
# Logout and login, or use:
newgrp input
```

Verify:
```bash
groups $USER
# Should include 'input'
```

### Step 7: Run the Application

```bash
python3 main.py
```

The GUI window should open.

### Note on Wayland

If using GNOME on Wayland (instead of X11), keyboard monitoring may require additional permissions:
```bash
# Check which display server:
echo $XDG_SESSION_TYPE
```

If "wayland" is returned:
1. Run with XWayland: Some key capture may work through XWayland compatibility
2. Or switch to X11 session in login screen

## macOS Installation

### Step 1: Install Python

#### Using Homebrew (Recommended):
```bash
# Install Homebrew first if not installed:
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"

# Install Python:
brew install python@3.10
```

#### Or Download Directly:
Download from https://www.python.org/downloads/mac-osx/

Verify installation:
```bash
python3 --version
```

### Step 2: Download/Clone the Project

```bash
cd ~/Downloads
git clone https://github.com/yourusername/activity_monitor.git
cd activity_monitor
```

Or download and extract ZIP:
```bash
cd ~/Downloads
# Extract activity_monitor-main.zip
cd activity_monitor
```

### Step 3: Create Virtual Environment

```bash
python3 -m venv venv
source venv/bin/activate
```

### Step 4: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 5: Grant Accessibility Permissions

**Important**: macOS requires explicit accessibility permission.

1. Run the application once:
   ```bash
   python3 main.py
   ```

2. macOS will prompt: "Activity Monitor would like to access the input monitoring system"
   - Click "Allow"

3. Manual grant (if prompt doesn't appear):
   - System Settings → Privacy & Security → Accessibility
   - Click the "+" button
   - Navigate to: `~/activity_monitor/venv/bin/python3`
   - Or select the terminal application being used
   - Restart the application

4. Verify permission granted:
   ```bash
   # Check accessibility permission
   ls -la ~/Library/Preferences/com.apple.universalaccess.plist
   ```

### Step 6: Run the Application

```bash
python3 main.py
```

The GUI window should open.

### Troubleshooting M1/M2 Macs

If you encounter architecture mismatches:

1. Ensure you're using native Python (not Rosetta 2):
   ```bash
   python3 -c "import platform; print(platform.processor())"
   # Should show 'arm' for native
   ```

2. If needed, install native Python:
   ```bash
   brew install python@3.10 --arch=arm64
   ```

3. Reinstall dependencies:
   ```bash
   pip uninstall -r requirements.txt
   pip install -r requirements.txt --no-binary :all:
   ```

## Desktop Shortcuts/Launchers

### Windows Shortcut

Create a batch file `run_monitor.bat`:
```batch
@echo off
cd /d "%~dp0"
venv\Scripts\python main.py
pause
```

Then create a shortcut to the `.bat` file and optionally set to run as administrator.

### Linux Desktop Launcher

Create `~/.local/share/applications/activity-monitor.desktop`:
```ini
[Desktop Entry]
Version=1.0
Type=Application
Name=Activity Monitor
Comment=System Activity Monitor
Exec=bash -c 'cd ~/activity_monitor && source venv/bin/activate && python3 main.py'
Icon=document-properties
Categories=System;Utility;
Terminal=false
```

Then run:
```bash
update-desktop-database ~/.local/share/applications
```

Launch from application menu.

### macOS App Bundle

Create `ActivityMonitor.command`:
```bash
#!/bin/bash
cd "$(dirname "$0")"
source venv/bin/activate
python3 main.py
```

Make executable:
```bash
chmod +x ActivityMonitor.command
```

## Verification

After installation, verify the setup:

```bash
# Windows
python main.py

# Linux
python3 main.py

# macOS
python3 main.py
```

Expected behavior:
1. GUI window opens
2. Status shows "Ready to start monitoring"
3. Platform name displayed
4. All buttons functional

## Uninstallation

### Complete Removal

#### Windows:
```cmd
# Deactivate virtual environment
deactivate

# Delete project folder
rmdir /s activity_monitor
```

#### Linux/macOS:
```bash
# Deactivate virtual environment
deactivate

# Delete project folder
rm -rf ~/activity_monitor
```

### Remove from System

If installed system-wide (not recommended):
```bash
# Windows (Command Prompt as Admin)
pip uninstall PyQt6 pynput Pillow psutil python-json-logger

# Linux/macOS
pip3 uninstall PyQt6 pynput Pillow psutil python-json-logger
```

## Common Issues

### "Python is not recognized"

**Windows**: Python not in PATH
- Uninstall Python
- Reinstall with "Add Python to PATH" checked

**Linux/macOS**: Using wrong command
- Use `python3` instead of `python`

### "ModuleNotFoundError: No module named 'PyQt6'"

**Solution**:
```bash
# Make sure virtual environment is activated
source venv/bin/activate  # Linux/macOS
# or
venv\Scripts\activate     # Windows

# Reinstall dependencies
pip install -r requirements.txt
```

### Permission Denied on Linux

**Solution**:
```bash
sudo usermod -a -G input $USER
# Log out and back in
```

### macOS Accessibility Permission

**Solution**:
1. System Settings → Privacy & Security → Accessibility
2. Find "python3" or terminal application
3. Grant permission
4. Restart application

### Virtual Environment Issues

**Reset virtual environment**:
```bash
# Remove old venv
rm -rf venv          # Linux/macOS
rmdir /s venv        # Windows

# Create new one
python3 -m venv venv  # Linux/macOS
python -m venv venv   # Windows

# Activate and reinstall
source venv/bin/activate
pip install -r requirements.txt
```

## Next Steps

After successful installation:
1. Read [README.md](README.md) for usage guide
2. Check [PERMISSIONS.md](PERMISSIONS.md) for platform details
3. See [TESTING.md](TESTING.md) for testing procedures
4. Review [BUILD.md](BUILD.md) for creating executables

---

**Installation Verified**: 2026-01-15
**Tested On**: Windows 11, Ubuntu 22.04, macOS 13
