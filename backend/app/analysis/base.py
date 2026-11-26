"""
============================================
Analysis Base Definitions & Contracts
============================================
Defines the base abstractions, data structures, and plugin contract
for the Static Analysis & Challenge Intelligence Engine.
Follows the Strategy Pattern for pluggable, independent analyzers.
============================================
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any


@dataclass
class FileIntelligence:
    """Complete technical metadata extracted for a file."""

    filename: str
    absolute_path: str
    relative_path: str
    extension: str
    file_size: int
    entropy: float
    entropy_label: str  # NORMAL, COMPRESSED, ENCRYPTED, PACKED
    magic_bytes: str  # Hex representation of first 16 bytes
    mime_type: str
    encoding: str
    permissions: str
    owner: str
    created_time: datetime | None
    modified_time: datetime | None
    sha256: str
    sha1: str
    md5: str
    crc32: str
    is_text: bool
    is_binary: bool
    is_archive: bool


@dataclass
class IndicatorItem:
    """An Indicator of Compromise (IOC) or CTF flag extracted by a plugin."""

    # Types: FLAG, IP, URL, DOMAIN, EMAIL, HASH, CRYPTO_WALLET, REGISTRY_KEY, MUTEX, API_KEY, SSH_KEY, PASSWORD
    indicator_type: str
    value: str
    context: str | None = None
    confidence: float = 90.0


@dataclass
class EvidenceItem:
    """Structured technical evidence discovered by a plugin."""

    category: str  # METADATA, ENTROPY, BINARY, NETWORK, CRYPTO, FORENSIC, WEB, STEGO
    title: str
    description: str
    raw_data: dict[str, Any] = field(default_factory=dict)
    severity: str = "INFO"  # INFO, LOW, MEDIUM, HIGH, CRITICAL
    weight: float = 1.0
    confidence: float = 90.0


@dataclass
class ToolExecutionRecord:
    """Record of an external or helper tool executed during analysis."""

    tool_name: str
    command: str
    exit_code: int
    stdout: str | None = None
    stderr: str | None = None
    execution_time: float = 0.0


@dataclass
class PluginOutput:
    """
    Standardized, normalized result contract returned by every analysis plugin.
    Guarantees consistent JSON output structure.
    """

    plugin: str
    status: str = "success"  # success, skipped, failed
    confidence: float = 100.0
    execution_time: float = 0.0
    findings: dict[str, Any] = field(default_factory=dict)
    recommendations: list[str] = field(default_factory=list)
    error_message: str | None = None
    evidence_items: list[EvidenceItem] = field(default_factory=list)
    indicators: list[IndicatorItem] = field(default_factory=list)
    tool_executions: list[ToolExecutionRecord] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        """Serializes findings into normalized JSON dictionary format."""
        return {
            "plugin": self.plugin,
            "status": self.status,
            "confidence": round(self.confidence, 2),
            "execution_time": round(self.execution_time, 4),
            "findings": self.findings,
            "recommendations": self.recommendations,
            "error_message": self.error_message,
        }


class BasePlugin(ABC):
    """
    Abstract Base Class for all Static Analysis Plugins.
    Enforces independence, pluggability, and consistent output normalization.
    """

    name: str
    version: str = "1.0.0"
    category: str = "general"
    description: str = ""
    author: str = "CTF Solver Core"

    @abstractmethod
    def supports_file(self, file_info: FileIntelligence) -> bool:
        """Determines whether this analyzer plugin is applicable for the given file."""
        raise NotImplementedError

    @abstractmethod
    async def analyze(
        self,
        file_path: str,
        file_info: FileIntelligence,
        context: dict[str, Any] | None = None,
    ) -> PluginOutput:
        """
        Executes static analysis on the target file.
        Must catch internal plugin exceptions and return a normalized PluginOutput.
        """
        raise NotImplementedError
