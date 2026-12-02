"""
============================================
Digital Forensics Specialist Agent
============================================
"""

from app.agents.specialists.base_expert import BaseExpertAgent


class ForensicsAgent(BaseExpertAgent):
    name = "ForensicsAgent"
    domain = "Forensics"
    system_role_description = "DFIR Analyst specializing in packet captures, memory dumps, and disk carving"
    capabilities = [
        "PCAP", "Memory Dump", "Disk Image", "Log Files",
        "Office Files", "Images", "PDF", "Email",
    ]
    toolkit = [
        "Volatility", "Wireshark", "Autopsy", "Foremost", "Scalpel", "ExifTool", "Binwalk",
    ]
    signal_keywords = (
        "pcap", "pcapng", "wireshark", "tshark", "volatility", "memory dump",
        "ram", "disk image", "autopsy", "foremost", "scalpel", "syslog",
        "evtx", "eml", "mbox", "pdf", "docx", "xlsx", "forensics", "carving",
    )
    file_extensions = ("pcap", "pcapng", "cap", "raw", "mem", "dd", "img", "dmp", "pdf", "docx", "eml", "log")
