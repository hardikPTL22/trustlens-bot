from collections import Counter, defaultdict
from dataclasses import dataclass
from typing import Dict, List


@dataclass
class GuildStatsSnapshot:
    total_messages: int
    safe: int
    caution: int
    dangerous: int
    top_reasons: List[str]


class StatsService:
    """
    In-memory, per-guild stats.
    Counts messages and risk levels without storing content.
    """

    def __init__(self) -> None:
        self._message_counts: Dict[int, int] = defaultdict(int)
        self._risk_counts: Dict[int, Counter] = defaultdict(Counter)
        self._reason_counts: Dict[int, Counter] = defaultdict(Counter)

    def record_result(
        self,
        guild_id: int | None,
        risk_level: str,
        reasons: list[str],
    ) -> None:
        if guild_id is None:
            # DM or unknown guild – ignore for stats
            return

        self._message_counts[guild_id] += 1
        self._risk_counts[guild_id][risk_level] += 1

        # Aggregate reason labels, not raw content
        for r in reasons:
            # Keep only the high-level part before colon, e.g. "Link" from "Link: Domain is new"
            label = r.split(":", 1)[0].strip()
            self._reason_counts[guild_id][label] += 1

    def snapshot(self, guild_id: int) -> GuildStatsSnapshot:
        total = self._message_counts[guild_id]
        risks = self._risk_counts[guild_id]
        reasons = self._reason_counts[guild_id]

        top_reasons = [f"{name} ({count})" for name, count in reasons.most_common(3)]

        return GuildStatsSnapshot(
            total_messages=total,
            safe=risks.get("Safe", 0),
            caution=risks.get("Caution", 0),
            dangerous=risks.get("Dangerous", 0),
            top_reasons=top_reasons,
        )

    def reset(self, guild_id: int) -> None:
        self._message_counts.pop(guild_id, None)
        self._risk_counts.pop(guild_id, None)
        self._reason_counts.pop(guild_id, None)
