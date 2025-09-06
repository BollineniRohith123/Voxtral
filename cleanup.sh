#!/bin/bash
echo "🧹 Cleaning up COMPLETELY FIXED server processes..."
pkill -f "uvicorn.*main:app" -SIGTERM 2>/dev/null || true
sleep 3
pkill -f "uvicorn.*main:app" -SIGKILL 2>/dev/null || true
pkill -f "ffmpeg.*webm" -SIGKILL 2>/dev/null || true
rm -f "$WORK_DIR/cleanup.sh" 2>/dev/null || true
echo "✅ COMPLETELY FIXED cleanup completed"
