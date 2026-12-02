"""
============================================
Cryptography Specialist Agent
============================================
"""

from app.agents.specialists.base_expert import BaseExpertAgent


class CryptoAgent(BaseExpertAgent):
    name = "CryptoAgent"
    domain = "Cryptography"
    system_role_description = "Cryptanalyst specializing in classical ciphers, asymmetric math, and hashing"
    capabilities = [
        "Caesar", "ROT13", "Base64", "Base32", "Base58", "Base85",
        "Hex", "Binary", "Vigenere", "Affine", "Rail Fence", "Morse",
        "AES", "DES", "RSA", "ECC", "Diffie-Hellman", "Hash Recognition",
        "JWT", "Certificates",
    ]
    toolkit = [
        "CyberChef", "Hashcat", "John", "RsaCtfTool", "OpenSSL", "Python scripts",
    ]
    signal_keywords = (
        "rsa", "aes", "des", "cipher", "crypto", "base64", "base32", "base58",
        "rot13", "caesar", "vigenere", "affine", "morse", "jwt", "pkcs",
        "modulus", "exponent", "hashid", "md5", "sha256", "certificate", "ecc", "diffie-hellman",
    )
    file_extensions = ("pem", "key", "crt", "pub", "enc", "asc", "gpg")
