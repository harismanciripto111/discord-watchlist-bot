import sqlite3
import logging
from datetime import datetime
from config import DATABASE_PATH

logger = logging.getLogger(__name__)


def get_connection():
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Initialize database and create tables if not exist."""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.executescript("""
        CREATE TABLE IF NOT EXISTS watchlist (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            guild_id TEXT NOT NULL,
            channel_id TEXT NOT NULL,
            message_id TEXT NOT NULL UNIQUE,
            author_id TEXT NOT NULL,
            author_name TEXT NOT NULL,
            content TEXT NOT NULL,
            embed_data TEXT,
            added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            status TEXT DEFAULT 'active',
            done_at TIMESTAMP,
            bot_reply_id TEXT,
            reminder_message_id TEXT
        );

        CREATE TABLE IF NOT EXISTS reminder_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            watchlist_id INTEGER NOT NULL,
            reminded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            reminder_message_id TEXT,
            FOREIGN KEY (watchlist_id) REFERENCES watchlist(id)
        );
    """)

    conn.commit()
    conn.close()
    logger.info("Database initialized.")


def add_to_watchlist(guild_id, channel_id, message_id, author_id, author_name, content, embed_data=None):
    """Add a new item to watchlist."""
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            INSERT INTO watchlist (guild_id, channel_id, message_id, author_id, author_name, content, embed_data)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (str(guild_id), str(channel_id), str(message_id), str(author_id), author_name, content, embed_data))
        conn.commit()
        item_id = cursor.lastrowid
        logger.info(f"Added to watchlist: message_id={message_id}, item_id={item_id}")
        return item_id
    except sqlite3.IntegrityError:
        logger.warning(f"Message {message_id} already in watchlist.")
        return None
    finally:
        conn.close()


def update_bot_reply(message_id, bot_reply_id):
    """Save the bot's reply message ID for a watchlist item."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        UPDATE watchlist SET bot_reply_id = ? WHERE message_id = ?
    """, (str(bot_reply_id), str(message_id)))
    conn.commit()
    conn.close()


def get_active_watchlist(guild_id):
    """Get all active watchlist items for a guild."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT * FROM watchlist
        WHERE guild_id = ? AND status = 'active'
        ORDER BY added_at ASC
    """, (str(guild_id),))
    rows = cursor.fetchall()
    conn.close()
    return rows


def get_all_active_watchlist():
    """Get all active watchlist items across all guilds."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT * FROM watchlist WHERE status = 'active' ORDER BY added_at ASC
    """)
    rows = cursor.fetchall()
    conn.close()
    return rows


def mark_done(item_id):
    """Mark a watchlist item as done (arsip), keep reminding tomorrow."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        UPDATE watchlist SET status = 'done', done_at = ?
        WHERE id = ?
    """, (datetime.utcnow().isoformat(), item_id))
    conn.commit()
    conn.close()
    logger.info(f"Marked watchlist item {item_id} as done.")


def remove_from_watchlist(item_id):
    """Remove (delete) a watchlist item permanently."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM watchlist WHERE id = ?", (item_id,))
    conn.commit()
    conn.close()
    logger.info(f"Removed watchlist item {item_id}.")


def get_item_by_reminder_message(reminder_message_id):
    """Find watchlist item by the reminder message ID."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT * FROM watchlist WHERE reminder_message_id = ?
    """, (str(reminder_message_id),))
    row = cursor.fetchone()
    conn.close()
    return row


def get_item_by_id(item_id):
    """Get a single watchlist item by its ID."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM watchlist WHERE id = ?", (item_id,))
    row = cursor.fetchone()
    conn.close()
    return row


def update_reminder_message_id(item_id, reminder_message_id):
    """Save the reminder message ID so we can track button interactions."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        UPDATE watchlist SET reminder_message_id = ? WHERE id = ?
    """, (str(reminder_message_id), item_id))
    conn.commit()
    conn.close()


def log_reminder(watchlist_id, reminder_message_id):
    """Log that a reminder was sent."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO reminder_log (watchlist_id, reminder_message_id)
        VALUES (?, ?)
    """, (watchlist_id, str(reminder_message_id)))
    conn.commit()
    conn.close()
