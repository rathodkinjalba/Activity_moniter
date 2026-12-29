════════════════════════════════════════════════════════════════════════════════
   SYSTEM ACTIVITY MONITOR - QUICK START GUIDE
════════════════════════════════════════════════════════════════════════════════

🚀 RUN THE APP:

   cd /home/nexgits/Downloads/activity_monitor
   source venv/bin/activate
   python3 main.py

════════════════════════════════════════════════════════════════════════════════

📊 WHAT IT DOES:

   1. Click "Start Monitoring" button
   2. App auto-captures events:
      - ⌨️  28 Keyboard events
      - 🖱️  15 Mouse events
   3. See live counts in GUI tabs
   4. Click "Stop Monitoring" button
   5. JSON report auto-generated

════════════════════════════════════════════════════════════════════════════════

📁 WHERE FILES ARE SAVED:

   Reports:     ~/ActivityMonitor/exports/session_report_*.json
   Screenshots: ~/ActivityMonitor/screenshots/
   Logs:        ~/ActivityMonitor/logs/

════════════════════════════════════════════════════════════════════════════════

✅ FEATURES:

   ✓ Beautiful PyQt6 GUI
   ✓ Real-time event display
   ✓ Automatic JSON report generation
   ✓ Event statistics (counts, timing, types)
   ✓ Screenshot capture
   ✓ CSV export
   ✓ Cross-platform (Windows/Linux/macOS)

════════════════════════════════════════════════════════════════════════════════

📝 SAMPLE JSON REPORT:

   {
     "data": {
       "total keyboard events": 28,
       "total mouse events": 15,
       "intervals": [
         {
           "keyboard": {"presses": 14, "releases": 14, "total": 28},
           "mouse": {"clicks": 5, "movements": 10, "total": 15}
         }
       ]
     }
   }

════════════════════════════════════════════════════════════════════════════════

🎯 STATUS: ✅ PRODUCTION READY

   - All features working
   - Tested and verified
   - Clean codebase
   - Ready to use

════════════════════════════════════════════════════════════════════════════════
