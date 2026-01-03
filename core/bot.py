import logging

import discord
from discord.ext import commands

from core.config import load_config, TrustLensConfig, DiscordConfig
from core.logging_config import setup_logging
from core.rate_limiter import SimpleRateLimiter
from scoring.trust_scorer import TrustScorer
from analyzers.url_analyzer import URLAnalyzer
from analyzers.message_intent_analyzer import MessageIntentAnalyzer
from analyzers.file_analyzer import FileAnalyzer
from commands.trust_commands import setup_trust_commands
from commands.admin_commands import setup_admin_commands
from services.discord_service import build_warning_embed
from services.stats_service import StatsService

log = logging.getLogger(__name__)


class TrustLensBot(commands.Bot):
    def __init__(self, discord_cfg: DiscordConfig, tl_cfg: TrustLensConfig) -> None:
        intents = discord.Intents.default()
        intents.message_content = True

        # ✅ NO PREFIX — SLASH COMMANDS ONLY
        super().__init__(
            command_prefix=None,
            intents=intents,
            application_id=discord_cfg.application_id,
        )

        self.discord_cfg = discord_cfg
        self.tl_cfg = tl_cfg

        self.rate_limiter = SimpleRateLimiter(
            max_actions_per_minute=tl_cfg.rate_limit_per_user_per_minute
        )

        self.url_analyzer = URLAnalyzer()
        self.message_analyzer = MessageIntentAnalyzer()
        self.file_analyzer = FileAnalyzer()
        self.scorer = TrustScorer(tl_cfg)

        # In-memory stats per guild (for /trust_stats)
        self.stats_service = StatsService()

    # ✅ SLASH COMMAND REGISTRATION + SYNC
    async def setup_hook(self) -> None:
        setup_trust_commands(self)
        setup_admin_commands(self)

        await self.tree.sync()
        log.info("TrustLens slash commands synced")

    async def on_ready(self) -> None:
        log.info("TrustLens connected as %s (%s)", self.user, self.user.id)

    async def _should_monitor_channel(self, channel: discord.abc.Messageable) -> bool:
        if not self.tl_cfg.auto_monitor_enabled:
            return False
        if not self.discord_cfg.monitored_channel_ids:
            return True
        if isinstance(channel, discord.TextChannel):
            return channel.id in self.discord_cfg.monitored_channel_ids
        return False

    async def on_message(self, message: discord.Message) -> None:
        # ✅ DO NOT process prefix commands
        if message.author.bot:
            return

        if not await self._should_monitor_channel(message.channel):
            return

        if not self.rate_limiter.allow(message.author.id):
            return

        # -------- URL ANALYSIS --------
        urls = self.url_analyzer.extract_urls(message.content)
        url_results = (
            [self.url_analyzer.analyze_url(url) for url in urls]
            if self.tl_cfg.url_analysis_enabled
            else []
        )

        # -------- MESSAGE INTENT --------
        msg_result = (
            self.message_analyzer.analyze_message(message.content)
            if self.tl_cfg.message_intent_enabled
            else None
        )

        # -------- FILE ANALYSIS --------
        file_results = []
        if self.tl_cfg.file_analysis_enabled and message.attachments:
            for att in message.attachments:
                file_results.append(await self.file_analyzer.analyze_attachment(att))

        # -------- SCORING --------
        overall = self.scorer.score(
            url_results=url_results,
            message_intent=msg_result,
            file_results=file_results,
        )

        # -------- STATS --------
        guild_id = message.guild.id if message.guild else None
        self.stats_service.record_result(
            guild_id=guild_id,
            risk_level=overall.risk_level,
            reasons=overall.user_facing_reasons,
        )

        if overall.risk_level == "Safe":
            return

        # -------- WARNING --------
        embed = build_warning_embed(overall, source_message=message)
        try:
            await message.reply(embed=embed, mention_author=False)
        except discord.HTTPException:
            log.warning("Failed to send warning in channel %s", message.channel.id)

        # -------- OPTIONAL DM --------
        if (
            overall.risk_level == "Dangerous"
            and self.discord_cfg.dm_user_alerts_enabled
        ):
            try:
                dm = await message.author.create_dm()
                await dm.send(
                    "TrustLens noticed something potentially unsafe in your message. "
                    "Please double-check before clicking or sharing."
                )
            except discord.HTTPException:
                log.info("Could not DM user %s", message.author.id)


def run_bot() -> None:
    discord_cfg, tl_cfg = load_config()
    setup_logging(tl_cfg.log_level)

    bot = TrustLensBot(discord_cfg, tl_cfg)
    bot.run(discord_cfg.token)
