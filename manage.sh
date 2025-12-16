#!/bin/bash

PLIST_NAME="com.lokiyao.hotcorner.plist"
PLIST_PATH="$HOME/Library/LaunchAgents/$PLIST_NAME"

function show_usage {
    echo "Usage: ./manage.sh [start|stop|restart|status]"
}

case "$1" in
    start)
        echo "Starting service..."
        launchctl load "$PLIST_PATH"
        echo "Service started."
        ;;
    stop)
        echo "Stopping service..."
        launchctl unload "$PLIST_PATH"
        echo "Service stopped."
        ;;
    restart)
        echo "Restarting service..."
        launchctl unload "$PLIST_PATH"
        launchctl load "$PLIST_PATH"
        echo "Service restarted."
        ;;
    status)
        echo "Checking status..."
        if launchctl list | grep -q "com.lokiyao.hotcorner"; then
            echo "✅ Service is RUNNING (PID: $(launchctl list | grep "com.lokiyao.hotcorner" | awk '{print $1}'))"
        else
            echo "❌ Service is STOPPED"
        fi
        ;;
    *)
        show_usage
        exit 1
        ;;
esac
