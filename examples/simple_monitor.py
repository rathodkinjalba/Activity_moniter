#!/usr/bin/env python3
"""
Simple Activity Monitor Example

Demonstrates basic usage of the monitoring modules without GUI.
"""

import sys
import time
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.keyboard_monitor import KeyboardMonitor
from src.mouse_monitor import MouseMonitor
from src.screenshot_capturer import ScreenshotCapturer
from src.file_manager import FileManager


def example_basic_monitoring():
    """Example: Basic monitoring with callbacks."""
    print("=" * 60)
    print("Example 1: Basic Keyboard and Mouse Monitoring")
    print("=" * 60)
    print()

    file_manager = FileManager()

    def on_keyboard_event(key, event_type):
        print(f"🔤 Keyboard: {key} ({event_type})")
        file_manager.save_keyboard_event(key, event_type)

    def on_mouse_event(x, y, button, event_type):
        if event_type == "moved":
            print(f"🖱️  Mouse: moved to ({x}, {y})")
        else:
            print(f"🖱️  Mouse: {button} {event_type} at ({x}, {y})")
        file_manager.save_mouse_event(x, y, button, event_type)

    # Create monitors
    keyboard = KeyboardMonitor(on_keyboard_event)
    mouse = MouseMonitor(on_mouse_event)

    # Start monitoring
    print("Starting monitors (press Esc to stop)...")
    print()

    keyboard.start()
    mouse.start()

    try:
        while True:
            time.sleep(0.1)
    except KeyboardInterrupt:
        print("\n\nStopping monitors...")

    keyboard.stop()
    mouse.stop()

    print("Monitors stopped")
    print()

    # Show summary
    summary = file_manager.get_log_summary()
    print(f"Captured: {summary['keyboard_events']} keyboard, "
          f"{summary['mouse_events']} mouse events")
    print()


def example_screenshots():
    """Example: Screenshot capture at intervals."""
    print("=" * 60)
    print("Example 2: Screenshot Capture")
    print("=" * 60)
    print()

    captured = []

    def on_screenshot(path):
        captured.append(path)
        print(f"📷 Screenshot captured: {path.name}")

    capturer = ScreenshotCapturer(on_screenshot)

    print("Capturing screenshots every 2 seconds (5 times)...")
    print()

    capturer.start_interval_capture(interval_seconds=2)

    try:
        for i in range(5):
            time.sleep(2)
            print(f"Screenshot {i + 1}/5")
    except KeyboardInterrupt:
        print("\n\nInterrupted by user")

    capturer.stop_interval_capture()

    print()
    print(f"Total screenshots captured: {len(captured)}")
    print()


def example_export_logs():
    """Example: Export logs to JSON and CSV."""
    print("=" * 60)
    print("Example 3: Export Logs")
    print("=" * 60)
    print()

    file_manager = FileManager()

    # Simulate some events
    print("Recording sample events...")
    for i in range(5):
        file_manager.save_keyboard_event("a", "pressed")
        file_manager.save_keyboard_event("a", "released")
        file_manager.save_mouse_event(100 + i * 10, 200, "none", "moved")

    print("Sample events recorded")
    print()

    # Export
    print("Exporting logs...")
    json_file = file_manager.export_to_json("keyboard")
    csv_file = file_manager.export_to_csv("mouse")

    print(f"✓ JSON export: {json_file}")
    print(f"✓ CSV export: {csv_file}")
    print()

    # Show summary
    summary = file_manager.get_log_summary()
    print("Log Summary:")
    print(f"  Keyboard events: {summary['keyboard_events']}")
    print(f"  Mouse events: {summary['mouse_events']}")
    print(f"  Screenshots: {summary['screenshots']}")
    print(f"  Storage location: {summary['logs_directory']}")
    print()


def example_context_manager():
    """Example: Using monitors with context managers."""
    print("=" * 60)
    print("Example 4: Context Manager Usage")
    print("=" * 60)
    print()

    events = []

    def on_event(key, event_type):
        events.append((key, event_type))

    print("Using KeyboardMonitor as context manager...")
    print("Type a few characters (Ctrl+C to stop)...")
    print()

    try:
        with KeyboardMonitor(on_event) as monitor:
            monitor.start()
            while len(events) < 10:
                time.sleep(0.1)
    except KeyboardInterrupt:
        pass

    print(f"\nCaptured {len(events)} events:")
    for key, event_type in events[:10]:
        print(f"  {key}: {event_type}")
    print()


def example_filtered_monitoring():
    """Example: Selective monitoring."""
    print("=" * 60)
    print("Example 5: Selective Monitoring")
    print("=" * 60)
    print()

    file_manager = FileManager()
    events = []

    def on_mouse_event(x, y, button, event_type):
        # Only log clicks, not movement
        if event_type == "pressed":
            events.append((x, y, button))
            file_manager.save_mouse_event(x, y, button, event_type)
            print(f"Click at ({x}, {y}) with {button} button")

    print("Monitoring only mouse clicks (track_movement=False)...")
    print("Click the mouse 3 times (Ctrl+C to stop)...")
    print()

    mouse = MouseMonitor(
        on_mouse_event,
        track_movement=False,  # Disable movement tracking
        track_clicks=True,     # Enable click tracking
        track_scroll=False     # Disable scroll tracking
    )

    try:
        mouse.start()
        while len(events) < 3:
            time.sleep(0.1)
    except KeyboardInterrupt:
        pass

    mouse.stop()

    print()
    print(f"Recorded {len(events)} clicks")
    print()


def show_menu():
    """Display example menu."""
    print()
    print("=" * 60)
    print("Activity Monitor - Examples Menu")
    print("=" * 60)
    print()
    print("Select an example to run:")
    print("  1. Basic Keyboard & Mouse Monitoring")
    print("  2. Screenshot Capture at Intervals")
    print("  3. Export Logs to JSON/CSV")
    print("  4. Context Manager Usage")
    print("  5. Selective/Filtered Monitoring")
    print("  0. Exit")
    print()


def main():
    """Main function."""
    while True:
        show_menu()
        choice = input("Enter your choice (0-5): ").strip()

        if choice == "1":
            example_basic_monitoring()
        elif choice == "2":
            example_screenshots()
        elif choice == "3":
            example_export_logs()
        elif choice == "4":
            example_context_manager()
        elif choice == "5":
            example_filtered_monitoring()
        elif choice == "0":
            print("Exiting...")
            break
        else:
            print("Invalid choice. Please try again.")

        input("\nPress Enter to continue...")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nProgram interrupted by user")
    except Exception as e:
        print(f"\nError: {e}")
        import traceback
        traceback.print_exc()
