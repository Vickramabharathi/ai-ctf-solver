"""
============================================
Reverse Engineering Specialist Agent
============================================
"""

from app.agents.specialists.base_expert import BaseExpertAgent


class ReverseEngineeringAgent(BaseExpertAgent):
    name = "ReverseEngineeringAgent"
    domain = "Reverse Engineering"
    system_role_description = "Binary Reverse Engineer specializing in static disassembly and bytecode inspection"
    capabilities = [
        "ELF", "PE", "DLL", "EXE", "Mach-O",
        "Python Bytecode", "Java Bytecode", "Android APK",
    ]
    toolkit = [
        "Ghidra", "IDA", "Radare2", "strings", "objdump", "readelf", "gdb",
    ]
    signal_keywords = (
        "elf", "pe32", "mach-o", "readelf", "objdump", "ghidra", "radare2",
        "ida", "upx", "disassembly", "keygen", "license", "decompile",
        "bytecode", "pyc", "apk", "dex", "reverse", "stripped", "entry point",
    )
    file_extensions = ("elf", "exe", "dll", "so", "bin", "out", "pyc", "class", "jar", "apk", "dylib")
