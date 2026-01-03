from dataclasses import dataclass
from typing import List, Optional

from analyzers.url_analyzer import URLAnalysisResult
from analyzers.message_intent_analyzer import MessageIntentResult
from analyzers.file_analyzer import FileAnalysisResult
from core.config import TrustLensConfig


@dataclass
class OverallTrustResult:
    score: int
    risk_level: str  # Safe / Caution / Dangerous
    user_facing_reasons: List[str]


class TrustScorer:
    def __init__(self, cfg: TrustLensConfig) -> None:
        self.cfg = cfg

    def score(
        self,
        url_results: List[URLAnalysisResult],
        message_intent: Optional[MessageIntentResult],
        file_results: List[FileAnalysisResult],
    ) -> OverallTrustResult:
        base_score = 100
        reasons: list[str] = []
        total_penalty = 0

        # URL risk
        has_very_new_domain = False
        for url_result in url_results:
            if (
                url_result.domain_age_days is not None
                and url_result.domain_age_days < 14
            ):
                has_very_new_domain = True
            for rf in url_result.risk_factors:
                total_penalty += rf.weight
                reasons.append(f"Link: {rf.description}")

        # Message intent
        if message_intent:
            for sig in message_intent.risk_signals:
                total_penalty += sig.weight
                reasons.append(f"Message: {sig.description}")

        # File analysis
        for fr in file_results:
            for rf in fr.risk_factors:
                total_penalty += rf.weight
                reasons.append(f"File '{fr.filename}': {rf.description}")

        # Cap total penalty to avoid going below 10 quickly
        total_penalty = min(total_penalty, 90)
        final_score = max(0, base_score - total_penalty)

        # Map to risk level by thresholds
        if final_score >= self.cfg.min_score_safe:
            risk_level = "Safe"
        elif final_score >= self.cfg.min_score_caution:
            risk_level = "Caution"
        else:
            risk_level = "Dangerous"

        # Zero‑day safety rule:
        # if domain is very new AND risk level would be Safe, downgrade to Caution.
        if has_very_new_domain and risk_level == "Safe":
            risk_level = "Caution"
            reasons.append(
                "This website is very new, so it is treated with extra caution even though nothing else looks risky yet."
            )

        if not reasons and risk_level == "Safe":
            reasons.append("Nothing in this message stands out as risky.")

        return OverallTrustResult(
            score=final_score,
            risk_level=risk_level,
            user_facing_reasons=reasons,
        )
