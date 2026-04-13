#!/bin/bash
# ── Discord Watchlist Bot — Screen Runner ──────────────────────────────────────────────

SESSION_NAME="watchlist-bot"
BOT_DIR="/opt/discord-watchlist-bot"

# Cek apakah session sudah jalan
if screen -list | grep -q "$SESSION_NAME"; then
    echo "⚠️  Bot sudah running di screen session '$SESSION_NAME'"
    echo "   Gunakan: screen -r $SESSION_NAME  (untuk attach)"
    echo "   Atau jalankan: ./stop.sh dulu sebelum start ulang"
    exit 1
fi

# Masuk ke directory bot & aktifkan venv, jalankan di screen
screen -dmS "$SESSION_NAME" bash -c "
    cd $BOT_DIR && \
    source venv/bin/activate && \
    python main.py 2>&1 | tee bot.log
"

echo "✅ Bot started di screen session '$SESSION_NAME'"
echo ""
echo "Commands:"
echo "  screen -r $SESSION_NAME     — attach (lihat log live)"
echo "  Ctrl+A lalu D               — detach (balik ke terminal)"
echo "  ./stop.sh                   — stop bot"
echo "  ./status.sh                 — cek status"
