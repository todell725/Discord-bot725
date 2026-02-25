import logging

import discord
from discord import app_commands
from discord.ext import commands

from config.constants import get_tier

logger = logging.getLogger(__name__)


class AdminCog(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        # Use shared service from bot instance
        self.profiles = bot.shared_profiles

    @app_commands.command(name="sync", description="Force sync slash commands (admin only)")
    @app_commands.checks.has_permissions(administrator=True)
    async def sync(self, interaction: discord.Interaction) -> None:
        await interaction.response.defer(ephemeral=True)
        synced = await self.bot.tree.sync()
        await interaction.followup.send(
            f"Synced {len(synced)} commands.", ephemeral=True
        )

    @app_commands.command(name="debug", description="Show debug info for a user (admin only)")
    @app_commands.checks.has_permissions(administrator=True)
    @app_commands.describe(user="The user to inspect")
    async def debug(self, interaction: discord.Interaction, user: discord.User) -> None:
        profile = self.profiles.load(user.id, display_name=user.display_name)
        tier = get_tier(profile.relationship_score)

        embed = discord.Embed(
            title=f"Debug: {user.display_name}",
            color=discord.Color.dark_grey(),
        )
        embed.add_field(name="User ID", value=str(profile.user_id), inline=True)
        embed.add_field(name="Score", value=str(profile.relationship_score), inline=True)
        embed.add_field(name="Tier", value=tier.name, inline=True)
        embed.add_field(name="Mood", value=profile.current_mood, inline=True)
        embed.add_field(name="Turns", value=str(profile.turn_count), inline=True)
        embed.add_field(
            name="Memory Notes",
            value=str(len(profile.memory_notes)),
            inline=True,
        )
        embed.add_field(
            name="Preferences",
            value=", ".join(profile.preferences[:10]) or "None",
            inline=False,
        )

        if profile.personality_summary:
            embed.add_field(
                name="Personality Summary",
                value=profile.personality_summary[:200],
                inline=False,
            )

        await interaction.response.send_message(embed=embed, ephemeral=True)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(AdminCog(bot))
