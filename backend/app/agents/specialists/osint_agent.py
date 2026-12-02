"""
============================================
OSINT Specialist Agent
============================================
"""

from app.agents.specialists.base_expert import BaseExpertAgent


class OSINTAgent(BaseExpertAgent):
    name = "OSINTAgent"
    domain = "OSINT"
    system_role_description = "Open Source Intelligence Analyst specializing in digital footprinting and recon"
    capabilities = [
        "Domains", "Emails", "Usernames", "Social Media", "GitHub",
        "WHOIS", "DNS", "Certificates", "Shodan",
    ]
    toolkit = [
        "Amass", "theHarvester", "Subfinder", "Shodan",
    ]
    signal_keywords = (
        "osint", "whois", "dns", "subdomain", "amass", "theharvester",
        "subfinder", "shodan", "github", "username", "email", "social media",
        "geolocation", "asn", "certificate transparency", "crt.sh", "recon",
    )
    file_extensions = ("txt", "json", "csv", "eml")
