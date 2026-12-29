#!/bin/bash
# System Activity Monitor - Easy Launcher

cd /home/nexgits/Downloads/activity_monitor
source venv/bin/activate

# Clean old logs
rm -f ~/ActivityMonitor/logs/keyboard_$(date +%Y%m%d).jsonl
rm -f ~/ActivityMonitor/logs/mouse_$(date +%Y%m%d).jsonl

# Run the GUI app
python3 main.py
