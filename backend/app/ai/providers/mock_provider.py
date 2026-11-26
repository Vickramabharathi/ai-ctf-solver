"""
============================================
Mock LLM Provider
============================================
Provides deterministic, rule-based intelligence for testing and offline development.
Accurately simulates real LLM reasoning based on file attributes and static evidence.
============================================
"""

import json
import time
from typing import Any, TypeVar

from pydantic import BaseModel

from app.ai.accounting.token_counter import TokenCounter
from app.ai.base import BaseLLM, LLMMessage, LLMResponse, TokenUsage
from app.ai.parsers.response_parser import ResponseParser

T = TypeVar("T", bound=BaseModel)


class MockLLMProvider(BaseLLM):
    """Hermetic mock LLM provider generating structured XAI responses."""

    def __init__(self, model_name: str = "mock-model", api_key: str = "", base_url: str = ""):
        super().__init__(model_name=model_name, api_key=api_key, base_url=base_url)

    @property
    def provider_name(self) -> str:
        return "mock"

    async def generate(
        self,
        messages: list[LLMMessage],
        temperature: float = 0.2,
        max_tokens: int = 2048,
        **kwargs: Any,
    ) -> LLMResponse:
        start_time = time.time()
        system_text = " ".join([m.content for m in messages if m.role == "system"]).lower()
        user_text = " ".join([m.content for m in messages if m.role == "user"]).lower()

        # Determine challenge category
        category = "Reverse Engineering"
        confidence = 0.92
        reasoning = (
            "Evidence shows an executable binary (ELF/PE) with stripped symbols and entry point. "
            "High entropy sections suggest potential packing or custom logic requiring disassembler analysis."
        )

        known_categories = [
            "Reverse Engineering",
            "Web Security",
            "Cryptography",
            "Forensics",
            "Steganography",
            "Binary Exploitation (Pwn)",
            "OSINT",
            "Miscellaneous",
        ]

        # Check explicit accepted/confirmed category in prompt
        matched_known = False
        for known_cat in known_categories:
            if (
                f"accepted category: {known_cat.lower()}" in user_text
                or f"category': '{known_cat.lower()}'" in user_text
                or f'category": "{known_cat.lower()}"' in user_text
            ):
                category = known_cat
                matched_known = True
                break

        if not matched_known:
            if any(k in user_text for k in ("pcap", "network packet", "volatility")):
                category = "Forensics"
                confidence = 0.89
                reasoning = "Network packet capture (PCAP) with suspicious HTTP/DNS traffic streams identified."
            elif any(k in user_text for k in ("stego", "exif", "lsb")):
                category = "Steganography"
                confidence = 0.86
                reasoning = (
                    "Image file containing non-standard metadata chunks and "
                    "anomalous LSB bitplane distributions."
                )
            elif any(k in user_text for k in ("rsa", "cipher", "crypto", "weak prng")):
                category = "Cryptography"
                confidence = 0.94
                reasoning = (
                    "Mathematical structures and cryptographic keys detected, "
                    "suggesting custom cipher or weak PRNG."
                )
            elif any(k in user_text for k in ("sqli", "jwt", "xss", "ssrf")):
                category = "Web Security"
                confidence = 0.91
                reasoning = (
                    "Web service parameters and source files indicating potential injection or access control bypass."
                )
            elif any(k in user_text for k in ("buffer overflow", "rop chain", "canary")):
                category = "Binary Exploitation (Pwn)"
                confidence = 0.90
                reasoning = (
                    "Binary executable with missing stack canaries and NX disabled, "
                    "suggesting memory corruption vector."
                )

        # Distinguish which agent prompt was executed
        is_strategy = (
            "strategy planner" in system_text
            or "solution strategy" in user_text
            or "strategy" in user_text and "phases" in user_text
        )
        is_judge = (
            "soc lead" in system_text
            or ("judge" in user_text or "verdict" in user_text) and not is_strategy
        )

        if is_strategy:
            content_dict: dict[str, Any] = {
                "category": category,
                "title": f"Analytical Roadmap for {category} Challenge",
                "phases": [
                    {
                        "phase_name": "Phase 1: Initial Triage & Reconnaissance",
                        "objective": "Verify headers, validate architecture, and inspect raw embedded strings.",
                        "tools": ["file", "strings", "rabin2"],
                    },
                    {
                        "phase_name": "Phase 2: Deep Analysis & Static Decompilation",
                        "objective": (
                            "Decompile target structures and trace control flow logic to find verification checks."
                        ),
                        "tools": ["Ghidra", "IDA Free", "CyberChef"],
                    },
                    {
                        "phase_name": "Phase 3: Verification & Flag Reconstruction",
                        "objective": "Reconstruct expected algorithm behavior and verify flag output format.",
                        "tools": ["python3", "pwntools"],
                    },
                ],
                "recommended_tools": ["Ghidra", "radare2", "CyberChef", "strings"],
                "pitfalls": ["Avoid brute forcing without checking key spaces", "Watch for anti-debugging traps"],
                "safety_guidelines": "Execute in isolated sandbox. Do not run untrusted binaries directly on host.",
            }
        elif is_judge:
            content_dict = {
                "verdict": "ACCEPT",
                "justification": f"Classifier correctly attributed technical characteristics to {category}.",
                "confirmed_category": category,
                "confidence_score": confidence,
                "recommended_specialist": f"{category.replace(' ', '')}Specialist",
                "recommended_tools": ["Ghidra", "radare2", "strings", "binwalk"],
                "evidence_coverage": "Strong evidence coverage with matching file headers and IOCs.",
            }
        else:
            # Default to Classifier Agent response
            content_dict = {
                "category": category,
                "confidence": confidence,
                "reasoning": reasoning,
                "alternative_categories": [
                    {"category": "Miscellaneous", "probability": 0.05, "rationale": "Possible custom wrapper script."},
                    {"category": "Forensics", "probability": 0.03, "rationale": "Potential hidden embedded archive."},
                ],
                "key_evidence": ["Magic byte validation", "Entropy scan", "String extraction"],
                "identified_indicators": ["flag{", "SUSPICIOUS_HEADER"],
                "recommended_tools": ["Ghidra", "objdump", "strings"],
                "risks": ["Possible UPX packing detected", "Anti-tamper checks present"],
            }

        content = json.dumps(content_dict, indent=2)
        latency_ms = int((time.time() - start_time) * 1000)
        p_tokens = TokenCounter.count_messages_tokens(messages)
        c_tokens = TokenCounter.count_tokens(content)

        return LLMResponse(
            content=content,
            model=self.model_name,
            provider=self.provider_name,
            usage=TokenUsage(
                prompt_tokens=p_tokens,
                completion_tokens=c_tokens,
                total_tokens=p_tokens + c_tokens,
            ),
            latency_ms=latency_ms,
            finish_reason="stop",
            raw_response=content_dict,
        )

    async def generate_structured(
        self,
        messages: list[LLMMessage],
        schema: type[T],
        temperature: float = 0.2,
        max_tokens: int = 2048,
        **kwargs: Any,
    ) -> tuple[T, LLMResponse]:
        response = await self.generate(messages, temperature, max_tokens, **kwargs)
        structured = ResponseParser.parse_structured(response.content, schema)
        return structured, response
