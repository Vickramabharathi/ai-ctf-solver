"""
============================================
Tool Wrappers & Registry Unit Tests
============================================
Verifies all 20+ tool plugins, CLI command construction, and output parsing.
============================================
"""

from app.tools.registry import ToolRegistry


def test_registry_contains_all_tools():
    all_tools = ToolRegistry.list_all()
    assert len(all_tools) >= 20
    names = ToolRegistry.get_tool_names()

    required_tools = [
        "file", "strings", "exiftool", "binwalk", "readelf", "objdump",
        "hashid", "yara", "pdfinfo", "pefile", "nmap", "gobuster",
        "ffuf", "sqlmap", "john", "hashcat", "pwntools", "gdb",
        "tshark", "volatility", "foremost", "scalpel",
    ]
    for t in required_tools:
        assert t in names, f"Required tool '{t}' missing from registry"


def test_file_wrapper():
    wrapper = ToolRegistry.get("file")
    assert wrapper is not None
    cmd = wrapper.build_command("sample.elf", ["-b"])
    assert cmd == ["file", "-b", "sample.elf"]

    parsed = wrapper.parse_output(0, "ELF 64-bit LSB executable, x86-64", "")
    assert parsed["is_executable"] is True
    assert len(wrapper.get_recommendations(parsed)) > 0


def test_strings_wrapper():
    wrapper = ToolRegistry.get("strings")
    assert wrapper is not None
    cmd = wrapper.build_command("binary.bin", ["-a"])
    assert "binary.bin" in cmd

    raw_output = "Welcome\nflag{found_in_strings}\nsecret_password\nHello\n"
    parsed = wrapper.parse_output(0, raw_output, "")
    assert len(parsed["flag_candidates"]) == 1
    assert "flag{found_in_strings}" in parsed["flag_candidates"][0]


def test_readelf_wrapper():
    wrapper = ToolRegistry.get("readelf")
    assert wrapper is not None
    sample_stdout = """ELF Header:
  Class:                             ELF64
  Machine:                           Advanced Micro Devices X86-64
  Entry point address:               0x401000
Section Headers:
  [ 1] .text
  [ 2] .rodata
"""
    parsed = wrapper.parse_output(0, sample_stdout, "")
    assert "X86-64" in parsed["architecture"]
    assert parsed["entry_point"] == "0x401000"
    assert parsed["section_count"] == 2


def test_pwntools_wrapper():
    wrapper = ToolRegistry.get("pwntools")
    assert wrapper is not None
    sample_output = """[*] '/path/vuln'
    Arch:     amd64-64-little
    RELRO:    Partial RELRO
    Stack:    No canary found
    NX:       NX disabled
    PIE:      No PIE (0x400000)
"""
    parsed = wrapper.parse_output(0, sample_output, "")
    assert parsed["stack_canary"] is False
    assert parsed["nx_bit"] is False
    assert parsed["pie"] is False
    recs = wrapper.get_recommendations(parsed)
    assert any("shellcode" in r for r in recs)
    assert any("Buffer overflow" in r for r in recs)


def test_sqlmap_wrapper():
    wrapper = ToolRegistry.get("sqlmap")
    assert wrapper is not None
    cmd = wrapper.build_command("http://127.0.0.1/vuln.php?id=1", [])
    assert "--batch" in cmd  # Enforce headless

    sample_output = "[*] sqlmap identified the following injection points with a total of 50 HTTP(s) requests:\n"
    parsed = wrapper.parse_output(0, sample_output, "")
    assert parsed["vulnerable"] is True
    recs = wrapper.get_recommendations(parsed)
    assert "CONFIRMED" in recs[0]
