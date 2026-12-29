"""
Cross-platform detector for OS identification and feature availability.
"""

import platform
import sys
from enum import Enum
from typing import NamedTuple


class Platform(Enum):
    """Supported platforms."""
    WINDOWS = "windows"
    LINUX = "linux"
    MACOS = "macos"
    UNKNOWN = "unknown"


class PlatformInfo(NamedTuple):
    """Container for platform information."""
    platform: Platform
    system: str
    release: str
    version: str
    machine: str


def detect_platform() -> PlatformInfo:
    """
    Detect the current operating system and version.

    Returns:
        PlatformInfo containing platform details
    """
    system = platform.system()

    if system == "Windows":
        plat = Platform.WINDOWS
    elif system == "Linux":
        plat = Platform.LINUX
    elif system == "Darwin":
        plat = Platform.MACOS
    else:
        plat = Platform.UNKNOWN

    return PlatformInfo(
        platform=plat,
        system=system,
        release=platform.release(),
        version=platform.version(),
        machine=platform.machine()
    )


def is_admin() -> bool:
    """
    Check if the application is running with admin/root privileges.

    Returns:
        True if running as admin/root, False otherwise
    """
    try:
        import os
        return os.geteuid() == 0 if hasattr(os, 'geteuid') else False
    except (AttributeError, ImportError):
        try:
            import ctypes
            return ctypes.windll.shell.IsUserAnAdmin()
        except Exception:
            return False


def get_platform_name() -> str:
    """Get readable platform name."""
    info = detect_platform()
    return f"{info.system} {info.release}"


def get_python_version() -> str:
    """Get Python version."""
    return f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
