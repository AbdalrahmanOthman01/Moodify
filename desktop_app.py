"""
Standalone Desktop Entry Point for Moodify AI Executable.
Launches Flask app silently without CLI window and auto-opens default web browser.
"""
import os
import sys
import time
import threading
import webbrowser
from app import create_app

# Create Flask Application Instance
app = create_app()


def open_browser():
    """Waits 1.5 seconds for Flask server boot, then opens default web browser."""
    time.sleep(1.5)
    webbrowser.open("http://127.0.0.1:5000")


def main():
    """Desktop Application Entry Point."""
    # Launch browser opener in daemon thread
    threading.Thread(target=open_browser, daemon=True).start()

    # Start Flask Server silently
    port = int(os.getenv("PORT", 5000))
    app.run(host="127.0.0.1", port=port, debug=False, use_reloader=False)


if __name__ == "__main__":
    main()
