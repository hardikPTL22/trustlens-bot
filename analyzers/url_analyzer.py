import logging
import re
from dataclasses import dataclass
from datetime import datetime
from typing import List, Optional
from urllib.parse import urlparse

import requests
import ssl
import socket

log = logging.getLogger(__name__)

_URL_REGEX = re.compile(
    r"(https?://[^\s<>]+)",
    re.IGNORECASE,
)

SHORTENER_DOMAINS = {
    "bit.ly",
    "t.co",
    "tinyurl.com",
    "goo.gl",
    "is.gd",
    "buff.ly",
    "ow.ly",
}

HIGH_RISK_KEYWORDS = {
    "login",
    "signin",
    "verify",
    "airdrop",
    "giveaway",
    "gift",
    "crypto",
    "wallet",
}

# High‑value brands where look‑alike domains are especially risky
TYPO_TARGETS = [
    "paypal.com",
    "discord.com",
    "binance.com",
    "coinbase.com",
    "steamcommunity.com",
]


@dataclass
class URLRiskFactor:
    description: str
    weight: int


@dataclass
class URLAnalysisResult:
    url: str
    expanded_url: str
    domain: str
    domain_age_days: Optional[int]
    risk_factors: List[URLRiskFactor]


class URLAnalyzer:
    def extract_urls(self, text: str) -> list[str]:
        return [m.group(1) for m in _URL_REGEX.finditer(text or "")]

    def analyze_url(self, url: str) -> URLAnalysisResult:
        expanded = self._expand_if_shortened(url)
        domain = urlparse(expanded).hostname or ""
        risk: list[URLRiskFactor] = []

        # 1) Shortener → slight risk, hides destination
        if domain in SHORTENER_DOMAINS:
            risk.append(
                URLRiskFactor(
                    "Link uses a URL shortener, so the final website is hidden",
                    10,
                )
            )

        # 2) Domain age → stronger signal for very new (zero‑day‑like) domains
        age_days = self._get_domain_age_days(domain)
        if age_days is not None:
            if age_days < 14:
                risk.append(
                    URLRiskFactor(
                        "Domain is very new (created in the last two weeks)",
                        25,
                    )
                )
            elif age_days < 90:
                risk.append(
                    URLRiskFactor(
                        "Domain is relatively new",
                        8,
                    )
                )

        # 3) Typosquatting heuristic – very conservative
        if self._looks_typosquatted(domain):
            risk.append(
                URLRiskFactor(
                    "Domain name looks very similar to a well‑known brand",
                    30,
                )
            )

        # 4) HTTPS and certificate
        if not expanded.lower().startswith("https://"):
            risk.append(
                URLRiskFactor(
                    "Link does not use HTTPS, connection is not securely encrypted",
                    20,
                )
            )
        else:
            if not self._has_valid_certificate(domain):
                risk.append(
                    URLRiskFactor(
                        "HTTPS certificate could not be checked or validated",
                        12,
                    )
                )

        # 5) Scam wording patterns in the URL itself
        if any(k in expanded.lower() for k in HIGH_RISK_KEYWORDS):
            risk.append(
                URLRiskFactor(
                    "Link mentions common scam‑related terms (login, giveaway, crypto, etc.)",
                    20,
                )
            )

        return URLAnalysisResult(
            url=url,
            expanded_url=expanded,
            domain=domain,
            domain_age_days=age_days,
            risk_factors=risk,
        )

    def _expand_if_shortened(self, url: str) -> str:
        host = urlparse(url).hostname or ""
        if host not in SHORTENER_DOMAINS:
            return url
        try:
            resp = requests.head(url, allow_redirects=True, timeout=4)
            return resp.url
        except requests.RequestException:
            return url

    def _get_domain_age_days(self, domain: str) -> Optional[int]:
        """
        Lightweight heuristic: use TLS certificate notBefore as a proxy for
        "public age". This is not exact, but gives a good hint for very new sites.
        """
        try:
            ctx = ssl.create_default_context()
            with ctx.wrap_socket(
                socket.socket(socket.AF_INET),
                server_hostname=domain,
            ) as s:
                s.settimeout(4)
                s.connect((domain, 443))
                cert = s.getpeercert()
            not_before = cert.get("notBefore")
            if not not_before:
                return None
            # Example: 'Jan  1 00:00:00 2024 GMT'
            dt = datetime.strptime(not_before, "%b %d %H:%M:%S %Y %Z")
            return (datetime.utcnow() - dt).days
        except Exception:
            return None

    def _has_valid_certificate(self, domain: str) -> bool:
        # Simple TLS check: if we can obtain a certificate, treat it as present.
        try:
            ctx = ssl.create_default_context()
            with ctx.wrap_socket(
                socket.socket(socket.AF_INET),
                server_hostname=domain,
            ) as s:
                s.settimeout(4)
                s.connect((domain, 443))
                s.getpeercert()
            return True
        except Exception:
            return False

    def _looks_typosquatted(self, domain: str) -> bool:
        base = domain.lower()
        for t in TYPO_TARGETS:
            if self._levenshtein(base, t) <= 1:
                return True
        return False

    def _levenshtein(self, a: str, b: str) -> int:
        if len(a) < len(b):
            a, b = b, a
        previous_row = list(range(len(b) + 1))
        for i, ca in enumerate(a, 1):
            current_row = [i]
            for j, cb in enumerate(b, 1):
                insertions = previous_row[j] + 1
                deletions = current_row[j - 1] + 1
                substitutions = previous_row[j - 1] + (ca != cb)
                current_row.append(min(insertions, deletions, substitutions))
            previous_row = current_row
        return previous_row[-1]
