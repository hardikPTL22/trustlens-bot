import re
from dataclasses import dataclass
from typing import List


@dataclass
class MessageRiskSignal:
    description: str
    weight: int


@dataclass
class MessageIntentResult:
    text: str
    risk_signals: List[MessageRiskSignal]


class MessageIntentAnalyzer:
    def __init__(self) -> None:
        self.urgency_patterns = [
            r"\bact\s+now\b",
            r"\bwithin\s+\d+\s*(minutes?|hours?)\b",
            r"\bimmediately\b",
            r"\blast\s+chance\b",
            r"\border\s+now\b",
        ]
        self.authority_patterns = [
            r"\bdiscord\s+staff\b",
            r"\bserver\s+admin\b",
            r"\bofficial\s+support\b",
            r"\bmoderation\s+team\b",
        ]
        self.emotional_patterns = [
            r"\byou'?ll\s+regret\b",
            r"\bdo\s+you\s+even\s+care\b",
            r"\bno\s+one\s+else\b",
            r"\bonly\s+idiots\b",
        ]
        self.reward_patterns = [
            r"\bfree\s+(nitro|gift|skin|item|tokens?)\b",
            r"\bguaranteed\s+win\b",
            r"\bclaim\s+your\s+reward\b",
            r"\bwinner\s+selected\b",
        ]
        self.unrealistic_patterns = [
            r"\bmake\s+\$?\d{3,}\s+(per\s+day|daily)\b",
            r"\b100%\s+guarantee\b",
            r"\bno\s+risk\b",
        ]

    def analyze_message(self, text: str) -> MessageIntentResult:
        lowered = text.lower()
        signals: list[MessageRiskSignal] = []

        if self._matches_any(lowered, self.urgency_patterns):
            signals.append(
                MessageRiskSignal(
                    "Message tries to create urgency or time pressure", 15
                )
            )

        if self._matches_any(lowered, self.authority_patterns):
            signals.append(
                MessageRiskSignal(
                    "Message refers to authority roles that could be impersonated", 18
                )
            )

        if self._matches_any(lowered, self.emotional_patterns):
            signals.append(
                MessageRiskSignal("Message uses emotional pressure or guilt", 10)
            )

        if self._matches_any(lowered, self.reward_patterns):
            signals.append(MessageRiskSignal("Message advertises gifts or rewards", 15))

        if self._matches_any(lowered, self.unrealistic_patterns):
            signals.append(
                MessageRiskSignal("Message promises unrealistic outcomes", 20)
            )

        return MessageIntentResult(text=text, risk_signals=signals)

    def _matches_any(self, text: str, patterns: list[str]) -> bool:
        return any(re.search(p, text, re.IGNORECASE) for p in patterns)
