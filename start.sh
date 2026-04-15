#!/bin/bash
# ── Discord Watchlist Bot — Start ────────────────────────────────────────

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

# Buat script runner supaya error keliatan di log
cat > "$BOT_DIR/.run.sh" << 'RUNNER'
#!/bin/bash
cd "$(dirname "$0")"
echo "=== Bot starting at $(date) ===" >> bot.log 2>&1

# Activate venv kalau ada
if [ -f "venv/bin/activate" ]; then
    source venv/bin/activate
    echo "venv activated" >> bot.log 2>&1
else
    echo "WARNING: venv not found, using system python" >> bot.log 2>&1
fi

# Jalankan bot, semua output masuk log
python3 main.py >> bot.log 2>&1
EXIT_CODE=$?
echo "=== Bot exited with code $EXIT_CODE at $(date) ===" >> bot.log 2>&1
RUNNER
chmod +x "$BOT_DIR/.run.sh"

# Jalankan di screen
screen -dmS "$SESSION_NAME" bash "$BOT_DIR/.run.sh"

sleep 3

# Verifikasi
if screen -list | grep -q "$SESSION_NAME"; then
    echo "Bot started! Session: $SESSION_NAME"
    echo ""
    echo "  screen -r $SESSION_NAME   -- lihat live"
    echo "  Ctrl+A lalu D             -- detach"
    echo "  tail -f $LOG_FILE         -- lihat log"
    echo "  ./stop.sh                 -- stop bot"
else
    echo "GAGAL start bot! Bot crash saat startup."
    echo ""
    echo "=== ERROR LOG ==="
    tail -30 "$LOG_FILE" 2>/dev/null || echo "(tidak ada log)"
    echo ""
    echo "Fix: cek .env sudah diisi token yang benar"
    exit 1
fi
