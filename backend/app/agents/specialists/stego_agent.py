"""
============================================
Steganography Specialist Agent
============================================
"""

from app.agents.specialists.base_expert import BaseExpertAgent


class SteganographyAgent(BaseExpertAgent):
    name = "SteganographyAgent"
    domain = "Steganography"
    system_role_description = "Steganalysis Specialist uncovering hidden channels in media and metadata"
    capabilities = [
        "Hidden Images", "Audio Stego", "LSB", "Metadata", "ZIP in Images",
    ]
    toolkit = [
        "Steghide", "zsteg", "binwalk", "ExifTool",
    ]
    signal_keywords = (
        "stego", "steganography", "steghide", "zsteg", "lsb", "bitplane",
        "exif", "exiftool", "trailing data", "polyglot", "zip in image",
        "spectrogram", "wav", "png", "jpg", "jpeg", "bmp", "comment",
    )
    file_extensions = ("png", "jpg", "jpeg", "gif", "bmp", "wav", "mp3", "flac")
