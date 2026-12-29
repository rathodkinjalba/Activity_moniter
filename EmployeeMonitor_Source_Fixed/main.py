#!/usr/bin/env python3
"""
System Activity Monitor - Main Entry Point
Cross-platform desktop application for monitoring keyboard, mouse, and screenshots.
"""

import sys
import os

sys.path.insert(0, os.path.dirname(__file__))

from src.gui import main


if __name__ == "__main__":
    main()
