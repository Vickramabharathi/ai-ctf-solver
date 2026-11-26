"""
============================================
Specialist Selector Node
============================================
Routes the validated challenge category to the corresponding
specialist domain agent.
============================================
"""

from typing import Any

from app.agents.state import ClassificationState

SPECIALIST_AGENT_MAP: dict[str, str] = {
    "Reverse Engineering": "ReverseEngineeringSpecialist",
    "Web Security": "WebSecuritySpecialist",
    "Cryptography": "CryptographySpecialist",
    "Forensics": "ForensicsSpecialist",
    "Steganography": "SteganographySpecialist",
    "Binary Exploitation (Pwn)": "BinaryExploitationSpecialist",
    "OSINT": "OSINTSpecialist",
    "Miscellaneous": "MiscellaneousSpecialist",
}


async def specialist_selector_node(state: ClassificationState) -> dict[str, Any]:
    """
    Selects the targeted specialist agent based on the confirmed primary category.
    """
    category = state.get("primary_category", "Miscellaneous")
    specialist = SPECIALIST_AGENT_MAP.get(category, f"{category.replace(' ', '')}Specialist")

    reasoning_step = {
        "step_name": "specialist_routing",
        "agent_role": "Dispatcher Agent",
        "reasoning_text": (
            f"Routing challenge category '{category}' to specialist agent '{specialist}' "
            "for domain-specific analysis planning."
        ),
        "confidence_score": 1.0,
        "supporting_evidence": {"assigned_specialist": specialist, "target_category": category},
        "alternatives_considered": [],
    }

    reasoning_steps = list(state.get("reasoning_steps", [])) + [reasoning_step]

    return {
        "recommended_specialist": specialist,
        "reasoning_steps": reasoning_steps,
    }
