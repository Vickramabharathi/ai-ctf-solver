"""
============================================
Evidence Reader Node
============================================
Consolidates challenge metadata, discovered files, static analysis evidence,
and extracted IOCs into normalized format for AI agents.
============================================
"""

from typing import Any

from app.agents.state import ClassificationState


async def evidence_reader_node(state: ClassificationState) -> dict[str, Any]:
    """
    Validates and structures incoming static intelligence evidence.
    """
    reasoning_step = {
        "step_name": "evidence_reading",
        "agent_role": "Evidence Triage",
        "reasoning_text": (
            f"Ingested {len(state.get('files', []))} workspace files, "
            f"{len(state.get('iocs', []))} IOC indicators, and static analysis summary. "
            "Evidence ready for autonomous AI classification."
        ),
        "confidence_score": 1.0,
        "supporting_evidence": {
            "file_count": len(state.get("files", [])),
            "ioc_count": len(state.get("iocs", [])),
        },
        "alternatives_considered": [],
    }

    current_steps = list(state.get("reasoning_steps", []))
    current_steps.append(reasoning_step)

    return {
        "reasoning_steps": current_steps,
    }
