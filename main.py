import discord
import logging
import asyncio
import json
from datetime import datetime, timezone, timedelta

import database as db
import reminder as rem
from config import (
    DISCORD_TOKEN,
    WATCHLIST_CHANNEL_ID,
    REMINDER_CHANNEL_ID,
    REMINDER_HOUR_WIB,
    REMINDER_MINUTE,
)

# ── Logging Setup ──────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler("bot.log", encoding="utf-8"),
    ],
)
logger = logging.getLogger(__name__)

WIB = timezone(timedelta(hours=7))

# ── Intents ──────────────────────────────────────────────────────────────────────
intents = discord.Intents.default()
intents.message_content = True
intents.messages = True
intents.guilds = True
intents.reactions = True

# ── Bot Client ───────────────────────────────────────────────────────────────────
class WatchlistBot(discord.Client):
    def __init__(self):
        super().__init__(intents=intents)
        self.tree = discord.app_commands.CommandTree(self)
        self._reminder_task = None

    async def setup_hook(self):
        # Re-register persistent views on startup so old buttons still work
        self._register_persistent_views()
        # Sync slash commands
        await self.tree.sync()
        logger.info("Slash commands synced.")

    def _register_persistent_views(self):
        """Re-attach persistent views for all active watchlist items."""
        try:
            items = db.get_all_active_watchlist()
            for item in items:
                view = rem.ReminderView(item_id=item["id"])
                self.add_view(view)
            logger.info(f"Registered {len(items)} persistent views.")
        except Exception as e:
            logger.error(f"Failed to register persistent views: {e}")

    async def on_ready(self):
        logger.info(f"Bot ready: {self.user} (ID: {self.user.id})")
        # Start the daily reminder scheduler
        if self._reminder_task is None or self._reminder_task.done():
            self._reminder_task = asyncio.create_task(self._reminder_scheduler())

    async def on_message(self, message: discord.Message):
        # Ignore bot messages
        if message.author.bot:
            return

        # Only process messages in the watchlist channel
        if message.channel.id != WATCHLIST_CHANNEL_ID:
            return

        logger.info(f"New message in watchlist channel from {message.author}: {message.content[:80]}")

        # Build the prompt view (Tambah ke Watchlist button)
        view = AddToWatchlistView(original_message=message)

        embed = discord.Embed(
            title="📌 Tambahkan ke Watchlist?",
            description=f"**Pesan dari {message.author.mention}:**\n{message.content[:500]}",
            color=discord.Color.gold(),
            timestamp=datetime.now(tz=timezone.utc)
        )
        embed.set_footer(text="Klik tombol di bawah untuk menambahkan ke project watchlist")

        reply = await message.reply(embed=embed, view=view)
        logger.info(f"Replied with watchlist prompt, reply_id={reply.id}")

    async def _reminder_scheduler(self):
        """Background task: sends reminders every day at REMINDER_HOUR_WIB:REMINDER_MINUTE WIB."""
        logger.info(f"Reminder scheduler started. Will send at {REMINDER_HOUR_WIB:02d}:{REMINDER_MINUTE:02d} WIB daily.")
        await self.wait_until_ready()

        while not self.is_closed():
            now = datetime.now(WIB)
            # Calculate seconds until next reminder time
            target = now.replace(hour=REMINDER_HOUR_WIB, minute=REMINDER_MINUTE, second=0, microsecond=0)
            if now >= target:
                # Already past today's time, schedule for tomorrow
                target = target + timedelta(days=1)

            wait_seconds = (target - now).total_seconds()
            logger.info(f"Next reminder in {wait_seconds:.0f} seconds ({target.strftime('%d %b %Y %H:%M WIB')})")

            await asyncio.sleep(wait_seconds)

            try:
                await rem.send_daily_reminders(self)
            except Exception as e:
                logger.error(f"Error sending daily reminders: {e}")

            # Sleep 61 seconds to avoid double-firing within the same minute
            await asyncio.sleep(61)


# ── Watchlist Prompt View (shown after user sends message in watchlist channel) ─
class AddToWatchlistView(discord.ui.View):
    def __init__(self, original_message: discord.Message):
        super().__init__(timeout=300)  # 5 minutes to decide
        self.original_message = original_message

    @discord.ui.button(
        label="Tambah ke Watchlist",
        style=discord.ButtonStyle.success,
        emoji="✅"
    )
    async def add_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        msg = self.original_message

        # Build embed data as JSON for storage (handles embeds if forwarded)
        embed_data = None
        if msg.embeds:
            try:
                embed_data = json.dumps(msg.embeds[0].to_dict())
            except Exception:
                pass

        item_id = db.add_to_watchlist(
            guild_id=msg.guild.id,
            channel_id=msg.channel.id,
            message_id=msg.id,
            author_id=msg.author.id,
            author_name=str(msg.author.display_name),
            content=msg.content or "(pesan tanpa teks — mungkin embed/gambar)",
            embed_data=embed_data,
        )

        if item_id is None:
            await interaction.response.send_message(
                "Pesan ini sudah ada di watchlist sebelumnya.", ephemeral=True
            )
            return

        # Update the prompt embed to confirmed state
        confirmed_embed = discord.Embed(
            title="✅ Ditambahkan ke Watchlist!",
            description=f"Pesan dari **{msg.author.display_name}** berhasil ditambahkan ke project watchlist.\nKamu akan diingatkan besok pagi jam **{REMINDER_HOUR_WIB:02d}:00 WIB**.",
            color=discord.Color.green(),
            timestamp=datetime.now(tz=timezone.utc)
        )
        confirmed_embed.set_footer(text=f"Watchlist ID: {item_id}")

        # Disable the button after click
        button.disabled = True
        button.label = "Sudah Ditambahkan ✅"

        await interaction.response.edit_message(embed=confirmed_embed, view=self)
        logger.info(f"Item {item_id} added to watchlist by {interaction.user}")

    @discord.ui.button(
        label="Lewati",
        style=discord.ButtonStyle.secondary,
        emoji="⏭️"
    )
    async def skip_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        skip_embed = discord.Embed(
            title="⏭️ Dilewati",
            description="Pesan ini tidak ditambahkan ke watchlist.",
            color=discord.Color.light_grey()
        )
        # Disable both buttons
        for child in self.children:
            child.disabled = True

        await interaction.response.edit_message(embed=skip_embed, view=self)

    async def on_timeout(self):
        # Disable all buttons after timeout
        for child in self.children:
            child.disabled = True


# ── Slash Commands ─────────────────────────────────────────────────────────────────
bot = WatchlistBot()


@bot.tree.command(name="watchlist", description="Lihat semua item di watchlist kamu")
async def show_watchlist(interaction: discord.Interaction):
    items = db.get_active_watchlist(guild_id=interaction.guild_id)

    if not items:
        await interaction.response.send_message(
            embed=discord.Embed(
                title="📋 Watchlist",
                description="Watchlist kamu kosong saat ini. 🎉",
                color=discord.Color.blue()
            ),
            ephemeral=True
        )
        return

    embed = discord.Embed(
        title=f"📋 Watchlist ({len(items)} item)",
        color=discord.Color.blurple(),
        timestamp=datetime.now(tz=timezone.utc)
    )

    for i, item in enumerate(items[:20], start=1):  # max 20 items in embed
        status_icon = "✅" if item["status"] == "done" else "🔵"
        content_preview = item["content"][:100] + "..." if len(item["content"]) > 100 else item["content"]
        embed.add_field(
            name=f"{status_icon} #{i} — {item['author_name']}",
            value=content_preview,
            inline=False
        )

    embed.set_footer(text="Gunakan /watchlist_remove <id> untuk hapus item")
    await interaction.response.send_message(embed=embed, ephemeral=True)


@bot.tree.command(name="watchlist_remove", description="Hapus item dari watchlist berdasarkan ID")
async def remove_watchlist(interaction: discord.Interaction, item_id: int):
    item = db.get_item_by_id(item_id)
    if not item:
        await interaction.response.send_message(
            f"Item dengan ID `{item_id}` tidak ditemukan.", ephemeral=True
        )
        return

    db.remove_from_watchlist(item_id)
    await interaction.response.send_message(
        f"Item `#{item_id}` berhasil dihapus dari watchlist.", ephemeral=True
    )


@bot.tree.command(name="reminder_test", description="Test kirim reminder sekarang (admin only)")
@discord.app_commands.checks.has_permissions(administrator=True)
async def test_reminder(interaction: discord.Interaction):
    await interaction.response.send_message("Mengirim test reminder...", ephemeral=True)
    await rem.send_daily_reminders(bot)


# ── Entry Point ────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    if not DISCORD_TOKEN:
        logger.error("DISCORD_TOKEN tidak ditemukan! Set di file .env")
        exit(1)
    if WATCHLIST_CHANNEL_ID == 0:
        logger.error("WATCHLIST_CHANNEL_ID belum diset di .env!")
        exit(1)
    if REMINDER_CHANNEL_ID == 0:
        logger.error("REMINDER_CHANNEL_ID belum diset di .env!")
        exit(1)

    db.init_db()
    logger.info("Starting Watchlist Bot...")
    bot.run(DISCORD_TOKEN, log_handler=None)
