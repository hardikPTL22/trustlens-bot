import logging
import mimetypes
from dataclasses import dataclass
from typing import List, Optional

import discord

log = logging.getLogger(__name__)

HIGH_RISK_EXTENSIONS = {
    ".exe",
    ".scr",
    ".bat",
    ".cmd",
    ".ps1",
    ".vbs",
    ".js",
    ".jar",
    ".msi",
    ".dll",
}

ARCHIVE_EXTENSIONS = {
    ".zip",
    ".rar",
    ".7z",
    ".gz",
    ".tar",
}

MAX_BYTES_TO_INSPECT = 4096


@dataclass
class FileRiskFactor:
    description: str
    weight: int


@dataclass
class FileAnalysisResult:
    filename: str
    size_bytes: int
    mime_type: Optional[str]
    risk_factors: List[FileRiskFactor]


class FileAnalyzer:
    async def analyze_attachment(
        self, attachment: discord.Attachment
    ) -> FileAnalysisResult:
        filename = attachment.filename or "file"
        size = attachment.size or 0
        ext = self._get_extension(filename)

        mime_type, _ = mimetypes.guess_type(filename)
        risk: list[FileRiskFactor] = []

        if ext in HIGH_RISK_EXTENSIONS:
            risk.append(
                FileRiskFactor(
                    f"File extension {ext} is commonly used for programs or scripts", 25
                )
            )

        if ext in ARCHIVE_EXTENSIONS:
            risk.append(
                FileRiskFactor(
                    "Archive files can contain hidden executables or scripts", 10
                )
            )

        header = await self._read_header(attachment)
        if header and self._looks_packed_or_encrypted(header):
            risk.append(
                FileRiskFactor("File header looks unusually random or compressed", 15)
            )

        return FileAnalysisResult(
            filename=filename,
            size_bytes=size,
            mime_type=mime_type,
            risk_factors=risk,
        )

    async def _read_header(self, attachment: discord.Attachment) -> bytes:
        try:
            data = await attachment.read(MAX_BYTES_TO_INSPECT)
            return data or b""
        except Exception:
            return b""

    def _get_extension(self, filename: str) -> str:
        dot = filename.rfind(".")
        if dot == -1:
            return ""
        return filename[dot:].lower()

    def _looks_packed_or_encrypted(self, data: bytes) -> bool:
        if len(data) < 64:
            return False
        # Simple entropy-like heuristic: if almost all bytes are non-zero and spread out
        unique_ratio = len(set(data)) / 256.0
        zero_ratio = data.count(0) / len(data)
        return unique_ratio > 0.6 and zero_ratio < 0.02
