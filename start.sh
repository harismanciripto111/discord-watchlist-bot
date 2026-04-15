#!/bin/bash
# ── Discord Watchlist Bot — Start ─────────────────────────────────────────────

SESSION_NAME="watchlist-bot"
BOT_DIR="$(cd "$(dirname "$0")" && pwd)"
LOG_FILE="$BOT_DIR/bot.log"

# Cek apakah session sudah jalan
if screen -list | grep -q "$SESSION_NAME"; then
    echo "Bot sudah running di screen session '$SESSION_NAME'"
    echo "  Attach:  screen -r $SESSION_NAME"
    echo "  Restart: ./restart.sh"
    exit 1
fi

# Jalankan bot di screen session
screen -dmS "$SESSION_NAME" -L -Logfile "$LOG_FILE" bash -c "
    cd $BOT_DIR &&
    source venv/bin/activate &&
    python main.py
"

sleep 1

# Verifikasi session berjalan
if screen -list | grep -q "$SESSION_NAME"; then
    echo "Bot started! Session: $SESSION_NAME"
    echo ""
    echo "  Lihat log live : screen -r $SESSION_NAME"
    echo "  Detach         : Ctrl+A lalu D"
    echo "  Cek log file   : tail -f $LOG_FILE"
    echo "  Stop           : ./stop.sh"
else
    echo "GAGAL start bot. Cek error:"
    cat "$LOG_FILE" 2>/dev/null || echo "(tidak ada log)"
    exit 1
fi
