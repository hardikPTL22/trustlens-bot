import logging

import discord
from discord import app_commands
from discord.ext import commands

from core.config import TrustLensConfig
from utils.security_utils import is_owner

log = logging.getLogger(__name__)


def setup_admin_commands(bot: commands.Bot) -> None:
    @app_commands.command(
        name="trust_config",
        description="View global TrustLens configuration.",
    )
    async def trust_config(interaction: discord.Interaction) -> None:
        if not interaction.guild:
            await interaction.response.send_message(
                "This command must be used inside a server.",
                ephemeral=True,
            )
            return

        tl_bot = bot  # type: ignore
        cfg: TrustLensConfig = tl_bot.tl_cfg  # type: ignore
        owner_ids = tl_bot.discord_cfg.owner_ids  # type: ignore

        if not (
            interaction.user.guild_permissions.administrator
            or is_owner(interaction.user.id, owner_ids)
        ):
            await interaction.response.send_message(
                "Only server admins can view TrustLens settings.",
                ephemeral=True,
            )
            return

        embed = discord.Embed(
            title="TrustLens global configuration",
            color=discord.Color.blurple(),
        )
        embed.add_field(
            name="Automatic monitoring",
            value="Enabled" if cfg.auto_monitor_enabled else "Disabled",
            inline=False,
        )
        embed.add_field(
            name="Modules",
            value=(
                f"URL analysis: {'On' if cfg.url_analysis_enabled else 'Off'}\n"
                f"Message intent: {'On' if cfg.message_intent_enabled else 'Off'}\n"
                f"File analysis: {'On' if cfg.file_analysis_enabled else 'Off'}"
            ),
            inline=False,
        )
        embed.add_field(
            name="Scoring thresholds",
            value=(
                f"Safe: ≥ {cfg.min_score_safe}\n"
                f"Caution: ≥ {cfg.min_score_caution}\n"
                f"Dangerous: < {cfg.min_score_caution}"
            ),
            inline=False,
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @app_commands.command(
        name="trust_stats",
        description="View basic TrustLens stats for this server (admin only).",
    )
    async def trust_stats(interaction: discord.Interaction) -> None:
        if not interaction.guild:
            await interaction.response.send_message(
                "This command must be used inside a server.",
                ephemeral=True,
            )
            return

        tl_bot = bot  # type: ignore
        owner_ids = tl_bot.discord_cfg.owner_ids  # type: ignore
        stats_service = tl_bot.stats_service  # type: ignore

        if not (
            interaction.user.guild_permissions.administrator
            or is_owner(interaction.user.id, owner_ids)
        ):
            await interaction.response.send_message(
                "Only server admins can view TrustLens stats.",
                ephemeral=True,
            )
            return

        snapshot = stats_service.snapshot(interaction.guild.id)

        if snapshot.total_messages == 0:
            await interaction.response.send_message(
                "No messages have been analyzed in this server since the bot started.",
                ephemeral=True,
            )
            return

        embed = discord.Embed(
            title="TrustLens server stats",
            color=discord.Color.green(),
        )
        embed.add_field(
            name="Messages analyzed (since last restart)",
            value=str(snapshot.total_messages),
            inline=False,
        )
        embed.add_field(
            name="Risk levels",
            value=(
                f"Safe: {snapshot.safe}\n"
                f"Caution: {snapshot.caution}\n"
                f"Dangerous: {snapshot.dangerous}"
            ),
            inline=False,
        )

        top_reason_text = (
            "\n".join(f"• {r}" for r in snapshot.top_reasons)
            if snapshot.top_reasons
            else "No specific risk reasons yet."
        )
        embed.add_field(
            name="Most common risk sources",
            value=top_reason_text,
            inline=False,
        )

        await interaction.response.send_message(embed=embed, ephemeral=True)

    bot.tree.add_command(trust_config)
    bot.tree.add_command(trust_stats)
