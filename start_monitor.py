#!/usr/bin/env python3
"""
Startup script for Hyperliquid Monitor
Provides options to run different monitoring modes.
"""

import os
import sys
import subprocess
import argparse
from dotenv import load_dotenv


def check_requirements():
    """Check if all requirements are installed"""
    try:
        import hyperliquid
        import websocket
        import requests
        import flask
        from dotenv import load_dotenv

        return True
    except ImportError as e:
        print(f"Missing requirement: {e}")
        print("Please run: pip install -r requirements.txt")
        return False


def check_config():
    """Check if configuration is valid"""
    load_dotenv()

    required_vars = ["SLACK_WEBHOOK_URL", "MONITORED_ADDRESSES"]
    missing_vars = []

    for var in required_vars:
        if not os.getenv(var):
            missing_vars.append(var)

    if missing_vars:
        print(f"Missing required environment variables: {', '.join(missing_vars)}")
        print("Please check your .env file or environment variables")
        return False

    return True


def run_websocket_monitor():
    """Run WebSocket monitor"""
    print("🚀 Starting WebSocket Monitor...")
    subprocess.run([sys.executable, "hyperliquid_websocket_monitor.py"])


def run_polling_monitor():
    """Run polling monitor"""
    print("🔄 Starting Polling Monitor...")
    subprocess.run([sys.executable, "hyperliquid_monitor.py"])


def run_dashboard():
    """Run dashboard"""
    print("📊 Starting Dashboard...")
    subprocess.run([sys.executable, "dashboard.py"])


def run_all():
    """Run all services"""
    import threading
    import time

    print("🚀 Starting all services...")

    # Start dashboard in background
    dashboard_thread = threading.Thread(target=run_dashboard)
    dashboard_thread.daemon = True
    dashboard_thread.start()

    # Wait a moment for dashboard to start
    time.sleep(2)

    # Start WebSocket monitor in foreground
    run_websocket_monitor()


def main():
    parser = argparse.ArgumentParser(description="Hyperliquid Monitor Startup Script")
    parser.add_argument(
        "mode",
        nargs="?",
        choices=["websocket", "polling", "dashboard", "all"],
        help="Monitoring mode to start",
    )
    parser.add_argument(
        "--check-only",
        action="store_true",
        help="Only check requirements and configuration",
    )

    args = parser.parse_args()

    print("🔍 Checking requirements...")
    if not check_requirements():
        sys.exit(1)

    print("🔍 Checking configuration...")
    if not check_config():
        sys.exit(1)

    if args.check_only:
        print("✅ All checks passed!")
        return

    if not args.mode:
        print("❌ Please specify a mode: websocket, polling, dashboard, or all")
        print("Use --check-only to only verify requirements and configuration")
        return

    print("✅ All checks passed! Starting monitor...")

    if args.mode == "websocket":
        run_websocket_monitor()
    elif args.mode == "polling":
        run_polling_monitor()
    elif args.mode == "dashboard":
        run_dashboard()
    elif args.mode == "all":
        run_all()


if __name__ == "__main__":
    main()
