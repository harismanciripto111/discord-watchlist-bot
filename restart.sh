#!/bin/bash
# ── Restart Discord Watchlist Bot ─────────────────────────────────────────────

BOT_DIR="$(cd "$(dirname "$0")" && pwd)"

echo "Stopping bot..."
"$BOT_DIR/stop.sh"
sleep 2
echo "Starting bot..."
"$BOT_DIR/start.sh"
