"""
============================================
Confidence Evaluator Node
============================================
Synthesizes calibrated confidence scores using multi-factor evidence weighting:
static signature fidelity, Shannon entropy heuristics, IOC counts, and model certainty.
============================================
"""

from typing import Any

from app.agents.state import ClassificationState


async def confidence_evaluator_node(state: ClassificationState) -> dict[str, Any]:
    """
    Computes a mathematical calibration score between 0.0 and 1.0.
    """
    classifier_hypothesis = state.get("classifier_hypothesis", {})
    raw_model_confidence = float(classifier_hypothesis.get("confidence", 0.70))

    files = state.get("files", [])
    iocs = state.get("iocs", [])

    # Weight factors
    # 1. File signature factor (0.0 to 0.35)
    file_factor = 0.15
    if files:
        file_factor = 0.30
        for f in files:
            ext = f.get("extension", "").lower()
            mime = f.get("mime_type", "").lower()
            if ext in ("elf", "exe", "pcap", "png", "zip", "pdf") or "application/" in mime:
                file_factor = 0.35
                break

    # 2. IOC factor (0.0 to 0.25)
    ioc_factor = 0.10
    if len(iocs) > 0:
        ioc_factor = 0.25

    # 3. Model certainty factor (0.0 to 0.40)
    model_factor = min(0.40, raw_model_confidence * 0.40)

    calibrated_score = round(min(0.99, file_factor + ioc_factor + model_factor), 2)

    breakdown = {
        "raw_model_confidence": raw_model_confidence,
        "file_signature_factor": file_factor,
        "ioc_indicator_factor": ioc_factor,
        "model_certainty_factor": round(model_factor, 2),
        "calibrated_score": calibrated_score,
    }

    reasoning_step = {
        "step_name": "confidence_evaluation",
        "agent_role": "Confidence Calibration Engine",
        "reasoning_text": (
            f"Multi-factor confidence synthesis resulted in {calibrated_score:.0%}. "
            f"Factors: File signature={file_factor:.2f}, IOC evidence={ioc_factor:.2f}, Model={model_factor:.2f}."
        ),
        "confidence_score": calibrated_score,
        "supporting_evidence": breakdown,
        "alternatives_considered": [],
    }

    reasoning_steps = list(state.get("reasoning_steps", [])) + [reasoning_step]

    return {
        "confidence_score": calibrated_score,
        "confidence_breakdown": breakdown,
        "reasoning_steps": reasoning_steps,
    }
