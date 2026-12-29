# Platform-Specific Permissions Guide

This document details the permissions required for each platform to enable full monitoring capabilities.

## Table of Contents

1. [Windows Permissions](#windows-permissions)
2. [Linux Permissions](#linux-permissions)
3. [macOS Permissions](#macos-permissions)
4. [Permission Verification](#permission-verification)
5. [Troubleshooting](#troubleshooting)

## Windows Permissions

### Administrator Privileges

**Keyboard Monitoring**:
- Works with standard user privileges
- Admin privileges recommended for comprehensive key capture
- Some system-level keys require elevated privileges

**Mouse Monitoring**:
- Works with standard user privileges
- No special permissions needed

**Screenshot Capture**:
- Works with standard user privileges
- No special permissions needed

### How to Run as Administrator

#### Method 1: Command Prompt

1. Press `Win + R`
2. Type `cmd` and press `Ctrl + Shift + Enter`
3. Navigate to project:
   ```cmd
   cd C:\Users\YourName\Downloads\activity_monitor
   venv\Scripts\activate
   python main.py
   ```

#### Method 2: Create Shortcut

1. Right-click on `main.py`
2. Select "Send to" → "Desktop (create shortcut)"
3. Right-click the shortcut → Properties
4. Click "Advanced" button
5. Check "Run as administrator"
6. Click OK twice
7. Double-click to run

#### Method 3: Task Scheduler

1. Open Task Scheduler
2. Create Basic Task
3. Name: "Activity Monitor"
4. Trigger: "At log on"
5. Action: Start a program
6. Program: `C:\...\venv\Scripts\python.exe`
7. Arguments: `main.py`
8. Check "Run with highest privileges"

### Registry Permissions

The application does not require registry modifications. All data is stored in user's Documents folder.

### File System Permissions

Ensure write access to:
```
C:\Users\YourName\Documents\ActivityMonitor\
```

If you encounter permission issues:
1. Right-click folder → Properties
2. Security tab
3. Click your username → Edit
4. Select "Full Control"
5. Apply → OK

### UAC (User Account Control)

The application respects Windows UAC:
- UAC may prompt when running with elevated privileges
- Click "Yes" to allow
- Application is digitally unsigned (expected for open-source)

## Linux Permissions

### Input Group Permission

**Required for**: Keyboard and mouse monitoring without root

### Setup Steps

1. Add user to `input` group:
   ```bash
   sudo usermod -a -G input $USER
   ```

2. Log out and back in:
   ```bash
   # Option A: Log out from GUI and back in
   # Option B: Use newgrp command
   newgrp input
   ```

3. Verify group membership:
   ```bash
   groups $USER
   # Should show: user adm ... input
   ```

### Input Device Access

The application monitors input devices at:
```
/dev/input/event*
/dev/input/mice
```

Permissions are automatically available via `input` group membership.

### Udev Rules (Alternative)

If group assignment doesn't work:

1. Create `/etc/udev/rules.d/99-input-monitor.rules`:
   ```bash
   sudo bash -c 'cat > /etc/udev/rules.d/99-input-monitor.rules << EOF
   # Input device access for Activity Monitor
   SUBSYSTEM=="input", MODE="0666"
   EOF
   '
   ```

2. Reload udev rules:
   ```bash
   sudo udevadm control --reload-rules
   sudo udevadm trigger
   ```

3. Reconnect input devices or reboot

### X11 vs Wayland

#### X11 (Standard)

Full support with proper permissions (input group)

Check:
```bash
echo $XDG_SESSION_TYPE
# Output: x11
```

#### Wayland (GNOME 3.14+)

Partial support through XWayland compatibility:

Check:
```bash
echo $XDG_SESSION_TYPE
# Output: wayland
```

Workaround:
1. Switch to X11 session:
   - Log out
   - Click username
   - Click ⚙️ icon
   - Select "GNOME on Xorg"
   - Log in

2. Or grant Wayland-specific permissions:
   ```bash
   sudo bash -c 'cat >> /etc/security/limits.d/input.conf << EOF
   # Input device monitoring
   @input - memlock unlimited
   @input - msgqueue unlimited
   EOF
   '
   ```

### File System Permissions

Default storage location: `~/ActivityMonitor/`

Ensure write access:
```bash
# Check permissions
ls -ld ~/ActivityMonitor

# If not writable, fix:
chmod 755 ~/ActivityMonitor
```

### AppArmor/SELinux

**AppArmor** (Ubuntu):
- Application runs in user context (confined)
- May restrict access to input devices
- Check in AppArmor logs:
  ```bash
  sudo grep -i activity /var/log/kern.log
  ```

**SELinux** (Fedora/RHEL):
- May restrict application execution
- Check status:
  ```bash
  getenforce
  ```

Workaround:
```bash
# Temporarily set to permissive (logs only, doesn't block)
sudo semanage permissive -a python_t
```

## macOS Permissions

### Accessibility Permission

**Critical**: macOS requires explicit accessibility permission for keyboard and mouse monitoring.

### Automatic Permission Prompt

On first run:
1. Run the application:
   ```bash
   python3 main.py
   ```

2. macOS displays: "Activity Monitor would like to access the input monitoring system"

3. Click "Allow" or "Open System Settings"

4. If prompted: Enter your password and click "Install Helper"

### Manual Permission Grant

If automatic prompt doesn't appear:

#### Method 1: System Settings

1. Open **System Settings**
2. Navigate to **Privacy & Security**
3. Scroll left sidebar to **Accessibility**
4. Click the "+" button in the right panel
5. Navigate and select **Python** executable:
   - Path: `/Users/YourName/activity_monitor/venv/bin/python3`
6. Or select the terminal application
7. Restart the application

#### Method 2: Terminal (Programmatic)

```bash
# Check if permission is granted
sqlite3 ~/Library/Application\ Support/com.apple.sharedfilelist.plist \
  "SELECT * FROM ZNAMEDENTITIES WHERE ZAPP LIKE '%python%';"

# Grant permission (creates entry if needed)
# This requires running as sudo once:
sudo chmod +a 'group:com.apple.access_control_clients allow search,add_file,write,delete' \
  ~/Library/Application\ Support/
```

#### Method 3: TCC Database Edit

**Advanced**: Direct modification of TCC (Transparency Consent & Control) database:

```bash
# Reset TCC database to clear old entries
rm ~/Library/Application\ Support/com.apple.sharedfilelist.plist

# Or specific to our app:
sqlite3 ~/Library/Application\ Support/com.apple.sharedfilelist.plist \
  "DELETE FROM ZNAMEDENTITIES WHERE ZAPP LIKE '%python%';"
```

Then restart the application and grant permission.

### Verifying Permission

Check if permission is granted:

```bash
# Check TCC database
sqlite3 ~/Library/Application\ Support/com.apple.sharedfilelist.plist \
  "SELECT ZAPP FROM ZNAMEDENTITIES WHERE ZSERVICE='kTCCServiceAccessibility';"

# Should output python path if granted
```

### File System Permissions

Default storage location: `~/ActivityMonitor/`

Ensure write access:
```bash
chmod 755 ~/ActivityMonitor
chmod 755 ~/ActivityMonitor/logs
chmod 755 ~/ActivityMonitor/screenshots
chmod 755 ~/ActivityMonitor/exports
```

### Gatekeeper & Code Signing

The unsigned Python application may trigger Gatekeeper:

**First Run Only**:
1. Right-click `main.py` or terminal window
2. Select "Open"
3. Click "Open" in the security dialog

Subsequent runs won't require this.

### Privacy & Security Settings

**Notifications**:
- May prompt for notification permission
- Safe to allow or deny based on preference

**Screen Recording**:
- Not required (application doesn't use Screen Recording API)

**Full Disk Access**:
- Not required for standard operation
- Only if you have restricted access to Documents folder

If needed:
1. System Settings → Privacy & Security → Full Disk Access
2. Click "+"
3. Select the terminal application or Python executable
4. Restart

### M1/M2 Silicon Macs

Additional considerations:

```bash
# Verify architecture
arch
# Output: arm64 (native) or i386 (Rosetta 2)

# Install native Python (recommended)
brew install python@3.11
# Or download from https://www.python.org/downloads/mac-osx/ (Apple Silicon version)

# Check Python architecture
python3 -c "import platform; print(platform.processor())"
```

### Keyboard Layout

Some keyboard layouts may not map correctly:

1. Install system input sources:
   - System Settings → Keyboard → Input Sources
   - Add desired layouts

2. If keys aren't recognized:
   - Try US keyboard layout temporarily
   - Report issue with keyboard layout name

## Permission Verification

### Windows

```batch
# Check if running as admin
net session >nul 2>&1
if %errorLevel% == 0 (
    echo Administrator privileges confirmed
) else (
    echo Not running as administrator
)
```

### Linux

```bash
# Check input group membership
groups $USER | grep input

# Check input device access
ls -la /dev/input/event*

# Check udev rules
cat /etc/udev/rules.d/*input*.rules
```

### macOS

```bash
# Check accessibility permission
sqlite3 ~/Library/Application\ Support/com.apple.sharedfilelist.plist \
  "SELECT ZAPP FROM ZNAMEDENTITIES WHERE ZSERVICE='kTCCServiceAccessibility';"

# Check full disk access
sqlite3 ~/Library/Application\ Support/com.apple.sharedfilelist.plist \
  "SELECT ZAPP FROM ZNAMEDENTITIES WHERE ZSERVICE='kTCCServiceSystemPolicyAllFiles';"
```

## Troubleshooting

### No Keyboard Events Captured

**Windows**:
- Try running as administrator
- Check if admin privileges help
- Some system shortcuts may still not be captured

**Linux**:
```bash
# Verify input group
id $USER | grep input

# If not present:
sudo usermod -a -G input $USER
newgrp input
```

**macOS**:
1. Verify accessibility permission granted:
   ```bash
   sqlite3 ~/Library/Application\ Support/com.apple.sharedfilelist.plist \
     "SELECT ZAPP FROM ZNAMEDENTITIES WHERE ZSERVICE='kTCCServiceAccessibility';"
   ```

2. If not listed, restart application and grant permission
3. Or manually add permission (see macOS section above)

### "Operation not permitted" (Linux)

```bash
# Likely missing input group permission
sudo usermod -a -G input $USER

# Log out and back in, or:
newgrp input

# Restart application
python3 main.py
```

### Permission Denied Creating Logs (All Platforms)

```bash
# Check directory permissions
ls -la ~/ActivityMonitor/

# Fix permissions
chmod 755 ~/ActivityMonitor
chmod 755 ~/ActivityMonitor/logs
chmod 755 ~/ActivityMonitor/screenshots
```

### macOS: "Not permitted to send input events"

1. Restart application after granting accessibility permission
2. Or restart computer if permission change made
3. Verify permission in System Settings

---

**Last Updated**: 2026-01-15
**Tested On**: Windows 11, Ubuntu 22.04, macOS 13
