import logging

import discord
from discord.ext import commands

logger = logging.getLogger(__name__)


class LunaBot(commands.Bot):
    def __init__(self) -> None:
        intents = discord.Intents.default()
        intents.message_content = True
        intents.members = True

        super().__init__(
            command_prefix="!",
            intents=intents,
            activity=discord.Activity(
                type=discord.ActivityType.listening, name="your thoughts"
            ),
        )

    async def setup_hook(self) -> None:
        cog_modules = [
            "bot.cogs.chat_cog",
            "bot.cogs.commands_cog",
            "bot.cogs.admin_cog",
        ]
        for module in cog_modules:
            try:
                await self.load_extension(module)
                logger.info("Loaded cog: %s", module)
            except Exception:
                logger.exception("Failed to load cog: %s", module)

        await self.tree.sync()
        logger.info("Slash commands synced")

    async def on_ready(self) -> None:
        logger.info("Luna is online as %s (ID: %s)", self.user, self.user.id)
