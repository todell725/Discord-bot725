import logging

import discord
from discord.ext import commands

from image_gen.fooocus_client import FooocusClient
from llm.client import LLMClient
from memory.chroma_store import ChromaStore
from memory.episodic import EpisodicMemory
from memory.observer import Observer
from memory.profile_manager import ProfileManager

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

        # Shared service instances — all cogs use the same objects
        self.shared_llm = LLMClient()
        self.shared_chroma = ChromaStore()
        self.shared_episodic = EpisodicMemory(self.shared_chroma)
        self.shared_profiles = ProfileManager()
        self.shared_fooocus = FooocusClient()
        self.shared_observer = Observer(
            self.shared_llm, self.shared_episodic, self.shared_profiles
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

        # Don't auto-sync on every startup — use /sync command instead
        logger.info("Cogs loaded. Use /sync to sync slash commands if needed.")

    async def on_ready(self) -> None:
        logger.info("Luna is online as %s (ID: %s)", self.user, self.user.id)

    async def close(self) -> None:
        await self.shared_fooocus.close()
        await super().close()
