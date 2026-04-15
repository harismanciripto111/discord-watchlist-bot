#!/bin/bash
# ── Check Bot Status ──────────────────────────────────────────────────────────

SESSION_NAME="watchlist-bot"
BOT_DIR="$(cd "$(dirname "$0")" && pwd)"
LOG_FILE="$BOT_DIR/bot.log"

if screen -list | grep -q "$SESSION_NAME"; then
    echo "[RUNNING] Bot aktif di screen session '$SESSION_NAME'"
    echo ""
    echo "  screen -r $SESSION_NAME   -- attach untuk lihat log"
    echo "  ./stop.sh                 -- stop bot"
else
    echo "[STOPPED] Bot tidak running."
    echo ""
    echo "  ./start.sh                -- start bot"
fi

# Tampilkan 10 baris log terakhir jika ada
if [ -f "$LOG_FILE" ]; then
    echo ""
    echo "-- Last 10 lines of bot.log --"
    tail -10 "$LOG_FILE"
fi
