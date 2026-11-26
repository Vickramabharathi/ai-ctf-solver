"""
============================================
IOC & Indicator Extraction Service
============================================
Robust regex and pattern-matching engine for detecting Indicators of Compromise (IOCs):
Flags, IP Addresses, URLs, Domains, Emails, Registry Keys, Mutex Names,
Crypto Wallets, Hashes, Passwords, Tokens, API Keys, and SSH Keys.
============================================
"""

import re

from app.analysis.base import IndicatorItem


class IOCService:
    """Service extracting and normalizing Indicators of Compromise from text and bytes."""

    # Pre-compiled Regex Patterns for High Performance
    FLAG_PATTERNS = [
        re.compile(r"(?:flag|FLAG)\{[A-Za-z0-9_\-!@#$%^&*+=?]+\}", re.IGNORECASE),
        re.compile(r"(?:htb|HTB)\{[A-Za-z0-9_\-!@#$%^&*+=?]+\}"),
        re.compile(r"(?:thm|THM)\{[A-Za-z0-9_\-!@#$%^&*+=?]+\}"),
        re.compile(r"picoCTF\{[A-Za-z0-9_\-!@#$%^&*+=?]+\}", re.IGNORECASE),
        re.compile(r"Hero\{[A-Za-z0-9_\-!@#$%^&*+=?]+\}"),
        re.compile(r"TryHackMe\{[A-Za-z0-9_\-!@#$%^&*+=?]+\}"),
        re.compile(r"(?:ctf|CTF)\{[A-Za-z0-9_\-!@#$%^&*+=?]+\}"),
    ]

    IPV4_PATTERN = re.compile(
        r"\b(?:(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\.){3}(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\b"
    )
    IPV6_PATTERN = re.compile(
        r"\b(?:[0-9a-fA-F]{1,4}:){7}[0-9a-fA-F]{1,4}\b"
    )
    URL_PATTERN = re.compile(
        r"\b(?:https?|ftp)://[a-zA-Z0-9_\-\.]+(?::[0-9]+)?(?:/[^\s\"'<>]*)?"
    )
    DOMAIN_PATTERN = re.compile(
        r"\b(?:[a-zA-Z0-9](?:[a-zA-Z0-9\-]{0,61}[a-zA-Z0-9])?\.)+(?:com|org|net|edu|gov|io|ai|me|info|biz|ru|cn|de|uk|xyz|top|site|club|online|dev)\b",
        re.IGNORECASE,
    )
    EMAIL_PATTERN = re.compile(
        r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"
    )
    REGISTRY_KEY_PATTERN = re.compile(
        r"\b(?:HKEY_LOCAL_MACHINE|HKEY_CURRENT_USER|HKEY_CLASSES_ROOT|HKEY_USERS|HKEY_CURRENT_CONFIG|HKLM|HKCU)\\[A-Za-z0-9_\\\-]+\b",
        re.IGNORECASE,
    )
    MUTEX_PATTERN = re.compile(
        r"\b(?:Global\\|Local\\|\\BaseNamedObjects\\)[A-Za-z0-9_\-\.]+\b"
    )
    BITCOIN_ADDRESS_PATTERN = re.compile(
        r"\b(?:[13][a-km-zA-HJ-NP-Z1-9]{25,34}|bc1[a-z0-9]{39,59})\b"
    )
    ETHEREUM_ADDRESS_PATTERN = re.compile(
        r"\b0x[a-fA-F0-9]{40}\b"
    )
    MD5_PATTERN = re.compile(r"\b[a-fA-F0-9]{32}\b")
    SHA1_PATTERN = re.compile(r"\b[a-fA-F0-9]{40}\b")
    SHA256_PATTERN = re.compile(r"\b[a-fA-F0-9]{64}\b")
    SSH_KEY_PATTERN = re.compile(
        r"-----BEGIN (?:RSA|OPENSSH|DSA|EC)?\s*PRIVATE KEY-----", re.IGNORECASE
    )
    JWT_PATTERN = re.compile(
        r"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\b"
    )
    AWS_KEY_PATTERN = re.compile(r"\bAKIA[0-9A-Z]{16}\b")

    @classmethod
    def extract_from_text(cls, text: str, max_matches_per_type: int = 50) -> list[IndicatorItem]:
        """
        Scans plain text string and returns extracted deduplicated IndicatorItems.
        """
        indicators: list[IndicatorItem] = []
        seen: set[tuple[str, str]] = set()

        def add_indicator(ind_type: str, val: str, context: str | None = None, confidence: float = 90.0):
            key = (ind_type, val)
            if key not in seen:
                seen.add(key)
                indicators.append(
                    IndicatorItem(
                        indicator_type=ind_type,
                        value=val,
                        context=context[:200] if context else None,
                        confidence=confidence,
                    )
                )

        # 1. CTF Flags
        for pattern in cls.FLAG_PATTERNS:
            for match in pattern.finditer(text):
                flag_val = match.group(0)
                ctx = text[max(0, match.start() - 20) : match.end() + 20]
                add_indicator("FLAG", flag_val, context=ctx, confidence=100.0)

        # 2. URLs & Domains
        for match in cls.URL_PATTERN.finditer(text):
            if len(indicators) >= max_matches_per_type * 10:
                break
            add_indicator("URL", match.group(0), confidence=95.0)

        for match in cls.DOMAIN_PATTERN.finditer(text):
            dom = match.group(0).lower()
            if not dom.endswith(".local"):
                add_indicator("DOMAIN", dom, confidence=85.0)

        # 3. IP Addresses
        for match in cls.IPV4_PATTERN.finditer(text):
            ip = match.group(0)
            # Filter non-routable / generic versions like 0.0.0.0 or 127.0.0.1 if desired, but keep for CTFs
            add_indicator("IP", ip, confidence=90.0)

        for match in cls.IPV6_PATTERN.finditer(text):
            add_indicator("IP", match.group(0), confidence=90.0)

        # 4. Email Addresses
        for match in cls.EMAIL_PATTERN.finditer(text):
            add_indicator("EMAIL", match.group(0), confidence=95.0)

        # 5. Windows Artifacts
        for match in cls.REGISTRY_KEY_PATTERN.finditer(text):
            add_indicator("REGISTRY_KEY", match.group(0), confidence=90.0)

        for match in cls.MUTEX_PATTERN.finditer(text):
            add_indicator("MUTEX", match.group(0), confidence=90.0)

        # 6. Crypto Wallets
        for match in cls.BITCOIN_ADDRESS_PATTERN.finditer(text):
            add_indicator("CRYPTO_WALLET", match.group(0), context="Bitcoin Address", confidence=90.0)

        for match in cls.ETHEREUM_ADDRESS_PATTERN.finditer(text):
            add_indicator("CRYPTO_WALLET", match.group(0), context="Ethereum Address", confidence=90.0)

        # 7. Secrets & Keys
        for match in cls.SSH_KEY_PATTERN.finditer(text):
            add_indicator("SSH_KEY", "SSH Private Key Header Found", context=match.group(0), confidence=100.0)

        for match in cls.JWT_PATTERN.finditer(text):
            add_indicator("API_KEY", match.group(0), context="JSON Web Token (JWT)", confidence=95.0)

        for match in cls.AWS_KEY_PATTERN.finditer(text):
            add_indicator("API_KEY", match.group(0), context="AWS Access Key ID", confidence=95.0)

        # 8. Cryptographic Hashes (only collect if looks standalone/hash-like)
        for match in cls.SHA256_PATTERN.finditer(text):
            add_indicator("HASH", match.group(0), context="SHA256 Hash", confidence=85.0)

        for match in cls.MD5_PATTERN.finditer(text):
            val = match.group(0)
            if not val.startswith("0x") and val.isalnum() is not False:
                add_indicator("HASH", val, context="MD5 Hash Candidate", confidence=75.0)

        return indicators
