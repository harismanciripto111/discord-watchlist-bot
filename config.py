import os
from dotenv import load_dotenv

load_dotenv()

# Bot Configuration
DISCORD_TOKEN = os.getenv("DISCORD_TOKEN")
WATCHLIST_CHANNEL_ID = int(os.getenv("WATCHLIST_CHANNEL_ID", "0"))
REMINDER_CHANNEL_ID = int(os.getenv("REMINDER_CHANNEL_ID", "0"))

# Reminder time (WIB = UTC+7)
REMINDER_HOUR_WIB = 8    # 08:00 WIB
REMINDER_MINUTE = 0

# Database
DATABASE_PATH = os.getenv("DATABASE_PATH", "watchlist.db")

# Emoji
EMOJI_ADD = "✅"
EMOJI_SKIP = "❌"
EMOJI_DONE = "✔️"
EMOJI_REMOVE = "❌"
