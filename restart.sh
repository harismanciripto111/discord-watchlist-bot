#!/bin/bash
# ── Restart Discord Watchlist Bot ──────────────────────────────────────────────────────

echo "Stopping bot..."
./stop.sh
sleep 2
echo "Starting bot..."
./start.sh
