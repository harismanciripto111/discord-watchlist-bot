#!/bin/bash
# ── Stop Discord Watchlist Bot ────────────────────────────────────────────────

SESSION_NAME="watchlist-bot"

if screen -list | grep -q "$SESSION_NAME"; then
    screen -S "$SESSION_NAME" -X quit
    echo "Bot stopped. Session '$SESSION_NAME' terminated."
else
    echo "Bot tidak sedang running."
fi
