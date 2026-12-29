# Build & Packaging Guide

Create standalone executable files for distribution without requiring Python installation.

## Table of Contents

1. [PyInstaller Installation](#pyinstaller-installation)
2. [Building Executables](#building-executables)
3. [Platform-Specific Builds](#platform-specific-builds)
4. [Distribution](#distribution)
5. [Troubleshooting](#troubleshooting)

## PyInstaller Installation

PyInstaller converts Python applications to standalone executables.

### Install PyInstaller

```bash
# Activate virtual environment
source venv/bin/activate       # Linux/macOS
venv\Scripts\activate          # Windows

# Install PyInstaller
pip install PyInstaller==6.1.0
```

### Verify Installation

```bash
pyinstaller --version
# Output: 6.1.0 or similar
```

## Building Executables

### Basic Build (All Platforms)

```bash
# Activate venv
source venv/bin/activate

# Build single executable
pyinstaller --onefile --name ActivityMonitor --icon=icon.png main.py
```

### Advanced Build (Recommended)

Create `build_config.spec`:

```python
# -*- mode: python ; coding: utf-8 -*-
import sys
from PyInstaller.utils.hooks import collect_submodules

block_cipher = None

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    datas=[],
    hiddenimports=['src.gui', 'src.keyboard_monitor', 'src.mouse_monitor', 
                   'src.screenshot_capturer', 'src.file_manager', 'src.platform_detector'],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludedimports=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='ActivityMonitor',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
```

Build:
```bash
pyinstaller build_config.spec --onefile
```

## Platform-Specific Builds

### Windows Build

#### Prerequisites
- Visual C++ Build Tools (for some dependencies)
- Administrator privileges recommended

#### Build Script (build.bat)

```batch
@echo off
setlocal enabledelayedexpansion

echo.
echo ========================================
echo Activity Monitor Windows Build
echo ========================================
echo.

REM Activate virtual environment
if exist venv\Scripts\activate.bat (
    call venv\Scripts\activate.bat
) else (
    echo Error: Virtual environment not found
    echo Run: python -m venv venv
    exit /b 1
)

REM Check PyInstaller
where pyinstaller >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo Installing PyInstaller...
    pip install PyInstaller
)

REM Clean previous builds
if exist dist (
    rmdir /s /q dist
)
if exist build (
    rmdir /s /q build
)
if exist ActivityMonitor.spec (
    del ActivityMonitor.spec
)

echo Building executable...
pyinstaller --onefile ^
    --name ActivityMonitor ^
    --windowed ^
    --icon=icon.ico ^
    --add-data="src:src" ^
    main.py

if %ERRORLEVEL% EQU 0 (
    echo.
    echo ========================================
    echo Build successful!
    echo Executable: dist\ActivityMonitor.exe
    echo ========================================
) else (
    echo Build failed!
    exit /b 1
)

pause
```

Run:
```batch
build.bat
```

#### Create Windows Icon

Convert PNG to ICO:
```bash
# Using ImageMagick
convert icon.png -define icon:auto-resize=256,128,96,64,48,32,16 icon.ico

# Or online: https://convertio.co/png-ico/
```

### Linux Build

#### Build Script (build.sh)

```bash
#!/bin/bash

echo "========================================"
echo "Activity Monitor Linux Build"
echo "========================================"
echo ""

# Activate virtual environment
if [ -d "venv" ]; then
    source venv/bin/activate
else
    echo "Error: Virtual environment not found"
    echo "Run: python3 -m venv venv"
    exit 1
fi

# Check PyInstaller
if ! command -v pyinstaller &> /dev/null; then
    echo "Installing PyInstaller..."
    pip install PyInstaller
fi

# Clean previous builds
rm -rf dist build *.spec

echo "Building executable..."
pyinstaller --onefile \
    --name ActivityMonitor \
    --add-data "src:src" \
    main.py

if [ $? -eq 0 ]; then
    echo ""
    echo "========================================"
    echo "Build successful!"
    echo "Executable: dist/ActivityMonitor"
    echo "========================================"
    
    # Optional: Create desktop launcher
    cat > ActivityMonitor.desktop << 'EOF'
[Desktop Entry]
Version=1.0
Type=Application
Name=Activity Monitor
Comment=System Activity Monitor
Exec=$(pwd)/dist/ActivityMonitor
Icon=document-properties
Categories=System;Utility;
Terminal=false
EOF
    
    echo "Desktop launcher created: ActivityMonitor.desktop"
else
    echo "Build failed!"
    exit 1
fi
```

Run:
```bash
chmod +x build.sh
./build.sh
```

### macOS Build

#### Prerequisites
```bash
brew install python@3.11
brew install create-dmg  # For DMG creation
```

#### Build Script (build.sh)

```bash
#!/bin/bash

echo "========================================"
echo "Activity Monitor macOS Build"
echo "========================================"
echo ""

# Activate virtual environment
if [ -d "venv" ]; then
    source venv/bin/activate
else
    echo "Error: Virtual environment not found"
    echo "Run: python3 -m venv venv"
    exit 1
fi

# Check PyInstaller
if ! command -v pyinstaller &> /dev/null; then
    echo "Installing PyInstaller..."
    pip install PyInstaller
fi

# Clean previous builds
rm -rf dist build *.spec

echo "Building executable..."
pyinstaller --onefile \
    --windowed \
    --name ActivityMonitor \
    --add-data "src:src" \
    --osx-bundle-identifier "com.example.activity-monitor" \
    main.py

if [ $? -eq 0 ]; then
    echo ""
    echo "========================================"
    echo "Build successful!"
    echo "Application: dist/ActivityMonitor.app"
    echo "========================================"
    
    # Optional: Code signing
    if [ ! -z "$CODE_SIGN_IDENTITY" ]; then
        echo "Signing application..."
        codesign --deep --force --verify --verbose --sign "$CODE_SIGN_IDENTITY" \
            dist/ActivityMonitor.app
    fi
    
    # Optional: Create DMG
    if command -v create-dmg &> /dev/null; then
        echo "Creating DMG..."
        create-dmg \
            --volname "ActivityMonitor" \
            --window-pos 200 120 \
            --window-size 600 400 \
            --icon-size 100 \
            ActivityMonitor.dmg \
            dist/ActivityMonitor.app
        
        echo "DMG created: ActivityMonitor.dmg"
    fi
else
    echo "Build failed!"
    exit 1
fi
```

Run:
```bash
chmod +x build.sh
./build.sh
```

#### Code Signing (Optional but Recommended)

```bash
# Requires Apple Developer certificate
codesign --deep --force --verify --verbose \
    --sign "Developer ID Application: Name (ID)" \
    dist/ActivityMonitor.app

# Verify
codesign --verify --verbose dist/ActivityMonitor.app
```

#### Notarization (macOS 10.15+)

Required for Gatekeeper:

```bash
# Create zip for submission
ditto -c -k --sequesterRsrc dist/ActivityMonitor.app \
    ActivityMonitor.zip

# Submit (requires Apple ID)
xcrun notarytool submit ActivityMonitor.zip \
    --apple-id "your-apple-id@example.com" \
    --password "app-specific-password" \
    --team-id "TEAM_ID"

# Wait for approval, then staple
xcrun notarytool staple dist/ActivityMonitor.app
```

## Distribution

### Create Release Package

#### Windows
```batch
# Create zip with executable
mkdir ActivityMonitor-v1.0.0-windows
copy dist\ActivityMonitor.exe ActivityMonitor-v1.0.0-windows\
copy README.md ActivityMonitor-v1.0.0-windows\
copy LICENSE ActivityMonitor-v1.0.0-windows\

# Compress
powershell Compress-Archive -Path ActivityMonitor-v1.0.0-windows `
    -DestinationPath ActivityMonitor-v1.0.0-windows.zip
```

#### Linux
```bash
# Create tar.gz with executable
mkdir ActivityMonitor-v1.0.0-linux
cp dist/ActivityMonitor ActivityMonitor-v1.0.0-linux/
cp README.md ActivityMonitor-v1.0.0-linux/
cp LICENSE ActivityMonitor-v1.0.0-linux/
cp ActivityMonitor.desktop ActivityMonitor-v1.0.0-linux/

tar -czf ActivityMonitor-v1.0.0-linux.tar.gz ActivityMonitor-v1.0.0-linux/
```

#### macOS
```bash
# Create disk image
mkdir ActivityMonitor-v1.0.0-macos
cp -r dist/ActivityMonitor.app ActivityMonitor-v1.0.0-macos/
cp README.md ActivityMonitor-v1.0.0-macos/
cp LICENSE ActivityMonitor-v1.0.0-macos/

create-dmg \
    --volname "ActivityMonitor" \
    ActivityMonitor-v1.0.0-macos.dmg \
    ActivityMonitor-v1.0.0-macos/
```

### File Structure After Build

```
activity_monitor/
├── dist/
│   ├── ActivityMonitor           # Linux executable
│   ├── ActivityMonitor.exe        # Windows executable
│   └── ActivityMonitor.app/       # macOS application bundle
├── build/
│   └── [build artifacts]
├── ActivityMonitor.spec
├── README.md
└── LICENSE
```

## Running Executables

### Windows
```batch
# Run from File Explorer
# Double-click: ActivityMonitor.exe

# Or command line
.\dist\ActivityMonitor.exe
```

### Linux
```bash
# From terminal
./dist/ActivityMonitor

# Or from application menu
# If desktop launcher installed
```

### macOS
```bash
# From Finder
# Double-click: ActivityMonitor.app

# Or terminal
./dist/ActivityMonitor.app/Contents/MacOS/ActivityMonitor

# Or using open command
open dist/ActivityMonitor.app
```

## Troubleshooting

### "Module not found" Error

**Problem**: PyInstaller misses hidden imports

**Solution**:
```bash
# Add to pyinstaller command:
--hidden-import=src.gui \
--hidden-import=src.keyboard_monitor \
--hidden-import=src.mouse_monitor
```

### Large Executable Size

**Problem**: Executable is 100+ MB

**Solution**: Use UPX compression
```bash
# Install UPX
# Windows: Download from https://upx.github.io/
# Linux: sudo apt-get install upx
# macOS: brew install upx

# Build with compression
pyinstaller --onefile --upx-dir=./upx main.py
```

### "Permission Denied" on Linux/macOS

**Solution**:
```bash
chmod +x dist/ActivityMonitor
```

### Keyboard Monitoring Not Working in Executable

**Cause**: Permissions not transferred to executable

**Solution for Linux**:
```bash
# Run with appropriate permissions
sudo ./dist/ActivityMonitor

# Or add to input group
sudo usermod -a -G input $USER
./dist/ActivityMonitor
```

**Solution for macOS**:
1. Grant Accessibility permission to the executable
2. System Settings → Privacy & Security → Accessibility
3. Add the executable path

### Antivirus False Positives

**Issue**: Windows Defender or other antivirus flags the executable

**Solutions**:
1. Submit to antivirus vendor for analysis
2. Sign the executable with a code signing certificate
3. Document the false positive
4. Users can add to antivirus whitelist

### Missing Icon

**Problem**: Icon doesn't appear on executable

**Solution**:
```bash
# Windows: Use valid .ico file
pyinstaller --icon=icon.ico main.py

# macOS: Icons handled automatically in .app bundle

# Linux: Icons handled by desktop launcher
```

### "Failed to execute script main"

**Problem**: Script execution fails in executable

**Solution**:
1. Check all imports are included
2. Add debug console for error messages:
   ```bash
   pyinstaller --onefile --console main.py
   ```
3. Check console output for specific errors
4. Verify all data files are included with `--add-data`

## Advanced Build Configuration

### Environment Variables

Add to build script:
```bash
# Define version
export APP_VERSION="1.0.0"

# Build with version info
pyinstaller --onefile \
    --name="ActivityMonitor-${APP_VERSION}" \
    main.py
```

### Multi-Platform Build Automation

Create `build_all.sh`:
```bash
#!/bin/bash

VERSION="1.0.0"
PLATFORMS=("windows" "linux" "macos")

for platform in "${PLATFORMS[@]}"; do
    echo "Building for $platform..."
    
    case $platform in
        windows)
            # Build Windows on Windows
            # Can use docker or VM
            ;;
        linux)
            ./build.sh
            ;;
        macos)
            # Build macOS on macOS
            ./build.sh
            ;;
    esac
done

echo "All builds complete!"
```

## Continuous Integration

### GitHub Actions Example

Create `.github/workflows/build.yml`:

```yaml
name: Build Executables

on: [push, pull_request]

jobs:
  build:
    runs-on: ${{ matrix.os }}
    strategy:
      matrix:
        os: [ubuntu-latest, windows-latest, macos-latest]

    steps:
    - uses: actions/checkout@v3
    
    - name: Set up Python
      uses: actions/setup-python@v4
      with:
        python-version: '3.11'
    
    - name: Install dependencies
      run: |
        python -m pip install --upgrade pip
        pip install -r requirements.txt
        pip install PyInstaller
    
    - name: Build executable
      run: |
        pyinstaller --onefile --name ActivityMonitor main.py
    
    - name: Upload artifacts
      uses: actions/upload-artifact@v3
      with:
        name: ActivityMonitor-${{ matrix.os }}
        path: dist/
```

---

**Last Updated**: 2026-01-15
**PyInstaller Version**: 6.1.0+
**Supported Platforms**: Windows, Linux, macOS
