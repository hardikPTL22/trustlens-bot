import time
from collections import defaultdict
from typing import Dict


class SimpleRateLimiter:
    """Per-user sliding window rate limiter."""

    def __init__(self, max_actions_per_minute: int) -> None:
        self.max_actions = max_actions_per_minute
        self.window_seconds = 60
        self._events: Dict[int, list[float]] = defaultdict(list)

    def allow(self, user_id: int) -> bool:
        now = time.time()
        window_start = now - self.window_seconds
        events = self._events[user_id]

        # Drop old events
        while events and events[0] < window_start:
            events.pop(0)

        if len(events) >= self.max_actions:
            return False

        events.append(now)
        return True
