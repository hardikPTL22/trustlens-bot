import os
from dataclasses import dataclass
from typing import List

from dotenv import load_dotenv

load_dotenv()


@dataclass
class DiscordConfig:
    token: str
    application_id: int | None
    guild_ids: List[int]
    dm_user_alerts_enabled: bool
    monitored_channel_ids: List[int]
    owner_ids: List[int]


@dataclass
class TrustLensConfig:
    min_score_safe: int
    min_score_caution: int
    auto_monitor_enabled: bool
    url_analysis_enabled: bool
    message_intent_enabled: bool
    file_analysis_enabled: bool
    rate_limit_per_user_per_minute: int
    log_level: str


def _read_int_list(env_value: str | None) -> list[int]:
    if not env_value:
        return []
    vals: list[int] = []
    for part in env_value.split(","):
        part = part.strip()
        if not part:
            continue
        try:
            vals.append(int(part))
        except ValueError:
            continue
    return vals


def load_config() -> tuple[DiscordConfig, TrustLensConfig]:
    # Discord
    token = os.getenv("DISCORD_TOKEN", "").strip()
    if not token:
        raise RuntimeError("DISCORD_TOKEN is required")

    application_id_raw = os.getenv("DISCORD_APPLICATION_ID", "").strip()
    application_id = int(application_id_raw) if application_id_raw else None

    guild_ids = _read_int_list(os.getenv("DISCORD_GUILD_IDS"))
    monitored_channel_ids = _read_int_list(os.getenv("DISCORD_MONITORED_CHANNEL_IDS"))
    owner_ids = _read_int_list(os.getenv("DISCORD_OWNER_IDS"))

    dm_user_alerts_enabled = os.getenv("TL_DM_USER_ALERTS", "false").lower() == "true"

    # TrustLens
    min_score_safe = int(os.getenv("TL_MIN_SCORE_SAFE", "70"))
    min_score_caution = int(os.getenv("TL_MIN_SCORE_CAUTION", "40"))
    auto_monitor_enabled = (
        os.getenv("TL_AUTO_MONITOR_ENABLED", "true").lower() == "true"
    )

    url_analysis_enabled = (
        os.getenv("TL_URL_ANALYSIS_ENABLED", "true").lower() == "true"
    )
    message_intent_enabled = (
        os.getenv("TL_MESSAGE_INTENT_ENABLED", "true").lower() == "true"
    )
    file_analysis_enabled = (
        os.getenv("TL_FILE_ANALYSIS_ENABLED", "true").lower() == "true"
    )

    rate_limit_per_user_per_minute = int(
        os.getenv("TL_RATE_LIMIT_PER_USER_PER_MINUTE", "6")
    )
    log_level = os.getenv("TL_LOG_LEVEL", "INFO").upper()

    discord_cfg = DiscordConfig(
        token=token,
        application_id=application_id,
        guild_ids=guild_ids,
        dm_user_alerts_enabled=dm_user_alerts_enabled,
        monitored_channel_ids=monitored_channel_ids,
        owner_ids=owner_ids,
    )

    trust_cfg = TrustLensConfig(
        min_score_safe=min_score_safe,
        min_score_caution=min_score_caution,
        auto_monitor_enabled=auto_monitor_enabled,
        url_analysis_enabled=url_analysis_enabled,
        message_intent_enabled=message_intent_enabled,
        file_analysis_enabled=file_analysis_enabled,
        rate_limit_per_user_per_minute=rate_limit_per_user_per_minute,
        log_level=log_level,
    )

    return discord_cfg, trust_cfg
