import logging
from typing import Optional

import discord
from discord import app_commands
from discord.ext import commands

from analyzers.url_analyzer import URLAnalyzer
from analyzers.message_intent_analyzer import MessageIntentAnalyzer
from analyzers.file_analyzer import FileAnalyzer
from scoring.trust_scorer import TrustScorer
from services.discord_service import build_warning_embed

log = logging.getLogger(__name__)


def setup_trust_commands(bot: commands.Bot) -> None:
    @app_commands.command(
        name="trust",
        description="Check how trustworthy a link or message looks.",
    )
    @app_commands.describe(content="Paste a link or message text to evaluate")
    async def trust(interaction: discord.Interaction, content: str) -> None:
        await _handle_trust_command(bot, interaction, content)

    @app_commands.command(
        name="trust_explanation",
        description="Explain how TrustLens scores content.",
    )
    async def trust_explanation(interaction: discord.Interaction) -> None:
        await interaction.response.send_message(
            (
                "TrustLens gives each message a score from 0 to 100.\n"
                "Higher scores mean things look more trustworthy.\n\n"
                "The score goes down when:\n"
                "• Links use new or suspicious domains\n"
                "• Messages use pressure, fear, or fake rewards\n"
                "• Files look like programs, scripts, or packed content\n\n"
                "The bot always explains in simple language why something looks risky."
            ),
            ephemeral=True,
        )

    @app_commands.command(
        name="trust_help",
        description="How to use TrustLens.",
    )
    async def trust_help(interaction: discord.Interaction) -> None:
        await interaction.response.send_message(
            (
                "**TrustLens help**\n\n"
                "• `/trust <text or link>` – Get a trust score for content.\n"
                "• `/trust_explanation` – Learn how scoring works.\n"
                "• Admins: use `/trust_config` to toggle modules.\n\n"
                "TrustLens never stores message contents permanently."
            ),
            ephemeral=True,
        )

    bot.tree.add_command(trust)
    bot.tree.add_command(trust_explanation)
    bot.tree.add_command(trust_help)


async def _handle_trust_command(
    bot: commands.Bot, interaction: discord.Interaction, content: str
) -> None:
    tl_bot = bot  # type: ignore
    url_analyzer: URLAnalyzer = tl_bot.url_analyzer  # type: ignore
    msg_analyzer: MessageIntentAnalyzer = tl_bot.message_analyzer  # type: ignore
    file_analyzer: FileAnalyzer = tl_bot.file_analyzer  # type: ignore
    scorer: TrustScorer = tl_bot.scorer  # type: ignore

    await interaction.response.defer(thinking=True, ephemeral=False)

    urls = url_analyzer.extract_urls(content)
    url_results = (
        [url_analyzer.analyze_url(u) for u in urls]
        if tl_bot.tl_cfg.url_analysis_enabled
        else []
    )
    msg_result: Optional[MessageIntentAnalyzer] = (
        msg_analyzer.analyze_message(content)
        if tl_bot.tl_cfg.message_intent_enabled
        else None
    )

    file_results: list = []  # no file input for slash command text

    overall = scorer.score(
        url_results=url_results,
        message_intent=msg_result,
        file_results=file_results,
    )

    embed = build_warning_embed(overall, source_message=None)
    await interaction.followup.send(embed=embed)
