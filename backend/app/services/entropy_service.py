"""
============================================
Entropy Service
============================================
Calculates mathematical Shannon entropy and sliding window entropy
to detect packed executables, encrypted payloads, and obfuscation.
Shannon Entropy formula: H(X) = -sum(P(x) * log2(P(x))) for bytes 0..255.
Output range: 0.0 (uniform/zeroed) to 8.0 (completely random / encrypted).
============================================
"""

import math
from collections import Counter
from typing import Any


class EntropyService:
    """Service providing Shannon entropy analysis and packing heuristics."""

    @staticmethod
    def calculate_entropy(data: bytes) -> float:
        """
        Calculates the Shannon entropy of a byte sequence.
        Returns a float between 0.0 and 8.0.
        """
        if not data:
            return 0.0

        length = len(data)
        counts = Counter(data)
        entropy = 0.0

        for count in counts.values():
            p_x = count / length
            entropy -= p_x * math.log2(p_x)

        return round(entropy, 4)

    @classmethod
    def calculate_file_entropy(cls, file_path: str, max_read_bytes: int = 10 * 1024 * 1024) -> float:
        """
        Calculates entropy of a file on disk (reads up to max_read_bytes).
        """
        try:
            with open(file_path, "rb") as f:
                data = f.read(max_read_bytes)
            return cls.calculate_entropy(data)
        except Exception:
            return 0.0

    @classmethod
    def calculate_windowed_entropy(
        cls, data: bytes, window_size: int = 1024, step_size: int = 512
    ) -> list[dict[str, Any]]:
        """
        Calculates sliding window entropy across a byte stream.
        Identifies specific internal high-entropy sections (e.g. encrypted payloads).
        """
        if not data or len(data) < window_size:
            return [{"offset": 0, "size": len(data), "entropy": cls.calculate_entropy(data)}]

        results: list[dict[str, Any]] = []
        for offset in range(0, len(data) - window_size + 1, step_size):
            chunk = data[offset : offset + window_size]
            chunk_entropy = cls.calculate_entropy(chunk)
            results.append({
                "offset": offset,
                "size": len(chunk),
                "entropy": chunk_entropy,
            })
        return results

    @staticmethod
    def classify_entropy(entropy: float) -> str:
        """
        Classifies entropy value into actionable security categories:
        - 0.0 - 1.0: LOW (padded/zeros)
        - 1.0 - 5.0: NORMAL (plain text, structured data, source code)
        - 5.0 - 6.8: NORMAL_BINARY (compiled executable code, uncompressed data)
        - 6.8 - 7.2: COMPRESSED (compressed archives, media)
        - 7.2 - 8.0: PACKED_OR_ENCRYPTED (packed malware, encrypted data, high randomness)
        """
        if entropy < 1.0:
            return "LOW"
        if entropy < 5.0:
            return "NORMAL"
        if entropy < 6.8:
            return "NORMAL_BINARY"
        if entropy < 7.2:
            return "COMPRESSED"
        return "PACKED_OR_ENCRYPTED"
