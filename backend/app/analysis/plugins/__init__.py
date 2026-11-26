"""
============================================
Analysis Plugins Package
============================================
Registers all built-in static analysis plugins into the global AnalyzerRegistry.
============================================
"""

from app.analysis.plugins.binwalk_plugin import BinwalkPlugin
from app.analysis.plugins.elf_plugin import ELFPlugin
from app.analysis.plugins.entropy_plugin import FileEntropyPlugin
from app.analysis.plugins.exif_plugin import ExifPlugin
from app.analysis.plugins.file_plugin import FilePlugin
from app.analysis.plugins.hashid_plugin import HashIDPlugin
from app.analysis.plugins.ioc_plugin import IOCPlugin
from app.analysis.plugins.objdump_plugin import ObjdumpPlugin
from app.analysis.plugins.office_plugin import OfficeMetadataPlugin
from app.analysis.plugins.pdf_plugin import PDFPlugin
from app.analysis.plugins.pe_plugin import PEPlugin
from app.analysis.plugins.readelf_plugin import ReadelfPlugin
from app.analysis.plugins.strings_plugin import StringsPlugin
from app.analysis.plugins.yara_plugin import YaraPlugin
from app.analysis.registry import analyzer_registry

# Register all built-in plugins
ALL_PLUGINS = [
    FilePlugin,
    StringsPlugin,
    FileEntropyPlugin,
    IOCPlugin,
    HashIDPlugin,
    ELFPlugin,
    PEPlugin,
    BinwalkPlugin,
    PDFPlugin,
    ExifPlugin,
    OfficeMetadataPlugin,
    YaraPlugin,
    ReadelfPlugin,
    ObjdumpPlugin,
]

for plugin_cls in ALL_PLUGINS:
    analyzer_registry.register(plugin_cls)

__all__ = [
    "ALL_PLUGINS",
    "FilePlugin",
    "StringsPlugin",
    "FileEntropyPlugin",
    "IOCPlugin",
    "HashIDPlugin",
    "ELFPlugin",
    "PEPlugin",
    "BinwalkPlugin",
    "PDFPlugin",
    "ExifPlugin",
    "OfficeMetadataPlugin",
    "YaraPlugin",
    "ReadelfPlugin",
    "ObjdumpPlugin",
]
