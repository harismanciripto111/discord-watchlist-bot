#!/bin/bash
# ── Check Bot Status ───────────────────────────────────────────────────────────────

SESSION_NAME="watchlist-bot"

if screen -list | grep -q "$SESSION_NAME"; then
    echo "✅ Bot RUNNING di screen session '$SESSION_NAME'"
    echo ""
    echo "  screen -r $SESSION_NAME   — attach untuk lihat log"
    echo "  ./stop.sh                 — stop bot"
else
    echo "❌ Bot TIDAK running."
    echo ""
    echo "  ./start.sh                — start bot"
fi

# Tampilkan 10 baris log terakhir jika ada
if [ -f "/opt/discord-watchlist-bot/bot.log" ]; then
    echo ""
    echo "── Last 10 lines of bot.log ──"
    tail -10 /opt/discord-watchlist-bot/bot.log
fi
