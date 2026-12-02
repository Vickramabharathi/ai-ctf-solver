"""
============================================
Binary Exploitation (Pwn) Specialist Agent
============================================
"""

from app.agents.specialists.base_expert import BaseExpertAgent


class BinaryExploitationAgent(BaseExpertAgent):
    name = "BinaryExploitationAgent"
    domain = "Binary Exploitation"
    system_role_description = "Vulnerability Researcher specializing in memory corruption and binary mitigations"
    capabilities = [
        "Buffer Overflow", "ROP", "Stack Canary", "NX", "PIE",
        "RELRO", "Format String", "Heap",
    ]
    toolkit = [
        "Pwntools", "GDB", "ROPgadget", "one_gadget", "checksec",
    ]
    signal_keywords = (
        "buffer overflow", "rop", "stack canary", "no canary", "nx disabled",
        "no pie", "relro", "format string", "heap", "pwntools", "checksec",
        "one_gadget", "ropgadget", "gets", "strcpy", "printf", "malloc", "free", "pwn",
    )
    file_extensions = ("elf", "bin", "out", "c", "cpp")
