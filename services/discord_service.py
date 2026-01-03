import discord

from scoring.trust_scorer import OverallTrustResult


def build_warning_embed(
    result: OverallTrustResult,
    source_message: discord.Message | None = None,
) -> discord.Embed:
    if result.risk_level == "Dangerous":
        color = discord.Color.red()
        title = "⚠️ TrustLens: High-Risk Content Detected"
    else:
        color = discord.Color.gold()
        title = "⚠️ TrustLens: Please Be Careful"

    embed = discord.Embed(
        title=title,
        color=color,
    )
    embed.add_field(
        name="Trust score",
        value=f"{result.score}/100 ({result.risk_level})",
        inline=False,
    )

    if result.user_facing_reasons:
        bullet_points = "\n".join(f"• {r}" for r in result.user_facing_reasons[:8])
        embed.add_field(
            name="Why this looks risky",
            value=bullet_points,
            inline=False,
        )

    if source_message is not None:
        embed.set_footer(
            text=f"Requested in #{source_message.channel} by @{source_message.author}"
        )

    return embed
