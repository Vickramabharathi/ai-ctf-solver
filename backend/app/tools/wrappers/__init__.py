"""
============================================
Tool Wrappers Registration
============================================
Registers all 22 cybersecurity tools into the central ToolRegistry.
============================================
"""

from app.tools.registry import ToolRegistry
from app.tools.wrappers.binary_analysis import (
    GdbToolWrapper,
    ObjdumpToolWrapper,
    PefileToolWrapper,
    PwntoolsToolWrapper,
    ReadelfToolWrapper,
)
from app.tools.wrappers.crypto_cracking import (
    HashcatToolWrapper,
    HashIdToolWrapper,
    JohnToolWrapper,
    YaraToolWrapper,
)
from app.tools.wrappers.file_inspection import (
    ExifToolWrapper,
    FileToolWrapper,
    PdfInfoToolWrapper,
    StringsToolWrapper,
)
from app.tools.wrappers.forensics_stego import (
    BinwalkToolWrapper,
    ForemostToolWrapper,
    ScalpelToolWrapper,
    TsharkToolWrapper,
    VolatilityToolWrapper,
)
from app.tools.wrappers.web_recon import (
    FfufToolWrapper,
    GobusterToolWrapper,
    NmapToolWrapper,
    SqlmapToolWrapper,
)


def register_all_tools() -> None:
    """Registers the complete catalog of 22 security tools."""
    wrappers = [
        # File Inspection & Basic Triaging (4)
        FileToolWrapper(),
        StringsToolWrapper(),
        ExifToolWrapper(),
        PdfInfoToolWrapper(),
        # Binary Analysis & Disassembly (5)
        ReadelfToolWrapper(),
        ObjdumpToolWrapper(),
        PefileToolWrapper(),
        PwntoolsToolWrapper(),
        GdbToolWrapper(),
        # Forensics & Steganography (5)
        BinwalkToolWrapper(),
        ForemostToolWrapper(),
        ScalpelToolWrapper(),
        TsharkToolWrapper(),
        VolatilityToolWrapper(),
        # Cryptography & Hash Cracking (4)
        HashIdToolWrapper(),
        JohnToolWrapper(),
        HashcatToolWrapper(),
        YaraToolWrapper(),
        # Web Security & Reconnaissance (4)
        NmapToolWrapper(),
        GobusterToolWrapper(),
        FfufToolWrapper(),
        SqlmapToolWrapper(),
    ]

    for w in wrappers:
        ToolRegistry.register(w)


# Automatically initialize registry on module import
register_all_tools()
