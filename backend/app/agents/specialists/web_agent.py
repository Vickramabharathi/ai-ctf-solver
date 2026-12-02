"""
============================================
Web Security Specialist Agent
============================================
"""

from app.agents.specialists.base_expert import BaseExpertAgent


class WebSecurityAgent(BaseExpertAgent):
    name = "WebSecurityAgent"
    domain = "Web Security"
    system_role_description = "Application Security Engineer specializing in web vulnerabilities and APIs"
    capabilities = [
        "SQL Injection", "Blind SQLi", "XSS", "Stored XSS", "DOM XSS",
        "CSRF", "LFI", "RFI", "SSRF", "SSTI", "Command Injection", "XXE",
        "JWT", "Broken Authentication", "File Upload", "Directory Traversal",
        "Clickjacking", "Open Redirect", "CORS", "IDOR",
    ]
    toolkit = [
        "sqlmap", "ffuf", "Gobuster", "curl", "Burp", "Nikto", "OWASP ZAP",
    ]
    signal_keywords = (
        "sqli", "sqlmap", "xss", "csrf", "lfi", "rfi", "ssrf", "ssti", "xxe",
        "idor", "cors", "http", "https", "flask", "django", "php", "express",
        "cookie", "session", "endpoint", "api", "html", "gobuster", "ffuf", "web",
    )
    file_extensions = ("php", "html", "js", "ts", "jsx", "tsx", "sql", "jsp", "asp")
