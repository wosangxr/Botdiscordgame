import asyncio
import logging
import discord
from discord.ext import commands

from config import Config, load_config
from database import Database

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("inventory-bot")


class InventoryBot(commands.Bot):
    def __init__(self, config: Config, db: Database) -> None:
        intents = discord.Intents.default()
        intents.message_content = True
        super().__init__(command_prefix="!", intents=intents)
        self.config = config
        self.db = db

    async def setup_hook(self) -> None:
        await self.db.connect()
        logger.info("เชื่อมต่อฐานข้อมูล Neon PostgreSQL สำเร็จ")

        await self.load_extension("cogs.accounts")

        guild = discord.Object(id=self.config.guild_id)
        self.tree.copy_global_to(guild=guild)
        synced = await self.tree.sync(guild=guild)
        logger.info("Sync Slash Commands จำนวน %d คำสั่งไปยัง Guild %s สำเร็จ", len(synced), self.config.guild_id)

    async def on_ready(self) -> None:
        logger.info("บอทออนไลน์แล้วในชื่อ %s (ID: %s)", self.user, self.user.id if self.user else "-")

    async def close(self) -> None:
        await self.db.close()
        await super().close()


async def main() -> None:
    config = load_config()
    db = Database(config.database_url)
    bot = InventoryBot(config=config, db=db)

    try:
        await bot.start(config.discord_token)
    finally:
        if not bot.is_closed():
            await bot.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
