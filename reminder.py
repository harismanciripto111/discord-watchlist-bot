import discord
import logging
import json
from datetime import datetime, timezone, timedelta
import database as db
from config import REMINDER_CHANNEL_ID, REMINDER_HOUR_WIB, REMINDER_MINUTE

logger = logging.getLogger(__name__)

WIB = timezone(timedelta(hours=7))


def build_reminder_embed(item) -> discord.Embed:
    """Build a rich embed for a watchlist reminder."""
    status_label = "DONE (Arsip)" if item["status"] == "done" else "Active"
    color = discord.Color.green() if item["status"] == "done" else discord.Color.orange()

    embed = discord.Embed(
        title="📋 Watchlist Reminder",
        description=item["content"],
        color=color,
        timestamp=datetime.now(tz=timezone.utc)
    )

    embed.add_field(name="Status", value=f"`{status_label}`", inline=True)
    embed.add_field(name="Ditambahkan oleh", value=item["author_name"], inline=True)

    # Parse added_at
    try:
        added_at = datetime.fromisoformat(item["added_at"]).replace(tzinfo=timezone.utc).astimezone(WIB)
        embed.add_field(
            name="Ditambahkan pada",
            value=added_at.strftime("%d %b %Y, %H:%M WIB"),
            inline=True
        )
    except Exception:
        pass

    if item["status"] == "done" and item["done_at"]:
        try:
            done_at = datetime.fromisoformat(item["done_at"]).replace(tzinfo=timezone.utc).astimezone(WIB)
            embed.add_field(
                name="Selesai pada",
                value=done_at.strftime("%d %b %Y, %H:%M WIB"),
                inline=True
            )
        except Exception:
            pass

    embed.set_footer(text=f"Watchlist ID: {item['id']} | Gunakan tombol di bawah untuk update status")
    return embed


def build_reminder_view(item_id: int) -> discord.ui.View:
    """Build a View with Centang (done) and X (remove) buttons."""
    view = ReminderView(item_id=item_id)
    return view


class ReminderView(discord.ui.View):
    def __init__(self, item_id: int):
        super().__init__(timeout=None)  # Persistent view, no timeout
        self.item_id = item_id

        # Add buttons with custom_id that encodes item_id
        self.add_item(DoneButton(item_id=item_id))
        self.add_item(RemoveButton(item_id=item_id))


class DoneButton(discord.ui.Button):
    def __init__(self, item_id: int):
        super().__init__(
            style=discord.ButtonStyle.success,
            label="Centang (Sudah Dibaca)",
            emoji="✅",
            custom_id=f"watchlist_done_{item_id}"
        )
        self.item_id = item_id

    async def callback(self, interaction: discord.Interaction):
        item = db.get_item_by_id(self.item_id)
        if not item:
            await interaction.response.send_message(
                "Item tidak ditemukan di watchlist.", ephemeral=True
            )
            return

        if item["status"] == "done":
            await interaction.response.send_message(
                "Item ini sudah ditandai selesai sebelumnya.", ephemeral=True
            )
            return

        db.mark_done(self.item_id)
        logger.info(f"Item {self.item_id} marked as done by {interaction.user}")

        # Update the embed to reflect done status
        updated_item = db.get_item_by_id(self.item_id)
        new_embed = build_reminder_embed(updated_item)

        # Disable done button, keep remove button
        new_view = discord.ui.View(timeout=None)
        done_btn = DoneButton(item_id=self.item_id)
        done_btn.disabled = True
        done_btn.label = "Sudah Dibaca ✅"
        new_view.add_item(done_btn)
        new_view.add_item(RemoveButton(item_id=self.item_id))

        await interaction.response.edit_message(embed=new_embed, view=new_view)
        await interaction.followup.send(
            f"Ditandai sebagai **selesai/sudah dibaca**. Item akan tetap muncul di reminder besok.",
            ephemeral=True
        )


class RemoveButton(discord.ui.Button):
    def __init__(self, item_id: int):
        super().__init__(
            style=discord.ButtonStyle.danger,
            label="Hapus dari Watchlist",
            emoji="❌",
            custom_id=f"watchlist_remove_{item_id}"
        )
        self.item_id = item_id

    async def callback(self, interaction: discord.Interaction):
        item = db.get_item_by_id(self.item_id)
        if not item:
            await interaction.response.send_message(
                "Item tidak ditemukan atau sudah dihapus.", ephemeral=True
            )
            return

        content_preview = item["content"][:80] + "..." if len(item["content"]) > 80 else item["content"]
        db.remove_from_watchlist(self.item_id)
        logger.info(f"Item {self.item_id} removed by {interaction.user}")

        # Disable all buttons after removal
        new_view = discord.ui.View(timeout=None)
        done_btn = DoneButton(item_id=self.item_id)
        done_btn.disabled = True
        remove_btn = RemoveButton(item_id=self.item_id)
        remove_btn.disabled = True
        remove_btn.label = "Dihapus ❌"
        new_view.add_item(done_btn)
        new_view.add_item(remove_btn)

        # Update embed to show removed status
        embed = discord.Embed(
            title="🗑️ Item Dihapus dari Watchlist",
            description=content_preview,
            color=discord.Color.red()
        )
        embed.set_footer(text="Item ini tidak akan muncul di reminder berikutnya.")

        await interaction.response.edit_message(embed=embed, view=new_view)
        await interaction.followup.send(
            "Item **dihapus dari watchlist** dan tidak akan diingatkan lagi.",
            ephemeral=True
        )


async def send_daily_reminders(bot: discord.Client):
    """Send daily reminder embeds for all active (and done) watchlist items."""
    now_wib = datetime.now(WIB)
    logger.info(f"Sending daily reminders at {now_wib.strftime('%H:%M WIB')}")

    channel = bot.get_channel(REMINDER_CHANNEL_ID)
    if not channel:
        logger.error(f"Reminder channel {REMINDER_CHANNEL_ID} not found!")
        return

    # Get all active + done items (done items still get reminded)
    conn = __import__('sqlite3').connect(__import__('config').DATABASE_PATH)
    conn.row_factory = __import__('sqlite3').Row
    cursor = conn.cursor()
    cursor.execute("""
        SELECT * FROM watchlist
        WHERE status IN ('active', 'done')
        ORDER BY added_at ASC
    """)
    items = cursor.fetchall()
    conn.close()

    if not items:
        await channel.send(
            embed=discord.Embed(
                title="📋 Daily Watchlist Reminder",
                description="Tidak ada item di watchlist hari ini. Good job! 🎉",
                color=discord.Color.blue(),
                timestamp=datetime.now(tz=timezone.utc)
            )
        )
        return

    # Header message
    header_embed = discord.Embed(
        title="📋 Daily Watchlist Reminder",
        description=f"**{len(items)} item** di watchlist kamu hari ini — {now_wib.strftime('%A, %d %B %Y')}",
        color=discord.Color.blurple(),
        timestamp=datetime.now(tz=timezone.utc)
    )
    await channel.send(embed=header_embed)

    # Send each item with its own embed + buttons
    for item in items:
        try:
            embed = build_reminder_embed(item)
            view = build_reminder_view(item["id"])
            msg = await channel.send(embed=embed, view=view)

            # Save the reminder message ID
            db.update_reminder_message_id(item["id"], msg.id)
            db.log_reminder(item["id"], msg.id)

            logger.info(f"Reminder sent for item {item['id']}, message_id={msg.id}")
        except Exception as e:
            logger.error(f"Failed to send reminder for item {item['id']}: {e}")
