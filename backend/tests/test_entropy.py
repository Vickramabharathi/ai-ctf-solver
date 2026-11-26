"""
============================================
Entropy Service Unit Tests
============================================
Tests Shannon mathematical entropy calculation,
sliding window entropy analysis, and classification heuristics.
============================================
"""

import os

from app.services.entropy_service import EntropyService


class TestEntropyService:
    """Tests Shannon entropy functions."""

    def test_calculate_entropy_empty(self):
        """Empty data should yield 0.0 entropy."""
        assert EntropyService.calculate_entropy(b"") == 0.0

    def test_calculate_entropy_uniform_zeros(self):
        """Repeated single byte should yield 0.0 entropy."""
        data = b"\x00" * 1024
        assert EntropyService.calculate_entropy(data) == 0.0
        assert EntropyService.classify_entropy(0.0) == "LOW"

    def test_calculate_entropy_text(self):
        """Plain English text has typical entropy between 3.0 and 5.0."""
        text = b"The quick brown fox jumps over the lazy dog. Cybersecurity CTF analysis engine."
        entropy = EntropyService.calculate_entropy(text)
        assert 3.0 <= entropy <= 5.0
        assert EntropyService.classify_entropy(entropy) == "NORMAL"

    def test_calculate_entropy_random_high(self):
        """Cryptographically random data yields high entropy (> 7.5)."""
        random_bytes = os.urandom(4096)
        entropy = EntropyService.calculate_entropy(random_bytes)
        assert entropy >= 7.5
        assert EntropyService.classify_entropy(entropy) == "PACKED_OR_ENCRYPTED"

    def test_windowed_entropy(self):
        """Sliding window detects low entropy padding followed by high entropy payload."""
        padding = b"\x00" * 1024
        random_payload = os.urandom(1024)
        combined = padding + random_payload

        windows = EntropyService.calculate_windowed_entropy(combined, window_size=512, step_size=512)
        assert len(windows) >= 3
        # First window is pure zeros
        assert windows[0]["entropy"] == 0.0
        # Later window contains random bytes
        assert windows[-1]["entropy"] >= 7.0
