"""
============================================
Specialist Agents Registry Initialization
============================================
Registers all 8 independent, replaceable domain expert agents.
============================================
"""

from app.agents.specialists.base_expert import (
    AgentComparisonItem,
    AgentContext,
    AgentRunTelemetry,
    BaseExpertAgent,
    CollaborativeJudgeOutput,
    ExecutionPlanOutput,
    ExpertAgentRegistry,
    PlanStep,
    SpecialistOutput,
)
from app.agents.specialists.crypto_agent import CryptoAgent
from app.agents.specialists.forensics_agent import ForensicsAgent
from app.agents.specialists.misc_agent import MiscAgent
from app.agents.specialists.osint_agent import OSINTAgent
from app.agents.specialists.pwn_agent import BinaryExploitationAgent
from app.agents.specialists.reverse_agent import ReverseEngineeringAgent
from app.agents.specialists.stego_agent import SteganographyAgent
from app.agents.specialists.web_agent import WebSecurityAgent


def register_default_experts() -> None:
    """Registers the 8 core cybersecurity domain expert agents."""
    experts: list[BaseExpertAgent] = [
        CryptoAgent(),
        WebSecurityAgent(),
        ReverseEngineeringAgent(),
        ForensicsAgent(),
        BinaryExploitationAgent(),
        SteganographyAgent(),
        OSINTAgent(),
        MiscAgent(),
    ]
    for expert in experts:
        ExpertAgentRegistry.register(expert)


register_default_experts()

__all__ = [
    "AgentContext",
    "AgentComparisonItem",
    "AgentRunTelemetry",
    "BaseExpertAgent",
    "CollaborativeJudgeOutput",
    "ExecutionPlanOutput",
    "ExpertAgentRegistry",
    "PlanStep",
    "SpecialistOutput",
    "CryptoAgent",
    "WebSecurityAgent",
    "ReverseEngineeringAgent",
    "ForensicsAgent",
    "BinaryExploitationAgent",
    "SteganographyAgent",
    "OSINTAgent",
    "MiscAgent",
    "register_default_experts",
]
