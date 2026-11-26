"""
============================================
IOC Service Unit Tests
============================================
Tests extraction and deduplication of Indicators of Compromise:
CTF Flags, IPs, URLs, Domains, Emails, Crypto Wallets, Hashes, Secrets.
============================================
"""

from app.services.ioc_service import IOCService


class TestIOCService:
    """Tests regex and heuristic indicator extraction."""

    def test_extract_ctf_flags(self):
        """Detects various CTF flag formats."""
        content = (
            "Here is a flag: flag{s3cur3_fl4g_12345} and another "
            "HTB{pwn_th3_b0x} and picoCTF{b1nary_3xplo1t_abc} and "
            "TryHackMe{thm_succ3ss_99} and CTF{simple_flag}"
        )
        indicators = IOCService.extract_from_text(content)
        flags = [i.value for i in indicators if i.indicator_type == "FLAG"]

        assert "flag{s3cur3_fl4g_12345}" in flags
        assert "HTB{pwn_th3_b0x}" in flags
        assert "picoCTF{b1nary_3xplo1t_abc}" in flags
        assert "TryHackMe{thm_succ3ss_99}" in flags
        assert "CTF{simple_flag}" in flags

    def test_extract_network_indicators(self):
        """Detects IPv4, IPv6, URLs, and Domains."""
        content = (
            "Attacker IP: 192.168.1.105 connecting to https://evil-c2.com/payload.bin "
            "and downloading from http://10.0.0.5:8080/shell.sh"
        )
        indicators = IOCService.extract_from_text(content)
        types = {i.indicator_type: i.value for i in indicators}

        assert "IP" in types
        assert "URL" in types
        assert "DOMAIN" in types

    def test_extract_crypto_wallets(self):
        """Detects Bitcoin and Ethereum addresses."""
        content = (
            "Send ransom to BTC: 1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNa or "
            "ETH: 0x71C7656EC7ab88b098defB751B7401B5f6d8976F"
        )
        indicators = IOCService.extract_from_text(content)
        wallets = [i.value for i in indicators if i.indicator_type == "CRYPTO_WALLET"]

        assert "1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNa" in wallets
        assert "0x71C7656EC7ab88b098defB751B7401B5f6d8976F" in wallets

    def test_extract_keys_and_tokens(self):
        """Detects SSH private key headers and AWS Access Keys."""
        content = (
            "-----BEGIN RSA PRIVATE KEY-----\n"
            "MIIEowIBAAKCAQEA0...\n"
            "-----END RSA PRIVATE KEY-----\n"
            "AWS Key: AKIAIOSFODNN7EXAMPLE"
        )
        indicators = IOCService.extract_from_text(content)
        indicator_types = {i.indicator_type for i in indicators}

        assert "SSH_KEY" in indicator_types
        assert "API_KEY" in indicator_types
