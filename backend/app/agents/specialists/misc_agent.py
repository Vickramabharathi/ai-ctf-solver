"""
============================================
Miscellaneous Specialist Agent
============================================
"""

from app.agents.specialists.base_expert import BaseExpertAgent


class MiscAgent(BaseExpertAgent):
    name = "MiscAgent"
    domain = "Misc"
    system_role_description = "Generalist Analyst handling esoteric encodings, logic puzzles, and unknown formats"
    capabilities = [
        "Encoding", "Logic", "Programming", "Custom challenges", "Unknown formats",
    ]
    toolkit = [
        "Python scripts", "CyberChef", "file", "strings",
    ]
    signal_keywords = (
        "misc", "miscellaneous", "puzzle", "esolang", "brainfuck", "whitespace",
        "qr", "barcode", "encoding", "custom protocol", "logic", "maze",
    )
    file_extensions = ("txt", "py", "json", "yaml", "yml", "xml")
