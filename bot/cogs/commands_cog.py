import logging

import discord
from discord import app_commands
from discord.ext import commands

from config.constants import get_tier
from image_gen.fooocus_client import FooocusClient
from llm.client import LLMClient
from memory.chroma_store import ChromaStore
from memory.episodic import EpisodicMemory
from memory.profile_manager import ProfileManager

logger = logging.getLogger(__name__)


class CommandsCog(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        self.llm = LLMClient()
        self.chroma = ChromaStore()
        self.episodic = EpisodicMemory(self.chroma)
        self.profiles = ProfileManager()
        self.fooocus = FooocusClient()

    @app_commands.command(name="profile", description="View your relationship profile with Luna")
    async def profile(self, interaction: discord.Interaction) -> None:
        profile = self.profiles.load(
            interaction.user.id, display_name=interaction.user.display_name
        )
        tier = get_tier(profile.relationship_score)

        embed = discord.Embed(
            title=f"🌙 Luna & {profile.display_name or interaction.user.display_name}",
            color=discord.Color.purple(),
        )
        embed.add_field(
            name="Relationship Tier",
            value=f"{tier.name} (Tier {tier.tier})",
            inline=True,
        )
        embed.add_field(
            name="Score",
            value=f"{profile.relationship_score}/100",
            inline=True,
        )
        embed.add_field(
            name="Conversations",
            value=str(profile.turn_count),
            inline=True,
        )
        embed.add_field(
            name="Current Mood",
            value=profile.current_mood.capitalize(),
            inline=True,
        )

        if profile.preferences:
            embed.add_field(
                name="Known Preferences",
                value=", ".join(profile.preferences[:10]),
                inline=False,
            )

        if profile.memory_notes:
            recent = profile.memory_notes[-3:]
            embed.add_field(
                name="Recent Memories",
                value="\n".join(f"• {note}" for note in recent),
                inline=False,
            )

        # Progress bar
        filled = int(profile.relationship_score / 10)
        bar = "█" * filled + "░" * (10 - filled)
        embed.set_footer(text=f"[{bar}] {profile.relationship_score}%")

        await interaction.response.send_message(embed=embed, ephemeral=True)

    @app_commands.command(name="mood", description="Check Luna's current mood")
    async def mood(self, interaction: discord.Interaction) -> None:
        profile = self.profiles.load(interaction.user.id)
        mood = profile.current_mood

        mood_descriptions = {
            "playful": "✨ Luna is feeling playful and mischievous~",
            "comforting": "💜 Luna is in a warm, nurturing mood",
            "serious": "🌑 Luna is feeling contemplative and serious",
        }

        description = mood_descriptions.get(
            mood, f"🌙 Luna is feeling {mood}"
        )
        await interaction.response.send_message(description, ephemeral=True)

    @app_commands.command(name="reset", description="Reset your profile and memories with Luna")
    async def reset(self, interaction: discord.Interaction) -> None:
        await interaction.response.send_message(
            "⚠️ This will erase all memories and reset your relationship with Luna. "
            "Are you sure? React with ✅ to confirm.",
            ephemeral=True,
        )

        msg = await interaction.original_response()
        await msg.add_reaction("✅")
        await msg.add_reaction("❌")

        def check(reaction: discord.Reaction, user: discord.User) -> bool:
            return (
                user.id == interaction.user.id
                and str(reaction.emoji) in ("✅", "❌")
                and reaction.message.id == msg.id
            )

        try:
            reaction, _ = await self.bot.wait_for("reaction_add", timeout=30.0, check=check)
            if str(reaction.emoji) == "✅":
                self.profiles.reset(interaction.user.id)
                self.episodic.clear(interaction.user.id)
                await interaction.followup.send(
                    "🌑 Memories faded... Like we're meeting for the first time. Hello, stranger.",
                    ephemeral=True,
                )
            else:
                await interaction.followup.send(
                    "💜 I'm glad you want to keep our memories.", ephemeral=True
                )
        except TimeoutError:
            await interaction.followup.send(
                "Reset cancelled (timed out).", ephemeral=True
            )

    @app_commands.command(name="status", description="Check Luna's system health")
    async def status(self, interaction: discord.Interaction) -> None:
        await interaction.response.defer(ephemeral=True)

        llm_ok = await self.llm.health_check()
        fooocus_ok = await self.fooocus.health_check()

        embed = discord.Embed(title="🌙 Luna System Status", color=discord.Color.purple())
        embed.add_field(
            name="LLM (Ollama)",
            value="✅ Online" if llm_ok else "❌ Offline",
            inline=True,
        )
        embed.add_field(
            name="Image Gen (Fooocus)",
            value="✅ Online" if fooocus_ok else "❌ Offline",
            inline=True,
        )
        embed.add_field(
            name="Memory (ChromaDB)",
            value="✅ Active",
            inline=True,
        )

        await interaction.followup.send(embed=embed, ephemeral=True)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(CommandsCog(bot))
